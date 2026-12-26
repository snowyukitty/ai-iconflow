# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 snowyukitty · https://ai-iconflow.com
"""The choice round (iconflow/choice.py): different ideas, a blind first pick, an honest ledger."""
from __future__ import annotations

import json
import os
import re
import tempfile
import unittest
from pathlib import Path

from iconflow import choice, shapefield

NEEDS_CHROMIUM = unittest.skipUnless(
    os.environ.get("ICONFLOW_BROWSER_TESTS") == "1",
    "set ICONFLOW_BROWSER_TESTS=1 after installing Chromium",
)
N = shapefield.GRID
SVG = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1024 1024"><title>{t}</title>{b}</svg>'
DISC = '<circle cx="512" cy="512" r="400" fill="#c33"/>'
BAR = '<rect x="80" y="400" width="864" height="220" fill="#36c"/>'
IDEA = ('[[project.idea]]\nid = "{id}"\nsvg = "{id}.svg"\nverb = "{verb}"\nname = {{ en = "Name {id}", zh = "名字" }}\n'
        'first = "First <{id}>"\nsecond = "Second"\nkeep = "Keep"\n')


def field(cells) -> shapefield.ShapeField:
    grid = tuple(1.0 if (x, y) in cells else 0.0 for y in range(N) for x in range(N))
    return shapefield.ShapeField(grid=grid, components=1, holes=0, coverage=len(cells) / N / N, aspect=1.0)


class Base(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)
        for name, body in (("original", BAR), ("a", DISC), ("b", BAR), ("c", DISC)):
            (self.dir / f"{name}.svg").write_text(SVG.format(t=name, b=body), encoding="utf-8")

    def write(self, *, a: str = "", b: str = "", verbs=("squint", "fall"), head: str = "", project: str = "") -> Path:
        path = self.dir / "round.toml"
        path.write_text(
            (head or 'schema = 1\nid = "round-1"\ntitle = "Pick"\n')
            + (project or '[[project]]\nid = "app"\ntitle = "App & co"\npurpose = "Does a thing"\noriginal = "original.svg"\n')
            + IDEA.format(id="a", verb=verbs[0]) + a + IDEA.format(id="b", verb=verbs[1]) + b, encoding="utf-8")
        return path

    def picks(self, rnd, final="a", first=None, **extra) -> bytes:
        row = {"project": "app", "first": first or final, "final": final, "blind": True, "note": "keep the cap"} | extra
        return json.dumps({"schema": 1, "round": rnd.id, "round_sha256": rnd.sha256, "picks": [row]}).encode()


class Rounds(Base):
    def test_a_round_offers_the_original_every_idea_and_none(self) -> None:
        rnd = choice.load(self.write())
        self.assertEqual(rnd.projects[0].options, ("original", "a", "b", "none"))

    def test_a_later_round_names_the_earlier_pick_as_its_baseline(self) -> None:
        source = self.write().read_text(encoding="utf-8")
        path = self.dir / "second.toml"
        path.write_text(source.replace('original = "original.svg"', 'original = "original.svg"\nbaseline = { en = "Your last pick", zh = "你上次選的" }'), encoding="utf-8")
        rnd = choice.load(path)
        fake = {(p.id, o): {"large": "", "16": "", "32": "", "60": "", "64": "", "120": ""} for p in rnd.projects for o in p.options}
        html = choice.page(rnd, fake)
        self.assertIn("Your last pick", html)
        self.assertNotIn(">Original<", html)
        self.assertEqual(rnd.projects[0].options[0], "original")
        path.write_text(source.replace('original = "original.svg"', 'baseline = "Your last pick"'), encoding="utf-8")
        with self.assertRaisesRegex(choice.ChoiceError, "needs an original"):
            choice.load(path)

    def test_what_cannot_be_a_round_is_refused(self) -> None:
        bad = {
            "schema": self.write(head='schema = 2\nid = "r"\ntitle = "t"\n').read_text(encoding="utf-8"),
            "favourite": self.write(a="favourite = true\n", b="favourite = true\n").read_text(encoding="utf-8"),
            "no such file": self.write().read_text(encoding="utf-8").replace('"b.svg"', '"gone.svg"'),
            "reserved": self.write().read_text(encoding="utf-8").replace('id = "a"', 'id = "none"'),
            "verb": self.write(verbs=("", "fall")).read_text(encoding="utf-8"),
            "2 to 5": self.write().read_text(encoding="utf-8").split('[[project.idea]]\nid = "b"')[0],
            "share an id": self.write().read_text(encoding="utf-8").replace('id = "b"', 'id = "a"'),
            "unknown language": self.write().read_text(encoding="utf-8").replace('zh = "名字"', 'xx = "?"', 1),
        }
        for message, text in bad.items():
            with self.subTest(message):
                path = self.dir / "bad.toml"
                path.write_text(text, encoding="utf-8")
                with self.assertRaisesRegex(choice.ChoiceError, message):
                    choice.load(path)

    def test_the_digest_covers_the_drawings(self) -> None:
        path = self.write()
        before = choice.load(path).sha256
        (self.dir / "a.svg").write_text(SVG.format(t="a", b=BAR), encoding="utf-8")
        self.assertNotEqual(before, choice.load(path).sha256)


