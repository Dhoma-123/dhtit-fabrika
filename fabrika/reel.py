"""Render a silent DHTIT Reel (1080x1920) from a job file.

style "A":  every beat is a full-bleed photo with slow zoom, text over a bottom shadow.
style "AB": beat 1 is a photo hook (as A), the rest are cards on navy.

Usage: python fabrika/reel.py jobs/reels/<name>.json   -> out/reels/<name>-<style>.mp4
"""
import io, json, os, subprocess, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageStat

ROOT = Path(__file__).resolve().parent.parent
W, H, FPS = 1080, 1920, 30
NAVY = (14, 32, 60)
CARD = (24, 52, 94)
BLUE = (31, 93, 166)
LIGHT = (150, 190, 235)
SOFT = (214, 225, 240)
MUTED = (150, 168, 192)
WHITE = (255, 255, 255)
GREEN = (120, 210, 160)
DARK = (6, 14, 28)
FONT = str(ROOT / "assets/fonts/Montserrat.ttf")
CLOSING = "Ndiqni DHTIT për çdo ndryshim që prek biznesin tuaj"
BEAT, HOOK, ENDLEN, TR = 6.0, 4.5, 5.0, 0.45
_fc = {}


def F(size, wght=700):
    k = (size, wght)
    if k not in _fc:
        f = ImageFont.truetype(FONT, size)
        f.set_variation_by_axes([wght])
        _fc[k] = f
    return _fc[k]


def ease(t):
    t = max(0.0, min(1.0, t))
    return 1 - (1 - t) ** 3


def wrap(d, text, f, maxw):
    out, cur = [], ""
    for w in text.split():
        t = (cur + " " + w).strip()
        if d.textlength(t, font=f) <= maxw:
            cur = t
        else:
            out.append(cur)
            cur = w
    out.append(cur)
    return out


def white_logo(width):
    logo = Image.open(ROOT / "assets/logo.png").convert("L")
    a = logo.point(lambda v: min(255, int((255 - v) * 1.25)))
    h = int(logo.size[1] * width / logo.size[0])
    img = Image.new("RGBA", (width, h), WHITE + (0,))
    img.putalpha(a.resize((width, h), Image.LANCZOS))
    return img


LOGO = white_logo(600)
BIGLOGO = white_logo(900)


def with_shadow(layer, radius=8, strength=150):
    out = Image.new("RGBA", layer.size, (0, 0, 0, 0))
    sh = Image.new("RGBA", layer.size, (0, 0, 0, 0))
    sh.putalpha(layer.getchannel("A").point(lambda v: min(strength, v)))
    out.alpha_composite(sh.filter(ImageFilter.GaussianBlur(radius)), (0, 3))
    out.alpha_composite(layer)
    return out


def fade(img, a):
    if a >= 1:
        return img
    img = img.copy()
    img.putalpha(img.getchannel("A").point(lambda v: int(v * a)))
    return img


# ---------------- photos ----------------
def pixabay_by_id(pid):
    import requests
    key = os.environ.get("PIXABAY_KEY") or os.environ["PIXABAY_API_KEY"]
    h = requests.get("https://pixabay.com/api/", params=dict(key=key, id=pid), timeout=30).json()["hits"][0]
    img = requests.get(h["largeImageURL"], timeout=60)
    img.raise_for_status()
    return Image.open(io.BytesIO(img.content)).convert("RGB")


def vgrad(y0, y1, a1, a0=0):
    m = Image.new("L", (1, H), 0)
    for y in range(H):
        t = 0 if y < y0 else 1 if y > y1 else (y - y0) / (y1 - y0)
        t = t * t * (3 - 2 * t)
        m.putpixel((0, y), int(a0 + (a1 - a0) * t))
    return m.resize((W, H))


SHADE_BOTTOM = vgrad(int(H * 0.38), int(H * 0.80), 232)
SHADE_TOP = vgrad(0, 420, 0, 160)


def prep_photo(img, zoom=1.10):
    """Cover-crop to 9:16 at zoom size; returns the enlarged canvas for slow-zoom cropping."""
    tw, th = int(W * zoom), int(H * zoom)
    r = max(tw / img.width, th / img.height)
    img = img.resize((int(img.width * r + 1), int(img.height * r + 1)), Image.LANCZOS)
    x, y = (img.width - tw) // 2, (img.height - th) // 3
    return img.crop((x, y, x + tw, y + th))


