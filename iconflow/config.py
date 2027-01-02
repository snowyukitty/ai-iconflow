# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 snowyukitty · https://ai-iconflow.com
"""Project configuration for IconFlow's brief-to-ship workflow.

``iconflow.toml`` is deliberately small and human-editable.  Relative paths are
resolved from the configuration file, so the same project behaves consistently
whether IconFlow is invoked from the project root, CI, or another directory.
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Mapping

from .casebook import AXES, normalize_detail, normalize_taxonomy, validate_scores

if sys.version_info >= (3, 11):
    import tomllib
else:  # pragma: no cover - exercised by the Python 3.10 CI job
    import tomli as tomllib


SCHEMA_VERSION = 1
CONFIG_FILENAME = "iconflow.toml"
TARGETS = ("web", "pwa", "tauri", "electron", "tray", "android", "emote", "ios")
# What "all" means: the 0.6 app-icon targets, frozen so an approved "all"
# receipt stays valid. Android and an emote pack are asked for by name.
APP_TARGETS = ("web", "pwa", "tauri", "electron", "tray")
REVIEW_STATUSES = ("pending", "reviewed", "approved", "shipped", "archived")


class ConfigError(ValueError):
    """Raised when an IconFlow project configuration is invalid.

    ``code`` is set when the failure is one of IconFlow's own gates rather than
    a malformed input: ``ship`` reports those as *blocked* (exit 1) with the
    stable identifier from ``docs/AGENT_CONTRACT.md``; a plain ``ConfigError``
    remains a configuration failure (exit 2).
    """

    def __init__(self, message: str, *, code: str | None = None):
        super().__init__(message)
        self.code = code


# Gate identifiers shared by the receipt validator and the config fallback.
GATE_STALE_SOURCE = "receipt-stale-source"
GATE_STALE_CONTRACT = "receipt-stale-contract"
GATE_NOT_READY = "receipt-not-ready"
GATE_SCORE_FLOOR = "score-below-floor"
GATE_QA_WARNINGS = "qa-warnings"
GATE_CODES = (
    GATE_STALE_SOURCE, GATE_STALE_CONTRACT, GATE_NOT_READY,
    GATE_SCORE_FLOOR, GATE_QA_WARNINGS,
)


@dataclass(frozen=True)
class ReviewReceipt:
    """Validated human-review decision bound to one SVG and target set."""

    source: Path
    source_sha256: str
    contract_sha256: str
    project: str
    targets: tuple[str, ...]
    scores: dict[str, int]
    notes: str
    # Review Packet v1 optional provenance (docs/AGENT_CONTRACT.md). Recorded
    # when present, never required, and never trusted as authority.
    toolchain: dict[str, Any] | None = None
    artifacts: dict[str, Any] | None = None
    reviewer: dict[str, Any] | None = None
    # 0.7: how the review was done (headless evidence vs the Lab) and any
    # independent second opinions. Recorded and reported, never a gate.
    review_surface: dict[str, Any] | None = None
    second_opinions: tuple[dict[str, Any], ...] = ()
    # 0.8: the render plan the reviewer approved (docs/RENDER_PLAN.md). None for
    # a receipt written before 0.8: valid, and reported as unbound.
    plan: dict[str, Any] | None = None
    # 0.9: the SHA-256 of the exact bytes parsed (one read, F08) and the build
    # contract they were validated against, whose source hashes bind every
    # linked source the approval covers.
    sha256: str | None = None
    build: dict[str, Any] | None = None


@dataclass
class IconFlowConfig:
    """Normalized project configuration.

    ``source`` is not serialized.  It anchors relative master/output/casebook
    paths and makes the configuration portable.
    """

    source: Path
    schema_version: int = SCHEMA_VERSION
    name: str = "App"
    master: str = "master.svg"
    output: str = "icon-out"
    casebook: str = "casebook"

    app_intent: str = ""
    user_job: str = ""
    essence: str = ""
    personality: list[str] = field(default_factory=list)

    palette: list[str] = field(default_factory=list)
    cliches: list[str] = field(default_factory=list)
    signature_device: str = ""
    device_family: str = ""
    device_detail: str = ""
    concept_lens: str = ""

    targets: list[str] = field(default_factory=lambda: ["web"])
    theme_color: str = "#0b0d12"
    background_color: str = "#ffffff"
    electron_radius: float = 0.0
    tray_ts: bool = False
    tray_svg: str = ""
    tray_template_mode: str = "auto"
    color_scheme: str = "light"
    optimize_png: bool = True
    # The maskable / adaptive composition (docs/OUTPUT_TARGETS.md). None means
    # the default: 0.8 for the master, 1.0 for a linked maskable source.
    maskable_scale: float | None = None
    maskable_svg: str = ""
    # Mark-only source for Android's themed (monochrome) layer; falls back to
    # tray_svg, then to a reduction of the foreground.
    monochrome_svg: str = ""
    # The iOS target (0.10): a linked source drawn for the dark home screen,
    # and whether IconFlow derives the dark and tinted icons ("auto") or
    # leaves both to iOS ("system").
    ios_dark_svg: str = ""
    ios_variants: str = "auto"

    # [neighbours] — docs/NEIGHBOURHOOD.md. `declared` is True when the table
    # exists at all, even empty: that is the opt-in that makes `check` consult
    # the bundled corpus. A project that never wrote the table is untouched.
    neighbours_declared: bool = False
    neighbours_avoid: list[str] = field(default_factory=list)
    neighbours_family: list[str] = field(default_factory=list)
    neighbours_portfolio: list[str] = field(default_factory=list)

    # [brand] — docs/BRAND_KIT.md. Kept as the table it was written as, and
    # serialised only when a project declared it.
    brand: dict[str, Any] = field(default_factory=dict)

    review_status: str = "pending"
    review_source_sha256: str = ""
    review_contract_sha256: str = ""
    review_scores: dict[str, int] = field(default_factory=dict)
    review_notes: str = ""

    def resolve(self, value: str | Path) -> Path:
        path = Path(value).expanduser()
        if not path.is_absolute():
            path = self.source.parent / path
        return path.resolve(strict=False)

    @property
    def master_path(self) -> Path:
        return self.resolve(self.master)

    @property
    def output_path(self) -> Path:
        path = Path(self.output).expanduser()
        if not path.is_absolute():
            path = self.source.parent / path
        # Preserve the final path component so build() can detect and reject an
        # output-directory symlink or Windows junction before writing.
        return Path(os.path.abspath(path))

    @property
    def casebook_path(self) -> Path:
        return self.resolve(self.casebook)

    @property
    def tray_svg_path(self) -> Path | None:
        return self.resolve(self.tray_svg) if self.tray_svg else None

    @property
    def maskable_svg_path(self) -> Path | None:
        return self.resolve(self.maskable_svg) if self.maskable_svg else None

    @property
    def monochrome_svg_path(self) -> Path | None:
        return self.resolve(self.monochrome_svg) if self.monochrome_svg else None

    @property
    def ios_dark_svg_path(self) -> Path | None:
        return self.resolve(self.ios_dark_svg) if self.ios_dark_svg else None

    def build_contract(self) -> dict[str, object]:
        """The visual-transform contract an approval of this config binds to."""
        return review_build_contract(**contract_inputs(
            theme_color=self.theme_color,
            background_color=self.background_color,
            electron_radius=self.electron_radius,
            tray_template_mode=self.tray_template_mode,
            color_scheme=self.color_scheme,
            targets=self.targets,
            tray_svg=self.tray_svg_path,
            maskable_scale=self.maskable_scale,
            maskable_svg=self.maskable_svg_path,
            monochrome_svg=self.monochrome_svg_path,
            ios_dark_svg=self.ios_dark_svg_path,
            ios_variants=self.ios_variants,
        ))


def _table(data: Mapping[str, Any], key: str) -> Mapping[str, Any]:
    value = data.get(key, {})
    if not isinstance(value, Mapping):
        raise ConfigError(f"[{key}] must be a TOML table")
    return value


def _string(table: Mapping[str, Any], key: str, default: str = "") -> str:
    value = table.get(key, default)
    if not isinstance(value, str):
        raise ConfigError(f"{key} must be a string")
    return value.strip()


def _strings(table: Mapping[str, Any], key: str) -> list[str]:
    value = table.get(key, [])
    # Accept comma-separated strings from early hand-written configs while
    # always writing the canonical TOML-array representation.
    if isinstance(value, str):
        value = value.split(",")
    if not isinstance(value, list) or any(not isinstance(item, str) for item in value):
        raise ConfigError(f"{key} must be an array of strings")
    return [item.strip() for item in value if item.strip()]


def _boolean(table: Mapping[str, Any], key: str, default: bool) -> bool:
    value = table.get(key, default)
    if not isinstance(value, bool):
        raise ConfigError(f"{key} must be true or false")
    return value


def _number(table: Mapping[str, Any], key: str, default: float) -> float:
    value = table.get(key, default)
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ConfigError(f"{key} must be a number")
    return float(value)


def _normalize_targets(values: list[str]) -> list[str]:
    normalized = [value.strip().lower() for value in values if value.strip()]
    if not normalized:
        raise ConfigError("build.targets must contain at least one target")
    if "all" in normalized:
        if len(set(normalized)) != 1:
            raise ConfigError("build.targets 'all' cannot be combined with other targets")
        return list(APP_TARGETS)
    unknown = sorted(set(normalized) - set(TARGETS))
    if unknown:
        raise ConfigError(
            f"unknown build target(s): {', '.join(unknown)}. "
            f"Choose from: {', '.join(TARGETS)}, all"
        )
    return [target for target in TARGETS if target in normalized]


def load_config(path: str | Path = CONFIG_FILENAME) -> IconFlowConfig:
    """Load and normalize an ``iconflow.toml`` file."""

    source = Path(path).expanduser().resolve(strict=False)
    try:
        raw = source.read_bytes()
    except FileNotFoundError as exc:
        raise ConfigError(
            f"configuration not found: {source}. Run `iconflow init` first."
        ) from exc
    try:
        data = tomllib.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, tomllib.TOMLDecodeError) as exc:
        raise ConfigError(f"invalid TOML in {source}: {exc}") from exc

    version = data.get("schema_version", SCHEMA_VERSION)
    if isinstance(version, bool) or not isinstance(version, int):
        raise ConfigError("schema_version must be an integer")
    if version != SCHEMA_VERSION:
        raise ConfigError(
            f"unsupported schema_version {version}; this IconFlow supports {SCHEMA_VERSION}"
        )

    project = _table(data, "project")
    brief = _table(data, "brief")
    design = _table(data, "design")
    build = _table(data, "build")
    review = _table(data, "review")
    neighbours = _table(data, "neighbours")
    brand = dict(_table(data, "brand"))
    for key, value in brand.items():
        if key in {"wordmark_scale", "clear_space"}:
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not 0 < value <= 1:
                raise ConfigError(f"brand.{key} must be a number in (0, 1]")
        elif not isinstance(value, str):
            raise ConfigError(f"brand.{key} must be a string")

    scores_value = review.get("scores", {})
    if not isinstance(scores_value, Mapping):
        raise ConfigError("review.scores must be a TOML table")
    scores: dict[str, int] = {}
    for axis, value in scores_value.items():
        if not isinstance(axis, str) or isinstance(value, bool) or not isinstance(value, int):
            raise ConfigError("review.scores values must be integers from 1 to 5")
        scores[axis.strip().lower()] = value
    try:
        validate_scores(scores)
    except ValueError as exc:
        raise ConfigError(f"invalid review.scores: {exc}") from exc

    status = _string(review, "status", "pending").lower()
    if status not in REVIEW_STATUSES:
        raise ConfigError(
            f"review.status must be one of: {', '.join(REVIEW_STATUSES)}"
        )
    review_digest = _string(review, "source_sha256").lower()
    if review_digest and not _is_sha256(review_digest):
        raise ConfigError("review.source_sha256 must be a full SHA-256 hex digest")
    review_contract_digest = _string(review, "contract_sha256").lower()
    if review_contract_digest and not _is_sha256(review_contract_digest):
        raise ConfigError("review.contract_sha256 must be a full SHA-256 hex digest")
    color_scheme = _string(build, "color_scheme", "light").lower()
    if color_scheme not in ("light", "dark"):
        raise ConfigError("build.color_scheme must be 'light' or 'dark'")
    radius = _number(build, "electron_radius", 0.0)
    if not 0.0 <= radius <= 0.5:
        raise ConfigError("build.electron_radius must be between 0 and 0.5")
    tray_template_mode = _string(build, "tray_template_mode", "auto").lower()
    if tray_template_mode not in ("auto", "alpha", "contrast", "knockout"):
        raise ConfigError("build.tray_template_mode must be 'auto', 'alpha', 'contrast', or 'knockout'")
    ios_variants = _string(build, "ios_variants", "auto").lower()
    if ios_variants not in ("auto", "system"):
        raise ConfigError("build.ios_variants must be 'auto' or 'system'")
    maskable_scale = None
    if "maskable_scale" in build:
        from .build import validate_maskable_scale
        try:
            maskable_scale = validate_maskable_scale(_number(build, "maskable_scale", 0.8))
        except ValueError as exc:
            raise ConfigError(f"build.{exc}") from exc
    theme_color = _string(build, "theme_color", "#0b0d12")
    background_color = _string(build, "background_color", "#ffffff")
    from . import assemble
    try:
        assemble.opaque_color(theme_color, "build.theme_color")
        assemble.opaque_color(background_color, "build.background_color")
    except ValueError as exc:
        raise ConfigError(str(exc)) from exc

    name = _string(project, "name", "App")
    master = _string(project, "master", "master.svg")
    output = _string(project, "output", "icon-out")
    casebook = _string(project, "casebook", "casebook")
    if not name:
        raise ConfigError("project.name cannot be empty")
    if not master:
        raise ConfigError("project.master cannot be empty")
    if not output:
        raise ConfigError("project.output cannot be empty")
    if not casebook:
        raise ConfigError("project.casebook cannot be empty")

    return IconFlowConfig(
        source=source,
        schema_version=version,
        name=name,
        master=master,
        output=output,
        casebook=casebook,
        app_intent=_string(brief, "app_intent"),
        user_job=_string(brief, "user_job"),
        essence=_string(brief, "essence"),
        personality=_strings(brief, "personality"),
        palette=_strings(design, "palette"),
        cliches=_strings(design, "cliches"),
        signature_device=normalize_detail(_string(design, "signature_device")),
        device_family=normalize_taxonomy(_string(design, "device_family")),
        device_detail=normalize_detail(_string(design, "device_detail")),
        concept_lens=normalize_taxonomy(_string(design, "concept_lens")),
        targets=_normalize_targets(_strings(build, "targets") or ["web"]),
        theme_color=theme_color,
        background_color=background_color,
        electron_radius=radius,
        tray_ts=_boolean(build, "tray_ts", False),
        tray_svg=_string(build, "tray_svg"),
        tray_template_mode=tray_template_mode,
        color_scheme=color_scheme,
        optimize_png=_boolean(build, "optimize_png", True),
        maskable_scale=maskable_scale,
        maskable_svg=_string(build, "maskable_svg"),
        monochrome_svg=_string(build, "monochrome_svg"),
        ios_dark_svg=_string(build, "ios_dark_svg"),
        ios_variants=ios_variants,
        neighbours_declared="neighbours" in data,
        neighbours_avoid=_strings(neighbours, "avoid"),
        neighbours_family=_strings(neighbours, "family"),
        neighbours_portfolio=_strings(neighbours, "portfolio"),
        brand=brand,
        review_status=status,
        review_source_sha256=review_digest,
        review_contract_sha256=review_contract_digest,
        review_scores=scores,
        review_notes=_string(review, "notes"),
    )


def validate_ship_scores(scores: Mapping[str, int]) -> None:
    """Enforce the visual-review gate used by the high-level ship command."""

    normalized = dict(scores)
    validate_scores(normalized)
    missing = [axis for axis in AXES if axis not in normalized]
    if missing:
        raise ConfigError(
            "review.scores is incomplete; add: " + ", ".join(missing),
            code=GATE_SCORE_FLOOR,
        )
    below = [f"{axis}={normalized[axis]}" for axis in AXES if normalized[axis] < 4]
    if below:
        raise ConfigError(
            "review gate failed (every axis must be >=4): " + ", ".join(below),
            code=GATE_SCORE_FLOOR,
        )


def load_review_receipt(
    path: str | Path, config: IconFlowConfig
) -> ReviewReceipt:
    """Load a Review Lab JSON receipt and bind it to the current build.

    A score file is useful only if it proves which editable source and target
    family a person actually inspected.  This validator therefore fails closed
    on stale hashes, mismatched project/targets, warnings, or partial scores.
    """

    source = Path(path).expanduser().resolve(strict=False)
    try:
        # Read once: the digest reported is of the bytes validated, never of a
        # file reopened later (0.9, F08).
        raw = source.read_bytes()
        value = json.loads(raw.decode("utf-8"))
    except FileNotFoundError as exc:
        raise ConfigError(f"review receipt not found: {source}") from exc
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise ConfigError(f"invalid review receipt {source}: {exc}") from exc
    if not isinstance(value, Mapping):
        raise ConfigError("review receipt must be a JSON object")
    schema = value.get("schema")
    if isinstance(schema, bool) or schema != 1:
        raise ConfigError("review receipt schema must be 1")

    digest = value.get("source_sha256")
    if not isinstance(digest, str) or not _is_sha256(digest):
        raise ConfigError("review receipt source_sha256 must be a full SHA-256 hex digest")
    current = svg_sha256(config.master_path)
    if digest.lower() != current:
        raise ConfigError(
            "review receipt is stale: source_sha256 does not match the current master SVG",
            code=GATE_STALE_SOURCE,
        )

    project = value.get("project")
    if not isinstance(project, str) or project != config.name:
        raise ConfigError(
            f"review receipt project mismatch: expected {config.name!r}, got {project!r}",
            code=GATE_STALE_CONTRACT,
        )
    raw_targets = value.get("targets")
    if not isinstance(raw_targets, list) or any(
        not isinstance(target, str) for target in raw_targets
    ):
        raise ConfigError("review receipt targets must be an array of strings")
    try:
        targets = _normalize_targets(raw_targets)
    except ConfigError as exc:
        raise ConfigError(f"invalid review receipt targets: {exc}") from exc
    if targets != config.targets:
        raise ConfigError(
            "review receipt target mismatch: expected "
            + ",".join(config.targets)
            + "; got "
            + ",".join(targets),
            code=GATE_STALE_CONTRACT,
        )

    actual_build = value.get("build")
    if not isinstance(actual_build, Mapping):
        raise ConfigError("review receipt build must be an object")
    expected_build = config.build_contract()
    if dict(actual_build) != expected_build:
        changed = sorted(
            key for key in set(actual_build) | set(expected_build)
            if actual_build.get(key) != expected_build.get(key)
        )
        raise ConfigError(
            "review receipt build contract mismatch on "
            + ", ".join(changed)
            + "; regenerate the review after changing colors, Electron radius, color "
            "scheme, tray source/mode, the maskable/monochrome composition, or the iOS "
            "variants and dark source",
            code=GATE_STALE_CONTRACT,
        )
    expected_contract_digest = review_contract_digest(
        source_sha256=current,
        project=config.name,
        targets=config.targets,
        build=expected_build,
    )
    receipt_contract_digest = value.get("contract_sha256")
    if receipt_contract_digest is not None:
        if not isinstance(receipt_contract_digest, str) or not _is_sha256(
            receipt_contract_digest
        ):
            raise ConfigError(
                "review receipt contract_sha256 must be a full SHA-256 hex digest"
            )
        if receipt_contract_digest.lower() != expected_contract_digest:
            raise ConfigError(
                "review receipt contract hash mismatch; regenerate after changing the source, "
                "project, targets, colors, Electron radius, color scheme, or tray source/mode",
                code=GATE_STALE_CONTRACT,
            )

    warnings = value.get("warnings")
    if not isinstance(warnings, list) or any(not isinstance(item, str) for item in warnings):
        raise ConfigError("review receipt warnings must be an array of strings")
    if warnings:
        raise ConfigError(
            "review receipt contains automated warnings; regenerate after fixing them",
            code=GATE_QA_WARNINGS,
        )
    if value.get("status") != "ready":
        raise ConfigError("review receipt status must be 'ready'", code=GATE_NOT_READY)

    raw_scores = value.get("scores")
    if not isinstance(raw_scores, Mapping):
        raise ConfigError("review receipt scores must be an object")
    scores: dict[str, int] = {}
    for axis, score in raw_scores.items():
        if not isinstance(axis, str) or isinstance(score, bool) or not isinstance(score, int):
            raise ConfigError("review receipt scores must be integer axis values")
        scores[axis.strip().lower()] = score
    validate_ship_scores(scores)
    notes = value.get("notes", "")
    if not isinstance(notes, str):
        raise ConfigError("review receipt notes must be a string")
    packet: dict[str, Any] = {}
    for key in ("toolchain", "artifacts", "reviewer", "review_surface"):
        extra = value.get(key)
        if extra is not None and not isinstance(extra, Mapping):
            raise ConfigError(f"review receipt {key} must be an object when present")
        packet[key] = dict(extra) if extra is not None else None
    opinions = value.get("second_opinions", [])
    if not isinstance(opinions, list) or any(not isinstance(item, Mapping) for item in opinions):
        raise ConfigError("review receipt second_opinions must be an array of objects")
    for item in opinions:
        opinion_scores = item.get("scores")
        if not isinstance(opinion_scores, Mapping) or any(
            not isinstance(axis, str) or isinstance(score, bool) or not isinstance(score, int)
            for axis, score in opinion_scores.items()
        ):
            raise ConfigError(
                "review receipt second_opinions[].scores must map axes to integers"
            )
    packet["second_opinions"] = tuple(dict(item) for item in opinions)
    if "plan" in value:
        from .plan import PlanError, validate_binding

        # Absent is legacy; present but malformed (null included) is never
        # quietly unbound.
        try:
            packet["plan"] = validate_binding(value["plan"])
        except PlanError as exc:
            raise ConfigError(str(exc)) from exc
    return ReviewReceipt(
        source=source,
        source_sha256=current,
        contract_sha256=expected_contract_digest,
        project=project,
        targets=tuple(targets),
        scores=scores,
        notes=notes.strip(),
        sha256=hashlib.sha256(raw).hexdigest(),
        build=dict(expected_build),
        **packet,
    )


def _is_sha256(value: str) -> bool:
    """Return whether ``value`` is exactly one lowercase/uppercase SHA-256."""

    return len(value) == 64 and all(character in "0123456789abcdefABCDEF" for character in value)


def svg_sha256(path: str | Path) -> str:
    """Hash the normalized SVG text used by render, review, and ship.

    Line endings are normalized first. ``.gitattributes`` checks SVG sources out
    with LF, so a source authored on Windows would otherwise hash differently
    before and after a clone and every approval bound to it would read as stale
    on the next machine. Rendering is unaffected either way, so the durability
    contract is the right place to make the digest newline-independent.
    """

    from .rasterize import load_svg
    text = load_svg(path).replace("\r\n", "\n").replace("\r", "\n")
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def contract_inputs(
    *, theme_color: str, background_color: str, electron_radius: float,
    tray_template_mode: str, color_scheme: str, targets,
    tray_svg: str | Path | None = None,
    maskable_scale: float | None = None,
    maskable_svg: str | Path | None = None,
    monochrome_svg: str | Path | None = None,
    ios_dark_svg: str | Path | None = None,
    ios_variants: str = "auto",
) -> dict[str, object]:
    """Keyword arguments for :func:`review_build_contract` from paths and targets.

    Linked sources are bound by hash only when a selected target consumes
    them, so linking a source a build ignores cannot stale an approval — with
    one exception kept since 0.6: a configured ``tray_svg`` is bound whatever
    the targets, so editing it stales an approval even when no ``tray`` target
    reads it (PF11). Changing that would stale every approval that binds it.
    """
    from .build import ADAPTIVE_TARGETS

    from .build import DEFAULT_MASKABLE_SCALE, resolve_maskable_scale

    selected = set(targets)
    adaptive = bool(ADAPTIVE_TARGETS & selected)
    monochrome = monochrome_svg if monochrome_svg else None
    linked = bool(maskable_svg) and adaptive
    # Bind the *effective* composition, and only when it is not the one 0.6
    # always shipped: an explicit 0.8 on the master changes no byte.
    effective = resolve_maskable_scale(maskable_scale, linked=linked)
    if not linked and effective == DEFAULT_MASKABLE_SCALE:
        maskable_scale = None
    else:
        maskable_scale = effective
    return {
        "theme_color": theme_color,
        "background_color": background_color,
        "electron_radius": electron_radius,
        "tray_template_mode": tray_template_mode,
        "color_scheme": color_scheme,
        "tray_source_sha256": svg_sha256(tray_svg) if tray_svg else None,
        "maskable_scale": maskable_scale if adaptive else None,
        "maskable_source_sha256": (
            svg_sha256(maskable_svg) if maskable_svg and adaptive else None
        ),
        "monochrome_source_sha256": (
            svg_sha256(monochrome) if monochrome and "android" in selected else None
        ),
        # iOS keys exist only for a build that selects ios, and only when they
        # change bytes, so no approval without ios can go stale (C-F01).
        "ios_variants": ios_variants if "ios" in selected and ios_variants != "auto" else None,
        "ios_dark_source_sha256": (
            svg_sha256(ios_dark_svg)
            if ios_dark_svg and "ios" in selected and ios_variants != "system" else None
        ),
    }


def review_build_contract(
    *, theme_color: str, background_color: str, electron_radius: float,
    tray_template_mode: str, color_scheme: str,
    tray_source_sha256: str | None,
    maskable_scale: float | None = None,
    maskable_source_sha256: str | None = None,
    monochrome_source_sha256: str | None = None,
    ios_variants: str | None = None,
    ios_dark_source_sha256: str | None = None,
) -> dict[str, object]:
    """Return the canonical visual-transform contract stored in a receipt.

    The 0.7 composition keys appear only when they differ from the default,
    so every receipt approved before they existed still matches.
    """

    from . import assemble

    def canonical_color(value: str, label: str) -> str:
        try:
            red, green, blue, _ = assemble.opaque_color(value, label)
        except ValueError as exc:
            raise ConfigError(str(exc)) from exc
        return f"#{red:02X}{green:02X}{blue:02X}"

    try:
        radius = assemble.validate_radius(electron_radius)
    except ValueError as exc:
        raise ConfigError(str(exc)) from exc
    if tray_template_mode not in {"auto", "alpha", "contrast", "knockout"}:
        raise ConfigError("tray template mode must be 'auto', 'alpha', 'contrast', or 'knockout'")
    if color_scheme not in {"light", "dark"}:
        raise ConfigError("color scheme must be 'light' or 'dark'")
    for label, digest in (
        ("tray source", tray_source_sha256),
        ("maskable source", maskable_source_sha256),
        ("monochrome source", monochrome_source_sha256),
        ("iOS dark source", ios_dark_source_sha256),
    ):
        if digest is not None and not _is_sha256(digest):
            raise ConfigError(f"{label} hash must be a full SHA-256 hex digest")
    contract: dict[str, object] = {
        "theme_color": canonical_color(theme_color, "theme color"),
        "background_color": canonical_color(background_color, "background color"),
        "electron_radius": radius,
        "tray_template_mode": tray_template_mode,
        "color_scheme": color_scheme,
        "tray_source_sha256": tray_source_sha256.lower() if tray_source_sha256 else None,
    }
    if maskable_scale is not None:
        from .build import validate_maskable_scale
        try:
            contract["maskable_scale"] = round(validate_maskable_scale(maskable_scale), 4)
        except ValueError as exc:
            raise ConfigError(str(exc)) from exc
    if maskable_source_sha256:
        contract["maskable_source_sha256"] = maskable_source_sha256.lower()
    if monochrome_source_sha256:
        contract["monochrome_source_sha256"] = monochrome_source_sha256.lower()
    if ios_variants is not None:
        if ios_variants not in ("auto", "system"):
            raise ConfigError("iOS variants must be 'auto' or 'system'")
        contract["ios_variants"] = ios_variants
    if ios_dark_source_sha256:
        contract["ios_dark_source_sha256"] = ios_dark_source_sha256.lower()
    return contract


def review_contract_digest(
    *, source_sha256: str, project: str, targets: list[str] | tuple[str, ...],
    build: Mapping[str, object],
) -> str:
    """Hash the complete source-and-transform contract behind an approval."""

    if not _is_sha256(source_sha256):
        raise ConfigError("review contract source hash must be a full SHA-256 hex digest")
    if not isinstance(project, str) or not project:
        raise ConfigError("review contract project must be a non-empty string")
    canonical = {
        "schema": 1,
        "source_sha256": source_sha256.lower(),
        "project": project,
        "targets": list(targets),
        "build": dict(build),
    }
    encoded = json.dumps(
        canonical, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def config_review_contract_digest(config: IconFlowConfig, *, build=None) -> str:
    """Return the approval hash required by the manual config fallback.

    ``build`` is a :meth:`IconFlowConfig.build_contract` the caller already
    computed, so the source hashes it binds are the ones it keeps.
    """

    source_digest = svg_sha256(config.master_path)
    build_contract = config.build_contract() if build is None else build
    return review_contract_digest(
        source_sha256=source_digest,
        project=config.name,
        targets=config.targets,
        build=build_contract,
    )


def _toml_string(value: str) -> str:
    return json.dumps(value, ensure_ascii=False)


def _toml_strings(values: list[str]) -> str:
    return "[" + ", ".join(_toml_string(value) for value in values) + "]"


def config_text(config: IconFlowConfig) -> str:
    """Serialize the stable, intentionally-commented IconFlow schema."""

    score_items = ", ".join(
        f"{axis} = {config.review_scores[axis]}"
        for axis in AXES if axis in config.review_scores
    )
    return f'''# IconFlow project brief and deterministic build contract.
# Relative paths are resolved from this file.
schema_version = {SCHEMA_VERSION}

[project]
name = {_toml_string(config.name)}
master = {_toml_string(config.master)}
output = {_toml_string(config.output)}
casebook = {_toml_string(config.casebook)}

[brief]
app_intent = {_toml_string(config.app_intent)}
user_job = {_toml_string(config.user_job)}
essence = {_toml_string(config.essence)}
personality = {_toml_strings(config.personality)}

[design]
palette = {_toml_strings(config.palette)}
cliches = {_toml_strings(config.cliches)}
signature_device = {_toml_string(normalize_detail(config.signature_device))}
device_family = {_toml_string(normalize_taxonomy(config.device_family))}
device_detail = {_toml_string(normalize_detail(config.device_detail))}
concept_lens = {_toml_string(normalize_taxonomy(config.concept_lens))}

[build]
targets = {_toml_strings(config.targets)}
theme_color = {_toml_string(config.theme_color)}
background_color = {_toml_string(config.background_color)}
electron_radius = {config.electron_radius:g}
tray_ts = {str(config.tray_ts).lower()}
tray_svg = {_toml_string(config.tray_svg)}
tray_template_mode = {_toml_string(config.tray_template_mode)}
color_scheme = {_toml_string(config.color_scheme)}
optimize_png = {str(config.optimize_png).lower()}
{_composition_text(config)}
{_neighbours_text(config)}{_brand_text(config)}[review]
status = {_toml_string(config.review_status)}
source_sha256 = {_toml_string(config.review_source_sha256)}
contract_sha256 = {_toml_string(config.review_contract_sha256)}
# Review Lab receipt is preferred. For this manual fallback, set status to
# "approved" and copy both hashes from the exported receipt; `ship` requires every
# score >= 4 and rejects any changed source, target, or visual transform.
{_ios_review_note(config)}scores = {{{score_items}}}
notes = {_toml_string(config.review_notes)}
'''


def _ios_review_note(config: IconFlowConfig) -> str:
    """Why the manual fallback cannot ship iOS; written only when ios is a target,
    so every other project's file is unchanged (PF12)."""
    if "ios" not in config.targets:
        return ""
    return ("# Not with ios: an iOS approval must carry the render plan it reviewed,\n"
            "# so ship a receipt from `review --evidence` + `score` (or the Lab).\n")


