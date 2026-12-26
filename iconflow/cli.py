# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 snowyukitty · https://ai-iconflow.com
"""Command-line interface.

    python -m iconflow build  master.svg --out ./out --targets web,tauri,tray
    python -m iconflow review --config iconflow.toml --html review.html
    python -m iconflow check  master.svg
    python -m iconflow ladder master.svg --sheet work/app/ladder.png
    python -m iconflow neighbours master.svg --config iconflow.toml --sheet work/app/neighbours.png
    python -m iconflow render master.svg --sizes 256,64 --out icon.png
    python -m iconflow new    gradient-glow --out master.svg
    python -m iconflow init   --essence flow --targets web,electron,tray
    python -m iconflow ship   --config iconflow.toml --review master-review.json
    python -m iconflow doctor
    python -m iconflow shortcut --target app.vbs --icon build/icon.ico --name "My App"
    python -m iconflow shortcut --powershell-script launch.ps1 --icon build/icon.ico --name "My App"
    python -m iconflow case new --slug my-app --essence save --device "letterform fusion" ...
    python -m iconflow case stats
    python -m iconflow setup
    python -m iconflow demo   --out ./iconflow-demo [--json]
    python -m iconflow docs   DESIGN_PLAYBOOK
    python -m iconflow skill  install

``doctor``, ``check``, ``review``, ``ship``, ``ladder``, ``neighbours``, ``family``, and
``demo`` accept ``--json`` and
then follow docs/AGENT_CONTRACT.md: stdout carries exactly one envelope, human
lines go to stderr, and the exit code is 0 (ok), 1 (blocked by an IconFlow
gate), or 2 (usage, configuration, or runtime failure).
"""
from __future__ import annotations

import argparse
import contextlib
import hashlib
import importlib.metadata
import importlib.resources
import json
import math
import os
import re
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path

from . import agentkit
from . import ladder as _LADDER
from . import neighbours as _NEIGHBOURS
from .styles import PRESETS, STYLE_CATALOG

# Commands whose result is a machine-readable Report (docs/AGENT_CONTRACT.md).
JSON_COMMANDS = frozenset({
    "doctor", "check", "review", "ship", "demo", "ladder", "neighbours", "family",
    "score", "budget", "brand", "choose",
})
DEMO_FILES = ("master.svg", "tray.svg", "maskable.svg", "iconflow.toml", "master-review.json")
JSON_HELP = "emit one docs/AGENT_CONTRACT.md envelope on stdout; human lines go to stderr"
EXIT_CODE_EPILOG = """exit codes (every command; docs/AGENT_CONTRACT.md):
  0  completed, no gating failure (advisories allowed)
  1  blocked by an IconFlow gate: check warnings, stale receipt, axis < 4, doctor FAIL
  2  usage, configuration, or runtime failure: bad flag, missing file, Chromium error"""

# `demo` is the only command that copies IconFlow's own identity into a
# directory the user chose, so the directory has to say what it is holding.
DEMO_NOTICE = """# What is in this directory

This is **IconFlow's own product mark** — the Petal Haypile family — copied here
so `iconflow demo` can prove the engine end to end against a real, source-bound
review receipt. A green run means the whole pipeline works on a design that
genuinely passed the quality gate.

**It is not a starting point for your icon.** These files are IconFlow's
finished artwork and identity — and so is everything `ship` just built from
them, including every `.ico`, `.icns`, and `.png` under `build/` and `icons/`
in this directory:

- licensed CC BY 4.0 (attribution required), and
- covered by the IconFlow trademark policy, which no copyright licence grants.

Shipping any of it as your product's identity is a trademark problem no
copyright licence solves.

## To design your own icon instead

    iconflow init --out iconflow.toml
    iconflow styles
    iconflow new <preset> --out work/<slug>/a.svg

The technique scaffolds behind `iconflow new` are CC0 public domain, and
**whatever you design from them is entirely yours** — no attribution, no
share-alike, commercial use unrestricted. Run `iconflow license` for the full
picture, or follow the complete procedure with `iconflow skill print`.
"""


@dataclass
class Report:
    """Outcome of one command in the Agent Contract v1 envelope shape.

    Commands keep printing their human lines; this object carries the same
    facts with stable codes so ``--json`` never has to parse prose.
    """

    command: str
    exit_code: int = 0
    warnings: list[dict] = field(default_factory=list)
    advisories: list[dict] = field(default_factory=list)
    outputs: dict = field(default_factory=dict)
    errors: list[dict] = field(default_factory=list)

    def warn(self, code: str, message: str) -> None:
        """Record a gating finding; the command is blocked (exit 1) unless it errors."""
        self.warnings.append({"code": code, "message": str(message)})
        self.exit_code = max(self.exit_code, 1)

    def advise(self, code: str, message: str) -> None:
        """Record a non-gating finding; it never changes the exit code."""
        self.advisories.append({"code": code, "message": str(message)})

    def error(self, code: str, message: str) -> None:
        """Record a usage, configuration, or runtime failure (exit 2)."""
        self.errors.append({"code": code, "message": str(message)})
        self.exit_code = 2

    @property
    def status(self) -> str:
        return {0: "ok", 1: "blocked"}.get(self.exit_code, "error")

    def envelope(self) -> dict:
        return {
            "schema": 1,
            "command": self.command,
            "status": self.status,
            "exit_code": self.exit_code,
            "warnings": list(self.warnings),
            "advisories": list(self.advisories),
            "outputs": dict(self.outputs),
            "errors": list(self.errors),
        }


def _abs(path: str | Path | None) -> str | None:
    """Absolute string form for envelope paths (``None`` stays ``None``)."""
    if path is None:
        return None
    return os.path.abspath(Path(path).expanduser())


def _shell_quote(value: str, platform: str | None = None) -> str:
    """Quote a copy-paste argument for the shell this platform's users have.

    Both are single-quoted literals: PowerShell (Windows' shell) doubles an
    inner apostrophe, POSIX closes and reopens the quote. Neither expands
    ``$`` or a backquote inside them (PF13, IR11).
    """
    platform = platform or sys.platform
    if platform.startswith("win"):
        if value and not re.search(r"[^\w@%+=:,./\\-]", value):
            return value
        return "'" + value.replace("'", "''") + "'"
    if value and not re.search(r"[^\w@%+=:,./-]", value):
        return value
    return "'" + value.replace("'", "'\\''") + "'"


def _shell_command(executable: str, platform: str | None = None) -> str:
    """An executable path, quoted so the line runs when pasted (PF13).

    PowerShell treats a quoted string at the start of a line as a value, not
    a command; the call operator ``&`` makes it one.
    """
    platform = platform or sys.platform
    quoted = _shell_quote(executable, platform)
    return f"& {quoted}" if platform.startswith("win") and quoted != executable else quoted


def _toolchain() -> dict[str, str | None]:
    """Versions the Review Packet records as provenance (never as authority)."""
    # The code that ran (see plan.toolchain), not installed metadata.
    from . import __version__ as iconflow_version
    try:
        import PIL
        pillow_version = getattr(PIL, "__version__", None)
    except ImportError:
        pillow_version = None
    chromium_version = None
    try:
        import playwright
        catalog = Path(playwright.__file__).resolve().parent / "driver" / "package" / "browsers.json"
        for browser in json.loads(catalog.read_text(encoding="utf-8")).get("browsers", []):
            if browser.get("name") == "chromium":
                chromium_version = browser.get("browserVersion") or None
                break
    except (ImportError, OSError, ValueError, AttributeError):
        chromium_version = None
    return {"iconflow": iconflow_version, "chromium": chromium_version, "pillow": pillow_version}


def _file_sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _version_at_least(current: str, required: tuple[int, ...]) -> bool:
    """Compare the numeric release prefix without adding a packaging dependency."""

    match = re.match(r"\s*(\d+(?:\.\d+)*)", current)
    if not match:
        return False
    parts = tuple(int(part) for part in match.group(1).split("."))
    width = max(len(parts), len(required))
    return parts + (0,) * (width - len(parts)) >= required + (0,) * (width - len(required))


def _csv(*values: str) -> list[str]:
    """Expand repeatable comma-separated CLI values into a clean list."""

    return [item.strip() for value in values for item in value.split(",") if item.strip()]


def _resource(package: str, name: str):
    """Return a packaged resource path/Traversable (see :mod:`iconflow.agentkit`)."""

    return agentkit.resource(package, name)


def _cmd_build(a) -> int:
    from .build import build
    try:
        web_options = _web_options(a)
    except ValueError as e:
        print(f"iconflow build: {e}", file=sys.stderr)
        return 2
    targets = [t.strip() for t in a.targets.split(",") if t.strip()]
    try:
        produced = build(
            a.master, a.out, targets,
            name=a.name, theme_color=a.theme, bg_color=a.bg,
            electron_radius=a.electron_radius, tray_ts=a.tray_ts,
            color_scheme=a.color_scheme, web_options=web_options,
            optimize_png=not a.no_optimize,
            tray_svg=a.tray_svg,
            tray_template_mode=a.tray_template_mode,
            maskable_scale=a.maskable_scale,
            maskable_svg=a.maskable_svg,
            monochrome_svg=a.monochrome_svg,
            ios_dark_svg=a.ios_dark_svg,
            ios_variants=a.ios_variants,
        )
    except ValueError as e:
        print(f"iconflow build: {e}", file=sys.stderr)
        return 2
    print(f"Built {len(produced)} files into {a.out}:")
    for p in produced:
        print(f"  {p}")
    print("Next (self-evolution loop): record this design —")
    print('  python -m iconflow case new --slug <slug> --essence <word> --device "<signature device>" \\')
    print('      --first "legibility=4 ..." --final "legibility=5 ..." --lesson "<reusable rule>"')
    return 0


def _cmd_init(a) -> int:
    from .casebook import normalize_detail, normalize_taxonomy
    from .config import ConfigError, IconFlowConfig, write_config

    try:
        targets = _init_targets(a)
        config = IconFlowConfig(
            source=Path(a.out),
            name=a.name or Path.cwd().name or "App",
            master=a.master,
            output=a.build_out,
            casebook=a.casebook,
            app_intent=a.app_intent,
            user_job=a.user_job,
            essence=a.essence,
            personality=_csv(*a.personality),
            palette=_csv(*a.palette),
            cliches=_csv(*a.cliche),
            signature_device=normalize_detail(a.signature_device),
            device_family=normalize_taxonomy(a.device_family),
            device_detail=normalize_detail(a.device_detail),
            concept_lens=normalize_taxonomy(a.concept_lens),
            targets=targets,
            theme_color=a.theme,
            background_color=a.bg,
            tray_svg=a.tray_svg,
            tray_template_mode=a.tray_template_mode,
            # A fresh project opts into the neighbourhood advisories; only an
            # avoid entry it adds later can gate (docs/NEIGHBOURHOOD.md).
            neighbours_declared=True,
        )
        path = write_config(config, force=a.force)
    except (ConfigError, ValueError) as exc:
        print(f"iconflow init: {exc}", file=sys.stderr)
        return 2
    print(f"Project workflow -> {path}")
    print("Next: fill the brief, diverge, then export a Review Lab receipt before `iconflow ship`.")
    return 0


def _init_targets(a) -> list[str]:
    """``--targets``, or the targets detected from the project, confirmed if interactive."""
    from .build import normalize_targets
    from .detect import detect_targets

    if a.targets.strip().lower() != "auto":
        return normalize_targets(_csv(a.targets))
    detected = detect_targets(Path(a.out).expanduser().resolve(strict=False).parent)
    if detected:
        print("Detected targets from this project:")
        for item in detected:
            print(f"  {item.target:9s} {item.reason}")
        proposal = [item.target for item in detected]
    else:
        print("No project files suggest a target; proposing web (a favicon set).")
        proposal = ["web"]
    if sys.stdin.isatty() and not a.yes:
        try:
            answer = input(f"Targets [{','.join(proposal)}]: ").strip()
        except EOFError:
            answer = ""
        if answer:
            return normalize_targets(_csv(answer))
    return normalize_targets(proposal)


def _ship_approval(a):
    """Resolve the reviewed approval ``ship`` must honour.

    Returns ``(config, master, receipt, scores, contract_sha256, sources)``,
    where ``sources`` maps each source role to the normalised SHA-256 the
    approval bound (0.9: ship refuses captured bytes that differ). Raises
    :class:`ConfigError` with a gate ``code`` when IconFlow's own rules block
    the ship, and a plain one when the configuration itself is invalid.
    """

    from .casebook import parse_scores
    from .config import (
        GATE_NOT_READY, GATE_STALE_CONTRACT, GATE_STALE_SOURCE, ConfigError,
        config_review_contract_digest, load_config, load_review_receipt,
        svg_sha256, validate_ship_scores,
    )

    config = load_config(a.config)
    master = config.master_path
    if not master.is_file():
        raise ConfigError(f"master SVG not found: {master}")
    if a.review:
        receipt = load_review_receipt(a.review, config)
        return (config, master, receipt, receipt.scores, receipt.contract_sha256,
                _approved_sources(receipt.source_sha256, receipt.build))

    scores = parse_scores(a.scores) if a.scores is not None else config.review_scores
    validate_ship_scores(scores)
    if config.review_status not in {"approved", "shipped"}:
        raise ConfigError(
            "review.status must be 'approved' (or provide a ready Review Lab receipt)",
            code=GATE_NOT_READY,
        )
    if not config.review_source_sha256:
        raise ConfigError(
            "approved config fallback requires review.source_sha256 "
            "(or provide a ready Review Lab receipt)",
            code=GATE_NOT_READY,
        )
    if config.review_source_sha256 != svg_sha256(master):
        raise ConfigError(
            "approved config review is stale: review.source_sha256 does not "
            "match the current master SVG",
            code=GATE_STALE_SOURCE,
        )
    if not config.review_contract_sha256:
        raise ConfigError(
            "approved config fallback requires review.contract_sha256 "
            "from the reviewed contract (or provide a ready Review Lab receipt)",
            code=GATE_NOT_READY,
        )
    build = config.build_contract()
    if config.review_contract_sha256 != config_review_contract_digest(config, build=build):
        raise ConfigError(
            "approved config review is stale: review.contract_sha256 does not "
            "match the current source, project, targets, or visual transforms",
            code=GATE_STALE_CONTRACT,
        )
    return (config, master, None, scores, config.review_contract_sha256,
            _approved_sources(config.review_source_sha256, build))


def _approved_sources(master_sha256: str, build) -> dict:
    """Source role -> the normalised SHA-256 an approval bound (None: not bound)."""
    build = build or {}
    return {
        "master": master_sha256,
        "tray": build.get("tray_source_sha256"),
        "maskable": build.get("maskable_source_sha256"),
        "monochrome": build.get("monochrome_source_sha256"),
        "ios_dark": build.get("ios_dark_source_sha256"),
    }


def _audit_line(inputs) -> str:
    """One human line naming every input the audit used."""
    described = inputs.describe()
    parts = [
        f"targets {','.join(described['targets'])}",
        f"background {described['background_color']}",
        f"{described['color_scheme']} scheme",
    ]
    if described["maskable_audit"]:
        source = Path(described["maskable_source"]).name if described["maskable_source"] else "master"
        parts.append(f"maskable {source} @ {described['maskable_scale']:g}")
    else:
        parts.append("no maskable audit")
    if described["tray_source"]:
        parts.append(f"tray {Path(described['tray_source']).name} ({described['tray_template_mode']})")
    if "ios_variants" in described:
        dark = described["ios_dark_source"]
        parts.append(f"ios {described['ios_variants']}"
                     + (f" (dark {Path(dark).name})" if dark else ""))
    if described["neighbours"]:
        parts.append("[neighbours] declared")
    return "Audit inputs: " + "; ".join(parts)


class AuditAdvisories:
    """An audit result seen only for its advisories (``ship`` gates warnings itself)."""

    def __init__(self, result):
        self.warnings = []
        self.advisories = result.advisories


def _record_audit(result, report: "Report", *, label: str = "") -> None:
    """Print and record a shared audit's findings the same way in every command."""
    from .qa import warning_code

    for warning in result.warnings:
        report.warn(warning_code(warning), warning)
    for advisory in result.advisories:
        code = warning_code(advisory)
        kind = (
            "tray template " if code.startswith("tray-")
            else "neighbourhood " if code.startswith("neighbour-")
            else label
        )
        print(f"  ~ {kind}advisory: {advisory}")
        report.advise(code, advisory)


def _advise_neighbourhood(hood, report: Report) -> None:
    """Print and record a neighbourhood's advisories; collisions are gated by the caller."""
    if hood is None:
        return
    for advisory in hood.findings()[1]:
        print(f"  ~ neighbourhood advisory: {advisory}")
        report.advise(advisory.code, advisory)


