import sys, pymupdf

doc = pymupdf.open(sys.argv[1])
for n in range(int(sys.argv[2]) - 1, int(sys.argv[3])):
    print(f"--- page {n + 1}")
    for block in doc[n].get_text("dict")["blocks"]:
        for line in block.get("lines", []):
            spans = line["spans"]
            text = "".join(s["text"] for s in spans).strip()
            if text:
                s = spans[0]
                bold = "B" if s["flags"] & 16 else "-"
                ital = "I" if s["flags"] & 2 else "-"
                print(f'{s["size"]:5.1f} {bold}{ital} {s["font"][:18]:18} {text[:50]}')
