import re
import pymupdf

doc = pymupdf.open("book.pdf")
FIRST = re.compile(r"(prologue|(chapter\s+)?(1|one|i))\b", re.I)
HEADING = re.compile(r"(prologue|chapter\s+\w+)\b", re.I)

def find_start():
    # 1. built-in bookmarks
    for _, title, page in doc.get_toc():
        if page > 0 and FIRST.match(title.strip()):
            return page - 1
    # 2. search the pages
    for i, page in enumerate(doc):
        lines = [l.strip() for l in page.get_text().splitlines()]
        if sum(bool(HEADING.match(l)) for l in lines) > 2:
            continue  # probably the contents page
        if any(HEADING.match(l) and FIRST.match(l) for l in lines):
            return i
    print("Couldn't find chapter 1, starting at page 1")
    return 0

start = find_start()
print("Starting at PDF page", start + 1)

seen, lines = set(), []
for page in doc.pages(start):
    for line in page.get_text().splitlines():
        line = line.strip()
        if line.isdigit():
            continue
        if re.fullmatch(r"chapter\s+\w+", line, re.I):
            if line.lower() in seen:
                continue
            seen.add(line.lower())
        lines.append(line)

open("book.txt", "w").write("\n".join(lines).replace("-\n", ""))
