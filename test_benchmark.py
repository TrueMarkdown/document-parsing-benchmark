import tempfile
import unittest
from pathlib import Path

from scoring import evaluate, finance, norm, redline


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


if __name__ == "__main__":
    unittest.main()