def shade(frame_rgb):
    base = frame_rgb.convert("RGBA")
    dark = Image.new("RGBA", (W, H), DARK + (255,))
    base = Image.composite(dark, base, SHADE_BOTTOM)
    base = Image.composite(dark, base, SHADE_TOP)
    lum = ImageStat.Stat(base.crop((0, int(H * 0.55), W, int(H * 0.82))).convert("L")).mean[0]
    if lum > 50:
        base = Image.composite(dark, base, vgrad(int(H * 0.45), int(H * 0.62), min(170, int((lum - 50) * 3))))
    return base


def zoom_frame(canvas, p):
    """p in [0,1]: zoom from full canvas (wide) toward the center (tight)."""
    z = 1 + 0.08 * p
    cw, ch = int(canvas.width / z), int(canvas.height / z)
    x, y = (canvas.width - cw) // 2, (canvas.height - ch) // 3
    return canvas.crop((x, y, x + cw, y + ch)).resize((W, H), Image.BILINEAR)


# ---------------- layers ----------------
def header(t, segs):
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    lay.alpha_composite(with_shadow(LOGO) if True else LOGO, (80, 150))
    d = ImageDraw.Draw(lay)
    gap = 12
    sw = (920 - gap * (len(segs) - 1)) / len(segs)
    for i, (a, b) in enumerate(segs):
        x = 80 + i * (sw + gap)
        d.rounded_rectangle([x, 330, x + sw, 338], radius=4, fill=(255, 255, 255, 90))
        p = max(0, min(1, (t - a) / (b - a)))
        if p > 0:
            d.rounded_rectangle([x, 330, x + sw * p, 338], radius=4, fill=WHITE)
    return lay


def text_block(beat, bottom=1520):
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    big = wrap(d, beat["big"], F(78, 800), W - 160)
    small = wrap(d, beat.get("small", ""), F(42, 500), W - 160) if beat.get("small") else []
    hgt = len(big) * 94 + (24 + len(small) * 56 if small else 0)
    y = bottom - hgt
    if beat.get("tag"):
        tag = beat["tag"].upper()
        tw = d.textlength(tag, font=F(34, 700))
        d.rounded_rectangle([80, y - 96, 80 + tw + 44, y - 34], radius=10, fill=BLUE)
        d.text((102, y - 86), tag, font=F(34, 700), fill=WHITE)
    for ln in big:
        d.text((80, y), ln, font=F(78, 800), fill=WHITE)
        y += 94
    y += 24
    for ln in small:
        d.text((80, y), ln, font=F(42, 500), fill=SOFT)
        y += 56
    return with_shadow(lay)


def card(c):
    cw, pad = 920, 60
    tmp = Image.new("RGBA", (cw, 1400), (0, 0, 0, 0))
    d = ImageDraw.Draw(tmp)
    y = pad
    d.text((pad, y), c["tag"].upper(), font=F(34, 700), fill=LIGHT)
    y += 76
    if c.get("number"):
        d.text((pad - 6, y), c["number"], font=F(170, 800), fill=GREEN if c.get("down") else WHITE)
        y += 214
    for ln in c.get("lines", []):
        for l in wrap(d, ln, F(52, 700), cw - 2 * pad):
            d.text((pad, y), l, font=F(52, 700), fill=WHITE)
            y += 66
        y += 14
    if c.get("note"):
        y += 10
        for l in wrap(d, c["note"], F(38, 500), cw - 2 * pad):
            d.text((pad, y), l, font=F(38, 500), fill=SOFT)
            y += 52
    h = y + pad
    out = Image.new("RGBA", (cw, h), (0, 0, 0, 0))
    od = ImageDraw.Draw(out)
    od.rounded_rectangle([0, 0, cw - 1, h - 1], radius=32, fill=CARD + (255,))
    od.rectangle([0, 40, 10, h - 40], fill=BLUE + (255,))
    out.alpha_composite(tmp.crop((0, 0, cw, h)))
    return out


