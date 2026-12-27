import html
import re
import shutil
import threading
import time
from pathlib import Path

import gradio as gr
import torch
import torchaudio as ta
from chatterbox.tts import ChatterboxTTS

OUT, VOICES = Path("/out"), Path("/voices")
PRESETS = {"Natural": (0.5, 0.5), "Calm": (0.3, 0.5), "Dramatic": (0.8, 0.3)}
device = "cuda" if torch.cuda.is_available() else "cpu"
model = ChatterboxTTS.from_pretrained(device=device)
stop = threading.Event()
pace_seen = []  # seconds per word, for clips made since the start

def split(text, limit=250):
    """Whole sentences, grouped into parts of up to about `limit` characters."""
    parts = []
    for s in re.split(r"(?<=[.!?])\s+|\n+", text.strip()):
        if parts and len(parts[-1]) + len(s) < limit:
            parts[-1] += " " + s
        elif s:
            parts.append(s)
    return parts

def estimate(text):
    n = len(text.split())
    if not n:
        return ""
    words = f"{n} word{'s' * (n > 1)}"
    if not pace_seen:
        return f"<p>{words}. The first clip after a restart is the slowest.</p>"
    s = n * pace_seen[-1]
    t = f"{max(1, round(s / 10)) * 10} seconds" if s < 90 else f"{round(s / 60)} minutes"
    return f"<p>{words}, about {t} to make.</p>"