class Difference(Base):
    LEFT, RIGHT = {(x, y) for x in range(2, 7) for y in range(2, 14)}, {(x, y) for x in range(9, 14) for y in range(2, 14)}

    def codes(self, path, a, b) -> list[str]:
        project = choice.load(path).projects[0]
        return [f.code for f in choice.assess_fields(project, {"a": field(a), "b": field(b)}).findings]

    def test_two_ideas_with_two_verbs_and_two_shapes_pass(self) -> None:
        self.assertEqual(self.codes(self.write(), self.LEFT, self.RIGHT), [])

    def test_one_verb_twice_is_one_idea(self) -> None:
        self.assertEqual(self.codes(self.write(verbs=("fall", "Fall")), self.LEFT, self.RIGHT), ["choice-same-verb"])

    def test_one_shape_twice_is_a_choice_of_colour(self) -> None:
        self.assertEqual(self.codes(self.write(), self.LEFT, self.LEFT), ["choice-twins"])

    def test_an_idea_without_a_second_look_is_named(self) -> None:
        path = self.write()
        path.write_text(path.read_text(encoding="utf-8").replace('second = "Second"\n', "", 1), encoding="utf-8")
        self.assertEqual(self.codes(path, self.LEFT, self.RIGHT), ["choice-unstated"])


class Page(Base):
    def html(self) -> str:
        rnd = choice.load(self.write(b="favourite = true\n"))
        pics = {(p.id, o): {k: "data:," for k in ("16", "32", "64", "60", "120", "large")}
                for p in rnd.projects for o in p.options if o != "none"}
        return choice.page(rnd, pics)

    def test_every_option_is_shown_the_same_way(self) -> None:
        html = self.html()
        self.assertEqual(re.findall(r'data-option="([^"]+)"', html.split("<script>")[0]), ["original", "a", "b"])
        for css in ("at-tab", "at-bar", "at-home"):
            self.assertEqual(html.count(f'class="{css}"'), 3)

    def test_every_drawing_can_be_loved_or_passed_over(self) -> None:
        html = self.html().split("<script>")[0]
        self.assertEqual((html.count('data-feel="love"'), html.count('data-feel="pass"')), (3, 3))

    def test_six_pictures_stand_in_two_rows_and_name_their_makers_inside_the_story(self) -> None:
        for name in "de":
            (self.dir / f"{name}.svg").write_text(SVG.format(t=name, b=DISC), encoding="utf-8")
        more = "".join(IDEA.format(id=i, verb=f"verb {i}") + f'by = "Maker <{i}>"\n' for i in "cde")
        rnd = choice.load(self.write(b=more))
        page = choice.page(rnd, {("app", o): {k: "data:," for k in ("large", *(str(px * d) for _, px in choice.PLACES for d in (1, 2)))} for o in rnd.projects[0].options})
        self.assertEqual(page.count('style="--n:3"'), 2)
        self.assertGreater(page.index("Drawn by Maker &lt;c&gt;"), page.index('class="stories"'))
        self.assertNotIn("Maker <c>", page)

    def test_stories_and_the_favourite_start_shut(self) -> None:
        html = self.html().split("<script>")[0]
        opened = html.split('<div class="stories"')[0]
        self.assertIn("hidden>", html.split('<div class="stories"')[1][:40])
        for told in ("First &lt;a&gt;", "The maker would take this one", "Name a"):
            self.assertIn(told, html)
            self.assertNotIn(told, opened)

    def test_text_is_escaped_and_nothing_is_fetched(self) -> None:
        html = self.html()
        self.assertIn("App &amp; co", html)
        self.assertNotIn("<a>", html)
        self.assertIsNone(re.search(r'(?:src|href)="(?:https?:)?//', html))