def _cmd_ship(a) -> Report:
    """Run the fail-closed quality gate, then publish the plan it approved.

    One state machine (0.9, F02): every source is captured once (the approval
    is validated by hashing the sources just before, F6-03), the plan is
    computed (or loaded) from those bytes, the audit measures the plan's own
    files, and only then is one outcome chosen, in 0.8's order — automated
    warnings first, then a plan that cannot be built or replayed, then drift.
    A failure that was deferred never reaches the report unless it is the
    outcome, because :class:`Report` fixes the exit code as it records.
    """

    from .audit import resolve_inputs, run_audit
    from .config import GATE_CODES, GATE_NOT_READY, GATE_QA_WARNINGS, ConfigError
    from .plan import (
        GATE_PLAN_DRIFT, GATE_PLAN_REPLAY, PlanError, audit_evidence, capture_sources, compare,
        compute_plan, consumed, frozen_view, load_plan, plan_parameters, write_plan,
    )
    from .qa import warning_code
    from .session import RenderSession

    report = Report("ship")
    try:
        config, master, receipt, scores, contract_sha256, approved_sources = _ship_approval(a)
    except ConfigError as exc:
        print(f"iconflow ship: {exc}", file=sys.stderr)
        if exc.code in GATE_CODES:
            report.warn(exc.code, str(exc))
        else:
            report.error("config", str(exc))
        return report
    except ValueError as exc:
        print(f"iconflow ship: {exc}", file=sys.stderr)
        report.error("config", str(exc))
        return report

    try:
        inputs = resolve_inputs(config=config)
    except (OSError, RuntimeError, ValueError) as exc:
        print(f"iconflow ship: QA could not run: {exc}", file=sys.stderr)
        report.error("runtime", f"QA could not run: {exc}")
        return report
    print(_audit_line(inputs))
    # Reported from here on, whatever the outcome (F09): the inputs resolved.
    report.outputs = {"audit": inputs.describe()}

    approved = receipt.plan if receipt else None
    if "ios" in config.targets and approved is None:
        # iOS ships appearances a person must have seen (0.10, C-F11): an
        # approval without the plan it reviewed names no pixels at all.
        note = ("an approval that ships ios must carry the render plan it reviewed; "
                "review with the Review Lab or `review --evidence` and score it, "
                "then ship that receipt")
        print(f"iconflow ship: {note}", file=sys.stderr)
        report.warn(GATE_NOT_READY, note)
        return report
    kwargs = _plan_kwargs(_config_review_options(config), config)
    replay = bool(getattr(a, "plan", None))
    output_path = (
        Path(os.path.abspath(Path(a.out).expanduser()))
        if a.out else config.output_path
    )
    from .build import output_link, project_base

    # ship checks the absolute destination it writes (build() and the legacy
    # writers check the path they are given, as the OS resolves it): --out
    # from the working directory, the configured output from the config's
    # folder (PF02). Reported where write_plan's own refusal of a linked
    # output always was, after every gate, so it never hides a gate (IR04).
    try:
        # output_path is the absolute path write_plan writes; the check
        # resolves that same path (SV01).
        link = output_link(output_path,
                           base=None if a.out else project_base(config.source.parent))
        output_problem = (None if link is None
                          else f"output directory goes through a link or junction: {link}")
    except OSError as exc:
        # Held like the link itself: an output that cannot be inspected is
        # reported after every gate, never instead of one (VR02).
        output_problem = f"output directory cannot be checked: {exc}"
    try:
        # Every source, once: the plan, the audit and the approval check below
        # all measure these bytes (F01).
        everything = capture_sources(
            master, kwargs["targets"], tray_svg=kwargs["tray_svg"],
            maskable_svg=kwargs["maskable_svg"], monochrome_svg=kwargs["monochrome_svg"],
            ios_dark_svg=kwargs["ios_dark_svg"], ios_variants=kwargs["ios_variants"],
            consumed_only=False,
        )
        sources = consumed(everything, kwargs["targets"], tray_svg=kwargs["tray_svg"],
                           maskable_svg=kwargs["maskable_svg"],
                           monochrome_svg=kwargs["monochrome_svg"],
                           ios_dark_svg=kwargs["ios_dark_svg"],
                           ios_variants=kwargs["ios_variants"])
    except (OSError, ValueError) as exc:
        print(f"iconflow ship: could not read the sources: {exc}", file=sys.stderr)
        report.error("runtime", f"could not read the sources: {exc}")
        return report
    moved = _unapproved_sources(everything, approved_sources)
    if moved:
        message = ("a source changed after its approval was checked ("
                   + ", ".join(moved) + "); nothing was written — run ship again")
        print(f"iconflow ship: {message}", file=sys.stderr)
        report.error("source-changed", message)
        return report

    with frozen_view(everything), RenderSession() as session:
        renderer = session.rasterizer(config.color_scheme)
        plan = None
        # (kind, code, message): held until an outcome is chosen.
        plan_failure = None
        try:
            if replay:
                # The reviewed bytes, verified and published without re-rendering.
                plan = load_plan(Path(a.plan).expanduser())
            else:
                plan = compute_plan(master, **kwargs, rasterizer=renderer, sources=sources)
        except PlanError as exc:
            plan_failure = ("warn", GATE_PLAN_REPLAY, str(exc))
        except (OSError, RuntimeError, ValueError) as exc:
            plan_failure = ("error", "runtime", f"build failed: {exc}")
        except Exception as exc:  # noqa: BLE001 - only the renderer's own errors
            if not _renderer_error(exc):
                raise
            plan_failure = ("error", "runtime", f"build failed: {exc}")

        problems: list[str] = []
        if replay and plan is not None:
            try:
                problems = _replay_problems(plan, approved, config, kwargs, plan_parameters,
                                            sources=sources)
            except Exception as exc:  # noqa: BLE001 - a malformed plan is a refusal, not a crash
                problems = [f"the saved plan cannot be checked: {exc}"]
        # The audit measures the plan's own files when the plan may be shipped;
        # a replay that will be refused is never measured as if it were ours.
        if plan is not None and not problems and plan_failure is None:
            # A plan that cannot stand as audit evidence (a file or frame its
            # targets ship is missing) is a plan failure, decided after QA like
            # any other, never a crash in the middle of the audit (N02).
            try:
                audit_evidence(plan)
                if inputs.ios_audited:
                    from .audit import check_ios_plan, ios_sources

                    def captured(role):
                        source = everything.get(role)
                        return source.text if source is not None else None

                    check_ios_plan(plan, inputs, *ios_sources(inputs, captured))
            except PlanError as exc:
                plan_failure = ("warn", GATE_PLAN_REPLAY,
                                f"the plan cannot be published as reviewed: {exc}")
        audited_plan = (plan if plan is not None and not problems and plan_failure is None
                        else None)
        try:
            audit = run_audit(inputs, rasterizer=renderer, plan=audited_plan, sources=everything)
        except (OSError, RuntimeError, ValueError) as exc:
            print(f"iconflow ship: QA could not run: {exc}", file=sys.stderr)
            report.error("runtime", f"QA could not run: {exc}")
            return report
        except Exception as exc:  # noqa: BLE001
            if not _renderer_error(exc):
                raise
            print(f"iconflow ship: QA could not run: {exc}", file=sys.stderr)
            report.error("runtime", f"QA could not run: {exc}")
            return report

        check = compare(approved, plan) if plan is not None else None
        mode = "replayed" if replay else "rendered"
        if check is not None:
            # Reported whatever the outcome, so a blocked ship still says what it
            # measured and what differed (R07). Recording facts never changes
            # the exit code; only the gates below do.
            report.outputs["plan"] = {**check.describe(plan), "mode": mode,
                                      "audited": audit.audited, "audit_frames": audit.frames}
        # A declared collision is a QA warning like any other and blocks the ship
        # through the same door; advisories only inform, and are reported here so
        # a ship is not the one place they go unseen.
        warnings = audit.warnings
        _record_audit(AuditAdvisories(audit), report)
        if warnings:
            print(f"SHIP BLOCKED — automated check found {len(warnings)} warning(s):",
                  file=sys.stderr)
            report.warn(
                GATE_QA_WARNINGS, f"automated check found {len(warnings)} warning(s)",
            )
            for warning in warnings:
                print(f"  ! {warning}", file=sys.stderr)
                report.warn(warning_code(warning), warning)
            print("Fix the warnings, regenerate review.png, and rescore before shipping.",
                  file=sys.stderr)
            return report
        if plan_failure is not None:
            kind, code, message = plan_failure
            print(f"iconflow ship: {message}", file=sys.stderr)
            (report.warn if kind == "warn" else report.error)(code, message)
            return report

        if replay:
            if problems:
                print("SHIP BLOCKED — the saved plan cannot be published as reviewed:",
                      file=sys.stderr)
                for problem in problems:
                    print(f"  ! {problem}", file=sys.stderr)
                    report.warn(GATE_PLAN_REPLAY, problem)
                return report
        elif check.verified is False:
            print("SHIP BLOCKED — these pixels are not the pixels that were reviewed "
                  f"({len(check.drift)} file(s) differ):", file=sys.stderr)
            for kind, paths in (("changed", check.changed), ("added", check.added),
                                ("removed", check.removed)):
                for path in paths:
                    print(f"  ! {kind}: {path}", file=sys.stderr)
            report.warn(GATE_PLAN_DRIFT, "rendered output differs from the reviewed plan: "
                        + ", ".join(check.drift))
            if dict(check.approved_toolchain or {}) != dict(plan.toolchain):
                print(f"  The toolchain changed since the review ({_toolchain_delta(check.approved_toolchain, plan.toolchain)}); "
                      "that explains the drift but does not approve it.", file=sys.stderr)
            print("  Publish the reviewed bytes with `ship --plan <evidence>/plan`, or review again.",
                  file=sys.stderr)
            return report
    try:
        if output_problem is not None:
            raise ValueError(output_problem)
        produced = write_plan(plan, output_path)
    except (OSError, ValueError) as exc:
        print(f"iconflow ship: build failed: {exc}", file=sys.stderr)
        report.error("runtime", f"build failed: {exc}")
        return report
    if check.verified is None:
        note = ("the approval carries no render plan (written before 0.8, or kept portable "
                "on purpose), so the shipped pixels are not compared with reviewed ones")
        print(f"  ~ plan-unbound: {note}")
        report.advise("plan-unbound", note)
    else:
        print(f"Render plan verified: {plan.digest[:12]} "
              + ("(byte for byte)" if check.bytes_verified else "(same pixels, re-encoded bytes)"))
    if audit.audited:
        measured = sorted({str(origin["file"]) for origin in audit.frames.values()
                           if origin.get("from") == "plan"})
        print("Audit measured the shipped files: " + ", ".join(measured))
    print(f"SHIP PASSED — built {len(produced)} files into {output_path}:")
    for path in produced:
        print(f"  {path}")
    print(f"Review scores: " + ", ".join(f"{axis}={scores[axis]}" for axis in scores))
    if receipt:
        print(f"Review receipt: {receipt.source}")
        surface = receipt.review_surface or {}
        if surface.get("interactive_lab") is False:
            print("Review surface: headless evidence — the interactive Review Lab was not "
                  "used (recorded in the receipt; record it in the case too).")
        from .headless import compare_opinion

        for opinion in receipt.second_opinions or []:
            for note in compare_opinion(scores, opinion.get("scores", {})):
                print(f"  ~ second-opinion advisory: {note}")
                report.advise("second-opinion-dissent", note)
    print(f"Record the shipped case in: {config.casebook_path}")
    report.outputs = {
        "files": [_abs(output_path / path) for path in produced],
        "receipt": _abs(receipt.source) if receipt else None,
        # The exact bytes of the receipt this run validated (F08); null for
        # an approval through the config's [review] table. It identifies the
        # approval; it does not authenticate it (docs/TRUST.md).
        "receipt_sha256": receipt.sha256 if receipt else None,
        "source_sha256": sources["master"].sha256,
        "contract_sha256": contract_sha256,
        "scores": dict(scores),
        # Review Packet v1: provenance recorded when present, never required.
        "toolchain": _toolchain(),
        "artifacts": receipt.artifacts if receipt else None,
        "reviewer": receipt.reviewer if receipt else None,
        "review_surface": receipt.review_surface if receipt else None,
        "audit": inputs.describe(),
        "plan": {**check.describe(plan), "mode": mode,
                 "audited": audit.audited, "audit_frames": audit.frames},
    }
    return report


def _unapproved_sources(sources, approved: dict) -> list[str]:
    """Captured roles whose bytes are not the ones the approval bound (F01)."""
    return sorted(role for role, source in sources.items()
                  if approved.get(role) is not None and source.sha256 != approved[role])


def _renderer_error(exc: BaseException) -> bool:
    """A failure raised by the rendering engine itself (Playwright's own errors).

    They are not ``RuntimeError``s, so without this a Chromium crash escaped
    as a traceback instead of an exit-2 envelope.
    """
    return type(exc).__module__.split(".")[0] == "playwright"


def _toolchain_delta(before, after) -> str:
    before, after = dict(before or {}), dict(after or {})
    changed = [f"{key} {before.get(key)} -> {after.get(key)}"
               for key in sorted(set(before) | set(after)) if before.get(key) != after.get(key)]
    return "; ".join(changed) or "no difference recorded"


def _replay_problems(plan, approved, config, kwargs, plan_parameters, *,
                     sources=None) -> list[str]:
    """Why a saved plan may not be published as the reviewed output (empty: it may).

    ``sources`` are the command's captured snapshots; the saved plan's inputs
    are compared with those bytes, never with a file reopened later.
    """
    from .config import svg_sha256

    from .plan import compare, consumed_roles

    def current(role, path):
        if sources is not None and role in sources:
            return sources[role].sha256
        return svg_sha256(path) if path is not None and Path(path).is_file() else None

    problems = []
    if approved is None:
        problems.append("the review receipt carries no plan, so there are no reviewed bytes "
                        "to replay; ship without --plan, or review again")
        return problems
    if plan.artifact_digest != approved["artifact_digest"]:
        problems.append("the saved plan's bytes are not the bytes the receipt approved")
    if plan.provenance_digest != approved["provenance_digest"]:
        problems.append("the saved plan's sources or settings are not the ones the receipt approved")
    # The receipt binds the content and every file's bytes as well as the two
    # aggregates; a replay must agree with all of them, or a binding that
    # contradicts itself would publish with verified=false (PF01).
    check = compare(approved, plan)
    if not check.verified:
        problems.append("the saved plan's content is not the content the receipt approved: "
                        + (", ".join(check.drift) or "the content digest differs"))
    contradicted = sorted(r.path for r in plan.files
                          if r.path in approved["files"]
                          and approved["files"][r.path]["sha256"] != r.sha256)
    if contradicted:
        problems.append("the receipt's per-file byte hashes contradict the saved plan: "
                        + ", ".join(contradicted))
    expected_roles = consumed_roles(
        kwargs["targets"], tray_svg=config.tray_svg_path,
        maskable_svg=config.maskable_svg_path, monochrome_svg=config.monochrome_svg_path,
        ios_dark_svg=config.ios_dark_svg_path, ios_variants=config.ios_variants,
    )
    if set(plan.inputs) != expected_roles:
        problems.append("the saved plan was made from other sources than iconflow.toml names: "
                        f"{', '.join(sorted(plan.inputs))} against {', '.join(sorted(expected_roles))}")
    expected = plan_parameters(
        kwargs["targets"], name=kwargs["name"], theme_color=kwargs["theme_color"],
        bg_color=kwargs["bg_color"], electron_radius=kwargs["electron_radius"],
        tray_ts=kwargs["tray_ts"], color_scheme=kwargs["color_scheme"], web_options=None,
        optimize_png=kwargs["optimize_png"], tray_template_mode=kwargs["tray_template_mode"],
        maskable_scale=kwargs["maskable_scale"], maskable_svg=kwargs["maskable_svg"],
        ios_variants=kwargs["ios_variants"],
    )
    recorded = json.loads(json.dumps(dict(_plain(plan.parameters))))
    if recorded != json.loads(json.dumps(expected)):
        changed = sorted(k for k in set(recorded) | set(expected) if recorded.get(k) != expected.get(k))
        problems.append("the saved plan was made with other settings than iconflow.toml now has: "
                        + ", ".join(changed))
    master = plan.inputs.get("master", {})
    if master.get("sha256") != current("master", config.master_path):
        problems.append("the saved plan was rendered from a different master SVG")
    for role, path in (("tray", config.tray_svg_path), ("maskable", config.maskable_svg_path),
                       ("monochrome", config.monochrome_svg_path),
                       ("ios_dark", config.ios_dark_svg_path)):
        if role not in expected_roles:
            continue
        recorded_source = plan.inputs.get(role) or {}
        digest = current(role, path)
        if digest is None or recorded_source.get("sha256") != digest:
            problems.append(f"the saved plan's {role} source no longer matches iconflow.toml")
    return problems


def _plain(value):
    from .plan import _thaw

    return _thaw(value)


