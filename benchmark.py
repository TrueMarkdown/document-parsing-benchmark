"""Document Parsing Benchmark v1. Run from the repository root."""
import argparse
import hashlib
import html
import json
from pathlib import Path
import re
import sys
from urllib.parse import quote
from urllib.request import urlopen
from xml.sax.saxutils import escape

if sys.version_info < (3, 10):
    sys.exit("Document Parsing Benchmark needs Python 3.12 (scoring needs at least 3.10). "
             f"This is Python {sys.version.split()[0]}.")

from scoring import evaluate, norm

WORK = Path("work")
CATALOG = Path("selection.json")
GOLD_SHA256 = "eabd50b831dd3c2dde83f45ca8900ad48f901f90ce46d699e4aa4242dd8972df"
CUAD = "https://huggingface.co/datasets/theatticusproject/cuad/resolve/a3c393f5d103fd0c516374e4fdff676c8176dcb1/CUAD_v1/"
TAT = "https://raw.githubusercontent.com/NExTplusplus/tat-qa/master/dataset_raw/tatqa_dataset_dev.json"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def sources(rows, root, download):
    files = [
        ("CUAD_v1.json", CUAD + "CUAD_v1.json", "ed0b77d85bdf4014d7495800e8e4a70565b48ee6f8a2e5dca9cf8655dbf10eae"),
        ("tatqa_dataset_dev.json", TAT, "8da095a819af6db3c14877c6df2d4d29960e41d1a63dd1fa853507bd2a616af5"),
    ]
    files.extend((r["path"], CUAD + quote(r["path"]), r["sha256"]) for r in rows if "path" in r)
    for name, url, expected in files:
        path = root / name
        if not path.exists() and download:
            print("Downloading", name, flush=True)
            with urlopen(url, timeout=90) as response:
                data = response.read()
            if digest(data) != expected:
                raise ValueError(f"Unexpected source bytes: {url}")
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
        if digest(path.read_bytes()) != expected:
            raise ValueError(f"Checksum mismatch: {path}. Remove it and retry download.")
    print(f"Verified {len(files)} sources")


def financial(path, entry, indices):
    from docx import Document
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import letter
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table

    title = "Financial Report Excerpt " + path.stem
    paras = [p["text"] for p in sorted(entry["paragraphs"], key=lambda p: p["order"])]
    rows = entry["table"]["table"]
    width = max(map(len, rows))
    grid = [row + [""] * (width - len(row)) for row in rows]
    if path.suffix == ".docx":
        doc = Document()
        doc.add_heading(title, level=1)
        for text in paras:
            doc.add_paragraph(text)
        table = doc.add_table(rows=len(rows), cols=width, style="Table Grid")
        for row, values in zip(table.rows, grid):
            for cell, value in zip(row.cells, values):
                cell.text = value
        doc.save(path)
    else:
        styles = getSampleStyleSheet()
        story = [Paragraph(title, styles["Title"]), Spacer(1, 12)]
        for text in paras:
            story.extend([Paragraph(escape(text), styles["BodyText"]), Spacer(1, 6)])
        story.append(Table(grid, style=[
            ("GRID", (0, 0), (-1, -1), 0.5, colors.black),
            ("FONTSIZE", (0, 0), (-1, -1), 8),
        ]))
        SimpleDocTemplate(str(path), pagesize=letter, invariant=1).build(story)
    answers = []
    for index in indices:
        answer = entry["questions"][index]["answer"]
        answers.append(list(map(str, answer)) if isinstance(answer, list) else [str(answer)])
    return dict(track="finance" + path.suffix, grid=grid, paragraphs=paras, answers=answers)


def revision_doc(path, context, edits):
    from docx import Document
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn

    paragraphs = []
    for block in re.split(r"\n\s*\n", context):
        clean = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", html.unescape(block))
        text = " ".join(clean.split())
        if len(text) >= 2 and re.search("[A-Za-z]", text):
            paragraphs.append(text)
    doc = Document()
    by_index = {e["paragraph"]: e for e in edits}
    changes = []
    revisions = []
    for index, text in enumerate(paragraphs):
        p = doc.add_paragraph()
        if index not in by_index:
            p.add_run(text)
            continue
        edit = by_index[index]
        start = edit["start"]
        end = start + edit["length"]
        old = text[start:end]
        new = edit["insert"] if edit["insert"] is not None else old + " Materials"
        p.add_run(text[:start])
        for kind, value in (("del", old), ("ins", new)):
            if not value:
                continue
            author = edit["authors"][kind]
            revisions.append(dict(kind=kind, text=value, author=author))
            wrapper = OxmlElement("w:" + kind)
            wrapper.set(qn("w:id"), str(len(revisions)))
            wrapper.set(qn("w:author"), author)
            wrapper.set(qn("w:date"), "2026-01-15T10:00:00Z")
            run = p.add_run(value)
            if kind == "del":
                run._r.find(qn("w:t")).tag = qn("w:delText")
            wrapper.append(run._r)
            p._p.append(wrapper)
        p.add_run(text[end:])
        changes.append(dict(before=old, after=new, paragraph=index, start=start))
        paragraphs[index] = text[:start] + new + text[end:]
    if len(changes) != len(edits):
        raise ValueError(f"Invalid edit coordinates: {path}")
    live = norm("\n".join(paragraphs))
    for change in changes:
        i, start = change.pop("paragraph"), change.pop("start")
        left = "\n".join(paragraphs[:i] + [paragraphs[i][:start]])
        right = "\n".join([paragraphs[i][start + len(change["after"]):]] + paragraphs[i+1:])
        width = 50
        while True:
            prefix, suffix = left[-width:], right[:width]
            current = norm(prefix + change["after"] + suffix)
            stale = norm(prefix + change["before"] + suffix)
            if live.count(current) == 1 and (not change["before"] or stale not in live):
                break
            if width >= max(len(left), len(right)):
                raise ValueError(f"Ambiguous revision: {path}, paragraph {i}")
            width *= 2
        change.update(left=prefix, right=suffix)
    doc.save(path)
    return dict(track="redline", changes=changes, revisions=revisions)


