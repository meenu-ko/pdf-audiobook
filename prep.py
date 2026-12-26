import json, re, sys
from collections import Counter
import pymupdf

pdf, first, last = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
doc = pymupdf.open(pdf)
pages = [doc[n].get_text("dict")["blocks"] for n in range(first - 1, last)]

sizes = Counter()
for blocks in pages:
    for b in blocks:
        for l in b.get("lines", []):
            for s in l["spans"]:
                sizes[round(s["size"], 1)] += len(s["text"])
body = sizes.most_common(1)[0][0]  # the usual text size

END = re.compile(r'[.!?…"”’)]$')
items = []

def add(kind, text):
    text = re.sub(r"\s+", " ", text).strip()
    if not text:
        return
    prev = items[-1] if items else None
    if prev and prev["kind"] == kind and (
            kind == "epigraph" or (kind == "body" and not END.search(prev["text"]))):
        prev["text"] += " " + text  # same paragraph continues
    else:
        items.append({"kind": kind, "text": text})

def join(lines):
    out = ""
    for t in lines:
        t = t.strip()
        if out.endswith("-") and t[:1].islower():
            out = out[:-1] + t  # word split across lines
        else:
            out += (" " if out else "") + t
    return out

for blocks in pages:
    full = max([l["bbox"][2] - l["bbox"][0] for b in blocks for l in b.get("lines", [])], default=0)
    for b in blocks:
        lines = b.get("lines", [])
        if not lines:
            continue
        texts = ["".join(s["text"] for s in l["spans"]) for l in lines]
        text = join(texts)
        first_span = lines[0]["spans"][0]
        size = round(first_span["size"], 1)
        ital = all(s["flags"] & 2 for l in lines for s in l["spans"])
        if text.strip().isdigit() and size <= body:
            continue  # page number
        if size > body * 1.2:
            word = text.strip()
            add("heading", f"Chapter {word}" if word.isdigit() else word.title())
        elif ital and len(text) < 300:
            add("epigraph", text)
        elif size < body * 0.9 and text.isupper():
            add("attribution", text.title())
        else:
            para = []
            for l, t in zip(lines, texts):
                para.append(t)
                if l["bbox"][2] - l["bbox"][0] < 0.8 * full and END.search(t.strip()):
                    add("body", join(para))  # short last line = paragraph end
                    para = []
            add("body", join(para))

with open("prep.json", "w") as f:
    json.dump(items, f, indent=1)
with open("prep.txt", "w") as f:
    f.write("\n\n".join(f'[{i["kind"]}] {i["text"]}' for i in items))
print(len(items), "pieces,", sum(len(i["text"]) for i in items), "characters")