def _parse_pairs(items: list[str], *, value_json: bool) -> dict:
    parsed: dict[str, object] = {}
    for item in items or []:
        if "=" not in item:
            raise ValueError(f"expected KEY=VALUE, got '{item}'")
        key, raw_value = item.split("=", 1)
        key = key.strip()
        if not key:
            raise ValueError(f"empty metadata key in '{item}'")
        if value_json:
            try:
                parsed[key] = json.loads(raw_value)
            except json.JSONDecodeError:
                parsed[key] = raw_value
        else:
            parsed[key] = raw_value
    return parsed


def _web_options(a):
    from .htmlhead import WebMetaOptions
    return WebMetaOptions(
        path_prefix=a.path_prefix,
        relative_paths=a.relative_paths,
        short_name=a.short_name,
        description=a.description,
        start_url=a.start_url,
        scope=a.scope,
        display=a.display,
        orientation=a.orientation,
        lang=a.lang,
        dir=a.dir,
        categories=[c.strip() for c in a.categories.split(",") if c.strip()],
        app_id=a.app_id,
        manifest_extra=_parse_pairs(a.manifest_extra, value_json=True),
        head_meta={k: str(v) for k, v in _parse_pairs(a.head_meta, value_json=False).items()},
        windows_tiles=a.windows_tiles,
        tile_color=a.tile_color,
    )


def _cmd_review(a) -> Report:
    from dataclasses import replace as _replace

    from .audit import resolve_inputs, run_audit
    from .config import ConfigError, load_config
    from .plan import capture_sources, changed_sources, consumed, frozen_view
    from .review import (
        ReviewOptions, contact_sheet, interactive_review, ladder_sheet,
        neighbour_sheet, receipt_seed, receipt_template,
    )
    from .session import RenderSession

    report = Report("review")
    try:
        config = load_config(a.config) if a.config else None
        inputs = resolve_inputs(
            config=config, master=a.master,
            targets=_csv(a.targets) if a.targets else None,
            background_color=a.bg, color_scheme=a.color_scheme,
            tray_svg=a.tray_svg, tray_template_mode=a.tray_template_mode,
        )
        master = inputs.master
        if not master.is_file():
            raise ConfigError(f"master SVG not found: {master}")
        targets = list(inputs.targets)
        background = inputs.background_color
        color_scheme = inputs.color_scheme
        electron_radius = (
            a.electron_radius if a.electron_radius is not None
            else config.electron_radius if config else 0.0
        )
        tray_svg = inputs.tray_svg
        tray_template_mode = inputs.tray_template_mode
        print(_audit_line(inputs))
        options = ReviewOptions(
            name=a.name or (config.name if config else master.stem),
            user_job=config.user_job if config else "",
            essence=config.essence if config else "",
            personality=", ".join(config.personality) if config else "",
            signature_device=config.signature_device if config else "",
            cliches=tuple(config.cliches) if config else (),
            targets=tuple(targets),
            theme_color=a.theme or (config.theme_color if config else "#17181c"),
            background_color=background,
            electron_radius=electron_radius,
            tray_svg=tray_svg,
            tray_template_mode=tray_template_mode,
            color_scheme=color_scheme,
            maskable_scale=inputs.maskable_scale,
            maskable_svg=inputs.maskable_svg,
            monochrome_svg=config.monochrome_svg_path if config else None,
            ios_dark_svg=config.ios_dark_svg_path if config else None,
            ios_variants=config.ios_variants if config else "auto",
            # Decided below, once the effective contract and the plan are known.
            scores={},
            notes="",
        )
        # Every source, once (F01): the plan, the audit and the sheets'
        # findings measure these bytes; a file that changes before the review
        # finishes is caught at the end.
        # Everything configured is frozen and checked, also a linked source
        # the selected targets do not build from but the sheets still show
        # (V-R01); the plan gets only what it consumes.
        everything = capture_sources(
            master, targets, tray_svg=tray_svg, maskable_svg=inputs.maskable_svg,
            monochrome_svg=options.monochrome_svg, ios_dark_svg=options.ios_dark_svg,
            ios_variants=options.ios_variants, consumed_only=False,
        )
        sources = consumed(everything, targets, tray_svg=tray_svg,
                           maskable_svg=inputs.maskable_svg, monochrome_svg=options.monochrome_svg,
                           ios_dark_svg=options.ios_dark_svg, ios_variants=options.ios_variants)
    except (ConfigError, ValueError) as exc:
        print(f"iconflow review: {exc}", file=sys.stderr)
        report.error("config", str(exc))
        return report

    evidence_dir = None
    if a.evidence:
        from .build import _validate_output_tree

        from .build import link_in_path

        evidence_dir = Path(os.path.abspath(Path(a.evidence).expanduser()))
        try:
            # Checked on the path as given: abspath would collapse '..' first.
            link = link_in_path(Path(a.evidence))
            if link is not None:
                raise ValueError(f"evidence directory goes through a link or junction: {link}")
            _validate_output_tree(evidence_dir)
        except ValueError as exc:
            print(f"iconflow review: {exc}", file=sys.stderr)
            report.error("config", str(exc))
            return report

    # One render session for the whole review (F09): the plan, the audit and
    # every sheet draw each frame from it once, in at most one browser per scheme.
    # Inside the frozen view every reader sees the captured sources (R01).
    with frozen_view(everything), RenderSession() as session:
        renderer = session.rasterizer(color_scheme)
        # The exact output this review shows and its receipt binds (R16). Computed
        # only for the surfaces that bind it: the Lab, the template, the evidence.
        plan = None
        if a.html or getattr(a, "receipt_template", None) or evidence_dir is not None:
            plan = _review_plan(master, options, config, rasterizer=renderer, sources=sources)
        try:
            # With a plan, the audit measures the plan's own files: what was
            # audited is what this review shows and what ship publishes.
            audit = run_audit(inputs, rasterizer=renderer, plan=plan, sources=everything)
        except (ConfigError, ValueError) as exc:
            print(f"iconflow review: {exc}", file=sys.stderr)
            report.error("config", str(exc))
            return report
        warnings = audit.warnings
        hood = audit.neighbourhood
        options = _replace(options, warnings=tuple(warnings))
        # A [review] decision pre-fills the Lab only while it still binds the
        # effective contract (command-line overrides included) and no plan is
        # bound: a config approval names no pixels, so it can never be shown
        # as a decision about these ones (R02).
        if (plan is None and _prior_review_current(config)
                and config.review_contract_sha256 == receipt_seed(master, options=options)["contract_sha256"]):
            options = _replace(options, scores=dict(config.review_scores),
                               notes=config.review_notes)
        master_text = sources["master"].text

        sheet_path = evidence_dir / "contact-sheet.png" if evidence_dir else Path(a.out)
        out = contact_sheet(
            master, sheet_path, background_color=background, color_scheme=color_scheme,
            maskable_scale=inputs.maskable_scale, maskable_svg=inputs.maskable_svg, plan=plan,
            rasterizer=renderer,
        )
        print(f"Review sheet -> {out}")
        print("Open it (or Read it as an image) and score against docs/REVIEW_CHECKLIST.md.")
        # A laddered source is three drawings, and the contact sheet shows the one
        # each size happens to land on. The ladder proof is where a person can see
        # whether detail appears as the size grows without the identity moving, so
        # it is written beside the sheet rather than behind a separate command.
        ladder_out = None
        if _LADDER.has_ladder(master_text):
            ladder_out = ladder_sheet(
                master,
                Path(out).with_name(f"{Path(out).stem}-ladder{Path(out).suffix or '.png'}"),
                color_scheme=color_scheme, rasterizer=renderer,
            )
            print(f"Detail-ladder proof -> {ladder_out}")
            print("Read it too: detail must APPEAR as the size grows, never change identity.")
        html_out = None
        if a.html:
            html_out = interactive_review(master, a.html, options=options, plan=plan,
                                          rasterizer=renderer)
            print(f"Review Lab -> {html_out}")
            print("Export its JSON receipt and pass it to `iconflow ship --review <receipt>`.")
        template_out = None
        if getattr(a, "receipt_template", None):
            template_out = receipt_template(master, a.receipt_template, options=options, plan=plan)
            print(f"Receipt template -> {template_out}")
            print("Score every axis, set status to \"ready\", then `iconflow ship --review <receipt>`.")
        if warnings:
            print(f"Review includes {len(warnings)} automated warning(s); ship remains blocked.")
        for warning in warnings:
            print(f"  ! {warning}")
        _record_audit(audit, report)
        seed = receipt_seed(master, options=options, plan=plan)
        # `review`'s envelope is frozen at schema 1 and the PR Proof action rejects
        # anything else, so the ladder proof is reported as a path on stderr and
        # through `iconflow ladder --json`, not as a new key here.
        # The neighbourhood proof lands beside the contact sheet the same way the
        # ladder proof does, and for the same reason: it is not a new `review`
        # output key, because that envelope is frozen at schema 1.
        neighbour_out = None
        if hood is not None:
            neighbour_out = Path(out).with_name(
                f"{Path(out).stem}-neighbours{Path(out).suffix or '.png'}"
            )
            neighbour_sheet(hood, neighbour_out, color_scheme=color_scheme, rasterizer=renderer)
            print(f"Neighbourhood proof -> {neighbour_out}")
        findings_out = None
        if evidence_dir is not None:
            from .headless import axis_walk, target_sheet, write_findings

            targets_out = target_sheet(master, evidence_dir / "targets.png", options=options,
                                       plan=plan, rasterizer=renderer)
            plan_dir = None
            if plan is not None:
                from .plan import export_plan

                plan_dir = evidence_dir / "plan"
                export_plan(plan, plan_dir)
                print(f"Render plan -> {plan_dir} ({len(plan.files)} files, {plan.digest[:12]}); "
                      "`ship --plan` can publish exactly these bytes")
            print(f"Target contexts -> {targets_out}")
            from .budget import budget_svg

            audit.metrics["budget"] = budget_svg(
                master_text, renderer, source=str(master),
            ).as_dict()
        # The checkpoint (F01): every sheet above was drawn from the captured
        # snapshot, but that snapshot is no longer the file on disk, so a score
        # given to it would bind a source that is gone (PF11).
        moved = changed_sources(everything)
        if moved:
            message = ("a source changed while the review ran (" + ", ".join(moved)
                       + "); the sheets show the version it replaced — review again")
            print(f"iconflow review: {message}", file=sys.stderr)
            report.error("source-changed", message)
            return report
        if evidence_dir is not None:
            findings_out = write_findings(
                evidence_dir, seed=seed, audit=audit, toolchain=_toolchain(), plan_dir=plan_dir,
                sheets={
                    "contact_sheet": Path(out), "targets": targets_out,
                    "ladder": Path(ladder_out) if ladder_out else None,
                    "neighbours": neighbour_out,
                },
            )
            print(f"Headless findings -> {findings_out}")
            print("Read every sheet, then score each axis:")
            import json as _json
            for line in axis_walk(_json.loads(findings_out.read_text(encoding="utf-8")), evidence_dir):
                print(f"  {line}")
            print(f"Then: iconflow score --config <iconflow.toml> --evidence {evidence_dir} "
                  '--scores "legibility=4 ..." --rationale legibility="..." ... --out master-review.json')
    if audit.audited:
        print("Audit measured the plan's own files: " + ", ".join(sorted(
            {str(origin["file"]) for origin in audit.frames.values()
             if origin.get("from") == "plan"})))
    report.outputs = {
        "sheet": _abs(out),
        "html": _abs(html_out),
        "receipt_template": _abs(template_out),
        "source_sha256": sources["master"].sha256,
        "contract_sha256": seed["contract_sha256"],
        "targets": list(targets),
        "audit": inputs.describe(),
        "findings": _abs(findings_out),
        "plan": ({"digest": plan.digest, "artifact_digest": plan.artifact_digest,
                  "verified": None, "bytes_verified": None, "drift": [],
                  "audited": audit.audited, "audit_frames": audit.frames}
                 if plan is not None else None),
    }
    return report


def _cmd_score(a) -> Report:
    """Walk the six axes over headless evidence and write a bound receipt."""
    from .casebook import AXES, parse_scores
    from .config import ConfigError, load_config
    from .headless import (
        HeadlessError, axis_walk, build_receipt, load_evidence, load_opinion,
        validate_rationale,
    )
    from .review import receipt_seed

    report = Report("score")
    try:
        config = load_config(a.config)
        master = config.master_path
        if not master.is_file():
            raise ConfigError(f"master SVG not found: {master}")
        options = _config_review_options(config)
        seed = receipt_seed(master, options=options)
        # Not resolved: load_evidence refuses a link or '..' in the path, and
        # resolving first would follow the link it is meant to see.
        evidence_dir = Path(a.evidence).expanduser()
        findings = load_evidence(
            evidence_dir, source_sha256=seed["source_sha256"],
            contract_sha256=seed["contract_sha256"],
            expected=_trusted_evidence(config, options, seed),
        )
        if "plan" in findings:
            seed["plan"] = findings["plan"]
        else:
            print("  ~ this evidence predates render plans (0.8): the receipt will not be "
                  "plan-bound; re-run `review --evidence` to bind it")

        def complete(scores, rationale) -> None:
            missing = [axis for axis in AXES if axis not in scores]
            if missing:
                raise ConfigError("score every axis; missing: " + ", ".join(missing))
            validate_rationale({k: str(v) for k, v in rationale.items()}, scores)

        # Everything the command line already carries is checked before the
        # walk is printed, so a short reason fails in one line, not after
        # twenty (0.9, F14). Interactive answers are checked as they come.
        if not a.notes.strip():
            raise ConfigError("--notes is required: the weakest axis and the decisive change")
        if not a.reviewer_name.strip():
            raise ConfigError("--reviewer-name is required (provenance, not authority)")
        if a.scores is not None:
            scores = parse_scores(a.scores)
            rationale = _parse_pairs(a.rationale, value_json=False)
            complete(scores, rationale)
        elif a.rationale:
            raise ConfigError("--rationale needs --scores; interactive scoring asks for "
                              "every axis's reason itself")
        elif not sys.stdin.isatty():
            raise ConfigError(
                "provide --scores and one --rationale per axis (stdin is not interactive)"
            )
        print("Headless review — the interactive Review Lab is not used; the gate is unchanged.")
        for line in axis_walk(findings, evidence_dir):
            print(f"  {line}")
        if findings.get("warnings"):
            print(f"Evidence carries {len(findings['warnings'])} automated warning(s); "
                  "the receipt will be blocked.")
        if a.scores is None:
            scores, rationale = _prompt_axes()
            complete(scores, rationale)
        reviewer = {
            "kind": a.reviewer_kind, "name": a.reviewer_name.strip(),
            "declared_at": _now_iso(),
        }
        opinions = [
            load_opinion(path, source_sha256=seed["source_sha256"],
                         contract_sha256=seed["contract_sha256"], primary_reviewer=reviewer,
                         plan_digest=(seed.get("plan") or {}).get("digest"))
            for path in a.second_opinion
        ]
    except (ConfigError, HeadlessError, ValueError) as exc:
        print(f"iconflow score: {exc}", file=sys.stderr)
        report.error("config", str(exc))
        return report
    seed["warnings"] = [item["message"] for item in findings.get("warnings", [])]
    receipt = build_receipt(
        seed=seed, scores=scores, notes=a.notes.strip(),
        rationale={k: str(v) for k, v in rationale.items()},
        reviewer=reviewer, findings=findings, toolchain=_toolchain(), opinions=opinions,
    )
    out = Path(a.out).expanduser()
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Receipt -> {out} (status {receipt['status']})")
    below = [f"{axis}={scores[axis]}" for axis in AXES if scores[axis] < 4]
    if below:
        report.warn("score-below-floor", "every axis must be >=4: " + ", ".join(below))
    for item in findings.get("warnings", []):
        report.warn(item["code"], item["message"])
    for opinion in receipt.get("second_opinions", []):
        for note in opinion["dissent"]:
            print(f"  ~ second-opinion advisory: {note}")
            report.advise("second-opinion-dissent", note)
    report.outputs = {
        "receipt": _abs(out),
        "status": receipt["status"],
        "scores": receipt["scores"],
        "source_sha256": receipt["source_sha256"],
        "contract_sha256": receipt["contract_sha256"],
        "review_surface": receipt["review_surface"],
        "second_opinions": len(opinions),
        "plan": ({"digest": seed["plan"]["digest"],
                  "artifact_digest": seed["plan"]["artifact_digest"],
                  "verified": None, "bytes_verified": None, "drift": []}
                 if seed.get("plan") else None),
    }
    return report


def _prompt_axes() -> tuple[dict[str, int], dict[str, str]]:
    """Ask for each axis in turn (a terminal session without the Lab)."""
    from .casebook import AXES

    scores: dict[str, int] = {}
    rationale: dict[str, str] = {}
    for axis in AXES:
        while True:
            raw = input(f"{axis} score 1-5: ").strip()
            if raw.isdigit() and 1 <= int(raw) <= 5:
                scores[axis] = int(raw)
                break
        rationale[axis] = input(f"{axis} — why (what you saw, on which sheet): ").strip()
    return scores, rationale


