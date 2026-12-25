#!/usr/bin/env python3
"""Check that every quote in quotes.json is in its file word for word. Prints the page for PDFs."""
import html, json, re, shutil, subprocess, sys


def pages(path):
    if path.lower().endswith(".pdf"):
        if shutil.which("pdftotext"):
            return subprocess.run(["pdftotext", "-layout", path, "-"], capture_output=True, text=True, check=True).stdout.split("\f")
        try:
            from pypdf import PdfReader
        except ImportError:
            sys.exit("Cannot read PDFs here: neither pdftotext nor pypdf is installed. Run: python3 -m pip install pypdf. If that fails, check the quotes by hand and say so.")
        return [p.extract_text() or "" for p in PdfReader(path).pages]
    text = open(path, encoding="utf-8", errors="replace").read()
    if path.lower().endswith((".htm", ".html")):
        text = html.unescape(re.sub(r"<[^>]+>", " ", text))
    return [text]


def norm(s):
    s = s.translate(str.maketrans({"\u2019": "'", "\u2018": "'", "\u201c": '"', "\u201d": '"', "\u2013": "-", "\u2014": "-"}))
    return re.sub(r"\s+", "", s).lower()


cache, missing = {}, 0
for q in json.load(open(sys.argv[1])):
    f = q["file"]
    if f not in cache:
        cache[f] = [norm(p) for p in pages(f)]
    want = norm(q["quote"])
    hit = next((i for i, p in enumerate(cache[f], 1) if want and want in p), None)
    if hit is None and want and want in "".join(cache[f]):
        hit = "across two pages"
    missing += hit is None
    where = "" if len(cache[f]) == 1 else f" (page {hit})"
    print(("NOT FOUND  " if hit is None else "ok         ") + q["quote"][:80] + ("" if hit is None else where))
print(f"{missing} not found" + (". A footnote number or table line inside a true sentence also breaks a match: try a shorter part." if missing else ""))
sys.exit(1 if missing else 0)
