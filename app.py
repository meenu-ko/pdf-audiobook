import re, shutil, subprocess, sys, time
from pathlib import Path
import gradio as gr
import pymupdf

HERE = Path(__file__).resolve().parent
JOBS = HERE / "jobs"

def convert(pdf, first, last):
    if not pdf:
        raise gr.Error("Upload a PDF first.")
    job = JOBS / time.strftime("%Y%m%d-%H%M%S")
    job.mkdir(parents=True)
    book = job / "book.pdf"
    shutil.copy(pdf, book)
    pages = len(pymupdf.open(book))
    first = int(first or 1)
    last = min(int(last or pages), pages)

    yield "Reading the PDF...", None, None
    r = subprocess.run([sys.executable, HERE / "prep.py", book, str(first), str(last)],
                       cwd=job, capture_output=True, text=True)
    if r.returncode:
        raise gr.Error("Couldn't read the PDF: " + r.stderr[-300:])

    p = subprocess.Popen([sys.executable, HERE / "narrate.py"], cwd=job, text=True,
                         stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    for line in p.stdout:
        if re.fullmatch(r"\d+/\d+", line.strip()):
            yield f"Narrating piece {line.strip()}", None, None
    if p.wait():
        raise gr.Error("Narration failed. Check Terminal for details.")

    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", "book.m4b",
                    "-c", "copy", "book.m4a"], cwd=job, check=True)  # for in-page playback
    yield "Done.", str(job / "book.m4a"), str(job / "book.m4b")

CSS = """
.gradio-container {
  --body-background-fill: #000; --background-fill-primary: #000; --background-fill-secondary: #1c1c1e;
  --block-background-fill: #1c1c1e; --block-border-color: #2c2c2e; --block-border-width: 1px;
  --block-label-background-fill: transparent; --block-label-text-color: #8e8e93;
  --body-text-color: #fff; --body-text-color-subdued: #8e8e93;
  --input-background-fill: #2c2c2e; --input-border-color: #3a3a3c;
  --border-color-primary: #2c2c2e; --color-accent: #0a84ff; --block-radius: 16px;
  font-family: -apple-system, "SF Pro Display", "Helvetica Neue", sans-serif !important;
  max-width: 100% !important; padding: 0 6vw !important;
}
body, .gradio-container { background: #000 !important; }
footer { display: none !important; }
.hero { padding: 48px 4px 20px; }
.hero .date { color: #30d158; font-size: 13px; font-weight: 600; letter-spacing: .08em; text-transform: uppercase; }
.hero h1 { color: #fff; font-size: 52px; font-weight: 700; letter-spacing: -.02em; margin: 6px 0 8px; }
.hero h1 span { background: linear-gradient(90deg, #0a84ff, #30d158); -webkit-background-clip: text; color: transparent; }
.hero p { color: #8e8e93; font-size: 19px; margin: 0; }
button.primary { background: linear-gradient(90deg, #0a84ff, #30d158) !important; border: 0 !important;
  color: #fff !important; border-radius: 14px !important; font-weight: 600 !important;
  font-size: 17px !important; padding: 14px !important; }
button.primary:hover { filter: brightness(1.1); }
"""

def hero():
    now = time.localtime()
    part = "morning" if now.tm_hour < 12 else "afternoon" if now.tm_hour < 18 else "evening"
    return (f'<div class="hero"><div class="date">{time.strftime("%A, %B %-d")}</div>'
            f'<h1>Good {part}, <span>Meenu</span>.</h1>'
            f'<p>Hand over a PDF. Get back a narrator.</p></div>')

with gr.Blocks(title="Audiobook", css=CSS,
               js="() => document.body.classList.add('dark')") as app:
    gr.HTML(hero)
    with gr.Row():
        with gr.Column(scale=1):
            pdf = gr.File(label="Your book (PDF)", file_types=[".pdf"], type="filepath")
            with gr.Row():
                first = gr.Number(label="Story starts on page", value=1, precision=0)
                last = gr.Number(label="Ends on page (blank = the end)", precision=0)
            go = gr.Button("Make audiobook", variant="primary")
        with gr.Column(scale=1):
            status = gr.Textbox(label="Status", value="Waiting for a book.", interactive=False)
            player = gr.Audio(label="Listen", type="filepath")
            download = gr.File(label="Take it with you (.m4b, with chapters)")
    go.click(convert, [pdf, first, last], [status, player, download])

app.launch(allowed_paths=[str(JOBS)])