def prepare(rows, root):
    contracts = json.loads((root / "CUAD_v1.json").read_bytes())["data"]
    reports = json.loads((root / "tatqa_dataset_dev.json").read_bytes())
    folder = WORK / "inputs"
    folder.mkdir(parents=True, exist_ok=True)
    gold = {}
    for row in rows:
        path = folder / row["file"]
        index = row["index"]
        if "path" in row:
            contract = contracts[index]
            if contract["title"] != Path(row["path"]).stem:
                raise ValueError(path)
            path.write_bytes((root / row["path"]).read_bytes())
            qas = contract["paragraphs"][0]["qas"]
            answers = [sorted({a["text"].strip() for a in qas[i]["answers"] if a["text"].strip()})
                       for i in row["questions"]]
            gold[path.name] = dict(track="legal", answers=answers)
        elif "edits" in row:
            context = contracts[index]["paragraphs"][0]["context"]
            gold[path.name] = revision_doc(path, context, row["edits"])
        else:
            gold[path.name] = financial(path, reports[index], row["questions"])
    data = json.dumps(gold).encode()
    if digest(data) != GOLD_SHA256:
        raise ValueError("Derived annotations differ from v1. Check sources and Python version.")
    (WORK / "gold.json").write_bytes(data)
    print(f"Prepared {len(gold)} inputs in {folder}")


SIDECAR_FIELDS = {"changes": ("before", "after"), "revisions": ("kind", "text", "author")}


def sidecar_errors(gold, folder):
    """Describe malformed structured-change sidecars before scoring, naming each file."""
    errors = []
    for name, item in gold.items():
        path = folder / (name + ".json")
        if item["track"] != "redline" or not path.is_file():
            continue
        try:
            data = json.loads(path.read_bytes())
        except (UnicodeDecodeError, json.JSONDecodeError) as error:
            errors.append(f"{path.name}: invalid UTF-8 JSON ({error})")
            continue
        if not isinstance(data, dict):
            errors.append(f"{path.name}: top level must be an object with optional "
                          "'changes' and 'revisions' arrays")
            continue
        for key, fields in SIDECAR_FIELDS.items():
            rows = data.get(key, [])
            if not isinstance(rows, list):
                errors.append(f"{path.name}: '{key}' must be an array")
                continue
            for index, row in enumerate(rows):
                bad = [f for f in fields if not isinstance(row, dict) or not isinstance(row.get(f), str)]
                if bad:
                    errors.append(f"{path.name}: {key}[{index}] needs string fields "
                                  f"{', '.join(bad)} (use \"\" for an absent side)")
    return errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    for action in ("download", "prepare"):
        commands.add_parser(action).add_argument("--source-dir", type=Path, default=WORK / "sources")
    score = commands.add_parser("score")
    score.add_argument("--input", type=Path, required=True)
    score.add_argument("--report", type=Path, default=WORK / "report.json")
    args = parser.parse_args()
    rows = json.loads(CATALOG.read_bytes())
    if args.action == "score":
        raw = (WORK / "gold.json").read_bytes()
        gold = json.loads(raw)
        if digest(raw) != GOLD_SHA256 or list(gold) != [r["file"] for r in rows] or not args.input.is_dir():
            parser.error("Check --input directory and rerun prepare for this selection.")
        errors = sidecar_errors(gold, args.input)
        if errors:
            sys.exit("Malformed structured-change files:\n  " + "\n  ".join(errors))
        result = evaluate(gold, args.input)
        result.update(version=1, selection=digest(CATALOG.read_bytes()), gold=digest(raw),
                      scorer=digest(Path("scoring.py").read_bytes()),
                      builder=digest(Path("benchmark.py").read_bytes()))
        args.report.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(result["summary"], indent=2))
    else:
        sources(rows, args.source_dir, args.action == "download")
        if args.action == "prepare":
            prepare(rows, args.source_dir)


if __name__ == "__main__":
    main()
