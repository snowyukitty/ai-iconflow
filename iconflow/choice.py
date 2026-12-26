# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 snowyukitty · https://ai-iconflow.com
"""The choice round — the owner picks between the original and two to five ideas.

Everything else in IconFlow asks whether a mark *survives*. Nothing asked
whether anyone would miss it. A maker scoring their own work against a floor of
four learns to reach four, and the one person whose opinion settles the matter
was never recorded. This module adds that person:

* :func:`load` reads a round: per project the original and its new ideas, each
  with the one verb that happens in the picture, a first look, a second look
  and the part that must stay at 16px.
* :func:`assess` measures what a machine can: that the ideas are *different
  ideas* (no shared verb, no two one shape at 16px) and that each states what
  it is. It has no opinion about which is good.
* :func:`build` writes one self-contained page: the same places and the same
  sizes for every option, each rendered from its own rung. The stories and the
  maker's favourite stay shut until a project has been picked, so the first
  answer is the eye's.
  Every option can also be loved or passed over on its own, picked or not: a
  heart says "keep this one near" about a drawing that did not win.
* :func:`record` appends the answers to a ledger the owner keeps, and
  :func:`stats` reads it back — the notes to read before the next brief.

Keeping the original, or taking none of them, is a result and not a failure.
The picked mark still goes through ``check``, ``review`` and ``ship``: a choice
says which idea, not that the drawing is finished. See docs/CHOICE_ROUND.md.
"""
from __future__ import annotations

import base64
import hashlib
import html
import io
import itertools
import json
import re
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

try:
    import tomllib
except ModuleNotFoundError:  # Python 3.10
    import tomli as tomllib

from . import ladder, neighbours, shapefield
from .findings import Finding
from .rasterize import load_svg

SCHEMA = 1
LANGS = ("en", "zh")
ORIGINAL, NONE = "original", "none"
MIN_IDEAS, MAX_IDEAS = 2, 5
#: Six pictures in one line are too small to like, so they stand in two rows of three.
COLUMNS = 5
#: What every option is shown at: (key, css px). Each is rendered at 1x and 2x.
PLACES = (("tab", 16), ("bar", 32), ("home", 60))
LARGE = 640
_ID = re.compile(r"^[a-z0-9][a-z0-9-]{0,63}$")
_LOOKS = ("first", "second", "keep")
Text = dict  # {"en": ..., "zh": ...}; "en" is always present


class ChoiceError(ValueError):
    """Raised when a round, a picks file or a ledger cannot be used."""


@dataclass(frozen=True)
class Idea:
    id: str
    svg: Path
    name: Text
    verb: str
    first: Text
    second: Text
    keep: Text
    favourite: bool = False
    by: str = ""  # who drew it; shown with the story, after the pick


@dataclass(frozen=True)
class Project:
    id: str
    title: str
    purpose: Text
    original: Path | None
    ideas: tuple[Idea, ...]
    #: What the original card is called when it is not the icon in use, for
    #: example the idea the owner took in an earlier round.
    baseline: Text | None = None

    @property
    def options(self) -> tuple[str, ...]:
        return ((ORIGINAL,) if self.original else ()) + tuple(i.id for i in self.ideas) + (NONE,)


@dataclass(frozen=True)
class Round:
    id: str
    title: Text
    projects: tuple[Project, ...]
    sha256: str
    source: Path


@dataclass
class Assessment:
    #: project id -> [(idea, idea, Separation)], closest first.
    pairs: dict[str, list[tuple[str, str, shapefield.Separation]]] = field(default_factory=dict)
    findings: list[Finding] = field(default_factory=list)


def _text(value, where: str, *, required: bool = True) -> Text:
    if isinstance(value, str):
        value = {"en": value}
    if value is None and not required:
        return {"en": ""}
    if not isinstance(value, dict) or not all(isinstance(v, str) for v in value.values()):
        raise ChoiceError(f"{where} must be text, or a table of languages")
    unknown = set(value) - set(LANGS)
    if unknown:
        raise ChoiceError(f"{where}: unknown language {sorted(unknown)[0]!r}; use {', '.join(LANGS)}")
    if required and not value.get("en", "").strip():
        raise ChoiceError(f"{where} needs an 'en' text")
    return {k: v.strip() for k, v in value.items()} | {"en": value.get("en", "").strip()}


def _identifier(value, where: str) -> str:
    if not isinstance(value, str) or not _ID.match(value):
        raise ChoiceError(f"{where} must be lowercase letters, digits and hyphens")
    return value


def _file(value, base: Path, where: str) -> Path:
    if not isinstance(value, str) or not value:
        raise ChoiceError(f"{where} must be a path")
    path = (base / value).resolve()
    if not path.is_file():
        raise ChoiceError(f"{where}: no such file: {value}")
    return path


