# Document Parsing Benchmark

**Can a PDF or DOCX parser preserve the right number under the right year? Can it tell a deleted contract term from the agreed replacement?**

Test Markdown extraction on 290 born-digital inputs with source-derived answers, no LLM judge, and no required account. Run your own parser locally. The benchmark never sends your documents to a conversion service.

| Track | Inputs | What gets checked |
| --- | ---: | --- |
| Legal | 100 original CUAD PDFs | 393 questions with annotated answer spans |
| Financial | 80 ruled PDFs + 80 Word tables | Exact grids, rows, labeled cells, paragraphs and 549 answer-string checks |
| Redline | 30 native tracked DOCX files | 284 scripted edits and 397 revision spans, including author attribution |

Legal and financial together are **Gold 260**. Financial layouts are controlled renders of TAT-QA data, not original annual reports. Redline 30 is synthetic editing of real contract text, not two-file comparison. No OCR or combined leaderboard score.

## Try it in 10 seconds

With Python 3.12, from the repository root:

```sh
python demo.py
```

The demo swaps two years without losing a single number. Both outputs score **2/2** on answer strings. Only one scores **2/2** on labeled cells. No downloads or packages needed.

## Run your own parser

```sh
python -m venv .venv
source .venv/bin/activate  # Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python benchmark.py download
python benchmark.py prepare
```

Review [source terms](SOURCES.md) first. Download fetches public source data; preparation creates `work/inputs/` and `work/gold.json` locally. Use only the inputs for conversion. Do not point the parser at the labels.

Run your converter separately. Write UTF-8 Markdown with `.md` appended to each full input filename. For example, `work/inputs/legal-001.pdf` becomes `work/output/legal-001.pdf.md`. An adapter can be as small as:

```python
from pathlib import Path
from your_parser import convert  # replace with your own import and call

output = Path("work/output")
output.mkdir(exist_ok=True)
for path in sorted(Path("work/inputs").iterdir()):
    markdown = convert(path)
    (output / (path.name + ".md")).write_text(markdown, encoding="utf-8")
```

Use a fresh output directory per run. For `cuad-*.docx`, preserve revision markup and optionally export [structured changes](METHODOLOGY.md#redline-30). Missing outputs stay in the denominators. A parser that only supports PDF can read the legal and financial PDF sections independently.

```sh
python benchmark.py score --input work/output
python -m unittest -v
```

The scorer uses only the Python standard library. `work/report.json` includes per-document counts, summaries and reproducibility hashes. Each pair is `[hits, opportunities]`; `[0, 0]` is undefined, not 100%.

## Reference run: TrueMarkdown Fast

Local build `2026.12.18.8`, default Fast for Gold 260; Fast with redline and structured changes enabled for Redline 30. No OCR or model calls. [Full scorecard](results/truemarkdown.json) · [Methodology and limitations](METHODOLOGY.md)

| Check | Result |
| --- | ---: |
| At least one literal answer span per legal question | 344/393 |
| Every distinct answer span per legal question | 305/393 |
| Exact grid, DOCX | 80/80 |
| Exact grid, ruled PDF | 66/80 |
| Labeled cells, DOCX / ruled PDF | 869/869 · 853/941 |
| Structured before/after pairs, recall and precision | 284/284 each |
| Revision text, kind and author, recall and precision | 397/397 each |
| Visible insertions / deletions, recall | 195/195 · 195/202 |
| Current wording in Markdown with old wording absent locally | 245/284 |

Structured data and rendered Markdown are separate outputs. Recovering every change pair did **not** guarantee perfect surrounding prose. These are benchmark counts, not a guarantee on unseen contracts.

Created by [TrueMarkdown](https://truemarkdown.com). The reference parser is proprietary and not required to use this toolkit. [Contributions](CONTRIBUTING.md) are welcome.