def _now_iso() -> str:
    from datetime import datetime, timezone

    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def _plan_kwargs(options, config=None) -> dict:
    """compute_plan's arguments for what review shows and ship builds.

    ``options`` carries the visual contract (with any command-line overrides
    review applied); the config adds what only the build reads.
    """
    return dict(
        targets=list(options.targets), name=options.name,
        theme_color=options.theme_color, bg_color=options.background_color,
        electron_radius=options.electron_radius,
        tray_ts=config.tray_ts if config is not None else False,
        color_scheme=options.color_scheme,
        optimize_png=config.optimize_png if config is not None else True,
        tray_svg=options.tray_svg, tray_template_mode=options.tray_template_mode,
        maskable_scale=options.maskable_scale, maskable_svg=options.maskable_svg,
        monochrome_svg=options.monochrome_svg,
        ios_dark_svg=options.ios_dark_svg, ios_variants=options.ios_variants,
    )


def _trusted_evidence(config, options, seed) -> dict:
    """What the current configuration says a review audited and planned (V-R04/R05)."""
    from .audit import resolve_inputs
    from .plan import consumed_roles, plan_parameters

    kwargs = _plan_kwargs(options, config)
    roles = consumed_roles(kwargs["targets"], tray_svg=kwargs["tray_svg"],
                           maskable_svg=kwargs["maskable_svg"],
                           monochrome_svg=kwargs["monochrome_svg"],
                           ios_dark_svg=kwargs["ios_dark_svg"],
                           ios_variants=kwargs["ios_variants"])
    build = seed["build"]
    inputs = resolve_inputs(config=config)
    trusted = {
        "audit": inputs.describe(),
        "roles": {role: (seed["source_sha256"] if role == "master"
                         else build.get(f"{role}_source_sha256")) for role in roles},
        "parameters": plan_parameters(
            kwargs["targets"], name=kwargs["name"], theme_color=kwargs["theme_color"],
            bg_color=kwargs["bg_color"], electron_radius=kwargs["electron_radius"],
            tray_ts=kwargs["tray_ts"], color_scheme=kwargs["color_scheme"], web_options=None,
            optimize_png=kwargs["optimize_png"], tray_template_mode=kwargs["tray_template_mode"],
            maskable_scale=kwargs["maskable_scale"], maskable_svg=kwargs["maskable_svg"],
            ios_variants=kwargs["ios_variants"],
        ),
    }
    if inputs.ios_audited:
        # What the current master and settings make, for score to hold the
        # saved plan's iOS set to (R02, R03).
        trusted["ios_inputs"] = inputs
    return trusted


def _prior_review_current(config) -> bool:
    """Whether the config's own [review] decision still binds the current contract."""
    if config is None or not config.review_scores or not config.review_contract_sha256:
        return False
    from .config import ConfigError, config_review_contract_digest

    try:
        return config.review_contract_sha256 == config_review_contract_digest(config)
    except (ConfigError, OSError, ValueError):
        return False


def _review_plan(master, options, config=None, *, rasterizer=None, sources=None):
    """The plan a review shows and binds, or None (with the reason printed).

    A review is still useful when nothing shippable can be computed — a tray
    template that cannot be derived is itself a finding — so a failure here
    leaves the receipt unbound rather than the review unwritten. An
    inconsistent plan (``PlanError``: captured sources that do not match the
    targets, a path named twice) is never downgraded to "unbound" (F02), and
    neither is most of what a defect in IconFlow raises: only a build's own
    refusals and the renderer's failures fall back (PF06), anything else is a
    runtime error. One residual stays: a plain ``ValueError`` the interpreter
    raises cannot be told from a refusal (see :func:`_build_refusal`; SV05).
    """
    from .plan import PlanError, compute_plan

    try:
        return compute_plan(master, **_plan_kwargs(options, config),
                            rasterizer=rasterizer, sources=sources)
    except PlanError:
        raise
    except Exception as exc:  # noqa: BLE001 - classified below
        if not (_build_refusal(exc) or _renderer_error(exc)):
            raise RuntimeError(
                f"computing the render plan failed unexpectedly ({type(exc).__name__}: {exc}); "
                "this is a defect in IconFlow, not in the icon"
            ) from exc
        print(f"  ~ no render plan ({exc}); this review's receipt will not be "
              "plan-bound and ship will report it unbound", file=sys.stderr)
        return None


def _build_refusal(exc: BaseException) -> bool:
    """A failure a build raises on purpose: an ``OSError``, a plain ``ValueError``,
    or one of IconFlow's own ``ValueError`` subclasses.

    A ``RuntimeError`` is never one: IconFlow raises it only for a renderer or
    session used wrongly, and the interpreter for its own defects (VR03). A
    builtin subclass — ``RecursionError``, a ``UnicodeError`` — is a defect too
    (IR06). A plain ``ValueError`` from the interpreter (a bad unpacking) cannot
    be told from a raised one here; ``docs/MILESTONE_v0.10.1.md`` keeps that
    limit visible.
    """
    if isinstance(exc, OSError) or type(exc) is ValueError:
        return True
    return isinstance(exc, ValueError) and type(exc).__module__.startswith("iconflow.")


def _config_review_options(config):
    """The ReviewOptions a config implies, with no command-line overrides."""
    from .review import ReviewOptions

    return ReviewOptions(
        name=config.name, user_job=config.user_job, essence=config.essence,
        personality=", ".join(config.personality),
        signature_device=config.signature_device, cliches=tuple(config.cliches),
        targets=tuple(config.targets), theme_color=config.theme_color,
        background_color=config.background_color, electron_radius=config.electron_radius,
        tray_svg=config.tray_svg_path, tray_template_mode=config.tray_template_mode,
        color_scheme=config.color_scheme, maskable_scale=config.maskable_scale,
        maskable_svg=config.maskable_svg_path, monochrome_svg=config.monochrome_svg_path,
        ios_dark_svg=config.ios_dark_svg_path, ios_variants=config.ios_variants,
    )


def _cmd_compare(a) -> int:
    from .review import compare_sheet
    if len(a.candidates) < 2:
        print("iconflow compare: provide at least two candidate SVGs", file=sys.stderr)
        return 2
    candidates = [(Path(p).stem, p) for p in a.candidates]
    out = compare_sheet(candidates, a.out)
    print(f"Bake-off sheet -> {out}")
    print("Read it: pick the most DISTINCTIVE candidate that still reads at 16px and in silhouette.")
    if not a.no_budget:
        from .budget import budget_svg
        from .rasterize import Rasterizer, load_svg

        print("16px budget (advisory; docs/LEGIBILITY_BUDGET.md):")
        with Rasterizer() as r:
            for name, path in candidates:
                measured = budget_svg(load_svg(path), r, source=str(path))
                print(f"  {name}: {measured.summary()}")
                for finding in measured.findings():
                    print(f"    ~ {finding}")
    return 0


def _cmd_brand(a) -> Report:
    """``brand build`` / ``brand sync`` / ``brand outline``."""
    return {"build": _brand_build, "sync": _brand_sync, "outline": _brand_outline}[a.brand_cmd](a)


def _brand_build(a) -> Report:
    from .brand import BrandError, build_kit, spec_from_config
    from .config import GATE_CODES, ConfigError

    report = Report("brand")
    if a.ship:
        shipped = _cmd_ship(argparse.Namespace(
            config=a.config, review=a.review, scores=a.scores, out=None, json=False,
        ))
        report.warnings.extend(shipped.warnings)
        report.advisories.extend(shipped.advisories)
        report.errors.extend(shipped.errors)
        report.exit_code = shipped.exit_code
        if shipped.exit_code:
            print("iconflow brand: the gated ship did not pass; no brand kit was written.",
                  file=sys.stderr)
            return report
    try:
        config, master, receipt, scores, contract, _sources = _ship_approval(a)
        spec = spec_from_config(config, output=a.out)
    except ConfigError as exc:
        print(f"iconflow brand: {exc}", file=sys.stderr)
        if exc.code in GATE_CODES:
            report.warn(exc.code, str(exc))
        else:
            report.error("config", str(exc))
        return report
    except (BrandError, ValueError) as exc:
        print(f"iconflow brand: {exc}", file=sys.stderr)
        report.error("config", str(exc))
        return report
    if not a.ship:
        # The kit carries the mark as far as the icons do, so it passes the
        # same automated gate ship applies, not only the human approval.
        from .audit import resolve_inputs, run_audit
        from .config import GATE_QA_WARNINGS
        from .qa import warning_code

        try:
            audit = run_audit(resolve_inputs(config=config))
        except (OSError, RuntimeError, ValueError) as exc:
            print(f"iconflow brand: QA could not run: {exc}", file=sys.stderr)
            report.error("runtime", f"QA could not run: {exc}")
            return report
        if audit.warnings:
            print(f"BRAND BLOCKED — automated check found {len(audit.warnings)} warning(s):",
                  file=sys.stderr)
            report.warn(GATE_QA_WARNINGS,
                        f"automated check found {len(audit.warnings)} warning(s)")
            for warning in audit.warnings:
                print(f"  ! {warning}", file=sys.stderr)
                report.warn(warning_code(warning), warning)
            return report
    approval = {
        "source_sha256": receipt.source_sha256 if receipt else config.review_source_sha256,
        "contract_sha256": contract,
        "receipt": receipt.source.name if receipt else None,
        "scores": dict(scores),
    }
    if a.ship and shipped.outputs.get("plan"):
        # Scoped: this digest covers the icon files the ship wrote, not the kit.
        approval["icon_plan"] = {
            key: shipped.outputs["plan"][key]
            for key in ("digest", "artifact_digest", "verified", "bytes_verified")
        }
    try:
        # Only a ship in this same run proves the icon tree carries this mark.
        shipped_files = None
        if a.ship:
            root = config.output_path
            shipped_files = [
                Path(path).resolve().relative_to(root.resolve()).as_posix()
                for path in shipped.outputs.get("files", [])
            ]
        result = build_kit(spec, approval=approval,
                           ship_output=config.output_path if a.ship else None,
                           shipped=shipped_files,
                           color_scheme=config.color_scheme)
    except (BrandError, ValueError) as exc:
        print(f"iconflow brand: {exc}", file=sys.stderr)
        report.error("config", str(exc))
        return report
    print(f"Brand kit -> {spec.output} ({len(result.files)} files)")
    for entry in result.files:
        print(f"  {entry['path']}")
    print(f"Manifest -> {result.manifest}")
    print(f"Review sheet -> {result.sheet}  (read it: every surface, before anything is published)")
    for advisory in result.advisories:
        print(f"  ~ brand advisory: {advisory}")
        report.advise(advisory.code, advisory)
    print("Next: iconflow brand sync --manifest "
          f"{_shell_quote(str(result.manifest))} --project <consuming project>")
    report.outputs = {
        "out": _abs(spec.output), "manifest": _abs(result.manifest), "sheet": _abs(result.sheet),
        "files": [_abs(spec.output / entry["path"]) for entry in result.files],
        "mark_sha256": approval["source_sha256"],
    }
    return report


def _brand_sync(a) -> Report:
    from .brand import MANIFEST, sync_report

    report = Report("brand")
    manifests = []
    for raw in a.manifest or [MANIFEST]:
        path = Path(raw)
        if path.is_dir():
            path = path / MANIFEST
        try:
            manifests.append(json.loads(path.read_text(encoding="utf-8")))
        except (OSError, ValueError) as exc:
            print(f"iconflow brand sync: cannot read {path}: {exc}", file=sys.stderr)
            report.error("config", f"cannot read {path}: {exc}")
            return report
    retired = sum(len(m.get("retired", [])) for m in manifests)
    hits, current, scanned = sync_report(a.project, manifests)
    print(f"Scanned {scanned} file(s) under {a.project}: {current} carry the current mark, "
          f"{len(hits)} still carry one of {retired} retired mark(s).")
    for hit in hits:
        print(f"  ! {hit.path}  ({hit.where}: was {hit.asset}, mark {hit.mark_sha256[:12]})")
        report.warn("brand-stale", f"{hit.path} still carries a retired mark ({hit.where}, "
                                   f"was {hit.asset})")
    if not retired:
        report.advise("brand-no-history", "no retired mark is recorded yet, so nothing can be "
                                          "stale; the manifest learns one when the mark changes")
    report.outputs = {"project": _abs(a.project), "scanned": scanned, "current": current,
                      "stale": [hit.as_dict() for hit in hits]}
    return report


def _brand_outline(a) -> Report:
    from .brand import BrandError, outline_wordmark

    from .build import link_in_path

    report = Report("brand")
    link = link_in_path(Path(a.out))
    if link is not None:
        print(f"iconflow brand outline: refusing to write through {link}", file=sys.stderr)
        report.error("config", f"refusing to write through a link, junction or '..': {link}")
        return report
    try:
        svg, licence = outline_wordmark(
            a.text, a.font, tracking=a.tracking, weight=a.weight, licence_ok=a.licence_ok,
        )
    except (BrandError, OSError, ValueError) as exc:
        print(f"iconflow brand outline: {exc}", file=sys.stderr)
        report.error("config", str(exc))
        return report
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(svg, encoding="utf-8")
    print(f"Wordmark -> {out} (from {licence['family']} {licence['style']}; "
          f"licence: {licence['licence'][:80] or 'see --licence-ok'})")
    print("No shaping: advance widths plus the font's kern table. Check the spacing "
          "before it becomes the brand.")
    report.outputs = {"wordmark": _abs(out), "font": licence}
    return report


def _cmd_budget(a) -> Report:
    """Measure the 16px pixel budget of candidates before the bake-off."""
    from .budget import ANALYSIS_SIZE, budget_sheet, measure
    from .rasterize import Rasterizer, load_svg

    report = Report("budget")
    entries = []
    with Rasterizer(color_scheme=a.color_scheme) as r:
        for raw in a.candidates:
            path = Path(raw)
            glyph = _LADDER.RungSource(load_svg(path)).rung("glyph")
            png256, png16 = r.render(glyph, ANALYSIS_SIZE), r.render(glyph, 16)
            measured = measure(png256, png16, source=str(path))
            entries.append((path.stem, png256, png16, measured))
    results = []
    for name, _big, _small, measured in entries:
        print(f"{name}: {measured.summary()}")
        findings = measured.findings()
        if not findings:
            print("  no budget deficit detected (a measurement, not a legibility verdict)")
        for finding in findings:
            print(f"  ~ {finding}")
            report.advise(finding.code, f"{name}: {finding}")
        results.append({"name": name, **measured.as_dict(), "source": _abs(measured.source)})
    sheet = None
    if a.sheet:
        sheet = budget_sheet(entries, a.sheet)
        print(f"Budget sheet -> {sheet}")
    print("Advisory: the budget measures; review still decides (it never gates).")
    report.outputs = {"candidates": results, "sheet": _abs(sheet)}
    return report


def _cmd_check(a) -> Report:
    from .audit import resolve_inputs, run_audit
    from .config import ConfigError, load_config

    report = Report("check")
    config = None
    try:
        if a.config:
            config = load_config(a.config)
        inputs = resolve_inputs(
            config=config, master=a.master,
            targets=_csv(a.targets) if a.targets else None,
            background_color=a.bg, color_scheme=a.color_scheme,
            tray_svg=a.tray_svg, tray_template_mode=a.tray_template_mode,
            skip_maskable=a.no_maskable_audit,
        )
    except (ConfigError, ValueError) as exc:
        print(f"iconflow check: {exc}", file=sys.stderr)
        report.error("config", str(exc))
        return report
    print(_audit_line(inputs))
    from .plan import capture_sources, frozen_view

    try:
        # One snapshot for every stage and for the digest reported below, so
        # an edit made while check runs cannot mix two versions (PF04).
        everything = capture_sources(
            inputs.master, inputs.targets, tray_svg=inputs.tray_svg,
            maskable_svg=inputs.maskable_svg,
            monochrome_svg=config.monochrome_svg_path if config is not None else None,
            ios_dark_svg=inputs.ios_dark_svg, ios_variants=inputs.ios_variants,
        )
        with frozen_view(everything):
            audit = run_audit(inputs, sources=everything)
    except (FileNotFoundError, PermissionError):
        raise  # _execute reports these with their own stable codes
    except (OSError, RuntimeError, ValueError) as exc:
        print(f"iconflow check: audit could not run: {exc}", file=sys.stderr)
        report.error("runtime", f"audit could not run: {exc}")
        return report
    if audit.warnings:
        print(f"{len(audit.warnings)} warning(s):")
        for warning in audit.warnings:
            print(f"  ! {warning}")
    else:
        print("OK — no automated warnings. Still do the visual review.")
    # Advisories inform the designer; they never turn a clean check into a block.
    _record_audit(audit, report)
    report.outputs = {
        "source": _abs(inputs.master),
        "source_sha256": everything["master"].sha256,
        "tray_source": _abs(inputs.tray_svg) if inputs.tray_svg else None,
        "audit": inputs.describe(),
    }
    return report