def end_layer(source):
    lay = Image.new("RGBA", (W, H), NAVY + (255,))
    lay.alpha_composite(BIGLOGO, ((W - BIGLOGO.width) // 2, 700))
    d = ImageDraw.Draw(lay)
    y = 700 + BIGLOGO.height + 90
    for l in wrap(d, CLOSING, F(52, 700), 860):
        d.text(((W - d.textlength(l, font=F(52, 700))) / 2, y), l, font=F(52, 700), fill=WHITE)
        y += 68
    y += 60
    for l in wrap(d, "Burimi: " + source, F(32, 500), 900):  # long sources wrap instead of running off the card
        d.text(((W - d.textlength(l, font=F(32, 500))) / 2, y), l, font=F(32, 500), fill=MUTED)
        y += 44
    return lay


# ---------------- voice + music ----------------
GEMINI_MODEL = "gemini-3.8-flash-tts"
VOICE = "Despina"
VOICE_STYLE = ("Read in standard Albanian, calm, clear and professional, like a presenter of business news "
               "on a serious channel. Normal pace, warm but not excited. Read the text exactly as written, word for word: "
               "never replace a word with a synonym or another form (for example 'Ndiqni' stays 'Ndiqni', never 'Ndiqni' -> 'Ndjekni'). "
               "Pronounce numbers exactly as written.")
MUSIC = ROOT / "fabrika/music"


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError(' '.join(cmd[:3]) + ' ... failed:\n' + r.stderr[-1500:])


def duration(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
                         capture_output=True, text=True).stdout
    return float(out.strip())


def gemini_tts(text, out_wav):
    import base64, time, requests
    key = os.environ["GEMINI_API_KEY"]
    bodies = [
        {"contents": [{"role": "user", "parts": [{"text": text, "speech_metadata": {"style": VOICE_STYLE}}]}],
         "generationConfig": {"responseModalities": ["AUDIO"], "speechConfig": {"voiceConfig": {"voice": VOICE}}}},
        {"contents": [{"role": "user", "parts": [{"text": f"{VOICE_STYLE}\n{text}"}]}],
         "generationConfig": {"responseModalities": ["AUDIO"],
                              "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": VOICE}}}}},
    ]
    last = ""
    for attempt in range(3):
        for body in bodies:
            r = requests.post(f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent",
                              headers={"x-goog-api-key": key}, json=body, timeout=180)
            if r.status_code == 200:
                part = r.json()["candidates"][0]["content"]["parts"][0]["inlineData"]
                raw = base64.b64decode(part["data"])
                src = out_wav.with_suffix(".raw")
                src.write_bytes(raw)
                inp = ["-i", str(src)] if raw[:4] == b"RIFF" else ["-f", "s16le", "-ar", "24000", "-ac", "1", "-i", str(src)]
                # trim leading/trailing silence so beats start on the voice
                run(["ffmpeg", "-y", *inp, "-af",
                     "silenceremove=start_periods=1:start_threshold=-45dB,areverse,"
                     "silenceremove=start_periods=1:start_threshold=-45dB,areverse",
                     "-ar", "44100", "-ac", "1", str(out_wav)])
                return
            last = f"{r.status_code} {r.text[:200]}"
            if r.status_code == 429:
                break
        time.sleep(65)
    raise RuntimeError("gemini tts failed: " + last)


# ---------------- timeline ----------------
LEAD, TAIL = 0.35, 0.55   # silence before / after the voice in each beat


