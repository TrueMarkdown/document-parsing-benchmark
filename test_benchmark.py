import hashlib
import json
import tempfile
import unittest
from collections import Counter
from pathlib import Path

from benchmark import sidecar_errors
from scoring import evaluate, finance, norm, redline

ROOT = Path(__file__).resolve().parent


class BenchmarkTests(unittest.TestCase):
    def test_financial_mutations(self):
        item = dict(grid=[["Item", "2024", "2025"], ["Net", "(1.20)", "1.20"]],
                    paragraphs=[], answers=[])
        table = "|Item|2024|2025|\n|---|---|---|\n|Net|(1.20)|1.20|"

        def score(raw):
            return finance(item, raw, norm(raw))

        self.assertEqual(score(table)["exact_grid"], [1, 1])
        self.assertEqual(score(table.replace("(1.20)", "1.20"))["labeled_cells"], [1, 2])
        self.assertEqual(score(table.replace("2024|2025", "2025|2024"))["labeled_cells"], [0, 2])
        self.assertEqual(score(table.rsplit("\n", 1)[0])["rows"], [1, 2])
        self.assertEqual(score(table + "\n\n" + table)["exact_grid"], [0, 1])
        html = "<table><tr><th>Item</th><th>2024</th><th>2025</th></tr>" \
               "<tr><td>Net</td><td>(1.20)</td><td>1.20</td></tr></table>"
        self.assertEqual(score(html)["exact_grid"], [1, 1])

    def test_missing_and_partial_spans(self):
        item = dict(track="legal", answers=[["Acme", "Beta"], ["90 days"]])
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            (folder / "a.pdf.md").write_text("Acme   pays in 190 days.")
            summary = evaluate({"a.pdf": item, "b.pdf": item}, folder)["summary"]["legal"]
            self.assertEqual(summary["any_span"], [1, 4])
            self.assertEqual(summary["all_spans"], [0, 4])
            self.assertEqual(summary["all_questions_any"], [0, 2])

    def test_revision_identity_and_stale_text(self):
        item = dict(changes=[dict(before="30", after="60", left="pay ", right=" days")],
                    revisions=[dict(kind="del", text="30", author="A"),
                               dict(kind="ins", text="60", author="B")])
        raw = "pay ~~30~~<ins>60</ins> days"
        self.assertEqual(redline(item, raw, item)["live_edits"], [1, 1])
        wrong = dict(revisions=[item["revisions"][0]] * 2)
        scores = redline(item, raw + " pay 30 days ~~30~~", wrong)
        self.assertEqual(scores["del_precision"], [1, 2])
        self.assertEqual(scores["live_edits"], [0, 1])
        self.assertEqual(scores["changes_recall"], [0, 1])
        self.assertEqual(scores["revisions_recall"], [1, 2])
        wrong = dict(revisions=[dict(r, author="C") for r in item["revisions"]])
        self.assertEqual(redline(item, raw, wrong)["revisions_recall"], [0, 2])

    def test_malformed_sidecars_are_named(self):
        gold = {f"cuad-{n}.docx": dict(track="redline") for n in "abcde"}
        gold["legal-001.pdf"] = dict(track="legal")
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            sidecars = {
                "a": {"changes": [{"before": "", "after": "60", "extra": 1}]},
                "b": [],
                "c": {"changes": [{"before": None, "after": "60"}]},
                "d": {"revisions": [{"kind": "ins", "text": "60"}]},
                "e": "{",
            }
            for key, value in sidecars.items():
                text = value if isinstance(value, str) else json.dumps(value)
                (folder / f"cuad-{key}.docx.json").write_text(text, encoding="utf-8")
            (folder / "legal-001.pdf.json").write_text("not checked")
            errors = sidecar_errors(gold, folder)
        self.assertEqual([e.split(":")[0] for e in errors],
                         ["cuad-b.docx.json", "cuad-c.docx.json", "cuad-d.docx.json", "cuad-e.docx.json"])
        self.assertIn("changes[0] needs string fields before", errors[1])
        self.assertIn("revisions[0] needs string fields author", errors[2])

    def test_published_scorecard_is_consistent(self):
        report = json.loads((ROOT / "results" / "truemarkdown.json").read_text(encoding="utf-8"))
        scorer = hashlib.sha256((ROOT / "scoring.py").read_bytes()).hexdigest()
        self.assertEqual(scorer, report["scorer"], "scoring.py changed; v1 results no longer apply")
        totals = {}
        for name, scores in report["documents"].items():
            track = ("legal" if name.startswith("legal-") else "redline" if name.startswith("cuad-")
                     else "finance" + Path(name).suffix)
            for metric, (hit, total) in scores.items():
                counts = totals.setdefault(track, {}).setdefault(metric, Counter())
                counts.update(hits=hit, total=total)
        rebuilt = {t: {m: [c["hits"], c["total"]] for m, c in ms.items()} for t, ms in totals.items()}
        self.assertEqual(rebuilt, report["summary"])


if __name__ == "__main__":
    unittest.main()