def _cmd_render(a) -> int:
    from .rasterize import Rasterizer, load_svg
    svg = load_svg(a.master)
    sizes = [int(s.strip()) for s in str(a.sizes).split(",") if s.strip()]
    if not sizes:
        print("No sizes given. Example: --sizes 256,64,32", file=sys.stderr)
        return 2

    def dest_for(size: int) -> Path:
        out = a.out
        if "{size}" in out:
            return Path(out.format(size=size))
        p = Path(out)
        if len(sizes) > 1:  # disambiguate: insert -<size> before the suffix
            return p.with_name(f"{p.stem}-{size}{p.suffix or '.png'}")
        return p

    with Rasterizer(color_scheme=a.color_scheme) as r:
        for size in sizes:
            dest = dest_for(size)
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(r.render(svg, size, bg=a.bg))
            print(f"  {dest} ({size}px)")
    return 0


def _cmd_ladder(a) -> Report:
    from . import ladder as detail_ladder
    from .config import svg_sha256
    from .rasterize import load_svg
    from .review import ladder_sheet

    report = Report("ladder")
    svg = load_svg(a.master)
    annotated = detail_ladder.has_ladder(svg)
    thresholds = {
        "containment_floor": a.containment,
        "iou_floor": a.iou,
        "centroid_ceiling": a.centroid_drift,
        "hue_ceiling": a.hue_drift,
    }
    audit = detail_ladder.ladder_report(
        a.master, color_scheme=a.color_scheme, size=a.size, **thresholds
    )

    if not annotated:
        print(
            f"{Path(a.master).name} is flat — no data-lod anywhere, so every size "
            "renders the same drawing."
        )
        print(
            "  That is a valid icon and nothing is broken. It is also the ceiling: "
            "the mark you tuned for 16px is the mark a 1024px store plate shows."
        )
        print("  To open the ladder, see: python -m iconflow docs DETAIL_LADDER")
        report.advise(
            "ladder-flat",
            "source has no data-lod annotations; every size renders one drawing",
        )
    else:
        named = ", ".join(audit["rungs"])
        print(f"Ladder: {named}  (compared at {audit['compare_size']}px)")
        for measure in audit["measures"]:
            hue = "-" if measure["hue"] is None else f"{measure['hue']:.0f} deg"
            print(
                f"  {measure['rung']:<6} {detail_ladder.rung_sizes(measure['rung']):>10}"
                f"   footprint {measure['coverage']:.1%}"
                f"   visible {measure['visible']:.1%}   hue {hue}"
            )
        for step in audit["steps"]:
            drift = step["centroid_drift"]
            hue = step["hue_drift"]
            print(
                f"  {step['smaller']} -> {step['larger']}: "
                f"shape {step['visible_iou']:.0%}, "
                f"footprint {step['footprint_iou']:.0%}, "
                f"centre moves {0.0 if drift is None else drift:.1%}, "
                f"hue moves {0.0 if hue is None else hue:.0f} deg"
            )

    for finding in audit["findings"]:
        print(f"  ! {finding['message']}")
        report.warn(finding["code"], finding["message"])

    sheet = None
    if a.sheet:
        sheet = ladder_sheet(
            a.master, a.sheet, color_scheme=a.color_scheme, compare_size=a.size
        )
        print(f"Ladder proof sheet -> {sheet}")
        print("Read it: detail should APPEAR as the size grows, never change identity.")

    report.outputs = {
        "source": _abs(a.master),
        "source_sha256": svg_sha256(a.master),
        "ladder": audit["ladder"],
        "rungs": audit["rungs"],
        "compare_size": audit["compare_size"],
        "measures": audit["measures"],
        "steps": audit["steps"],
        "sheet": _abs(sheet) if sheet else None,
    }
    return report


def _cmd_neighbours(a) -> Report:
    from .config import ConfigError, load_config, svg_sha256
    from .qa import neighbourhood_audit
    from .review import neighbour_sheet

    report = Report("neighbours")
    try:
        config = load_config(a.config) if a.config else None
        master = Path(a.master).expanduser() if a.master else (
            config.master_path if config else None
        )
        if master is None:
            raise ConfigError("provide MASTER or --config iconflow.toml")
        if not master.is_file():
            raise ConfigError(f"master SVG not found: {master}")
        if not math.isfinite(a.radius) or a.radius <= 0:
            raise ConfigError("--radius must be a positive finite number")
    except ConfigError as exc:
        print(f"iconflow neighbours: {exc}", file=sys.stderr)
        report.error("config", str(exc))
        return report

    # A path typed on the command line is relative to where it was typed;
    # a path in the config is relative to the config. Absolutise the first
    # kind here so both can share one base.
    def from_cwd(specs):
        return [
            spec if spec.startswith("@") or Path(spec).expanduser().is_absolute()
            else str(Path.cwd() / spec)
            for spec in (specs or [])
        ]

    avoid = list(config.neighbours_avoid if config else []) + from_cwd(a.avoid)
    family = list(config.neighbours_family if config else []) + from_cwd(a.family)
    portfolio = list(config.neighbours_portfolio if config else [])
    base = config.source.parent if config else Path.cwd()
    # The scheme the build ships in, unless the flag says otherwise: the
    # audit and the sheet must measure and show the same render.
    color_scheme = a.color_scheme or (config.color_scheme if config else "light")
    try:
        hood = neighbourhood_audit(
            master, avoid=avoid, family=family, portfolio=portfolio, base=base,
            radius=a.radius, nearest=a.nearest, color_scheme=color_scheme,
        )
    except (OSError, RuntimeError, ValueError) as exc:
        print(f"iconflow neighbours: {exc}", file=sys.stderr)
        report.error("runtime", str(exc))
        return report

    candidate = hood.candidate.field
    print(
        f"{Path(master).name} at 16px: {candidate.components} piece(s), "
        f"{candidate.holes} hole(s), {candidate.coverage:.0%} of the canvas; "
        f"radius {hood.radius:.2f}"
    )
    if not hood.nearest:
        print("  nothing to compare against: no bundled index and no declared sets")
    for hit in hood.nearest:
        inside = hit.within(hood.radius)
        mark = "!" if inside and hit.entry.set == "avoid" else ("~" if inside else " ")
        topo = "same topology" if hit.separation.same_topology else "different topology"
        print(
            f"  {mark} {hit.distance:.3f}  {hit.entry.id:<40} {hit.entry.title[:36]}"
            f"  ({topo})"
        )
    for hit in hood.family:
        print(f"    {hit.distance:.3f}  {hit.entry.id:<40} family - never gated")
    warnings, _advisories = hood.findings()
    for warning in warnings:
        print(f"  ! {warning}")
        report.warn(warning.code, warning)
    _advise_neighbourhood(hood, report)
    if not warnings:
        declared = "the avoid set" if avoid else "an avoid set (none declared)"
        print(f"OK - no collision against {declared}. Read the sheet; the number is not the proof.")
    print(
        "  Not a clearance check: shape distance at 16px is not a legal opinion, "
        "and the human distinctiveness gate (>=4/5) still applies."
    )

    sheet = None
    if a.sheet:
        sheet = neighbour_sheet(hood, a.sheet, color_scheme=color_scheme)
        print(f"Neighbourhood proof sheet -> {sheet}")
        print("Read it: the candidate sits beside what it is nearest to, at real 16px.")

    report.outputs = {
        "source": _abs(master),
        "source_sha256": svg_sha256(master),
        **hood.as_dict(),
        "sheet": _abs(sheet) if sheet else None,
    }
    return report


def _cmd_family(a) -> Report:
    from . import family as _FAMILY
    from .config import svg_sha256

    report = Report("family")
    try:
        paths = _FAMILY.resolve_members(a.members, Path.cwd())
        if len(paths) < 2:
            raise _FAMILY.FamilyError("a family needs at least two member SVGs")
        fam = _FAMILY.audit(paths)
    except (_FAMILY.FamilyError, OSError, RuntimeError, ValueError) as exc:
        print(f"iconflow family: {exc}", file=sys.stderr)
        report.error("config" if isinstance(exc, _FAMILY.FamilyError) else "runtime", str(exc))
        return report

    print(
        f"{len(fam.members)} members, {sum(1 for g in fam.groups if len(g) > 1)} carrier group(s); "
        f"coherence {_FAMILY.COHERENCE:.2f}, twin floor {_FAMILY.TWIN_FLOOR:.2f}"
    )
    for index, group in enumerate(fam.groups):
        if len(group) > 1:
            print(f"  group {index + 1}: " + ", ".join(Path(m.source).stem for m in group))
    if fam.loners:
        print("  stand alone: " + ", ".join(Path(m.source).stem for m in fam.loners))
    print("  closest siblings:")
    for pair in fam.nearest():
        measure = (f"residual {pair.residual:.3f}" if pair.residual is not None
                   else f"raw {pair.raw.distance:.3f}")
        print(f"  {'!' if pair.twin else ' '} {measure}  {Path(pair.a.source).stem} / {Path(pair.b.source).stem}")
    for finding in fam.findings():
        print(f"  ! {finding}")
        report.warn(finding.code, finding)
    if not fam.twins:
        print("OK - no two members are one mark at 16px. Read the sheet; the number is not the proof.")
    print("  Coherence is measured, not judged: a person still decides whether the set reads as one family.")

    sheet = None
    if a.sheet:
        sheet = _FAMILY.family_sheet(fam, a.sheet)
        print(f"Family proof sheet -> {sheet}")

    report.outputs = {
        **fam.as_dict(),
        "sources": {Path(m.source).stem: svg_sha256(Path(m.source)) for m in fam.members},
        "sheet": _abs(sheet) if sheet else None,
    }
    return report


def _cmd_choose(a) -> Report:
    """``choose build`` / ``choose record`` / ``choose stats``."""
    from . import choice as _CHOICE

    report = Report("choose")
    try:
        if a.choose_cmd == "stats":
            summary = _CHOICE.stats(_CHOICE.read_ledger(a.ledger))
            print(f"{summary['choices']} choice(s): {summary['new']} new, {summary['kept_original']} kept the "
                  f"original, {summary['none']} took none")
            print(f"  agreed with the maker's favourite: {summary['agreed_with_maker']} of "
                  f"{summary['maker_had_favourite']}; changed after the story: {summary['changed_after_story']}")
            for item in summary["history"]:
                won = "still open" if item["final"] is None else item["won"]
                print(f"  {item['project']}: {won}  over  {', '.join(item['over'])}"
                      + (f"\n      loved: {', '.join(item['loved'])}" if item["loved"] else "")
                      + (f"\n      not for them: {', '.join(item['passed'])}" if item["passed"] else "")
                      + (f'\n      "{item["note"]}"' if item["note"] else ""))
            print("Read the notes, not the rates: this is one person's taste, and that person decides.")
            report.outputs = {"action": "stats", "ledger": _abs(a.ledger), **summary}
            return report
        rnd = _CHOICE.load(a.round)
        if a.choose_cmd == "record":
            rows = _CHOICE.record(rnd, a.picks, a.ledger)
            for row in rows:
                print(f"  {row['project']}: {row['final'] or 'still open'}" + (f"  ({row['note']})" if row["note"] else "")
                      + (f"  loved {', '.join(row['loved'])}" if row["loved"] else "")
                      + (f"  passed {', '.join(row['passed'])}" if row["passed"] else ""))
            print(f"{len(rows)} choice(s) -> {a.ledger}")
            print("A choice names the idea. Each picked mark still goes through check, review and ship.")
            report.outputs = {"action": "record", "ledger": _abs(a.ledger), "round": rnd.id, "recorded": rows}
            return report
        page, found = _CHOICE.build(rnd, a.out)
    except (_CHOICE.ChoiceError, OSError, RuntimeError, ValueError) as exc:
        print(f"iconflow choose: {exc}", file=sys.stderr)
        report.error("config" if isinstance(exc, _CHOICE.ChoiceError) else "runtime", str(exc))
        return report
    for pid, pairs in found.pairs.items():
        first, second, sep = pairs[0]
        print(f"  {pid}: closest pair {first} / {second} at {sep.distance:.2f}")
    for finding in found.findings:
        print(f"  ! {finding}")
        report.warn(finding.code, finding)
    print(f"Choice page -> {page}")
    print("Let the owner pick before you say which you prefer; then `iconflow choose record`.")
    report.outputs = {
        "action": "build", "round": rnd.id, "round_sha256": rnd.sha256, "page": _abs(page),
        "projects": [{"id": p.id, "options": list(p.options),
                      "closest": {"a": found.pairs[p.id][0][0], "b": found.pairs[p.id][0][1],
                                  **found.pairs[p.id][0][2].as_dict()}} for p in rnd.projects],
    }
    return report


def _cmd_new(a) -> int:
    try:
        src = _resource("presets", f"{a.preset}.svg")
    except (ModuleNotFoundError, TypeError) as exc:
        print(f"iconflow new: packaged presets are unavailable: {exc}", file=sys.stderr)
        return 2
    if not src.is_file():
        print(f"Unknown preset '{a.preset}'. Choose from: {', '.join(PRESETS)}", file=sys.stderr)
        return 2
    destination = Path(a.out)
    if destination.is_symlink():
        print(
            f"iconflow new: destination must not be a symlink: {destination}",
            file=sys.stderr,
        )
        return 2
    if destination.exists() and not a.force:
        print(
            f"iconflow new: destination already exists: {destination} "
            "(use --force to replace it)",
            file=sys.stderr,
        )
        return 2
    destination.parent.mkdir(parents=True, exist_ok=True)
    # The scaffold's licence header stays on IconFlow's copy. Carried into this
    # one it would ride master.svg into the favicon the user serves in
    # production, which is precisely the attribution LICENSES.md §1 promises
    # never to require. Tell the person instead of their visitors' browsers.
    destination.write_text(
        agentkit.strip_spdx_comment(src.read_text(encoding="utf-8")),
        encoding="utf-8",
        newline="\n",
    )
    print(f"Copied {a.preset} preset -> {destination}")
    print("It is a public-domain (CC0) scaffold: this file and whatever you make")
    print("from it are yours — no attribution, no conditions. `iconflow license`.")
    print("Now edit it following `iconflow docs DESIGN_PLAYBOOK`, then `review` and `ship`.")
    return 0


def _cmd_styles(a) -> int:
    """Describe or render the packaged technique-scaffold catalog."""
    if a.force and not a.gallery:
        print("iconflow styles: --force requires --gallery PNG", file=sys.stderr)
        return 2
    if a.gallery:
        from .review import style_gallery

        destination = Path(a.gallery)
        if destination.is_symlink():
            print(
                f"iconflow styles: gallery destination must not be a symlink: {destination}",
                file=sys.stderr,
            )
            return 2
        if destination.exists() and not a.force:
            print(
                f"iconflow styles: gallery destination already exists: {destination} "
                "(use --force to replace it)",
                file=sys.stderr,
            )
            return 2
        sources = []
        try:
            for style in STYLE_CATALOG:
                sources.append((style, _resource("presets", f"{style.slug}.svg").read_text(
                    encoding="utf-8"
                )))
            destination = style_gallery(sources, destination)
        except (FileNotFoundError, ModuleNotFoundError, OSError, TypeError, ValueError) as exc:
            print(f"iconflow styles: {exc}", file=sys.stderr)
            return 2
        print(f"Style gallery -> {destination}")
        print("Read it at actual size: every tile includes 16px proof on light and dark.")
        return 0

    if a.json:
        print(json.dumps([style.to_dict() for style in STYLE_CATALOG], indent=2))
        return 0

    width = max(len(style.slug) for style in STYLE_CATALOG)
    print(f"{len(STYLE_CATALOG)} technique scaffolds (starting points, not finished logos):")
    for style in STYLE_CATALOG:
        print(f"  {style.slug:<{width}}  {style.technique}")
        print(f"  {'':<{width}}  16px: {style.small_size_rule}")
    print("\nInspect the full matrix: iconflow styles --gallery style-gallery.png")
    print("Then: iconflow new <style> --out master.svg")
    return 0


def _cmd_shortcut(a) -> int:
    from .shortcut import create_shortcut
    target = a.target
    args_line = a.args_line
    if a.powershell_script:
        if target:
            print("iconflow shortcut: use either --target or --powershell-script, not both", file=sys.stderr)
            return 2
        if args_line:
            print("iconflow shortcut: --args is not supported with --powershell-script", file=sys.stderr)
            return 2
        script = Path(a.powershell_script)
        target = r"C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe"
        args_line = f'-NoProfile -ExecutionPolicy Bypass -File "{script}"'
    elif not target:
        print("iconflow shortcut: either --target or --powershell-script is required", file=sys.stderr)
        return 2

    try:
        lines = create_shortcut(
            target=target, name=a.name, icon=a.icon, args=args_line,
            workdir=a.workdir, desc=a.desc, out=a.out, verify=a.verify,
            content_address_icon=a.content_address_icon,
        )
    except SystemExit as exc:
        # The library refuses with a message; the command's contract is exit 2
        # for a runtime failure, not SystemExit's 1, which means "gated" (PF03).
        if not isinstance(exc.code, str):
            raise
        print(exc.code, file=sys.stderr)
        return 2
    for ln in lines:
        print(f"  {ln}")
    return 0 if any(ln.startswith("OK") for ln in lines) else 1


