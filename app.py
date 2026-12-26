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
  --font: "Iowan Old Style", "Times New Roman", Times, serif; font-family: "Iowan Old Style", "Times New Roman", Times, serif !important;
  max-width: 100% !important; padding: 0 6vw !important;
}
html, body { background: #000 !important; }
.gradio-container, gradio-app { background: transparent !important; position: relative; z-index: 1; }
.gradio-container button, .gradio-container input, .gradio-container textarea,
.gradio-container label, .gradio-container span { font-family: inherit; }
footer { display: none !important; }
.hero { padding: 48px 4px 20px; text-align: center; }
.hero .date { font-family: ui-monospace, Menlo, monospace; color: #30d158; font-size: 13px; font-weight: 600; letter-spacing: .08em; text-transform: uppercase; }
.hero h1 { color: #fff; font-size: 52px; font-weight: 700; letter-spacing: -.02em; margin: 6px 0 8px; }
.hero h1 span { background: linear-gradient(90deg, #0a84ff, #30d158); -webkit-background-clip: text; color: transparent; }
.hero p { color: #8e8e93; font-size: 19px; margin: 0; }
.hero .orn { color: #30d158; opacity: .35; font: 12px/1 ui-monospace, Menlo, monospace;
  letter-spacing: .05em; margin-top: 18px; white-space: pre; }
button.primary { background: linear-gradient(90deg, #0a84ff, #30d158) !important; border: 0 !important;
  color: #fff !important; border-radius: 14px !important; font-weight: 600 !important;
  font-size: 17px !important; padding: 14px !important; }
button.primary:hover { filter: brightness(1.1); }
button.primary.flick { animation: flick .32s steps(4); }
@keyframes flick {
  0%, 100% { box-shadow: 0 0 0 transparent; }
  35% { box-shadow: 0 0 16px #0a84ffaa; transform: translateX(-1px); }
  70% { box-shadow: 0 0 16px #30d158aa; transform: translateX(1px); }
}
.vine { position: fixed; top: 0; left: 0; width: 100vw; height: 100vh; z-index: 0;
  pointer-events: none; opacity: .07; animation: breathe 9s ease-in-out infinite; }
@keyframes breathe { 50% { opacity: .04; } }
.words { position: fixed; top: 0; left: 0; width: 100vw; height: 100vh; z-index: 0;
  pointer-events: none; animation: fadein 3s ease both; }
@keyframes fadein { from { opacity: 0; } to { opacity: .35; } }
@media (max-width: 1000px) { .vine, .words { display: none; } }
"""

JS = r"""() => {
  document.body.classList.add('dark');
  if (document.querySelector('.vine')) return;

  // filigree + words
  const still = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const mkc = cls => { const c = document.createElement('canvas'); c.className = cls;
                       document.body.appendChild(c); return c; };
  const cv = mkc('vine'), tv = mkc('words');
  const ctx = cv.getContext('2d'), tx = tv.getContext('2d');
  const S = 3;                      // px between dots
  let wseed = 0, pts = [], m = 0, seed = 11, GW = 0, GH = 0, dp = 1;
  const rnd = () => (seed = seed * 16807 % 2147483647) / 2147483647;
  const dot = (x, y) => { x = Math.round(x); y = Math.round(y);
    if (x >= 0 && y >= 0 && x < GW && y < GH) pts.push(x, y); };
  const thick = (x, y, a, w) => { for (let j = 0; j < w; j++) {
    const o = (j - (w - 1) / 2) * 1.5; dot(x - Math.sin(a) * o, y + Math.cos(a) * o); } };

  // tightening spiral that ends a tendril, finished with a small bead
  function spiral(x, y, a, r, dir, w) {
    for (let i = 0; r > 2.2 && i < 300; i++) {
      a += dir * 1.1 / r; r *= 0.97;
      x += Math.cos(a) * 1.1; y += Math.sin(a) * 1.1;
      thick(x, y, a, w);
    }
    for (let t = 0; t < 6.3; t += 0.9) dot(x + Math.cos(t) * 1.6, y + Math.sin(t) * 1.6);
  }
  // S-curved stem that throws off tendrils, each ending in a spiral
  function stem(x, y, a, len, bend, d, w, dir) {
    const n = Math.floor(len / 1.1);
    for (let i = 0; i < n; i++) {
      const f = i / n;
      a += bend * Math.sin(f * Math.PI * 1.6) * 0.035;
      x += Math.cos(a) * 1.1; y += Math.sin(a) * 1.1;
      thick(x, y, a, w);
      if (d < 2 && i > 10 && i % 17 === 0 && f < 0.85) {
        const sd = ((i / 17) | 0) % 2 ? 1 : -1;
        stem(x, y, a + sd * 0.9, len * (0.34 + rnd() * 0.1), sd * 0.8, d + 1, Math.max(1, w - 1), -sd);
      }
    }
    spiral(x, y, a, d === 0 ? 16 : d === 1 ? 9 : 6, dir, w);
  }
  // double-line vine along an edge with the odd curl
  function edge(horiz, n) {
    for (let t = 0; t < n; t++) {
      const w = 6 + 2.5 * Math.sin(t * 0.09);
      for (let j = -1; j <= 1; j += 2) horiz ? dot(t, w + j * 1.1) : dot(w + j * 1.1, t);
      if (t > 140 && t % 120 === 70) {
        const sd = ((t / 120) | 0) % 2 ? 1 : -1;
        stem(horiz ? t : w, horiz ? w : t, horiz ? Math.PI / 2 : 0, 14, sd * 0.6, 2, 1, -sd);
      }
    }
  }

  // words
  const TYPE = '"American Typewriter", "Courier New", Courier, monospace';
  const SCRIPT = '"Snell Roundhand", "Apple Chancery", "Zapfino", cursive';
  const LINES = ['say it again, slower', 'between the lines', 'not yet, not quite',
    'read it aloud', 'in the margins', 'a voice, a page', 'turn the page', 'listen closely',
    'chapter, then silence', 'and then', 'footnote', 'once more, from the top', 'the end, almost'];
  function block(font, x, y, rot, size, n, alpha, tight, sd) {
    seed = sd + wseed * 7919;
    tx.save(); tx.translate(x, y); tx.rotate(rot); tx.font = size + 'px ' + font;
    let yy = 0;
    for (let i = 0; i < n; i++) {
      const t = LINES[Math.floor(rnd() * LINES.length)];
      const dx = (rnd() - 0.5) * size * 3;
      yy += size * (tight ? 0.45 + rnd() * 0.9 : 1.1 + rnd() * 0.3);
      tx.fillStyle = 'rgba(255,255,255,' + (alpha * (0.35 + rnd() * 0.65)) + ')';
      tx.fillText(t, dx, yy);
      if (rnd() < 0.45) tx.fillText(t, dx + (rnd() - 0.5) * size, yy + size * 0.3);  // echo
    }
    tx.restore();
  }
  function drawWords() {
    tx.setTransform(dp, 0, 0, dp, 0, 0);
    tx.clearRect(0, 0, innerWidth, innerHeight);
    const W = innerWidth, H = innerHeight;
    block(TYPE, 16, H * 0.8, -Math.PI / 2, 11, 3, 0.8, true, 3);       // left margin, reads upward
    block(TYPE, W - 14, H * 0.2, Math.PI / 2, 11, 3, 0.8, true, 5);    // right margin, reads downward
    block(TYPE, 26, H - 150, 0, 13, 7, 0.75, true, 9);                 // bottom-left pile
    block(SCRIPT, W - 260, 60, -0.05, 18, 4, 0.8, false, 13);          // top-right script
    block(SCRIPT, W - 140, 250, Math.PI - 0.05, 18, 4, 0.4, false, 13); // its upside-down ghost
    block(SCRIPT, 34, 190, -0.08, 15, 3, 0.45, false, 21);             // behind top-left flourish
    block(SCRIPT, W - 330, H - 170, Math.PI - 0.08, 15, 3, 0.45, false, 21);
  }
  let busy = false;
  function burst() {
    if (busy) return;
    if (still) { wseed++; drawWords(); return; }
    busy = true; let n = 0;
    const t = setInterval(() => {
      if (++n < 6) {
        for (let i = 0; i < 5; i++) {
          const sy = Math.random() * innerHeight, h = 6 + Math.random() * 40, dx = (Math.random() - 0.5) * 70;
          tx.drawImage(tv, 0, sy * dp, tv.width, h * dp, dx, sy, innerWidth, h);
        }
      } else { clearInterval(t); wseed++; drawWords(); busy = false; }
    }, 60);
  }

  function build() {
    dp = devicePixelRatio || 1;
    for (const c of [cv, tv]) { c.width = innerWidth * dp; c.height = innerHeight * dp; }
    ctx.setTransform(dp, 0, 0, dp, 0, 0);
    GW = Math.ceil(innerWidth / S); GH = Math.ceil(innerHeight / S);
    seed = 11; pts = [];
    stem(8, 8, 0.2, 125, 1.0, 0, 3, 1);
    stem(8, 8, 1.35, 150, -1.0, 0, 3, -1);
    stem(8, 8, 0.78, 95, 1.2, 0, 3, 1);
    edge(true, GW); edge(false, GH);
    m = pts.length;
    for (let i = 0; i < m; i += 2) pts.push(GW - 1 - pts[i], GH - 1 - pts[i + 1]);
    drawWords();
  }
  function paint(k) {
    ctx.clearRect(0, 0, innerWidth, innerHeight);
    ctx.fillStyle = '#fff';
    for (let i = 0; i < k; i += 2) {
      ctx.fillRect(pts[i] * S, pts[i + 1] * S, 1.6, 1.6);
      ctx.fillRect(pts[m + i] * S, pts[m + i + 1] * S, 1.6, 1.6);
    }
  }
  let k = 0;
  function grow() { k = Math.min(m, k + m / 160); paint(Math.floor(k / 2) * 2);
                    if (k < m) requestAnimationFrame(grow); }
  build();
  still ? paint(m) : grow();
  document.addEventListener('click', e => { if (e.target.closest && e.target.closest('button')) burst(); });
  let rt;
  addEventListener('resize', () => { clearTimeout(rt); rt = setTimeout(() => { build(); k = m; paint(m); }, 150); });

  // glitch buttons
  const G = '▒░/\\#%<>~|';
  document.addEventListener('mouseover', e => {
    const b = e.target.closest && e.target.closest('button.primary');
    if (!b || b.dataset.g) return;
    const orig = b.textContent;
    b.dataset.g = '1';
    b.classList.add('flick');
    let n = 0;
    const t = setInterval(() => {
      n++;
      const keep = Math.floor(orig.length * n / 10);
      b.textContent = [...orig].map((ch, i) =>
        (ch === ' ' || i < keep) ? ch : G[Math.floor(Math.random() * G.length)]).join('');
      if (n >= 10) {
        clearInterval(t);
        b.textContent = orig;
        b.classList.remove('flick');
        delete b.dataset.g;
      }
    }, 32);
  });
}"""

def hero():
    now = time.localtime()
    part = "morning" if now.tm_hour < 12 else "afternoon" if now.tm_hour < 18 else "evening"
    return (f'<div class="hero"><div class="date">{time.strftime("%A, %B %-d")}</div>'
            f'<h1>Good {part}, <span>Meenu</span>.</h1>'
            f'<p>Hand over a PDF. Get back a narrator.</p>'
            f'<div class="orn">~ ~ ~ ~ ~ ~ ~ ~ [ = | = ] ~ ~ ~ ~ ~ ~ ~ ~</div></div>')

with gr.Blocks(title="Audiobook", css=CSS, js=JS) as app:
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
