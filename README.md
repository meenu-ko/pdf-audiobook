# pdf-audiobook

Hand over a PDF. Get back a narrator.

A small local web page that turns a book PDF into an audiobook (`.m4b`, with chapters) you can play in the browser or send to Apple Books. Everything runs on your machine. No API keys, no accounts, no uploads anywhere.

## How it works

1. **`prep.py`** reads the PDF with PyMuPDF and uses font size, bold and italic to sort text into headings, epigraphs, attributions and paragraphs. It rejoins hyphenated words and sentences split across pages, drops page numbers, and title-cases ALL-CAPS attribution lines so names aren't spelled out letter by letter.
2. **`narrate.py`** reads each piece aloud with [Kokoro](https://github.com/hexgrad/kokoro) (voice `af_heart`), one sentence at a time, with silences tuned by context: longer after headings, shorter after paragraphs. Headings become chapter marks, and ffmpeg packs everything into `book.m4b`.
3. **`app.py`** is the Gradio page that ties it together: upload, pick pages, click, listen, download.

Each finished piece is cached in `cache/`, so an interrupted run picks up where it stopped. Changing the voice, speed or pauses re-renders only what changed.

## Setup

Built and tested on an Apple Silicon Mac with Python 3.12.

```
brew install ffmpeg espeak-ng
python3.12 -m venv .venv
source .venv/bin/activate
pip install kokoro soundfile numpy pymupdf gradio torch
```

## Run

```
source .venv/bin/activate
python app.py
```

Open the page, drop in a PDF, enter the page where the story starts and where it ends, and click **Make audiobook**. Output lands in a timestamped folder under `jobs/`.

You can also run the steps by hand:

```
python prep.py book.pdf START_PAGE END_PAGE
python narrate.py
```

## Speed

Narration runs on the Apple graphics chip (`mps`). Measured on an M5 MacBook Air, that is roughly 13x to 22x real time depending on the text, so a full novel takes somewhere between 30 and 70 minutes. On CPU alone it is about half that speed.

The cache is large (about 1.7 GB per 10 hours of audio). Delete `cache/` once you're happy with a book.

## Tweaking the voice

In `narrate.py`:

| Setting | What it does |
|---|---|
| `GAP` | Pause between sentences (default 0.4s) |
| `SPEED` | Speaking rate, 0.9 to 1.0 sounds natural (default 0.95) |
| `AFTER` | Pause after each kind of piece: heading, epigraph, attribution, body |
| `VOICE` | Any Kokoro voice |

## The page

Black, with a serif greeting and a background of faint typewriter and script text. Click any button and the words smear sideways and redraw. The greeting is hardcoded in `hero()` in `app.py`, so change the name there.

## Known limits

- **You supply the page range.** Auto-detecting chapters didn't generalize across books, so the start and end pages are manual.
- **Tuned on one book.** The heading and epigraph rules were developed against a single PDF. Others may be detected differently.
- **Flat dialogue.** Rules can't change tone for quotes or speakers.
- **ALL-CAPS fixing** covers headings and attributions, not body text.
- **Scanned PDFs** without a text layer won't work. There's no OCR.
- **Prosody is Kokoro's.** Intonation is good, not human. It sometimes misplaces emphasis.

## Ideas

- A prosody model that predicts pauses and emphasis from the text and feeds them to the TTS
- An optional "director" pass that marks speakers and quotes
- Distilling a faster model from Kokoro's output

## Files

| File | Purpose |
|---|---|
| `app.py` | Gradio page |
| `prep.py` | PDF to structured text |
| `narrate.py` | Text to audio, chapters, `.m4b` |
| `peek.py` | Prints each line's font info, for debugging detection |

## Credits

Voice synthesis by [Kokoro-82M](https://huggingface.co/hexgrad/Kokoro-82M). PDF parsing by [PyMuPDF](https://pymupdf.readthedocs.io/). UI by [Gradio](https://www.gradio.app/).

Only use it on books you have the right to convert.