def _cmd_case_new(a) -> int:
    from .casebook import new_case, parse_scores
    try:
        path = new_case(
            a.dir, a.slug, project=a.project, targets=a.targets, essence=a.essence,
            style_family=a.style, signature_device=a.device, cliche_avoided=a.cliche,
            device_family=a.device_family, device_detail=a.device_detail,
            concept_lens=a.concept_lens, status=a.status,
            scores_first=parse_scores(a.first or ""),
            scores_final=parse_scores(a.final or ""),
            iterations=a.iterations, summary=a.summary,
            lessons=a.lesson, date=a.date or "",
        )
    except ValueError as e:
        print(f"iconflow case new: {e}", file=sys.stderr)
        return 2
    print(f"Case recorded -> {path}")
    print("Fill in 'What failed first' and the Lessons bullets, then run: iconflow case stats")
    return 0


def _cmd_case_stats(a) -> int:
    from .casebook import format_stats, load_casebook, stats, validate_date
    cases = load_casebook(a.dir)
    if a.since or a.until:
        try:
            since = validate_date(a.since) if a.since else ""
            until = validate_date(a.until) if a.until else ""
        except ValueError as exc:
            print(f"iconflow case stats: {exc}", file=sys.stderr)
            return 2
        # Cases without a date cannot be placed in a window, so they are left out.
        cases = [
            case for case in cases
            if case.date and (not since or case.date >= since) and (not until or case.date <= until)
        ]
        window = f"{since or 'start'} .. {until or 'today'}"
        print(f"window: {window} ({len(cases)} case(s) with a date in it)")
    for line in format_stats(stats(cases), all_items=a.all):
        print(line)
    return 0


def _cmd_case_list(a) -> int:
    from .casebook import load_casebook
    cases = load_casebook(a.dir)
    if not cases:
        print(f"No cases in {a.dir}.")
        return 0
    for c in cases:
        undistilled = len(c.undistilled)
        extra = f"  ({undistilled} undistilled lesson(s))" if undistilled else ""
        print(f"  {c.path.name}: {c.essence or '?'} / {c.signature_device or '?'}{extra}")
    return 0


def _cmd_case_lint(a) -> int:
    from .casebook import lint_casebook

    issues = lint_casebook(a.dir)
    if not issues:
        print(f"OK — casebook is clean: {Path(a.dir).resolve(strict=False)}")
        return 0
    for issue in issues:
        print(f"  {issue.severity.upper():<7} {issue.path.name}: {issue.message}")
    errors = sum(issue.severity == "error" for issue in issues)
    warnings = len(issues) - errors
    print(f"case lint: {errors} error(s), {warnings} warning(s)")
    return 1 if errors or (a.strict and warnings) else 0


def _cmd_case_atlas(a) -> int:
    from .casebook import load_casebook, write_atlas

    cases = load_casebook(a.dir)
    path = write_atlas(a.dir, a.out, cases=cases)
    print(f"Casebook atlas -> {path} ({len(cases)} case(s))")
    return 0


def _cmd_setup(a) -> int:
    print("Installing Playwright Chromium...")
    # `demo --json --setup`: the installer's own output must not reach stdout.
    sink = sys.__stderr__ if getattr(a, "json", False) else None
    return subprocess.call(
        [sys.executable, "-m", "playwright", "install", "chromium"], stdout=sink,
    )


def _writable_dir_probe(path: Path) -> bool:
    """True when ``path`` or its nearest existing ancestor is a writable directory."""
    probe = path
    while not probe.exists() and probe != probe.parent:
        probe = probe.parent
    return probe.is_dir() and os.access(probe, os.W_OK)


def _cmd_doctor(a) -> Report:
    """Diagnose install/runtime readiness without mutating the environment."""

    python = _shell_command(sys.executable)
    report = Report("doctor")
    checks: list[dict] = []

    def record(ok: bool | None, label: str, detail: str = "", fix: str | None = None) -> None:
        # Human: PASS / SKIP / FAIL. Machine: PASS / WARN / FAIL — a skipped
        # check is reported as WARN because nothing was verified.
        state = "PASS" if ok is True else "SKIP" if ok is None else "FAIL"
        suffix = f" — {detail}" if detail else ""
        print(f"{state:<4} {label}{suffix}")
        checks.append({
            "name": label,
            "status": "PASS" if ok is True else "WARN" if ok is None else "FAIL",
            "detail": detail,
            "fix": fix if ok is False else None,
        })
        if ok is False:
            report.warn(re.sub(r"[^a-z0-9]+", "-", label.lower()).strip("-"), f"{label}: {detail}")

    record(
        sys.version_info >= (3, 10), "Python", sys.version.split()[0],
        fix="Install Python 3.10 or newer and recreate the virtual environment: python3 -m venv .venv",
    )
    try:
        import PIL
        pillow_version = getattr(PIL, "__version__", "unknown")
        record(
            _version_at_least(pillow_version, (10, 0)),
            "Pillow",
            f"{pillow_version} (requires >=10.0)",
            fix=f'{python} -m pip install "Pillow>=10.0"',
        )
    except ImportError as exc:
        record(False, "Pillow", str(exc), fix=f'{python} -m pip install "Pillow>=10.0"')
    try:
        import playwright  # noqa: F401
        playwright_version = importlib.metadata.version("playwright")
        record(
            _version_at_least(playwright_version, (1, 40)),
            "Playwright package",
            f"{playwright_version} (requires >=1.40)",
            fix=f'{python} -m pip install "playwright>=1.40"',
        )
    except (ImportError, importlib.metadata.PackageNotFoundError) as exc:
        record(
            False, "Playwright package", str(exc),
            fix=f'{python} -m pip install "playwright>=1.40"',
        )

    missing_resources: list[str] = []
    resource_sets = (
        ("presets", [f"{preset}.svg" for preset in PRESETS]),
        ("templates", ["master.svg", "grid-overlay.svg"]),
        ("docs", ["DESIGN_PLAYBOOK.md", "REVIEW_CHECKLIST.md", "OUTPUT_TARGETS.md"]),
        ("demo", list(DEMO_FILES)),
        ("skill", list(agentkit.SKILL_FILES)),
    )
    for package, names in resource_sets:
        for name in names:
            try:
                if not _resource(package, name).is_file():
                    missing_resources.append(f"{package}/{name}")
            except (ModuleNotFoundError, TypeError):
                missing_resources.append(f"{package}/{name}")
    record(
        not missing_resources, "Packaged resources",
        ", ".join(missing_resources) if missing_resources
        else f"{len(PRESETS)} presets + base templates + docs + demo family + agent skill",
        fix=f"{python} -m pip install --force-reinstall --no-deps iconflow",
    )

    config = None
    config_path = Path(a.config) if a.config else Path("iconflow.toml")
    config_arg = _shell_quote(str(config_path))
    if config_path.exists() or a.config:
        try:
            from .config import config_review_contract_digest, load_config, svg_sha256
            config = load_config(config_path)
            record(True, "Project config", str(config.source))
            master_exists = config.master_path.is_file()
            record(
                master_exists, "Master SVG", str(config.master_path),
                fix=f"{python} -m iconflow new flat-geometric --out {_shell_quote(str(config.master_path))}",
            )
            if config.tray_svg_path:
                record(
                    config.tray_svg_path.is_file(),
                    "Semantic tray SVG",
                    str(config.tray_svg_path),
                    fix=f"{python} -m iconflow new flat-geometric --out {_shell_quote(str(config.tray_svg_path))}",
                )
            re_review = f"{python} -m iconflow review --config {config_arg} --html review.html"
            if config.review_source_sha256 and master_exists:
                current_digest = svg_sha256(config.master_path)
                record(
                    config.review_source_sha256 == current_digest,
                    "Approved source hash",
                    "matches current master" if config.review_source_sha256 == current_digest
                    else "stale review.source_sha256",
                    fix=re_review,
                )
            else:
                record(None, "Approved source hash", "no bound approved fallback")
            if config.review_contract_sha256 and master_exists:
                current_contract = config_review_contract_digest(config)
                record(
                    config.review_contract_sha256 == current_contract,
                    "Approved review contract",
                    "matches current build" if config.review_contract_sha256 == current_contract
                    else "stale review.contract_sha256",
                    fix=re_review,
                )
            else:
                record(None, "Approved review contract", "no bound approved fallback")
            record(
                _writable_dir_probe(config.output_path),
                "Writable build output",
                str(config.output_path),
                fix=f"mkdir {_shell_quote(str(config.output_path))}",
            )
        except (OSError, ValueError) as exc:
            record(
                False, "Project config", str(exc),
                fix=f"{python} -m iconflow init --out {config_arg} --force",
            )
    else:
        record(None, "Project config", "no iconflow.toml in this directory")

    from .casebook import default_casebook_dir
    casebook = (
        config.casebook_path if config is not None
        else default_casebook_dir().expanduser().resolve(strict=False)
    )
    record(
        _writable_dir_probe(casebook), "Writable casebook", str(casebook),
        fix=f"mkdir {_shell_quote(str(casebook))}",
    )

    chromium = "SKIPPED"
    if a.no_browser:
        record(None, "Chromium runtime", "skipped by --no-browser")
    else:
        try:
            from playwright.sync_api import sync_playwright
            with sync_playwright() as manager:
                browser = manager.chromium.launch(headless=True)
                browser.close()
            record(True, "Chromium runtime")
            chromium = "PASS"
        except Exception as exc:  # Playwright exposes several runtime-specific exceptions
            fix = chromium_fix(python)
            record(False, "Chromium runtime", f"{exc} (fix: {fix})", fix=fix)
            chromium = "FAIL"

    hint = path_hint()
    if hint:
        print(f"WARN iconflow command — {hint['detail']}")
        checks.append({"name": "iconflow command", "status": "WARN",
                       "detail": hint["detail"], "fix": hint["fix"]})

    report.outputs = {"checks": checks, "chromium": chromium}
    failures = len(report.warnings)
    if failures:
        print(f"Doctor found {failures} blocking issue(s).", file=sys.stderr)
        return report
    print("IconFlow is ready.")
    return report


def chromium_fix(python: str, platform: str | None = None) -> str:
    """The remediation that actually fixes a failed Chromium launch on this OS.

    On Linux the usual cause is missing shared libraries, which ``iconflow
    setup`` cannot install; Playwright's ``--with-deps`` can, with root.
    """
    platform = platform or sys.platform
    if platform.startswith("linux"):
        # The explanation is a shell comment, so the line still runs when
        # pasted whole (PF13).
        return (f"{python} -m playwright install --with-deps chromium  "
                "# --with-deps installs system libraries; it needs sudo on Debian/Ubuntu")
    return f"{python} -m iconflow setup"


def path_hint(platform: str | None = None, which=None) -> dict | None:
    """A WARN when the package imports but the ``iconflow`` command is not on PATH.

    After ``pipx install`` or ``uv tool install`` the command often appears only
    in a new shell after the tool's PATH step; users then report it as a bug.
    """
    import shutil

    which = which or shutil.which
    if which("iconflow"):
        return None
    platform = platform or sys.platform
    fix = "pipx ensurepath   # or: uv tool update-shell — then open a new terminal"
    if platform == "win32":
        fix = ("pipx ensurepath   # or: uv tool update-shell — then open a new "
               "PowerShell window; inside a venv, use python -m iconflow")
    return {
        "detail": "the package imports, but `iconflow` is not on PATH "
                  "(python -m iconflow works meanwhile)",
        "fix": fix,
    }


def _materialize_demo(out: Path, *, force: bool) -> dict[str, Path]:
    """Copy the packaged, already-reviewed brand family into ``out``."""
    if out.is_symlink():
        raise ValueError(f"destination must not be a symlink: {out}")
    if out.exists() and not force:
        raise ValueError(f"destination already exists: {out} (use --force to reuse it)")
    try:
        sources = {name: _resource("demo", name) for name in DEMO_FILES}
        missing = [name for name, source in sources.items() if not source.is_file()]
    except (ModuleNotFoundError, TypeError) as exc:
        raise RuntimeError(f"packaged demo family is unavailable: {exc}") from exc
    if missing:
        raise RuntimeError(
            "packaged demo family is incomplete: missing " + ", ".join(missing)
        )
    out.mkdir(parents=True, exist_ok=True)
    copied: dict[str, Path] = {}
    for name, source in sources.items():
        destination = out / name
        if destination.is_symlink():
            raise ValueError(f"destination must not be a symlink: {destination}")
        destination.write_bytes(source.read_bytes())
        copied[name] = destination
    # This directory now holds IconFlow's real product mark, which is the one
    # thing the toolkit copies out that is NOT a starting point for your icon.
    notice = out / "LICENSE-NOTICE.md"
    if notice.is_symlink():
        # Skipping the notice would leave IconFlow's own mark sitting in a
        # directory with nothing saying so. Fail closed instead.
        raise ValueError(f"destination must not be a symlink: {notice}")
    notice.write_text(DEMO_NOTICE, encoding="utf-8", newline="\n")
    copied["LICENSE-NOTICE.md"] = notice
    return copied


def _cmd_demo(a) -> Report:
    """Prove the engine end to end on the packaged brand family."""

    report = Report("demo")
    out = Path(os.path.abspath(Path(a.out).expanduser()))
    try:
        files = _materialize_demo(out, force=a.force)
    except ValueError as exc:
        print(f"iconflow demo: {exc}", file=sys.stderr)
        report.error("usage", str(exc))
        return report
    except (OSError, RuntimeError) as exc:
        print(f"iconflow demo: {exc}", file=sys.stderr)
        report.error("runtime", str(exc))
        return report
    print(f"Demo family -> {out}")
    for name in DEMO_FILES:
        print(f"  {name}")

    if a.setup:
        print("Step setup: iconflow setup")
        setup_code = _cmd_setup(a)
        if setup_code != 0:
            print("iconflow demo: setup failed; Chromium is required for review and ship", file=sys.stderr)
            report.error("runtime", f"iconflow setup exited with {setup_code}")
            report.outputs = {"out": str(out), "steps": [], "files": [], "receipt": None}
            return report

    from .config import load_config
    config = load_config(files["iconflow.toml"])
    config_arg = str(files["iconflow.toml"])
    plan = [
        ("doctor", ["doctor", "--config", config_arg]),
        ("check", [
            "check", str(files["master.svg"]), "--bg", config.background_color,
            "--tray-svg", str(files["tray.svg"]),
            "--tray-template-mode", config.tray_template_mode,
        ]),
        ("review", [
            "review", "--config", config_arg,
            "--out", str(out / "review.png"), "--html", str(out / "review.html"),
        ]),
        ("ship", ["ship", "--config", config_arg, "--review", str(files["master-review.json"])]),
    ]
    parser = build_parser()
    steps: list[dict] = []
    shipped: Report | None = None
    for name, argv in plan:
        print(f"Step {name}: iconflow {' '.join(argv)}")
        step = _execute(parser.parse_args(argv))
        assert isinstance(step, Report)
        steps.append({"name": name, "status": step.status, "exit_code": step.exit_code})
        report.warnings.extend(step.warnings)
        report.advisories.extend(step.advisories)
        report.errors.extend(step.errors)
        report.exit_code = max(report.exit_code, step.exit_code)
        if step.exit_code != 0:
            print(f"iconflow demo: step '{name}' {step.status} (exit {step.exit_code}); stopping.", file=sys.stderr)
            break
        if name == "ship":
            shipped = step

    evidence = {
        "review_png_sha256": out / "review.png",
        "review_html_sha256": out / "review.html",
    }
    report.outputs = {
        "out": str(out),
        "steps": steps,
        "files": list(shipped.outputs.get("files", [])) if shipped else [],
        "receipt": str(files["master-review.json"]),
        # Review Packet v1 artifact hashes for the evidence this run produced.
        "artifacts": {
            key: _file_sha256(path) if path.is_file() else None
            for key, path in evidence.items()
        },
    }
    if report.exit_code == 0:
        print(f"DEMO PASSED — doctor, check, review, and ship agreed on {out}")
        print(f"Open {out / 'review.html'} to see the evidence; edit master.svg and re-run ship to watch it fail closed.")
    return report