class Ledger(Base):
    def setUp(self) -> None:
        super().setUp()
        self.rnd = choice.load(self.write(b="favourite = true\n"))
        self.ledger, self.file = self.dir / "own" / "choices.jsonl", self.dir / "picks.json"

    def answer(self, *args, **kwargs) -> None:
        self.file.write_bytes(self.picks(self.rnd, *args, **kwargs))
        choice.record(self.rnd, self.file, self.ledger)

    def test_a_pick_is_kept_with_what_it_beat_and_the_owners_words(self) -> None:
        self.answer("a", first="b")
        summary = choice.stats(choice.read_ledger(self.ledger))
        self.assertEqual((summary["new"], summary["agreed_with_maker"], summary["changed_after_story"]), (1, 0, 1))
        self.assertEqual(summary["history"][0]["won"], "Name a (squint)")
        self.assertEqual(summary["history"][0]["over"], ["Name b (fall)"])
        self.assertEqual(summary["history"][0]["note"], "keep the cap")

    def test_hearts_are_kept_beside_the_pick_and_without_one(self) -> None:
        data = json.loads(self.picks(self.rnd, "a"))
        feelings = [{"project": "app", "loved": ["original", "b"], "passed": ["a"]}]
        for picks, final in ((data["picks"], "a"), ([], None)):
            with self.subTest(final=final):
                self.file.write_text(json.dumps(data | {"picks": picks, "feelings": feelings}), encoding="utf-8")
                row = choice.record(self.rnd, self.file, self.ledger)[0]
                self.assertEqual((row["final"], row["loved"], row["passed"]), (final, ["original", "b"], ["a"]))
        summary = choice.stats(choice.read_ledger(self.ledger))
        self.assertEqual((summary["choices"], summary["none"], summary["loved"], summary["passed"]), (0, 0, 2, 1))
        self.assertEqual(summary["history"][0]["loved"], ["original", "Name b (fall)"])

    def test_hearts_for_what_was_not_shown_are_refused(self) -> None:
        data = json.loads(self.picks(self.rnd, "a"))
        for wrong in ([{"project": "app", "loved": ["none"]}], [{"project": "app", "loved": ["a"], "passed": ["a"]}],
                      [{"project": "gone", "loved": ["a"]}], [{"project": "app", "loved": "a"}], {"app": 1}):
            with self.subTest(wrong):
                self.file.write_text(json.dumps(data | {"feelings": wrong}), encoding="utf-8")
                with self.assertRaises(choice.ChoiceError):
                    choice.record(self.rnd, self.file, self.ledger)
        self.assertFalse(self.ledger.exists())

    def test_a_ledger_from_before_the_hearts_still_reads(self) -> None:
        self.answer("a")
        old = json.loads(self.ledger.read_text(encoding="utf-8"))
        del old["loved"], old["passed"]
        self.ledger.write_text(json.dumps(old) + "\n", encoding="utf-8")
        self.assertEqual(choice.stats(choice.read_ledger(self.ledger))["loved"], 0)

    def test_a_later_answer_wins_and_the_first_line_stays(self) -> None:
        self.answer("a")
        self.answer("original")
        self.assertEqual(len(self.ledger.read_text(encoding="utf-8").splitlines()), 2)
        summary = choice.stats(choice.read_ledger(self.ledger))
        self.assertEqual((summary["choices"], summary["kept_original"]), (1, 1))

    def test_answers_to_other_pictures_are_refused_and_nothing_is_written(self) -> None:
        good = json.loads(self.picks(self.rnd))
        for change in ({"round": "round-2"}, {"round_sha256": "0" * 64}, {"picks": []},
                       {"picks": good["picks"] * 2}, {"picks": [good["picks"][0] | {"final": "z"}]}, {"schema": 9}):
            with self.subTest(change):
                self.file.write_text(json.dumps(good | change), encoding="utf-8")
                with self.assertRaises(choice.ChoiceError):
                    choice.record(self.rnd, self.file, self.ledger)
        self.assertFalse(self.ledger.exists())

    def test_a_damaged_ledger_is_named_by_line(self) -> None:
        self.answer("a")
        with self.ledger.open("a", encoding="utf-8") as handle:
            handle.write("{}\n")
        with self.assertRaisesRegex(choice.ChoiceError, "line 2"):
            choice.read_ledger(self.ledger)


@NEEDS_CHROMIUM
class Rendered(Base):
    def test_build_writes_the_page_and_measures_the_pair(self) -> None:
        page, found = choice.build(choice.load(self.write()), self.dir / "out")
        self.assertEqual(found.findings, [])
        self.assertEqual(page.read_text(encoding="utf-8").count("data:image/webp"), 3 * 7)


if __name__ == "__main__":
    unittest.main()
