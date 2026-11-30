#!/usr/bin/env python3
"""Check that two writer briefs share one skeleton (ai-assisted-blog-post, Step 3c).

    python3 .claude/skills/ai-assisted-blog-post/scripts/check-brief.py brief-en.md brief-id.md

The briefs are written in their own languages, so their sentences differ by design. What
must match is the skeleton: the same `## S<n>` sections in the same order, and the same
request (R<n>), evidence (D<n>) and feature (F<n>) IDs. A missing or extra ID means one
writer covers a point the other skips, which is how a pair drifts off topic.

It also reads the Indonesian brief (the second file, or any file whose name contains
"-id") for English notes: a line with two or more English function words outside italics,
code, links and quotation marks is a REVIEW, because the writer copies the brief's phrases.

Prints ERROR / REVIEW lines and exits 1 on any ERROR.
"""
import re
import sys

SECTION = re.compile(r"^##\s+(S\d+)\b")
ID = re.compile(r"(?<![\w/#-])([RDF]\d{1,2})(?![\w-])")
EN_WORDS = {
    "the", "of", "and", "to", "is", "are", "with", "for", "that", "this", "at", "on", "it",
    "be", "by", "from", "which", "but", "not", "as", "was", "were", "has", "have", "its",
    "their", "they", "you", "your", "an", "or", "if", "into", "than", "then", "should",
}


def skeleton(path):
    sections, ids = [], set()
    with open(path, encoding="utf-8") as f:
        for line in f:
            m = SECTION.match(line)
            if m:
                sections.append(m.group(1))
            ids.update(ID.findall(line))
    return sections, ids


def english_lines(path):
    out = []
    with open(path, encoding="utf-8") as f:
        for n, line in enumerate(f, 1):
            t = re.sub(r"`[^`]*`", " ", line)
            t = re.sub(r"\]\([^)]*\)|https?://\S+", " ", t)
            t = re.sub(r"\*[^*\n]+\*|_[^_\n]+_", " ", t)       # italics: kept English terms
            t = re.sub(r"\"[^\"\n]*\"|“[^”\n]*”", " ", t)       # quotations from sources
            hits = [w for w in re.findall(r"[A-Za-z']+", t) if w.lower() in EN_WORDS]
            if len(hits) >= 2:
                out.append((n, line.strip(), hits))
    return out


def main():
    if len(sys.argv) != 3:
        print(__doc__)
        return 2
    a, b = sys.argv[1], sys.argv[2]
    (sa, ia), (sb, ib) = skeleton(a), skeleton(b)
    errors = reviews = 0
    if not sa or not sb:
        print(f"ERROR  no '## S<n>' sections in {a if not sa else b}")
        errors += 1
    if sa != sb:
        print(f"ERROR  sections differ: {a}: {' '.join(sa)} | {b}: {' '.join(sb)}")
        errors += 1
    for i in sorted(ia - ib, key=lambda x: (x[0], int(x[1:]))):
        print(f"ERROR  {i} is in {a} but not in {b}")
        errors += 1
    for i in sorted(ib - ia, key=lambda x: (x[0], int(x[1:]))):
        print(f"ERROR  {i} is in {b} but not in {a}")
        errors += 1
    id_brief = b if "-id" in b or "-en" in a else (a if "-id" in a else b)
    for n, line, hits in english_lines(id_brief):
        print(f"REVIEW {id_brief}:{n}  English note? ({', '.join(hits)}): {line[:140]}")
        reviews += 1
    print(f"\n{len(sa)} sections, {len(ia | ib)} IDs; {errors} error(s), {reviews} to review.")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