def _cmd_docs(a) -> int:
    """Serve the packaged reference documents the design procedure cites.

    An agent that installed a wheel has no `docs/` directory to read; this is
    how it gets DESIGN_PLAYBOOK, CONCEPTING, and the rest without a checkout.
    """
    if a.json and a.name:
        print(
            "iconflow docs: --json lists the catalog; drop NAME, or read the "
            "document with `iconflow docs NAME` or `--path`",
            file=sys.stderr,
        )
        return 2
    try:
        if a.out:
            names = [agentkit.resolve_doc(a.name)] if a.name else None
            written = agentkit.export_docs(Path(a.out), names)
            for path in written:
                print(path)
            print(
                f"{len(written)} file(s) -> {Path(a.out).resolve()}. "
                "Read them from disk; images resolve beside the markdown.",
                file=sys.stderr,
            )
            print(
                "Reference copies, not your work: the documents are CC BY-SA 4.0 and "
                "the images beside them are CC BY 4.0.\nKeep them out of version "
                "control unless you accept those terms for your copy — a gitignored "
                "work/ directory is the usual place.\nReading them obliges you "
                "nothing, and icons you design afterwards are yours: `iconflow license`.",
                file=sys.stderr,
            )
            return 0
        if not a.name:
            names = agentkit.doc_names()
            if a.json:
                print(json.dumps(
                    [{"name": name, "summary": agentkit.doc_summary(name)} for name in names],
                    ensure_ascii=False, indent=2,
                ))
                return 0
            width = max((len(name) for name in names), default=0)
            for name in names:
                summary = agentkit.doc_summary(name)
                print(f"{name.ljust(width)}  {summary}" if summary else name)
            sys.stdout.flush()
            print("\nRead one with: iconflow docs DESIGN_PLAYBOOK", file=sys.stderr)
            return 0
        name = agentkit.resolve_doc(a.name)
        if a.path:
            return _print_resource_path("docs", f"{name}.md")
        print(agentkit.read_doc(name))
        return 0
    except ValueError as exc:
        print(f"iconflow docs: {exc}", file=sys.stderr)
        return 2


def _print_resource_path(package: str, name: str) -> int:
    """Print a packaged resource's real path, or explain why there isn't one.

    An install that keeps resources inside a zip has no filesystem path to
    print; saying so beats printing something that cannot be opened.
    """
    located = agentkit.resource(package, name)
    path = Path(str(located))
    if not path.is_file():
        print(
            f"iconflow: {name} is packaged without a filesystem path in this "
            "install; use `iconflow docs --out DIR` or `iconflow skill print`",
            file=sys.stderr,
        )
        return 2
    print(path)
    return 0


def _skill_roots(a) -> list[Path]:
    """Resolve which `skills/` roots this invocation writes into."""
    if a.dir:
        return [Path(value).expanduser() for value in a.dir]
    if a.project:
        return agentkit.project_skill_roots(Path.cwd())
    return agentkit.default_skill_roots()


def _cmd_skill(a) -> int:
    """Deploy or print the packaged Agent Skill.

    `install` is the no-checkout path: it copies SKILL.md and its client
    metadata out of the wheel into the discovery roots current Agent Skills
    clients scan, so any agent picks up the same procedure the repository ships.
    """
    if a.skill_cmd == "print":
        print(agentkit.skill_text())
        return 0
    if a.skill_cmd == "path":
        return _print_resource_path("skill", "SKILL.md")

    chose_roots = bool(a.dir or a.project)
    roots = _skill_roots(a)
    try:
        installed, replaced = agentkit.install_skill(roots)
    except OSError as exc:
        print(f"iconflow skill install: {exc}", file=sys.stderr)
        return 2
    removed = [] if chose_roots else agentkit.remove_legacy_skills()
    for path in installed:
        print(f"Installed IconFlow skill to {path}")
    for path in replaced + removed:
        print(f"Removed superseded IconFlow skill file {path}", file=sys.stderr)
    sys.stdout.flush()
    plugin_dirs = [] if chose_roots else agentkit.claude_plugin_dirs()
    if plugin_dirs:
        print(
            f"\nSkipped ~/.claude/skills — the IconFlow Claude Code plugin at "
            f"{plugin_dirs[0]} already carries this skill, and a second copy "
            "would show up twice.\nPass --dir to install there anyway.",
            file=sys.stderr,
        )
    else:
        print(
            "\nClaude Code users can instead install the plugin, which carries this"
            "\nsame skill plus /iconflow:icon and /iconflow:setup:"
            "\n  /plugin marketplace add snowyukitty/ai-iconflow"
            "\n  /plugin install iconflow@iconflow",
            file=sys.stderr,
        )
    print(
        "Restart the agent client so it rescans skills, then ask it for an icon."
        "\nThe skill itself is CC BY-SA 4.0 reference material; committing a copy "
        "to a public\nrepository redistributes it under those terms. It puts no "
        "condition on the icons you make.",
        file=sys.stderr,
    )
    return 0