def build(job, style, durs):
    beats = job["beats"]
    photos = [prep_photo(pixabay_by_id(b["photo"])) if (style == "A" or i == 0) else None
              for i, b in enumerate(beats)]
    segs, t = [], 0.0
    for d in durs[:-1]:
        segs.append((t, t + d))
        t += d
    end = (t, t + durs[-1])
    cards = [card(c) for c in job.get("cards", [])]
    text_layers = [text_block(b) for b in beats]
    endl = end_layer(job["source_short"])

    def scene_bg(i, tt):
        a, b = segs[i]
        if style == "A" or i == 0:
            return shade(zoom_frame(photos[i], (tt - a) / (b - a)))
        return Image.new("RGBA", (W, H), NAVY + (255,))

    def frame(tt):
        if tt >= end[0]:
            a = ease((tt - end[0]) / TR)
            return Image.blend(scene_bg(len(beats) - 1, end[0]), endl, a).convert("RGB")
        i = next(k for k, (a, b) in enumerate(segs) if a <= tt < b)
        a, b = segs[i]
        bg = scene_bg(i, tt)
        if i > 0 and tt - a < TR:
            bg = Image.blend(scene_bg(i - 1, a), bg, ease((tt - a) / TR))
        ain = ease((tt - a - 0.1) / TR)
        aout = ease((b - tt) / 0.3) if i < len(beats) - 1 else ease((end[0] + TR - tt) / TR)
        al = max(0.0, min(ain, aout))
        dy = int((1 - ain) * 70)
        if style == "AB" and i > 0:
            c = cards[i - 1]
            bg.alpha_composite(fade(c, al), (80, 1000 - c.height // 2 + dy))
        else:
            bg.alpha_composite(fade(text_layers[i], al), (0, dy))
        bg.alpha_composite(header(tt, segs))
        return bg.convert("RGB")

    return frame, end[1]


def voice_track(job, tmp):
    """One TTS clip per beat (+ closing line). Returns clip paths and beat durations."""
    lines = [b["say"] for b in job["beats"]] + [job.get("closing_say", "")]
    clips, durs = [], []
    for k, text in enumerate(lines):
        if not text:
            clips.append(None)
            durs.append(ENDLEN)
            continue
        wav = tmp / f"v{k}.wav"
        gemini_tts(text, wav)
        clips.append(wav)
        d = LEAD + duration(wav) + TAIL
        durs.append(max(d, HOOK if k == 0 else 3.0))
    return clips, durs


def check_voice(job, clips):
    """Transcribe each clip and compare with the script (word overlap)."""
    import re
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        return None
    model = WhisperModel("small", device="cpu", compute_type="int8")
    norm = lambda s: re.findall(r"[a-zçë]+", s.lower())
    report = []
    lines = [b["say"] for b in job["beats"]] + [job.get("closing_say", "")]
    for text, clip in zip(lines, clips):
        if not clip:
            continue
        segs, _ = model.transcribe(str(clip), language="sq")
        heard = " ".join(s.text for s in segs)
        a, b = norm(text), norm(heard)
        overlap = len(set(a) & set(b)) / max(1, len(set(a)))
        report.append({"script": text, "heard": heard.strip(), "word_match": round(overlap, 2)})
    return report


def render(job, style, out, clips, durs):
    frame, total = build(job, style, durs)
    out.parent.mkdir(parents=True, exist_ok=True)
    silent = out.with_suffix(".silent.mp4")
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                          "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast",
                          "-crf", "20", "-pix_fmt", "yuv420p", str(silent)], stdin=subprocess.PIPE)
    for k in range(int(total * FPS)):
        p.stdin.write(frame(k / FPS).tobytes())
    p.stdin.close()
    p.wait()
    # voice: each clip placed at its beat start + LEAD
    starts, t = [], 0.0
    for d in durs:
        starts.append(t + LEAD)
        t += d
    inputs, parts, labels = [], [], []
    for k, (clip, st) in enumerate(zip(clips, starts)):
        if clip:
            inputs += ["-i", str(clip)]
            n = len(labels) + 1
            parts.append(f"[{n}:a]adelay={int(st * 1000)}|{int(st * 1000)},aresample=44100[a{n}]")
            labels.append(f"[a{n}]")
    music = MUSIC / job.get("music", "uplifting-1.mp3")
    mi = len(labels) + 1
    flt = (";".join(parts) + f";{''.join(labels)}amix=inputs={len(labels)}:normalize=0,apad,atrim=0:{total},"
           f"loudnorm=I=-16:TP=-2,asplit=2[vo][sc];"
           f"[{mi}:a]atrim=0:{total},volume=0.10,afade=t=out:st={total - 2}:d=2[m];"
           f"[m][sc]sidechaincompress=threshold=0.02:ratio=6:attack=20:release=400[md];"
           f"[vo][md]amix=inputs=2:normalize=0:duration=first,loudnorm=I=-14:TP=-1.5:LRA=11[out]")
    run(["ffmpeg", "-y", "-f", "lavfi", "-i", f"anullsrc=r=44100:cl=stereo:d={total}", *inputs,
         "-stream_loop", "-1", "-i", str(music), "-filter_complex", flt, "-map", "[out]",
         "-ac", "2", "-ar", "44100", str(out.with_suffix(".m4a"))])
    run(["ffmpeg", "-y", "-i", str(silent), "-i", str(out.with_suffix(".m4a")), "-map", "0:v", "-map", "1:a",
         "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", str(out)])
    silent.unlink()
    out.with_suffix(".m4a").unlink()


def main(path):
    import tempfile
    job = json.loads(Path(path).read_text(encoding="utf-8"))
    stem = Path(path).stem
    tmp = Path(tempfile.mkdtemp())
    clips, durs = voice_track(job, tmp)
    for style in job.get("styles", ["A"]):
        out = ROOT / "out/reels" / f"{stem}-{style}.mp4"
        render(job, style, out, clips, durs)
        print("rendered", out, round(sum(durs), 1), "s")
    # the voice check runs separately (fabrika/voicecheck.py) on the finished video

if __name__ == "__main__":
    main(sys.argv[1])
