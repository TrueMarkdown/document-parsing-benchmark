# Methodology v1

The unit of comparison is one named metric on one frozen track. Summaries add hits and opportunities across documents (micro counts). There is no weighting across tracks. This measures extraction, not retrieval, legal correctness, OCR, speed, cost, or question answering.

## Selection and verification

`selection.json` freezes the historical Gold 260 selection and format assignments. Indices are zero-based into CUAD `data` or TAT-QA dev, then into `paragraphs[0].qas` or `questions`. The legal sample used up to four seeded, answerable questions per selected PDF. The financial sample favored table-based questions and uses 160 distinct table IDs, not paired formats. Only span and multi-span questions are included. These are development-exposed examples, not a blind random sample.

Preparation verifies the two annotation files and every original PDF by SHA-256, then verifies the complete derived gold. The reference report fingerprints the selection, gold, builder and scorer. Generated file metadata such as ZIP timestamps may vary; comparison is by source and logical labels, not generated binary identity. Use Python 3.12 and pinned rendering dependencies. The reference run used Python 3.12.15. No parser output supplies a label.

Missing Markdown is empty text. Missing structured output yields no predicted records. Invalid JSON, invalid UTF-8 and malformed required record fields are errors. Do not round a non-perfect count to a claim of perfection.

Toolkit 1.0.1 changes only `benchmark.py`: it stops on Python older than 3.10 and lists every malformed structured-change file before scoring. `scoring.py`, the selection and the gold are unchanged, so a 1.0.1 report matches the v1 reference run in every count and fingerprint except `builder`.

## Legal

Normalize Unicode to NFC and collapse whitespace throughout the benchmark. Legal comparisons preserve case and punctuation; they search the raw Markdown with word boundaries at alphanumeric ends. Formatting inserted inside an answer can break a match. `any_span` needs one annotated answer, `all_spans` every distinct answer, and `all_questions_any` at least one per question across the whole document. Presence does not establish clause location or interpretation.

## Financial

Each excerpt uses ordered source paragraphs and one rectangular table, padded with empty cells. DOCX uses Table Grid. PDF uses US Letter, ReportLab, 8-point table text and half-point rules. Some PDF tables split across pages; a wide source table can overflow (notably `tatqa_0035_361835e5.pdf`). The reference remains the source grid, including clipped content. Do not extrapolate to borderless statements, complex merged headers or all PDFs.

Use simple HTML tables (`tr`, `th`, `td`) or contiguous Markdown pipe tables with a dash separator on row two. HTML cells concatenate inline text and decode entities; pipe cells decode entities and escaped pipes. Line breaks via `<br>` become spaces. No span expansion, layout inference or page joining. Avoid nested tables, literal table examples, mixed representations and non-table pipe lines. HTML tables are collected before pipe tables.

- `exact_grid`: exactly one parsed table, identical dimensions, order and cells, including blanks. Signs, parentheses, decimals and units matter.
- `first_row`, `rows`, `cells`: compare the first parsed table at source coordinates. Count the first row separately, all whole rows, and all nonempty cells. Extra rows hurt exact grid but do not reduce source cell recall.
- `labeled_cells`: each nonempty interior cell with nonempty first-column and first-row labels requires all three at their source coordinates. This deliberately simple check does not infer deeper header levels.
- `paragraphs`: complete source paragraph present under the legal matching rule.
- `answer_strings`: all literal answer components present somewhere under the same rule, without appending separate scale metadata. This lexical diagnostic can match a number inside a signed amount, another period, or unrelated prose. It is **not** numeric accuracy; use grid metrics for that.

## Redline 30

The first 30 lexicographically sorted CUAD IDs in an existing 100-case commercial edit collection were frozen before this run. IDs use the first 12 hex characters of SHA-256 of the CUAD title. Seven contracts also appear in Legal. Source paragraphs are cleaned and edits replayed from character offsets, lengths and synthetic insertions (`null` means append " Materials" to the replaced term). Native Word deletions and insertions have two synthetic author identities. No comments, PDF simulation or actual negotiation histories. Cases include modal swaps, figure changes, internal word edits, struck sentences and paragraphs, added clauses and renamed terms.

Write `~~30~~<ins>60</ins>` or `<del>30</del><ins>60</ins>` for a replacement. Only those exact, non-nested delimiters are recognized. Underlining alone is not insertion. For an input named `cuad-EXAMPLE.docx`, optional `cuad-EXAMPLE.docx.json` beside `cuad-EXAMPLE.docx.md`:

```json
{
  "changes": [{"before": "30", "after": "60"}],
  "revisions": [
    {"kind": "del", "text": "30", "author": "Customer Legal"},
    {"kind": "ins", "text": "60", "author": "Counterparty Counsel"}
  ]
}
```

Use empty strings for absent sides. Either array may be omitted. Additional fields are ignored.

`ins` and `del` compare marked text separately. `changes` compares before/after pairs. `revisions` compares triples of kind, text and author. All four use multiset intersection (duplicates count only up to their source multiplicity), divided by source count for recall and prediction count for precision. They do not test order or location.

`live_edits` removes deletions and keeps insertion text in Markdown. Each edit needs the new wording in its source context and, for deletions or replacements, no stale wording in that context. Start with 50 characters on each side in accepted source prose and double until unique and unambiguous. Surrounding Markdown formatting can fail this strict check even with correct structured records.