def _composition_text(config: IconFlowConfig) -> str:
    """The 0.7 composition keys, written only when a project uses them.

    Unused, they are written as comments naming the defaults, so a project
    can discover them; loading never requires them.
    """
    lines = []
    if config.maskable_scale is not None:
        lines.append(f"maskable_scale = {config.maskable_scale:g}")
    if config.maskable_svg:
        lines.append(f"maskable_svg = {_toml_string(config.maskable_svg)}")
    if config.monochrome_svg:
        lines.append(f"monochrome_svg = {_toml_string(config.monochrome_svg)}")
    if config.ios_dark_svg:
        lines.append(f"ios_dark_svg = {_toml_string(config.ios_dark_svg)}")
    if config.ios_variants != "auto":
        lines.append(f"ios_variants = {_toml_string(config.ios_variants)}")
    if not lines:
        return ("# maskable_scale = 0.8   # artwork share of the maskable/adaptive canvas\n"
                "# maskable_svg = \"\"     # a linked source drawn for the adaptive crop\n"
                "# monochrome_svg = \"\"   # mark-only source for Android's themed icon\n")
    return "\n".join(lines) + "\n"


def _brand_text(config: IconFlowConfig) -> str:
    """The [brand] table, only for a project that declared one."""
    if not config.brand:
        return ""
    lines = ["[brand]", "# docs/BRAND_KIT.md: an outlined wordmark, colours, the kit's output."]
    for key, value in config.brand.items():
        rendered = _toml_string(value) if isinstance(value, str) else f"{value:g}"
        lines.append(f"{key} = {rendered}")
    return "\n".join(lines) + "\n\n"


def _neighbours_text(config: IconFlowConfig) -> str:
    """The [neighbours] table, only for a project that declared one.

    Serialising it unconditionally would flip an older project's opt-in on a
    load → write round trip, and with it the extra renders and advisories.
    """
    if not config.neighbours_declared:
        return ""
    return f'''[neighbours]
# Shape collision at 16px against named sets (docs/NEIGHBOURHOOD.md). Paths and
# globs resolve from this file; "@collision" and "@house" name the bundled sets.
# avoid gates `check`; family is never compared; portfolio counts toward a rut.
avoid = {_toml_strings(config.neighbours_avoid)}
family = {_toml_strings(config.neighbours_family)}
portfolio = {_toml_strings(config.neighbours_portfolio)}

'''


def write_config(config: IconFlowConfig, *, force: bool = False) -> Path:
    """Write a new project config without silently replacing existing intent."""

    requested = config.source.expanduser()
    if requested.is_symlink():
        raise ConfigError(f"configuration path must not be a symlink: {requested}")
    path = requested.resolve(strict=False)
    if path.exists() and not force:
        raise ConfigError(f"configuration already exists: {path} (use --force to replace it)")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(config_text(config), encoding="utf-8")
    return path