def _cmd_license(a) -> int:
    """Answer "may I ship this commercially?" without anyone reading a lawyer.

    An agent working in someone else's repository needs this in one call, and
    the honest answer is short: the icon it just designed carries no IconFlow
    conditions at all.
    """
    if a.json:
        print(json.dumps(agentkit.license_summary(), ensure_ascii=False, indent=2))
        return 0
    summary = agentkit.license_summary()
    print(summary["headline"])
    print()
    for line in summary["your_output"]:
        print(f"  - {line}")
    print()
    print("This repository is not under one licence. What each part carries:")
    width = max(len(tier["paths"]) for tier in summary["tiers"])
    for tier in summary["tiers"]:
        print(f"  {tier['paths'].ljust(width)}  {tier['license']}")
    print()
    for line in summary["notes"]:
        print(line)
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="iconflow",
        description="IconFlow design-proof and build engine",
        epilog=EXIT_CODE_EPILOG,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    from . import __version__
    p.add_argument("--version", action="version", version=f"IconFlow {__version__}")
    sub = p.add_subparsers(dest="cmd", required=True)

    init = sub.add_parser("init", help="create a project brief and build contract (iconflow.toml)")
    init.add_argument("--out", default="iconflow.toml", help="configuration path")
    init.add_argument("--force", action="store_true", help="replace an existing configuration")
    init.add_argument("--name", help="app/product name (defaults to the current directory name)")
    init.add_argument("--master", default="master.svg", help="editable SVG source path")
    init.add_argument("--build-out", default="icon-out", help="generated icon directory")
    init.add_argument("--casebook", default="casebook", help="writable project casebook directory")
    init.add_argument("--app-intent", default="", help="what the app enables")
    init.add_argument("--user-job", default="", help="the user's job-to-be-done")
    init.add_argument("--essence", default="", help="one-word design essence")
    init.add_argument("--personality", action="append", default=[],
                      help="personality trait(s), comma-separated or repeatable")
    init.add_argument("--palette", action="append", default=[],
                      help="brand/color token(s), comma-separated or repeatable")
    init.add_argument("--cliche", action="append", default=[],
                      help="category cliché to avoid, repeatable")
    init.add_argument("--signature-device", default="", help="the single ownable visual device")
    init.add_argument("--device-family", default="", help="normalized device family")
    init.add_argument("--device-detail", default="", help="specific execution of the device")
    init.add_argument("--concept-lens", default="", help="winning concept lens")
    init.add_argument("--targets", default="auto",
                      help="comma list of build targets, or 'auto' (default): detect them "
                           "from the project (Tauri, Electron, Android, PWA, web) and ask "
                           "when interactive")
    init.add_argument("--yes", action="store_true",
                      help="accept the detected targets without asking")
    init.add_argument("--theme", default="#0b0d12", help="theme color")
    init.add_argument("--bg", default="#ffffff", help="flattening/background color")
    init.add_argument("--tray-svg", default="", help="optional semantic foreground SVG for tray output")
    init.add_argument("--tray-template-mode", default="auto",
                      choices=["auto", "alpha", "contrast"],
                      help="macOS tray template extraction mode")
    init.set_defaults(func=_cmd_init)

    ship = sub.add_parser("ship", help="quality-gated build driven by iconflow.toml")
    ship.add_argument("--config", default="iconflow.toml", help="project configuration path")
    ship.add_argument(
        "--out",
        help="output directory override (does not change the reviewed visual contract)",
    )
    ship_review = ship.add_mutually_exclusive_group()
    ship_review.add_argument(
        "--review",
        help="Review Lab JSON receipt; verifies the current source and target set",
    )
    ship_review.add_argument(
        "--scores",
        help="six-axis override for an approved config, e.g. 'legibility=4 ...'",
    )
    ship.add_argument(
        "--plan", metavar="DIR",
        help="publish the saved render plan (review --evidence writes DIR/plan) byte for "
             "byte instead of rendering again; it must be the plan the receipt approved",
    )
    ship.add_argument("--json", action="store_true", help=JSON_HELP)
    ship.set_defaults(func=_cmd_ship)

    b = sub.add_parser("build", help="build icon set(s) from a master SVG")
    b.add_argument("master")
    b.add_argument("--out", default="./icon-out")
    b.add_argument("--targets", default="web",
                   help="comma list: web,pwa,tauri,electron,tray,android,emote,ios,all "
                        "(all = web,pwa,tauri,electron,tray)")
    b.add_argument("--name", default="App")
    b.add_argument("--short-name", help="manifest short_name (defaults to --name)")
    b.add_argument("--description", help="manifest/head description")
    b.add_argument("--theme", default="#0b0d12", help="manifest theme_color")
    b.add_argument("--bg", default="#ffffff", help="manifest/apple-icon background_color")
    b.add_argument("--path-prefix", default="/",
                   help="prefix for generated head/manifest asset URLs, e.g. /assets/icons/")
    b.add_argument("--relative-paths", action="store_true",
                   help="emit ./favicon.ico head paths and relative manifest icon paths")
    b.add_argument("--start-url", help="manifest start_url")
    b.add_argument("--scope", help="manifest scope")
    b.add_argument("--display", default="standalone",
                   choices=["fullscreen", "standalone", "minimal-ui", "browser"])
    b.add_argument("--orientation", help="manifest orientation")
    b.add_argument("--lang", help="manifest lang")
    b.add_argument("--dir", choices=["ltr", "rtl", "auto"], help="manifest text direction")
    b.add_argument("--categories", default="", help="comma list for manifest categories")
    b.add_argument("--app-id", help="manifest id")
    b.add_argument("--manifest-extra", action="append", default=[],
                   help="extra manifest KEY=JSON_VALUE entry; may be repeated")
    b.add_argument("--head-meta", action="append", default=[],
                   help="extra <meta name=...> KEY=VALUE entry; may be repeated")
    b.add_argument("--windows-tiles", action="store_true",
                   help="also emit Windows tile PNGs and browserconfig.xml")
    b.add_argument("--tile-color", help="Windows tile background color (defaults to --theme)")
    b.add_argument("--electron-radius", type=float, default=0.0,
                   help="round electron icon corners, fraction of side (e.g. 0.18)")
    b.add_argument("--tray-ts", action="store_true", help="also emit trayIcon.ts data-url module")
    b.add_argument("--tray-svg", help="semantic foreground SVG for tray/menu-bar output")
    b.add_argument("--tray-template-mode", default="auto",
                   choices=["auto", "alpha", "contrast"],
                   help="macOS template extraction mode")
    b.add_argument("--maskable-scale", type=float,
                   help="artwork share of the maskable/adaptive canvas, 0.5-1.0 "
                        "(default 0.8; 1.0 with --maskable-svg)")
    b.add_argument("--maskable-svg", help="linked source drawn for the maskable/adaptive crop")
    b.add_argument("--monochrome-svg",
                   help="mark-only source for Android's themed icon (default: --tray-svg)")
    b.add_argument("--ios-dark-svg",
                   help="linked source for the iOS dark icon (default: the master's mark, "
                        'when it declares id="iconflow-background")')
    b.add_argument("--ios-variants", default="auto", choices=["auto", "system"],
                   help="derive the iOS dark and tinted icons (auto) or leave them to iOS")
    b.add_argument("--color-scheme", default="light", choices=["light", "dark"])
    b.add_argument("--no-optimize", action="store_true",
                   help="skip lossless PNG re-packing")
    b.set_defaults(func=_cmd_build)

    r = sub.add_parser("review", help="render static proof and a target-aware Review Lab")
    r.add_argument("master", nargs="?", help="SVG source (optional with --config)")
    r.add_argument("--config", help="load brief, source, targets, transforms, and prior scores")
    r.add_argument("--out", default="review.png")
    r.add_argument("--html", help="also write a self-contained interactive HTML review")
    r.add_argument("--name", help="project name override")
    r.add_argument("--targets",
                   help="target override: web,pwa,tauri,electron,tray,android,emote,ios,all")
    r.add_argument("--theme", help="theme color override")
    r.add_argument("--bg", help="maskable and flattened background color override")
    r.add_argument("--electron-radius", type=float, help="Electron corner radius override")
    r.add_argument("--tray-svg", help="semantic tray/menu-bar SVG override")
    r.add_argument("--tray-template-mode", choices=["auto", "alpha", "contrast"],
                   help="macOS template extraction override")
    r.add_argument("--color-scheme", choices=["light", "dark"],
                   help="static review sheet SVG color scheme")
    r.add_argument("--receipt-template", metavar="JSON",
                   help="also write an unscored receipt bound to this source and contract")
    r.add_argument("--evidence", metavar="DIR",
                   help="headless review: write every sheet plus findings.json into DIR "
                        "for `iconflow score`: renders with IconFlow's headless Chromium; "
                        "scoring it needs no interactive browser")
    r.add_argument("--json", action="store_true", help=JSON_HELP)
    r.set_defaults(func=_cmd_review)

    sc_ = sub.add_parser(
        "score",
        help="headless review: walk the six axes over `review --evidence` and write the receipt",
    )
    sc_.add_argument("--config", default="iconflow.toml", help="project configuration path")
    sc_.add_argument("--evidence", required=True, metavar="DIR",
                     help="directory written by `iconflow review --evidence`")
    sc_.add_argument("--scores", help="six-axis scores, e.g. 'legibility=4 distinctiveness=4 ...' "
                                      "(omit in a terminal to be asked axis by axis)")
    sc_.add_argument("--rationale", action="append", default=[], metavar="AXIS=TEXT",
                     help="why that score, from which sheet; required for every axis, repeatable")
    sc_.add_argument("--notes", default="", help="the weakest axis and the decisive change (required)")
    sc_.add_argument("--reviewer-name", default="", help="who scored it (provenance, not authority)")
    sc_.add_argument("--reviewer-kind", choices=["agent", "human"], default="agent")
    sc_.add_argument("--second-opinion", action="append", default=[], metavar="RECEIPT",
                     help="another reviewer's receipt over the same evidence; recorded and "
                          "compared, never a substitute for the gate (repeatable)")
    sc_.add_argument("--out", default="master-review.json", help="receipt path")
    sc_.add_argument("--json", action="store_true", help=JSON_HELP)
    sc_.set_defaults(func=_cmd_score)

    cmp = sub.add_parser("compare", help="bake-off: compare candidate SVGs side by side")
    cmp.add_argument("candidates", nargs="+", help="two or more master SVG paths")
    cmp.add_argument("--out", default="compare.png")
    cmp.add_argument("--no-budget", action="store_true",
                     help="skip the 16px budget measurement printed after the sheet")
    cmp.set_defaults(func=_cmd_compare)

    br = sub.add_parser(
        "brand",
        help="brand kit from the approved mark: lockups, tiles, social cards, one manifest",
    )
    br_sub = br.add_subparsers(dest="brand_cmd", required=True)
    bb = br_sub.add_parser("build", help="write the brand kit and brand-manifest.json")
    bb.add_argument("--config", default="iconflow.toml", help="project configuration path")
    bb_review = bb.add_mutually_exclusive_group()
    bb_review.add_argument("--review", help="the mark's review receipt (as for ship)")
    bb_review.add_argument("--scores", help="six-axis override for an approved config")
    bb.add_argument("--out", help="output directory (default: [brand] output, else brand-kit)")
    bb.add_argument("--ship", action="store_true",
                    help="run the gated ship first, so icons and kit move together")
    bb.add_argument("--json", action="store_true", help=JSON_HELP)
    bb.set_defaults(func=_cmd_brand)
    bs = br_sub.add_parser(
        "sync", help="list every file in a project still carrying a retired mark",
    )
    bs.add_argument("--project", default=".", help="consuming project to scan")
    bs.add_argument("--manifest", action="append", metavar="PATH",
                    help="brand-manifest.json (or its directory); repeatable")
    bs.add_argument("--json", action="store_true", help=JSON_HELP)
    bs.set_defaults(func=_cmd_brand)
    bo = br_sub.add_parser(
        "outline", help="outline a wordmark from a local, licence-checked font (needs fontTools)",
    )
    bo.add_argument("--text", required=True)
    bo.add_argument("--font", required=True, help="a local .ttf/.otf file")
    bo.add_argument("--out", default="wordmark.svg")
    bo.add_argument("--tracking", type=float, default=0.0, help="extra spacing, in em")
    bo.add_argument("--weight", type=float, help="wght axis value for a variable font")
    bo.add_argument("--licence-ok", default="",
                    help="record why an unrecognised or restricted licence covers this use")
    bo.add_argument("--json", action="store_true", help=JSON_HELP)
    bo.set_defaults(func=_cmd_brand)

    bd = sub.add_parser(
        "budget",
        help="measure each candidate's 16px pixel budget: narrow cuts, fusing gaps, "
             "thin accents, what survives at 16px (advisory)",
    )
    bd.add_argument("candidates", nargs="+", metavar="SVG")
    bd.add_argument("--sheet", help="write a sheet ringing each narrow feature")
    bd.add_argument("--color-scheme", choices=["light", "dark"], default="light")
    bd.add_argument("--json", action="store_true", help=JSON_HELP)
    bd.set_defaults(func=_cmd_budget)

    c = sub.add_parser(
        "check",
        help="run automated QA warnings (with --config: exactly the audit `ship` runs)",
    )
    c.add_argument("master", nargs="?", help="SVG source (optional with --config)")
    c.add_argument("--no-maskable-audit", action="store_true",
                   help="skip the maskable safe-zone detail audit")
    c.add_argument("--bg",
                   help="maskable background override (default: the config's, else #ffffff)")
    c.add_argument("--targets",
                   help="target override (default: the config's, else web,pwa)")
    c.add_argument("--color-scheme", choices=["light", "dark"],
                   help="render scheme override (default: the config's, else light)")
    c.add_argument("--tray-svg",
                   help="also audit the macOS template derived from this tray source")
    c.add_argument("--tray-template-mode", choices=["auto", "alpha", "contrast"],
                   help="extraction mode used by the tray audit (default: the config's, else auto)")
    c.add_argument("--config",
                   help="iconflow.toml: audit with its targets, background, scheme, linked "
                        "sources and [neighbours], exactly as `review` and `ship` do")
    c.add_argument("--json", action="store_true", help=JSON_HELP)
    c.set_defaults(func=_cmd_check)

    ld = sub.add_parser(
        "ladder",
        help="audit the detail ladder: does the big icon stay the same mark as the small one?",
    )
    ld.add_argument("master")
    ld.add_argument("--sheet", help="also write the visual ladder proof sheet here")
    ld.add_argument("--size", type=int, default=_LADDER.COMPARE_SIZE,
                    help="pixel size every rung is rendered at before comparison")
    ld.add_argument("--color-scheme", choices=["light", "dark", "no-preference"],
                    default="light")
    ld.add_argument("--containment", type=float, default=_LADDER.CONTAINMENT_FLOOR,
                    help="minimum share of a rung that must sit inside the rung above it")
    ld.add_argument("--iou", type=float, default=_LADDER.IOU_FLOOR,
                    help="minimum silhouette overlap between adjacent rungs")
    ld.add_argument("--centroid-drift", type=float, default=_LADDER.CENTROID_DRIFT_CEILING,
                    help="maximum optical-centre movement between adjacent rungs")
    ld.add_argument("--hue-drift", type=float, default=_LADDER.HUE_DRIFT_CEILING,
                    help="maximum dominant-hue shift, in degrees, between adjacent rungs")
    ld.add_argument("--json", action="store_true", help=JSON_HELP)
    ld.set_defaults(func=_cmd_ladder)

    nb = sub.add_parser(
        "neighbours",
        help="which known marks is this the same shape as at 16px? (not a clearance check)",
    )
    nb.add_argument("master", nargs="?", help="candidate SVG (or take it from --config)")
    nb.add_argument("--config", help="iconflow.toml with [neighbours] avoid/family/portfolio")
    nb.add_argument("--avoid", action="append", metavar="SVG",
                    help="an extra mark this one must not resemble (repeatable)")
    nb.add_argument("--family", action="append", metavar="SVG",
                    help="an extra mark that is supposed to be close (repeatable)")
    nb.add_argument("--sheet", help="write the visual proof sheet here")
    nb.add_argument("--radius", type=float, default=_NEIGHBOURS.COLLISION_RADIUS,
                    help="distance at or below which two marks are one shape at 16px")
    nb.add_argument("--nearest", type=int, default=_NEIGHBOURS.NEAREST,
                    help="how many nearest neighbours to report and draw")
    nb.add_argument("--color-scheme", choices=["light", "dark", "no-preference"],
                    default=None,
                    help="render scheme for the audit and sheet (default: the config's, else light)")
    nb.add_argument("--json", action="store_true", help=JSON_HELP)
    nb.set_defaults(func=_cmd_neighbours)

    fm = sub.add_parser(
        "family",
        help="are these marks one family, and is every member still its own mark at 16px?",
    )
    fm.add_argument("members", nargs="+", metavar="SVG",
                    help="member SVGs or globs (quoted globs work on every shell)")
    fm.add_argument("--sheet", help="write the visual proof sheet here")
    fm.add_argument("--json", action="store_true", help=JSON_HELP)
    fm.set_defaults(func=_cmd_family)

    ch = sub.add_parser(
        "choose",
        help="a choice round: original beside two to four new ideas, and the owner picks",
    )
    ch_sub = ch.add_subparsers(dest="choose_cmd", required=True)
    cb = ch_sub.add_parser("build", help="check the ideas differ and write the page the owner picks on")
    cb.add_argument("round", metavar="ROUND.toml", help="projects, originals and ideas (docs/CHOICE_ROUND.md)")
    cb.add_argument("--out", required=True, help="directory for index.html")
    cr = ch_sub.add_parser("record", help="append the owner's answers to a ledger")
    cr.add_argument("round", metavar="ROUND.toml")
    cr.add_argument("picks", metavar="picks.json", help="saved from the page")
    cr.add_argument("--ledger", required=True, help="JSON Lines file to append to; keep it where the owner's notes may live")
    ct = ch_sub.add_parser("stats", help="what the owner took, over what, and why; read it before the next brief")
    ct.add_argument("--ledger", required=True)
    for command in (cb, cr, ct):
        command.add_argument("--json", action="store_true", help=JSON_HELP)
        command.set_defaults(func=_cmd_choose)

    rn = sub.add_parser("render", help="rasterize a master SVG to exact pixel size(s)")
    rn.add_argument("master")
    rn.add_argument("--sizes", default="256", help="comma list of px sizes, e.g. 256,64,32")
    rn.add_argument("--out", default="icon-{size}.png",
                    help="output path; '{size}' is substituted, else -<size> is appended for multiple sizes")
    rn.add_argument("--bg", default="transparent",
                    help="flat backdrop CSS color, or 'transparent' to keep alpha")
    rn.add_argument("--color-scheme", default="light", choices=["light", "dark"])
    rn.set_defaults(func=_cmd_render)

    styles = sub.add_parser(
        "styles",
        help="list or render the small-size-first technique scaffolds",
    )
    style_output = styles.add_mutually_exclusive_group()
    style_output.add_argument("--json", action="store_true", help="emit catalog metadata as JSON")
    style_output.add_argument("--gallery", metavar="PNG", help="render all packaged styles as a proof matrix")
    styles.add_argument("--force", action="store_true", help="replace an existing --gallery destination")
    styles.set_defaults(func=_cmd_styles)

    n = sub.add_parser("new", help="copy a style preset to start from")
    n.add_argument("preset", choices=PRESETS)
    n.add_argument("--out", default="master.svg")
    n.add_argument("--force", action="store_true", help="replace an existing destination")
    n.set_defaults(func=_cmd_new)

    sc = sub.add_parser("shortcut",
                        help="(Windows) create a desktop/Start-menu .lnk wearing your built icon")
    sc.add_argument("--target", help="what the shortcut launches (exe/script/file)")
    sc.add_argument("--powershell-script",
                    help="shortcut helper: launch this .ps1 via powershell.exe with safe default flags")
    sc.add_argument("--name", required=True, help="shortcut display name (CJK ok); '.lnk' is appended")
    sc.add_argument("--icon", default="", help="path to icon.ico to apply")
    sc.add_argument("--args", dest="args_line", default="", help="arguments passed to --target")
    sc.add_argument("--workdir", default="", help="working directory ('Start in')")
    sc.add_argument("--desc", default="", help="hover description")
    sc.add_argument("--out", default="desktop", help="desktop | startmenu | <directory>")
    sc.add_argument("--verify", action="store_true",
                    help="read back TargetPath/Arguments/WorkingDirectory/IconLocation after creation")
    sc.add_argument(
        "--content-address-icon", action="store_true",
        help="copy --icon to a SHA-256-named alias and imply --verify (avoids stale Shell pixels)",
    )
    sc.set_defaults(func=_cmd_shortcut)

    ca = sub.add_parser("case", help="casebook: record shipped designs, surface what to evolve")
    ca_sub = ca.add_subparsers(dest="case_cmd", required=True)
    from .casebook import CASE_STATUSES, default_casebook_dir
    default_dir = str(default_casebook_dir())

    cn = ca_sub.add_parser("new", help="record a shipped icon as a structured case file")
    cn.add_argument("--slug", required=True, help="short kebab-case id, e.g. tgs-planning-site")
    cn.add_argument("--project", default="", help="what the icon was for")
    cn.add_argument("--targets", default="", help="targets built, e.g. web,pwa,tray")
    cn.add_argument("--essence", default="", help="the brief's one-word essence")
    cn.add_argument("--style", default="", help="style family used (gradient-glow, flat-geometric, ...)")
    cn.add_argument("--device", default="", help="the signature device chosen")
    cn.add_argument("--device-family", default="", help="normalized device family")
    cn.add_argument("--device-detail", default="", help="specific device execution")
    cn.add_argument("--concept-lens", default="", help="winning concept lens")
    cn.add_argument("--cliche", default="", help="the category cliche(s) deliberately avoided")
    cn.add_argument("--status", default="shipped", choices=CASE_STATUSES)
    cn.add_argument("--first", default="", help='first-pass rubric scores, e.g. "legibility=3 distinctiveness=4"')
    cn.add_argument("--final", default="", help="final rubric scores, same format")
    cn.add_argument("--iterations", type=int, default=1, help="review passes needed to ship")
    cn.add_argument("--summary", default="", help="one paragraph: brief, winning concept, why")
    cn.add_argument("--lesson", action="append", default=[],
                    help="a reusable lesson learned; may be repeated")
    cn.add_argument("--date", default="", help="override date (YYYY-MM-DD), defaults to today")
    cn.add_argument("--dir", default=default_dir)
    cn.set_defaults(func=_cmd_case_new)

    cs = ca_sub.add_parser("stats", help="aggregate the casebook: weakest axis, house cliches, undistilled lessons")
    cs.add_argument("--dir", default=default_dir)
    cs.add_argument("--all", action="store_true", help="show every entry in the frequency lists")
    cs.add_argument("--since", default="",
                    help="only cases dated on or after YYYY-MM-DD (measure a change's effect)")
    cs.add_argument("--until", default="", help="only cases dated on or before YYYY-MM-DD")
    cs.set_defaults(func=_cmd_case_stats)

    cl = ca_sub.add_parser("list", help="list recorded cases")
    cl.add_argument("--dir", default=default_dir)
    cl.set_defaults(func=_cmd_case_list)

    lint = ca_sub.add_parser("lint", help="strictly validate case metadata and taxonomy")
    lint.add_argument("--dir", default=default_dir)
    lint.add_argument("--strict", action="store_true", help="treat migration warnings as failures")
    lint.set_defaults(func=_cmd_case_lint)

    atlas = ca_sub.add_parser("atlas", help="write a self-contained visual casebook report")
    atlas.add_argument("--dir", default=default_dir)
    atlas.add_argument("--out", default="case-atlas.html")
    atlas.set_defaults(func=_cmd_case_atlas)

    docs = sub.add_parser(
        "docs",
        help="list, print, or export the packaged reference documents",
    )
    docs.add_argument("name", nargs="?", help="document name, e.g. DESIGN_PLAYBOOK")
    docs_mode = docs.add_mutually_exclusive_group()
    docs_mode.add_argument(
        "--out",
        help="export documents (and the images they reference) into this directory",
    )
    docs_mode.add_argument(
        "--path", action="store_true",
        help="print the resolved file path only, so you can Read the document",
    )
    docs_mode.add_argument(
        "--json", action="store_true", help="list documents as JSON (no NAME)",
    )
    docs.set_defaults(func=_cmd_docs)

    skill = sub.add_parser(
        "skill",
        help="install or print the packaged IconFlow Agent Skill",
    )
    skill_sub = skill.add_subparsers(dest="skill_cmd", required=True)
    skill_install = skill_sub.add_parser(
        "install",
        help="copy the skill into the agent skill discovery roots (no checkout needed)",
    )
    skill_scope = skill_install.add_mutually_exclusive_group()
    skill_scope.add_argument(
        "--dir", action="append", default=[],
        help="skills root to install into (an `iconflow/` directory is created "
             "inside it); repeatable. Default: the user-level roots",
    )
    skill_scope.add_argument(
        "--project", action="store_true",
        help="install into this project's own skills roots instead of the user's",
    )
    skill_install.set_defaults(func=_cmd_skill)
    skill_print = skill_sub.add_parser("print", help="write SKILL.md to stdout")
    skill_print.set_defaults(func=_cmd_skill, dir=[], project=False)
    skill_path = skill_sub.add_parser("path", help="print the packaged SKILL.md path")
    skill_path.set_defaults(func=_cmd_skill, dir=[], project=False)

    lic = sub.add_parser(
        "license",
        help="who owns what: your icons, the tool, the methodology, the artwork",
    )
    lic.add_argument("--json", action="store_true", help="emit the summary as JSON")
    lic.set_defaults(func=_cmd_license)

    s = sub.add_parser("setup", help="install the Playwright Chromium runtime")
    s.set_defaults(func=_cmd_setup)

    doctor = sub.add_parser("doctor", help="diagnose package resources and Chromium readiness")
    doctor.add_argument("--config", help="also validate this project configuration")
    doctor.add_argument("--no-browser", action="store_true", help="skip launching Chromium")
    doctor.add_argument("--json", action="store_true", help=JSON_HELP)
    doctor.set_defaults(func=_cmd_doctor)

    demo = sub.add_parser(
        "demo",
        help="materialize the packaged, reviewed brand family and run doctor → check → review → ship",
    )
    demo.add_argument("--out", required=True, help="directory to create (must not exist unless --force)")
    demo.add_argument("--setup", action="store_true", help="run `iconflow setup` first (network)")
    demo.add_argument("--force", action="store_true", help="reuse an existing --out directory")
    demo.add_argument("--json", action="store_true", help=JSON_HELP)
    demo.set_defaults(func=_cmd_demo)
    return p



def _execute(args) -> Report | int:
    """Run one parsed command, translating stray exceptions into exit 2.

    Contract commands always come back as a :class:`Report` so ``--json`` (and
    ``demo``, which runs them in-process) can read the structured outcome.
    """
    report = Report(args.cmd) if args.cmd in JSON_COMMANDS else None
    try:
        return args.func(args)
    except FileNotFoundError as exc:
        print(f"iconflow {args.cmd}: file not found: {exc.filename or exc}", file=sys.stderr)
        if report is None:
            return 2
        report.error("file-not-found", f"file not found: {exc.filename or exc}")
    except PermissionError as exc:
        print(f"iconflow {args.cmd}: permission denied: {exc.filename or exc}", file=sys.stderr)
        if report is None:
            return 2
        report.error("permission-denied", f"permission denied: {exc.filename or exc}")
    except (OSError, RuntimeError, ValueError) as exc:
        print(f"iconflow {args.cmd}: {exc}", file=sys.stderr)
        if report is None:
            return 2
        report.error("config" if isinstance(exc, ValueError) else "runtime", str(exc))
    except Exception as exc:  # noqa: BLE001 - Playwright's errors only; the rest propagate
        if not _renderer_error(exc):
            raise
        print(f"iconflow {args.cmd}: the renderer failed: {exc}", file=sys.stderr)
        if report is None:
            return 2
        report.error("runtime", f"the renderer failed: {exc}")
    return report


def main(argv=None) -> int:
    # Windows consoles default to a legacy codepage; CJK shortcut names then crash
    # on print. Force UTF-8 so non-ASCII output never raises UnicodeEncodeError.
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass
    raw = list(sys.argv[1:] if argv is None else argv)
    wants_json = "--json" in raw
    intended = next((token for token in raw if not token.startswith("-")), None)
    try:
        args = build_parser().parse_args(argv)
    except SystemExit as exc:
        # argparse already printed usage to stderr. Under --json the contract
        # still promises exactly one envelope on stdout.
        if wants_json and exc.code not in (0, None) and intended in JSON_COMMANDS:
            report = Report(intended)
            report.error("usage", "invalid arguments; see the usage message on stderr")
            print(json.dumps(report.envelope(), ensure_ascii=False, indent=2))
            return 2
        raise
    json_mode = args.cmd in JSON_COMMANDS and bool(getattr(args, "json", False))
    stdout = sys.stdout
    # In JSON mode every human line moves to stderr so stdout is exactly one object.
    with contextlib.redirect_stdout(sys.stderr) if json_mode else contextlib.nullcontext():
        result = _execute(args)
    if isinstance(result, Report):
        if json_mode:
            print(json.dumps(result.envelope(), ensure_ascii=False, indent=2), file=stdout)
        return result.exit_code
    return result