def _tables(value, where: str) -> list[dict]:
    if not isinstance(value, list) or not all(isinstance(v, dict) for v in value):
        raise ChoiceError(f"{where} must be an array of tables")
    return value


def _by(value, at: str) -> str:
    if not isinstance(value, str) or len(value) > 60:
        raise ChoiceError(f"{at}: 'by' is a short name")
    return value.strip()


def load(path: str | Path) -> Round:
    """Read and validate a round. Paths are relative to the round file."""
    path = Path(path)
    raw = path.read_bytes()
    try:
        data = tomllib.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, tomllib.TOMLDecodeError) as exc:
        raise ChoiceError(f"{path.name} is not valid TOML: {exc}") from exc
    if data.get("schema") != SCHEMA:
        raise ChoiceError(f"schema must be {SCHEMA}")
    base, projects = path.resolve().parent, []
    for p in _tables(data.get("project"), "project"):
        pid = _identifier(p.get("id"), "project id")
        ideas = []
        for i in _tables(p.get("idea"), f"{pid}: idea"):
            iid = _identifier(i.get("id"), f"{pid}: idea id")
            at = f"{pid}/{iid}"
            if iid in (ORIGINAL, NONE):
                raise ChoiceError(f"{at}: {iid!r} is reserved")
            svg = _file(i.get("svg"), base, f"{at}: svg")
            if svg.suffix.lower() != ".svg":
                raise ChoiceError(f"{at}: an idea must be an SVG master")
            if not isinstance(i.get("verb"), str) or not i["verb"].strip():
                raise ChoiceError(f"{at}: name the one verb that happens in the picture")
            ideas.append(Idea(
                id=iid, svg=svg, name=_text(i.get("name"), f"{at}: name"), verb=i["verb"].strip(),
                **{k: _text(i.get(k), f"{at}: {k}", required=False) for k in _LOOKS},
                favourite=i.get("favourite") is True, by=_by(i.get("by", ""), at),
            ))
        if not MIN_IDEAS <= len(ideas) <= MAX_IDEAS:
            raise ChoiceError(f"{pid}: show {MIN_IDEAS} to {MAX_IDEAS} ideas, not {len(ideas)}")
        if len({i.id for i in ideas}) != len(ideas):
            raise ChoiceError(f"{pid}: two ideas share an id")
        if sum(i.favourite for i in ideas) > 1:
            raise ChoiceError(f"{pid}: only one idea can be the maker's favourite")
        projects.append(Project(
            id=pid, title=_text(p.get("title"), f"{pid}: title")["en"],
            purpose=_text(p.get("purpose"), f"{pid}: purpose"),
            original=_file(p["original"], base, f"{pid}: original") if p.get("original") else None,
            ideas=tuple(ideas),
            baseline=_text(p["baseline"], f"{pid}: baseline") if p.get("baseline") else None,
        ))
        if p.get("baseline") and not p.get("original"):
            raise ChoiceError(f"{pid}: a baseline names the original card, so it needs an original")
    if not projects:
        raise ChoiceError("a round needs at least one project")
    if len({p.id for p in projects}) != len(projects):
        raise ChoiceError("two projects share an id")
    # The digest covers the drawings too: a picks file answers these exact pictures.
    digest = hashlib.sha256(raw)
    for p in projects:
        for f in ([p.original] if p.original else []) + [i.svg for i in p.ideas]:
            digest.update(hashlib.sha256(f.read_bytes()).digest())
    return Round(id=_identifier(data.get("id"), "id"), title=_text(data.get("title"), "title"),
                 projects=tuple(projects), sha256=digest.hexdigest(), source=path)


def assess_fields(project: Project, fields: dict[str, shapefield.ShapeField]) -> Assessment:
    """Are these different ideas? Reads the words and the 16px shapes, not the taste."""
    out, pairs = Assessment(), []
    for a, b in itertools.combinations(project.ideas, 2):
        sep = shapefield.separation(fields[a.id], fields[b.id])
        pairs.append((a.id, b.id, sep))
        if a.verb.casefold() == b.verb.casefold():
            out.findings.append(Finding(
                "choice-same-verb",
                f"{project.id}: {a.id} and {b.id} both say {a.verb!r}. Another version means another "
                "decision; replace one with a picture in which something else happens."))
        if sep.distance <= neighbours.COLLISION_RADIUS and sep.same_topology:
            out.findings.append(Finding(
                "choice-twins",
                f"{project.id}: {a.id} and {b.id} are one shape at 16px (distance {sep.distance:.2f}, "
                f"radius {neighbours.COLLISION_RADIUS:.2f}). The owner would be choosing a colour."))
    for idea in project.ideas:
        missing = [k for k in _LOOKS if not getattr(idea, k)["en"]]
        if missing:
            out.findings.append(Finding(
                "choice-unstated",
                f"{project.id}/{idea.id}: no {', '.join(missing)}. If the second look cannot be written "
                "in one sentence, it is not in the drawing yet."))
    out.pairs[project.id] = sorted(pairs, key=lambda t: t[2].distance)
    return out


