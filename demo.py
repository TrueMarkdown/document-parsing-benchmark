"""Two synthetic parser outputs, identical numbers but different meanings."""
from pathlib import Path
from tempfile import TemporaryDirectory

from scoring import evaluate

gold = {"sample.pdf": dict(track="finance.pdf", paragraphs=[], answers=[["120"], ["180"]],
                           grid=[["Revenue", "2024", "2025"], ["Sales", "120", "180"]])}
with TemporaryDirectory() as tmp:
    folder = Path(tmp)
    for periods in ("2024|2025", "2025|2024"):
        table = f"|Revenue|{periods}|\n|---|---|---|\n|Sales|120|180|"
        (folder / "sample.pdf.md").write_text(table, encoding="utf-8")
        scores = evaluate(gold, folder)["summary"]["finance.pdf"]
        print(table)
        for key in ("answer_strings", "labeled_cells", "exact_grid"):
            print(f"{key}: {scores[key][0]}/{scores[key][1]}")
        print()
