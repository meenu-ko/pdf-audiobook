import pymupdf

doc = pymupdf.open("book.pdf")
text = "\n".join(page.get_text() for page in doc)
open("book.txt", "w").write(text)
print(len(doc), "pages,", len(text), "characters")
