"""Offline, standard-library scoring. Each metric is [hits, opportunities]."""
from collections import Counter, defaultdict
import html
from html.parser import HTMLParser
import json
import re
import unicodedata


def norm(text):
    return " ".join(unicodedata.normalize("NFC", text).split())


def contains(text, fragment):
    fragment = norm(fragment)
    if not fragment:
        return False
    left = r"(?<!\w)" if fragment[0].isalnum() else ""
    right = r"(?!\w)" if fragment[-1].isalnum() else ""
    return bool(re.search(left + re.escape(fragment) + right, text))


class HTMLTables(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tables = []
        self.depth = 0
        self.cell = None

    def handle_starttag(self, tag, attrs):
        if tag == "table":
            self.depth += 1
            self.tables.append([])
        elif self.depth and tag == "tr":
            self.tables[-1].append([])
        elif self.depth and tag in ("td", "th"):
            self.cell = "" if self.tables[-1] else None
        elif tag == "br" and self.cell is not None:
            self.cell += " "

    def handle_data(self, data):
        if self.cell is not None:
            self.cell += data

    def handle_endtag(self, tag):
        if tag in ("td", "th") and self.cell is not None:
            self.tables[-1][-1].append(norm(self.cell))
            self.cell = None
        elif tag == "table" and self.depth:
            self.depth -= 1
            self.cell = None


def tables(text):
    parser = HTMLTables()
    parser.feed(text)
    parser.close()
    result = parser.tables
    block = []
    for line in text.splitlines() + [""]:
        line = line.strip()
        if "|" not in line:
            if len(block) >= 2 and all(re.fullmatch(r":?-+:?", c) for c in block[1]):
                result.append(block[:1] + block[2:])
            block = []
            continue
        line = line.removeprefix("|")
        if not line.endswith(r"\|"):
            line = line.removesuffix("|")
        block.append([norm(html.unescape(re.sub(r"<br\s*/?>", " ", c.replace(r"\|", "|"))))
                      for c in re.split(r"(?<!\\)\|", line)])
    return result


def hits(checks):
    values = list(checks)
    return [sum(values), len(values)]


def finance(item, raw, text):
    expected = [[norm(c) for c in row] for row in item["grid"]]
    grids = tables(raw)
    first = grids[0] if grids else []
    scores = {
        "exact_grid": [int(grids == [expected]), 1],
        "first_row": [int(first[:1] == expected[:1]), 1],
        "rows": hits(i < len(first) and first[i] == row for i, row in enumerate(expected)),
        "paragraphs": hits(contains(text, p) for p in item["paragraphs"] if norm(p)),
        "answer_strings": hits(all(contains(text, a) for a in answers) for answers in item["answers"]),
    }
    def matches(i, j):
        return i < len(first) and j < len(first[i]) and first[i][j] == expected[i][j]

    scores["cells"] = hits(matches(i, j) for i, row in enumerate(expected)
                           for j, value in enumerate(row) if value)
    scores["labeled_cells"] = hits(
        matches(i, j) and matches(0, j) and matches(i, 0)
        for i, row in enumerate(expected) for j, value in enumerate(row)
        if i and j and value and row[0] and expected[0][j])
    return scores


MARK = re.compile(r"~~(.+?)~~|<del>(.+?)</del>|<ins>(.+?)</ins>", re.S)


def redline(item, raw, sidecar):
    marked = []

    def live(match):
        deleted, other, inserted = match.groups()
        marked.append(("ins", norm(inserted)) if inserted else ("del", norm(deleted or other)))
        return inserted or ""

    current = norm(MARK.sub(live, raw))
    scores = {}
    for kind in ("ins", "del"):
        expected = [norm(r["text"]) for r in item["revisions"] if r["kind"] == kind]
        actual = [value for tag, value in marked if tag == kind]
        overlap(scores, kind, expected, actual)
    for key, fields in (("changes", ("before", "after")), ("revisions", ("kind", "text", "author"))):
        def records(rows):
            return [tuple(norm(row[f]) for f in fields) for row in rows]

        overlap(scores, key, records(item[key]), records(sidecar.get(key, [])))
    scores["live_edits"] = hits(
        norm(e["left"] + e["after"] + e["right"]) in current
        and (not e["before"] or norm(e["left"] + e["before"] + e["right"]) not in current)
        for e in item["changes"])
    return scores


def overlap(scores, name, expected, actual):
    matched = (Counter(expected) & Counter(actual)).total()
    scores[name + "_recall"] = [matched, len(expected)]
    scores[name + "_precision"] = [matched, len(actual)]


def evaluate(gold, folder):
    results = {}
    totals = defaultdict(Counter)
    for name, item in gold.items():
        path = folder / (name + ".md")
        raw = path.read_text(encoding="utf-8") if path.is_file() else ""
        text = norm(raw)
        track = item["track"]
        if track == "legal":
            groups = [[contains(text, value) for value in group] for group in item["answers"]]
            scores = {"any_span": hits(map(any, groups)), "all_spans": hits(map(all, groups))}
            scores["all_questions_any"] = [int(all(map(any, groups))), 1]
        elif track == "redline":
            extra = folder / (name + ".json")
            sidecar = json.loads(extra.read_bytes()) if extra.is_file() else {}
            scores = redline(item, raw, sidecar)
        else:
            scores = finance(item, raw, text)
        results[name] = scores
        for key, (count, total) in scores.items():
            totals[track][key, 0] += count
            totals[track][key, 1] += total
    summary = {track: {k: [counts[k, 0], counts[k, 1]] for k, i in counts if i == 0}
               for track, counts in totals.items()}
    return dict(summary=summary, documents=results)