def speak(text, sample, emotion, pace, progress=gr.Progress()):
    parts = split(text)
    if not parts:
        raise gr.Error("Type what it should say first.")
    if not sample:
        raise gr.Error("Pick a saved voice or add a sample first.")
    stop.clear()
    start = time.time()
    gap = torch.zeros(1, model.sr // 4)
    wavs = []
    for i, p in enumerate(parts):
        progress((i, len(parts)), desc=f"Part {i + 1} of {len(parts)}", unit="parts")
        # the voice only has to be read from the sample once
        wavs += [model.generate(p, audio_prompt_path=None if i else sample,
                                exaggeration=emotion, cfg_weight=pace), gap]
        if stop.is_set():
            gr.Info("Stopped. No clip was saved.")
            return gr.skip()
    out = OUT / f"clip-{time.strftime('%Y%m%d-%H%M%S')}.wav"
    ta.save(str(out), torch.cat(wavs[:-1], 1), model.sr)
    out.with_suffix(".txt").write_text(text.strip())
    pace_seen.append((time.time() - start) / len(text.split()))
    return str(out)

def voices():
    return {p.stem: str(p) for p in sorted(VOICES.iterdir())}

def save_voice(name, sample):
    name = re.sub(r"[^\w -]", "", name).strip()
    if not sample:
        raise gr.Error("Add a sample to save first.")
    if not name:
        raise gr.Error("Give the voice a name first.")
    if name in voices():
        raise gr.Error(f"There is already a voice called {name}.")
    shutil.copy(sample, VOICES / (name + Path(sample).suffix))
    gr.Info(f"Saved {name}.")
    return gr.Dropdown(choices=list(voices()), value=name), ""

def delete_voice(name):
    if name in voices():
        Path(voices()[name]).unlink()
    return gr.Dropdown(choices=list(voices()), value=None), None

def clip_html(p):
    txt = p.with_suffix(".txt")
    said = html.escape(txt.read_text()) if txt.exists() else "No script saved for this one"
    when = time.strftime("%b %-d, %-I:%M %p", time.localtime(p.stat().st_mtime))
    url = f"/gradio_api/file={p}"
    return (f'<div class="clip"><p>{said}</p><audio controls preload="metadata" src="{url}"></audio>'
            f'<span>{when}</span><a href="{url}" download="{p.name}">Download</a></div>')

gr.set_static_paths(["/app/assets"])

with gr.Blocks(title="Monolyric", fill_width=True) as app:
    gr.HTML('<header><img src="/gradio_api/file=/app/assets/logo.svg" width="40" height="40" alt="">'
            "<h1>Monolyric</h1></header>", elem_id="bar", padding=False)
    with gr.Row(elem_id="desk"):
        with gr.Column(elem_id="side", min_width=300, scale=0):
            with gr.Column(elem_classes="card"):
                gr.HTML("<h2>Voice</h2>")
                voice = gr.Dropdown(label="Saved voices", choices=list(voices()), value=None)
                sample = gr.Audio(label="New sample, 10 to 20 seconds", type="filepath",
                                  sources=["microphone", "upload"], elem_id="sample")
                gr.HTML('<p>Browsers block the microphone at this address. To record, open Monolyric at localhost '
                        'on the computer it runs on. Or upload a recording.</p>',
                        elem_id="nomic", padding=False)
                with gr.Row(elem_classes="line"):
                    name = gr.Textbox(show_label=False, placeholder="Name this voice", min_width=120, scale=3)
                    save = gr.Button("Save voice", min_width=110, scale=1)
                remove = gr.Button("Delete the selected voice", elem_classes="quiet")
            with gr.Column(elem_classes="card"):
                gr.HTML("<h2>Delivery</h2>")
                with gr.Row(elem_classes="line"):
                    presets = {k: gr.Button(k, min_width=80) for k in PRESETS}
                emotion = gr.Slider(0.25, 1.5, value=0.5, step=0.05, label="Emotion",
                                    info="0.5 is normal talking. Higher is more dramatic.")
                pace = gr.Slider(0.2, 1.0, value=0.5, step=0.05, label="Pace",
                                 info="Try 0.3 if the sample talks fast.")
        with gr.Column(elem_id="main", min_width=300):
            with gr.Column(elem_id="stage"):
                text = gr.Textbox(label="What should it say?", lines=3, max_lines=14, elem_id="script",
                                  placeholder="Hello and welcome back. Today we are building something new.")
                with gr.Row(elem_id="go"):
                    note = gr.HTML(estimate(""), elem_id="note", padding=False)
                    halt = gr.Button("Stop", min_width=90, scale=0)
                    make = gr.Button("Make the clip", variant="primary", min_width=190, scale=0)
            with gr.Column(elem_classes="card", elem_id="latest"):
                result = gr.Audio(label="Latest clip", interactive=False)

    with gr.Column(elem_id="clips"):
        gr.HTML("<h2>Your clips</h2>")
        deleted = gr.State(0)  # goes up after a delete, which draws the list again

        ticked = gr.State([])  # so ticks are still there after a new clip arrives

        @gr.render(inputs=[deleted, ticked], triggers=[app.load, result.change, deleted.change])
        def history(n, was):
            clips = sorted(OUT.glob("clip-*.wav"), key=lambda p: p.stat().st_mtime, reverse=True)[:20]
            if not clips:
                gr.HTML("<p>Clips you make show up here.</p>")
                return

            def drop(*picked):
                for p, yes in zip(clips, picked):
                    if yes:
                        p.unlink(missing_ok=True)
                        p.with_suffix(".txt").unlink(missing_ok=True)
                return n + 1

            many = gr.Button("Delete ticked clips", elem_classes="quiet", elem_id="many", key="many")
            ticks = []
            for i, p in enumerate(clips):
                with gr.Row(elem_classes="cliprow", key=p.name):
                    ticks.append(gr.Checkbox(p.name in was, label="Tick this clip", container=False, min_width=24, scale=0,
                                             elem_classes="tick"))
                    gr.HTML(clip_html(p))
                    one = gr.Button("Delete", elem_classes="quiet", min_width=70, scale=0)
                one.click(lambda i=i: drop(*(k == i for k in range(len(clips)))), None, deleted,
                          js="() => { if (!confirm('Delete this clip?')) throw 0; }")
            for t in ticks:
                t.input(lambda *on: [p.name for p, yes in zip(clips, on) if yes], ticks, ticked,
                        show_progress="hidden", queue=False)
            many.click(drop, ticks, deleted, js="""(...t) => {
                const n = t.filter(Boolean).length;
                if (!n) { alert('Tick the clips you want to delete first.'); throw 0; }
                if (!confirm(n > 1 ? `Delete these ${n} clips?` : 'Delete this clip?')) throw 0;
                return t.length > 1 ? t : t[0]; }""")

    app.load(lambda: gr.Dropdown(choices=list(voices())), None, voice)
    # without https the browser hides the microphone, so start on upload and say why
    app.load(None, js="""() => { if (!window.isSecureContext) {
        document.querySelector('#nomic').style.display = 'block';
        document.querySelector('#sample [aria-label="Upload file"]')?.click(); } }""")
    text.change(estimate, text, note, show_progress="hidden")
    voice.input(lambda v: voices().get(v), voice, sample)
    save.click(save_voice, [name, sample], [voice, name])
    remove.click(delete_voice, voice, [voice, sample],
                 js="v => { if (!v || !confirm(`Delete the voice ${v}?`)) throw 0; return v; }")
    for k, b in presets.items():
        b.click(lambda v=PRESETS[k]: v, None, [emotion, pace], show_progress="hidden")
    make.click(lambda: None, None, result, show_progress="hidden").then(speak, [text, sample, emotion, pace], result)
    halt.click(lambda: (stop.set(), gr.Info("Stopping after this part."))[0])

app.launch(server_name="0.0.0.0", server_port=7860, allowed_paths=[str(OUT), str(VOICES)],
           css_paths="/app/style.css", footer_links=[],
           favicon_path="/app/assets/icon.png")