def assess(rnd: Round, rasterizer) -> Assessment:
    out = Assessment()
    for project in rnd.projects:
        fields = {i.id: shapefield.field_from_svg(load_svg(i.svg), rasterizer) for i in project.ideas}
        one = assess_fields(project, fields)
        out.pairs.update(one.pairs)
        out.findings += one.findings
    return out


# ── The page ────────────────────────────────────────────────────────────────────────────────────

def _webp(png: bytes, *, lossless: bool) -> str:
    from PIL import Image

    buf = io.BytesIO()
    Image.open(io.BytesIO(png)).convert("RGBA").save(buf, "WEBP", lossless=lossless, quality=90, method=4)
    return "data:image/webp;base64," + base64.b64encode(buf.getvalue()).decode("ascii")


def _pictures(path: Path, rasterizer) -> dict[str, str]:
    """Every size of one option, each from the rung a person would really be shown."""
    if path.suffix.lower() == ".svg":
        source = ladder.RungSource(load_svg(path))

        def at(size: int) -> bytes:
            return source.render(rasterizer, size)
    else:
        from PIL import Image

        with Image.open(path) as opened:
            picture = opened.convert("RGBA")

        def at(size: int) -> bytes:
            buf, scaled = io.BytesIO(), picture.copy()
            scaled.thumbnail((size, size), Image.LANCZOS)
            card = Image.new("RGBA", (size, size))
            card.paste(scaled, ((size - scaled.width) // 2, (size - scaled.height) // 2))
            card.save(buf, "PNG")
            return buf.getvalue()

    sizes = {px * d for _, px in PLACES for d in (1, 2)}
    return {str(s): _webp(at(s), lossless=True) for s in sorted(sizes)} | {"large": _webp(at(LARGE), lossless=False)}


def _t(text: Text) -> str:
    """Both languages in the document; CSS shows the one the reader chose."""
    en, zh = text["en"], text.get("zh") or text["en"]
    if en == zh:
        return html.escape(en)
    return f'<span lang="en">{html.escape(en)}</span><span lang="zh-Hant">{html.escape(zh)}</span>'


def _w(en: str, zh: str) -> str:
    return _t({"en": en, "zh": zh})


_HEART_PATH = "M12 20.500C5.500 15.600 2.500 12.300 2.500 8.600A5 5 0 0 1 12 6.300a5 5 0 0 1 9.500 2.300c0 3.700-3 7-9.500 11.900Z"
_HEART = f'<svg viewBox="0 0 24 24" aria-hidden="true"><path d="{_HEART_PATH}"/></svg>'
_HEART_OFF = f'<svg viewBox="0 0 24 24" aria-hidden="true"><path d="{_HEART_PATH}"/><path d="M4 3.500 20 21"/></svg>'


def _option(project: Project, oid: str, label: str, name: str, pics: dict[str, str]) -> str:
    def img(place: str, px: int) -> str:
        return (f'<img class="at-{place}" src="{pics[str(px)]}" srcset="{pics[str(px * 2)]} 2x" '
                f'width="{px}" height="{px}" alt="">')

    alt = html.escape(f"{project.title}, {re.sub('<[^>]+>', '', name)}", quote=True)
    return (
        f'<div class="option" data-option="{oid}"><label><input type="radio" name="{project.id}" value="{oid}" aria-label="{alt}">'
        f'<span class="stage"><img src="{pics["large"]}" width="240" height="240" alt="{alt}"></span>'
        f'<span class="label">{label}</span></label>'
        f'<div class="places" aria-hidden="true"><span class="tabstrip"><span class="tab">{img("tab", 16)}'
        f'<i>{html.escape(project.title)}</i></span></span><span class="taskbar">{img("bar", 32)}</span>'
        f'<span class="phone">{img("home", 60)}</span></div>'
        f'<div class="feel" role="group" aria-label="{alt}">'
        f'<button type="button" class="love" data-feel="love" aria-pressed="false" title="Love it · 喜歡">{_HEART}<span class="vh">{_w("Love it", "喜歡")}</span></button>'
        f'<button type="button" class="closer">{_w("Look closer", "放大看")}</button>'
        f'<button type="button" class="pass" data-feel="pass" aria-pressed="false" title="Not for me · 不愛">{_HEART_OFF}<span class="vh">{_w("Not for me", "不愛")}</span></button></div></div>'
    )


def _story(idea: Idea) -> str:
    rows = ((_w("First look", "第一眼"), idea.first), (_w("Look again", "再看一次"), idea.second),
            (_w("Stays when small", "縮小也留著"), idea.keep))
    lines = "".join(f"<dt>{k}</dt><dd>{_t(v)}</dd>" for k, v in rows if v["en"])
    star = f'<p class="maker">{_w("The maker would take this one.", "畫的人會選這一個。")}</p>' if idea.favourite else ""
    by = f'<p class="by">{_w(f"Drawn by {idea.by}", f"作者：{idea.by}")}</p>' if idea.by else ""
    return f'<div class="story"><h3>{_t(idea.name)}</h3><dl>{lines}</dl>{by}{star}</div>'


def page(rnd: Round, pictures: dict[tuple[str, str], dict[str, str]]) -> str:
    sections = []
    for project in rnd.projects:
        cards, stories = [], []
        if project.original:
            name = project.baseline or {"en": "Original", "zh": "原版"}
            cards.append(_option(project, ORIGINAL, _t(name), name["en"].lower(), pictures[project.id, ORIGINAL]))
            stories.append('<div class="story"></div>')
        for n, idea in enumerate(project.ideas, 1):
            cards.append(_option(project, idea.id, _w(f"New {n}", f"新 {n}"), f"new {n}", pictures[project.id, idea.id]))
            stories.append(_story(idea))
        columns = len(cards) if len(cards) <= COLUMNS else (len(cards) + 1) // 2
        sections.append(
            f'<section id="{project.id}" data-title="{html.escape(project.title, quote=True)}">'
            f'<header><h2>{html.escape(project.title)}</h2><p>{_t(project.purpose)}</p></header>'
            f'<div class="row" style="--n:{columns}" role="radiogroup" aria-label="{html.escape(project.title, quote=True)}">{"".join(cards)}</div>'
            f'<div class="after"><label class="none"><input type="radio" name="{project.id}" value="{NONE}">'
            f'<span>{_w("None of these", "都不要")}</span></label>'
            f'<label class="note"><span>{_w("Anything to keep, change or borrow from another?", "想保留、修改，或從別張借來的地方？")}</span>'
            f'<input type="text" maxlength="400"></label></div>'
            f'<div class="stories" style="--n:{columns}" hidden>{"".join(stories)}</div></section>'
        )
    meta = json.dumps({
        "schema": SCHEMA, "round": rnd.id, "round_sha256": rnd.sha256,
        "projects": [{"id": p.id, "options": list(p.options)} for p in rnd.projects],
    }).replace("<", "\\u003c")
    return (_PAGE.replace("%TITLE%", html.escape(rnd.title["en"])).replace("%HEADING%", _t(rnd.title))
            .replace("%COUNT%", str(len(rnd.projects))).replace("%SECTIONS%", "".join(sections)).replace("%META%", meta))


def build(rnd: Round, out: str | Path, *, rasterizer=None) -> tuple[Path, Assessment]:
    """Assess the round and write ``index.html`` in `out`."""
    from .rasterize import Rasterizer

    def work(active) -> tuple[Path, Assessment]:
        found = assess(rnd, active)
        pictures = {}
        for p in rnd.projects:
            if p.original:
                pictures[p.id, ORIGINAL] = _pictures(p.original, active)
            for i in p.ideas:
                pictures[p.id, i.id] = _pictures(i.svg, active)
        target = Path(out) / "index.html"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(page(rnd, pictures), encoding="utf-8", newline="\n")
        return target, found

    if rasterizer is not None:
        return work(rasterizer)
    with Rasterizer() as owned:
        return work(owned)


# ── The answers ─────────────────────────────────────────────────────────────────────────────────

def _parse_feelings(known: dict[str, Project], value) -> dict[str, dict[str, list[str]]]:
    """``loved`` and ``passed`` option ids per project. An option is one or the other."""
    if not isinstance(value, list):
        raise ChoiceError("feelings must be a list")
    out: dict[str, dict[str, list[str]]] = {}
    for item in value:
        project = known.get(item.get("project")) if isinstance(item, dict) else None
        if project is None or project.id in out:
            raise ChoiceError("the hearts name a project twice, or one that is not in the round")
        loved, passed = item.get("loved", []), item.get("passed", [])
        shown = [o for o in project.options if o != NONE]
        if not isinstance(loved, list) or not isinstance(passed, list) or any(o not in shown for o in loved + passed):
            raise ChoiceError(f"{project.id}: a heart names a drawing that was not shown")
        if len(set(map(str, loved + passed))) != len(loved) + len(passed):
            raise ChoiceError(f"{project.id}: one drawing cannot be loved and passed over")
        if loved or passed:
            out[project.id] = {"loved": loved, "passed": passed}
    return out


def parse_picks(rnd: Round, raw: bytes) -> list[dict]:
    """Validate a picks file against the round it answers; return ledger rows."""
    try:
        data = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ChoiceError(f"the picks file is not JSON: {exc}") from exc
    if not isinstance(data, dict) or data.get("schema") != SCHEMA or not isinstance(data.get("picks"), list):
        raise ChoiceError("the picks file was not written by a choice page")
    if data.get("round") != rnd.id:
        raise ChoiceError(f"these picks answer round {data.get('round')!r}, not {rnd.id!r}")
    if data.get("round_sha256") != rnd.sha256:
        raise ChoiceError("the round or a drawing changed after this page was built; rebuild it and ask again")
    known, rows, seen = {p.id: p for p in rnd.projects}, [], set()
    feelings = _parse_feelings(known, data.get("feelings", []))
    now = datetime.now(timezone.utc).replace(microsecond=0).isoformat()

    def row(project: Project, first, final, blind: bool, note: str) -> dict:
        return {
            "schema": SCHEMA, "recorded_at": now, "round": rnd.id, "project": project.id,
            "first": first, "final": final, "blind": blind, "note": note,
            **feelings.get(project.id, {"loved": [], "passed": []}),
            "maker_favourite": next((i.id for i in project.ideas if i.favourite), None),
            "shown": [{"id": i.id, "name": i.name["en"], "verb": i.verb, **({"by": i.by} if i.by else {}),
                       "sha256": hashlib.sha256(i.svg.read_bytes()).hexdigest()} for i in project.ideas],
        }

    for pick in data["picks"]:
        project = known.get(pick.get("project")) if isinstance(pick, dict) else None
        if project is None or project.id in seen:
            raise ChoiceError("the picks name a project twice, or one that is not in the round")
        seen.add(project.id)
        first, final, note = pick.get("first"), pick.get("final"), pick.get("note", "")
        if first not in project.options or final not in project.options:
            raise ChoiceError(f"{project.id}: {final!r} is not an option of this round")
        if not isinstance(note, str) or len(note) > 400:
            raise ChoiceError(f"{project.id}: the note must be text of at most 400 characters")
        rows.append(row(project, first, final, pick.get("blind") is True, note.strip()))
    # A heart is an answer about a drawing even when the project is still open.
    rows += [row(known[pid], None, None, False, "") for pid in feelings if pid not in seen]
    if not rows:
        raise ChoiceError("nothing was picked")
    return rows


def record(rnd: Round, picks: str | Path, ledger: str | Path) -> list[dict]:
    """Append the owner's answers to `ledger` (JSON Lines). Never rewrites a line."""
    rows = parse_picks(rnd, Path(picks).read_bytes())
    ledger = Path(ledger)
    ledger.parent.mkdir(parents=True, exist_ok=True)
    with ledger.open("a", encoding="utf-8", newline="\n") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")
    return rows


def read_ledger(ledger: str | Path) -> list[dict]:
    """The latest answer per round and project, oldest first."""
    latest: dict[tuple, dict] = {}
    for number, line in enumerate(Path(ledger).read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            row = json.loads(line)
            key = (row["round"], row["project"])
            row["final"], row["first"], row["shown"]
        except (json.JSONDecodeError, KeyError, TypeError) as exc:
            raise ChoiceError(f"{Path(ledger).name} line {number} is not a recorded choice") from exc
        latest.pop(key, None)
        latest[key] = row
    return list(latest.values())


def stats(rows: list[dict]) -> dict:
    """Counts only. Eight answers are eight answers; read the notes, not the rates."""
    answered = [r for r in rows if r["final"] is not None]
    new = [r for r in answered if r["final"] not in (ORIGINAL, NONE)]
    judged = [r for r in new if r.get("maker_favourite")]
    names = {(r["round"], r["project"]): {s["id"]: s for s in r["shown"]} for r in rows}

    def describe(r: dict) -> dict:
        shown = names[r["round"], r["project"]]
        won = shown.get(r["final"])
        def called(ids: list[str]) -> list[str]:
            return [f"{shown[i]['name']} ({shown[i]['verb']})" if i in shown else i for i in ids]

        return {"project": r["project"], "round": r["round"], "final": r["final"],
                "won": f"{won['name']} ({won['verb']})" if won else r["final"],
                "over": [f"{s['name']} ({s['verb']})" for i, s in shown.items() if i != r["final"]],
                "loved": called(r.get("loved", [])), "passed": called(r.get("passed", [])),
                "note": r.get("note", "")}

    return {
        "choices": len(answered), "new": len(new),
        "kept_original": sum(r["final"] == ORIGINAL for r in rows),
        "none": sum(r["final"] == NONE for r in rows),
        "agreed_with_maker": sum(r["final"] == r["maker_favourite"] for r in judged), "maker_had_favourite": len(judged),
        "loved": sum(len(r.get("loved", [])) for r in rows), "passed": sum(len(r.get("passed", [])) for r in rows),
        "changed_after_story": sum(r["first"] != r["final"] for r in rows),
        "history": [describe(r) for r in rows],
    }


_EGG = ("%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'%3E%3Cpath d='M32 3C47 3 57 25 57 39a25 23 0 0 1-50 0C7 25 17 3 32 3Z' fill='%23ffd9a0'/%3E"
        "%3Cpath d='M7 36l9-8 8 8 8-9 8 9 8-8 9 8c0 5-1 8-3 11l-6-6-8 7-8-7-8 7-8-7-6 6C8 44 7 41 7 36Z' fill='%23402a52'/%3E"
        "%3Ccircle cx='24' cy='38' r='4.500' fill='%23fff'/%3E%3Ccircle cx='41' cy='38' r='4.500' fill='%23fff'/%3E%3C/svg%3E")

_PAGE = """<!doctype html>
<html lang="en" data-lang="en">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex">
<title>%TITLE%</title>
<link rel="icon" href="data:image/svg+xml,""" + _EGG + """">
<style>
:root{--paper:#fbf7f0;--ink:#2b2136;--soft:#6b6077;--line:#ddd3c8;--pick:#c8321f;--stage:#fff}
[data-ground=dark]{--stage:#17181d}
*{box-sizing:border-box}
body{margin:0;background:var(--paper);color:var(--ink);font:16px/1.6 "Segoe UI","Hiragino Sans","PingFang TC","Microsoft JhengHei",system-ui,sans-serif}
[data-lang=en] [lang=zh-Hant],[data-lang=zh] [lang=en]{display:none}
main,.top{max-width:1240px;margin:auto;padding:0 28px}
.top{padding-top:44px;display:flex;flex-wrap:wrap;gap:14px 28px;align-items:end}
h1{font-size:clamp(30px,4.200vw,50px);line-height:1.120;margin:0;letter-spacing:-.02em;flex:1 1 420px;text-wrap:balance}
.how{flex:1 1 100%;margin:0;max-width:42em;color:var(--soft)}
.tools{display:flex;gap:10px}
button,select{font:inherit;color:inherit;background:none;border:1.500px solid var(--line);border-radius:10px;padding:7px 14px;cursor:pointer;min-height:44px}
button:hover,select:hover{border-color:var(--ink)}
:focus-visible{outline:3px solid #2f7de1;outline-offset:3px}
section{padding:58px 0 12px;scroll-margin-top:10px}
section header{display:flex;flex-wrap:wrap;gap:2px 18px;align-items:baseline;margin-bottom:18px}
h2{font-size:28px;margin:0;letter-spacing:-.01em}
section header p{margin:0;color:var(--soft)}
.row,.stories{display:grid;grid-template-columns:repeat(var(--n),minmax(0,1fr));gap:18px}
.option{position:relative;text-align:center}
.option label{display:block;cursor:pointer}
.option input{position:absolute;opacity:0;width:1px;height:1px}
.stage{display:grid;place-items:center;aspect-ratio:1;background:var(--stage);border-radius:22px;border:3px solid transparent;transition:border-color .15s,transform .25s}
.stage img{width:82%;height:auto}
.option label:hover .stage{border-color:var(--line)}
.option input:checked+.stage{border-color:var(--pick)}
.option input:focus-visible+.stage{outline:3px solid #2f7de1;outline-offset:3px}
.label{display:inline-block;margin:10px 0 8px;padding:2px 14px;border-radius:99px;font-weight:650;font-size:17px}
input:checked~.label{background:var(--pick);color:#fff}
.places{display:grid;grid-template-columns:1fr 60px 76px;gap:8px;align-items:stretch}
.places>span{display:grid;place-items:center;border-radius:10px;overflow:hidden;min-height:76px}
.tabstrip{background:#dfe3ea;align-items:end!important;padding:0 6px}
.tab{display:flex;gap:7px;align-items:center;background:#fff;border-radius:8px 8px 0 0;padding:9px;width:100%;min-width:0;font-size:12px;color:#33363d;line-height:16px}
.tab i{font-style:normal;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.tab img{flex:none}
.taskbar{background:#1c1f27}
.phone{background:linear-gradient(160deg,#8fc3d9,#e5b9a7)}
.feel{display:flex;justify-content:center;align-items:center;gap:6px;margin-top:4px}
.feel button{padding:0 6px}.love,.pass{border:0!important;min-width:44px;display:inline-grid;place-items:center;border-radius:50%}
.feel svg{width:25px;height:25px;fill:none;stroke:var(--soft);stroke-width:1.800;stroke-linecap:round;stroke-linejoin:round;transition:transform .18s cubic-bezier(.3,1.8,.5,1)}
.feel button:hover svg{stroke:var(--ink);transform:scale(1.120)}
.love[aria-pressed=true] svg{fill:var(--pick);stroke:var(--pick);transform:scale(1.180)}
.pass[aria-pressed=true] svg{stroke:var(--ink);stroke-width:2.400}
.option[data-feel=pass] .stage img{opacity:.32}
.vh{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%);white-space:nowrap}
.closer{border:0;color:var(--soft);font-size:14px;text-decoration:underline;text-underline-offset:3px}
.after{display:flex;flex-wrap:wrap;gap:12px 22px;align-items:end;margin-top:8px}
.none{display:flex;gap:9px;align-items:center;min-height:44px;cursor:pointer}
.none input{width:20px;height:20px;accent-color:var(--pick)}
.note{flex:1 1 340px;font-size:14px;color:var(--soft)}
.note input{display:block;width:100%;font:16px/1.4 inherit;font-family:inherit;color:var(--ink);background:#fff;border:1.500px solid var(--line);border-radius:10px;padding:9px 12px;margin-top:3px}
.stories{margin-top:20px;font-size:15px}
.stories[hidden]{display:none}
.story h3{font-size:17px;margin:0 0 8px}
.story dl{margin:0}.story dt{font-size:13px;color:var(--soft);margin-top:8px}.story dd{margin:0}
.by{margin:10px 0 0;font-size:14px;opacity:.75}.maker{margin:12px 0 0;font-weight:650;color:var(--pick)}
.reply{position:sticky;bottom:0;margin-top:56px;background:var(--ink);color:#fff}
.reply>div{max-width:1240px;margin:auto;padding:12px 28px;display:flex;flex-wrap:wrap;gap:10px 18px;align-items:center}
.reply output{flex:1 1 300px;font-size:15px;overflow-wrap:anywhere}
.reply button{border-color:#ffffff66}.reply button:hover{border-color:#fff}
.reply .main{background:#ffd57a;color:#2b2136;border-color:#ffd57a;font-weight:650}
dialog{border:0;padding:0;border-radius:24px;background:var(--stage);max-width:min(92vw,720px)}
dialog::backdrop{background:#120d1acc}
dialog img{display:block;width:min(92vw,86vh,680px);height:auto;padding:5%;cursor:zoom-out}
@media(max-width:820px){main,.top{padding-left:16px;padding-right:16px}.row{grid-template-columns:1fr 1fr;gap:22px 12px}.stories{grid-template-columns:1fr}.story:empty{display:none}.places{grid-template-columns:1fr 1fr}.tabstrip{grid-column:1/-1;min-height:48px!important}.reply>div{padding:10px 16px}}
@media(prefers-reduced-motion:reduce){*{transition:none!important}}
</style>
<div class="top"><h1>%HEADING%</h1><div class="tools">
<button type="button" id="ground" aria-pressed="false"><span lang="en">Dark ground</span><span lang="zh-Hant">深色底</span></button>
<select id="lang" aria-label="Language"><option value="en">English</option><option value="zh">中文</option></select></div>
<p class="how"><span lang="en">Pick with your eyes first. The stories open once you have chosen, and you can still change your mind. Keeping the original is a real answer. A heart is for any drawing that you like, picked or not.</span><span lang="zh-Hant">先用眼睛選。選了之後故事才會打開，隨時可以改。留下原版也是一個答案。喜歡的都可以打心，不一定要選它。</span></p></div>
<main>%SECTIONS%</main>
<div class="reply"><div><output id="answer" aria-live="polite"></output>
<button type="button" id="stories"><span lang="en">Open every story</span><span lang="zh-Hant">打開全部故事</span></button>
<button type="button" id="save"><span lang="en">Save picks.json</span><span lang="zh-Hant">存成 picks.json</span></button>
<button type="button" id="copy" class="main"><span lang="en">Copy my answer</span><span lang="zh-Hant">複製我的答案</span></button></div></div>
<dialog id="large"><img alt=""></dialog>
<script>
const META=%META%,KEY='iconflow-choice:'+META.round_sha256,$=(s,r=document)=>r.querySelector(s),all=(s,r=document)=>[...r.querySelectorAll(s)],root=document.documentElement;
let state={picks:{},notes:{},feel:{},open:false};try{state=Object.assign(state,JSON.parse(localStorage.getItem(KEY))||{})}catch{}
const zh=()=>root.dataset.lang==='zh',keep=()=>{try{localStorage.setItem(KEY,JSON.stringify(state))}catch{}};
function lang(v){root.dataset.lang=v;root.lang=v==='zh'?'zh-Hant':'en';$('#lang').value=v;draw()}
const word=(s,v)=>v==='none'?(zh()?'都不要':'none'):$(`[data-option="${v}"] .label [lang=${zh()?'zh-Hant':'en'}]`,s).textContent;
const felt=(s,k)=>all('[data-option]',s).map(o=>o.dataset.option).filter(o=>(state.feel[s.id]||{})[o]===k);
function answer(){return all('section').filter(s=>state.picks[s.id]||felt(s,'love').length||felt(s,'pass').length).map(s=>{const l=felt(s,'love').map(o=>word(s,o)),p=felt(s,'pass').map(o=>word(s,o)),j=zh()?'、':', ';
return s.dataset.title+(zh()?'：':': ')+[state.picks[s.id]&&word(s,state.picks[s.id].final),l.length&&'♥ '+l.join(j),p.length&&(zh()?'不愛 ':'not for me ')+p.join(j)].filter(Boolean).join(zh()?'；':'; ')+(state.notes[s.id]?(zh()?`（${state.notes[s.id]}）`:` (${state.notes[s.id]})`):'')})}
function draw(){for(const s of all('section')){const p=state.picks[s.id];for(const i of all('input[type=radio]',s))i.checked=!!p&&i.value===p.final;$('.stories',s).hidden=!(p||state.open);for(const o of all('[data-option]',s)){const f=(state.feel[s.id]||{})[o.dataset.option]||'';o.dataset.feel=f;for(const b of all('[data-feel]',o))b.setAttribute('aria-pressed',b.dataset.feel===f)}}
const a=answer();$('#answer').textContent=a.length?a.join(zh()?'　':'  ·  '):(zh()?'還沒選。共 %COUNT% 個。':'Nothing picked yet, of %COUNT%.')}
for(const s of all('section')){s.addEventListener('change',e=>{if(e.target.type!=='radio')return;const v=e.target.value,p=state.picks[s.id];state.picks[s.id]=p?{...p,final:v}:{first:v,final:v,blind:!state.open};keep();draw()});
const n=$('.note input',s);n.value=state.notes[s.id]||'';n.addEventListener('input',()=>{state.notes[s.id]=n.value.trim();keep();draw()});
for(const b of all('.feel [data-feel]',s))b.addEventListener('click',()=>{const o=b.closest('[data-option]').dataset.option,f=state.feel[s.id]||(state.feel[s.id]={});if(f[o]===b.dataset.feel)delete f[o];else f[o]=b.dataset.feel;keep();draw()});
for(const b of all('.closer',s))b.addEventListener('click',()=>{const from=$('.stage img',b.closest('.option')),to=$('#large img');to.src=from.src;to.alt=from.alt;$('#large').showModal()})}
$('#large').addEventListener('click',()=>$('#large').close());
$('#ground').addEventListener('click',e=>{const d=root.dataset.ground!=='dark';root.dataset.ground=d?'dark':'light';e.currentTarget.setAttribute('aria-pressed',d)});
$('#stories').addEventListener('click',()=>{state.open=true;keep();draw()});
$('#lang').addEventListener('change',e=>{try{localStorage.setItem('iconflow-lang',e.target.value)}catch{}lang(e.target.value)});
const told=(b,en,z)=>{const h=b.innerHTML;b.textContent=zh()?z:en;setTimeout(()=>b.innerHTML=h,1600)};
$('#copy').addEventListener('click',async e=>{const b=e.currentTarget,t=answer().join('\\n');if(!t)return;try{await navigator.clipboard.writeText(t)}catch{const a=document.createElement('textarea');a.value=t;document.body.append(a);a.select();document.execCommand('copy');a.remove()}told(b,'Copied','已複製')});
$('#save').addEventListener('click',()=>{const picks=Object.entries(state.picks).map(([project,p])=>({project,...p,note:state.notes[project]||''})),feelings=all('section').map(s=>({project:s.id,loved:felt(s,'love'),passed:felt(s,'pass')})).filter(f=>f.loved.length||f.passed.length);if(!picks.length&&!feelings.length)return;const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([JSON.stringify({schema:META.schema,round:META.round,round_sha256:META.round_sha256,picks,feelings},null,2)],{type:'application/json'}));a.download='picks.json';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000)});
let l;try{l=localStorage.getItem('iconflow-lang')}catch{}
lang(l||(/^zh\\b/i.test(navigator.language)||Intl.DateTimeFormat().resolvedOptions().timeZone==='Asia/Taipei'?'zh':'en'));
</script>
</html>
"""
