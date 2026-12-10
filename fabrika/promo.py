"""Render SILENT training-promo videos (1080x1920, music only, no voice, no Gemini quota).

Job: jobs/promo/<name>.json
  {"models": ["P1","P2","P3"], "music": "piano-2.mp3",
   "title": "...", "dates": "...", "cta": "...", "cta_small": "...",
   "contact": "...", "hook": {"photo": id, "big": "...", "small": "..."},
   "facts": [{"photo": id, "q": "...", "a": "..."}, ...],
   "end_photo": id}
Optional voice: hook.say, facts[].say, closing_say -> Despina voice (Gemini quota) + voice check.
Output: out/promo/<name>-<model>.mp4 (+ <name>-voicecheck.json)

P1  full photo + bottom shadow (like the news), sky-blue number and TRAJNIM tag
P2  photo on top, blue panel with the text below
P3  full photo + white card with navy text
"""
import io, json, os, subprocess, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
W, H, FPS = 1080, 1920, 30
NAVY = (14, 32, 60); BLUE = (31, 93, 166); SKY = (98, 178, 238); WHITE = (255, 255, 255)
SOFT = (220, 232, 246); DARK = (6, 14, 28); INK = (18, 30, 52); GREY = (78, 92, 116)
FONT = str(ROOT / "assets/fonts/Montserrat.ttf")
HOOK, FACT, END, TR = 3.5, 6.2, 5.0, 0.45
_fc = {}


def F(size, w=700):
    k = (size, w)
    if k not in _fc:
        f = ImageFont.truetype(FONT, size); f.set_variation_by_axes([w]); _fc[k] = f
    return _fc[k]


def ease(t):
    t = max(0.0, min(1.0, t)); return 1 - (1 - t) ** 3


def wrap(d, text, f, maxw):
    out, cur = [], ""
    for w in text.split():
        t = (cur + " " + w).strip()
        if d.textlength(t, font=f) <= maxw: cur = t
        else: out.append(cur); cur = w
    out.append(cur); return out


def logo(width, color=WHITE):
    lg = Image.open(ROOT / "assets/logo.png").convert("L")
    a = lg.point(lambda v: min(255, int((255 - v) * 1.25)))
    h = int(lg.size[1] * width / lg.size[0])
    img = Image.new("RGBA", (width, h), color + (0,)); img.putalpha(a.resize((width, h), Image.LANCZOS)); return img


def with_shadow(layer, radius=8, strength=150):
    out = Image.new("RGBA", layer.size, (0, 0, 0, 0))
    sh = Image.new("RGBA", layer.size, (0, 0, 0, 0))
    sh.putalpha(layer.getchannel("A").point(lambda v: min(strength, v)))
    out.alpha_composite(sh.filter(ImageFilter.GaussianBlur(radius)), (0, 3)); out.alpha_composite(layer)
    return out


def photo(pid, cache):
    if pid in cache: return cache[pid]
    import requests
    key = os.environ.get("PIXABAY_KEY") or os.environ["PIXABAY_API_KEY"]
    import time
    for attempt in range(6):
        q = requests.get("https://pixabay.com/api/", params=dict(key=key, id=pid), timeout=30)
        if q.status_code != 429: break
        time.sleep(30)
    h = q.json()["hits"][0]
    for attempt in range(6):   # Pixabay rate limit (429): wait and retry
        r = requests.get(h["largeImageURL"], timeout=60)
        if r.status_code != 429: break
        time.sleep(30)
    r.raise_for_status()
    cache[pid] = Image.open(io.BytesIO(r.content)).convert("RGB")
    return cache[pid]


def canvas(img, w, h, zoom=1.10):
    tw, th = int(w * zoom), int(h * zoom)
    r = max(tw / img.width, th / img.height)
    img = img.resize((int(img.width * r + 1), int(img.height * r + 1)), Image.LANCZOS)
    x, y = (img.width - tw) // 2, (img.height - th) // 3
    return img.crop((x, y, x + tw, y + th))


def zoomed(cv, p, w, h):
    z = 1 + 0.08 * p
    cw, ch = int(cv.width / z), int(cv.height / z)
    x, y = (cv.width - cw) // 2, (cv.height - ch) // 3
    return cv.crop((x, y, x + cw, y + ch)).resize((w, h), Image.BILINEAR)


def vgrad(y0, y1, a1, a0=0, h=H):
    m = Image.new("L", (1, h), 0)
    for y in range(h):
        t = 0 if y < y0 else 1 if y > y1 else (y - y0) / (y1 - y0)
        t = t * t * (3 - 2 * t); m.putpixel((0, y), int(a0 + (a1 - a0) * t))
    return m.resize((W, h))


SHADE_BOTTOM = vgrad(int(H * 0.30), int(H * 0.72), 236)
SHADE_TOP = vgrad(0, 420, 0, 150)
LOGO = logo(560)
BIGLOGO = logo(820)


def shade_full(img):
    base = img.convert("RGBA"); dark = Image.new("RGBA", (W, H), DARK + (255,))
    base = Image.composite(dark, base, SHADE_BOTTOM)
    return Image.composite(dark, base, SHADE_TOP)


TAG = "TRAJNIM"


def header(lay, k, n, t_in_beat):
    """Logo, TRAJNIM tag, and n step bars (sky blue)."""
    lay.alpha_composite(with_shadow(LOGO), (70, 130))
    d = ImageDraw.Draw(lay)
    f = F(30, 800); txt = TAG; tw = d.textlength(txt, font=f)
    x1 = W - 70; x0 = x1 - tw - 52
    d.rounded_rectangle((x0, 146, x1, 204), radius=29, fill=SKY + (255,))
    d.text((x0 + 26, 158), txt, font=f, fill=NAVY)
    if k is None: return
    gap = 12; sw = (W - 140 - gap * (n - 1)) / n
    for i in range(n):
        x = 70 + i * (sw + gap)
        d.rounded_rectangle([x, 300, x + sw, 308], radius=4, fill=(255, 255, 255, 80))
        p = 1 if i < k else (min(1, t_in_beat / FACT) if i == k else 0)
        if p > 0: d.rounded_rectangle([x, 300, x + sw * p, 308], radius=4, fill=SKY + (255,))


def fade_layer(lay, a):
    if a >= 1: return lay
    lay = lay.copy(); lay.putalpha(lay.getchannel("A").point(lambda v: int(v * a))); return lay


# ---------------- beats ----------------
def hook_frame(m, job, cv, lt):
    p = lt / HOOK
    if m == "P2":
        img = Image.new("RGBA", (W, H), BLUE + (255,))
        img.paste(zoomed(cv, p, W, 1060), (0, 0))
        img.alpha_composite(Image.new("RGBA", (W, 420), (0, 0, 0, 0)), (0, 0))
        img = Image.composite(Image.new("RGBA", (W, H), DARK + (255,)), img, vgrad(0, 420, 0, 140))
    else:
        img = shade_full(zoomed(cv, p, W, H))
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); header(lay, None, 0, 0)
    d = ImageDraw.Draw(lay); a = ease(lt / 0.6); b = ease((lt - 0.9) / 0.6)
    big = wrap(d, job["hook"]["big"], F(90, 900), W - 160)
    small = wrap(d, job["hook"]["small"], F(50, 600), W - 160)
    y = (1180 if m == "P2" else 1560 - len(big) * 108 - len(small) * 66 - 40) + int((1 - a) * 40)
    t1 = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d1 = ImageDraw.Draw(t1)
    for l in big: d1.text((80, y), l, font=F(90, 900), fill=WHITE); y += 108
    y += 30
    t2 = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d2 = ImageDraw.Draw(t2)
    d2.rectangle((80, y - 8, 200, y - 2), fill=SKY)
    y += 24
    for l in small: d2.text((80, y), l, font=F(50, 600), fill=SKY if m != "P2" else SOFT); y += 66
    lay.alpha_composite(fade_layer(with_shadow(t1), a)); lay.alpha_composite(fade_layer(with_shadow(t2), b))
    img.alpha_composite(lay); return img


def fact_frame(m, job, k, cv, lt):
    n = len(job["facts"]); q, ans = job["facts"][k]["q"], job["facts"][k]["a"]
    p = lt / FACT; a_in = ease(lt / TR); b = ease((lt - 0.8) / 0.5)
    num = f"{k + 1}/{n}"
    if m == "P1":
        img = shade_full(zoomed(cv, p, W, H))
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); header(lay, k, n, lt)
        tmp = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(tmp)
        qf = F(70 if len(q) < 60 else 60, 800); af = F(44, 500)
        ql = wrap(d, q, qf, W - 160); al = wrap(d, ans, af, W - 160)
        hq = len(ql) * int(qf.size * 1.2); ha = len(al) * 60
        y = 1600 - hq - ha - 40
        d.text((80, y - 150), num, font=F(80, 900), fill=SKY)
        for l in ql: d.text((80, y), l, font=qf, fill=WHITE); y += int(qf.size * 1.2)
        y += 40
        t2 = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d2 = ImageDraw.Draw(t2)
        for l in al: d2.text((80, y), l, font=af, fill=SOFT); y += 60
        lay.alpha_composite(fade_layer(with_shadow(tmp), a_in)); lay.alpha_composite(fade_layer(with_shadow(t2), b))
        img.alpha_composite(lay); return img
    if m == "P2":
        img = Image.new("RGBA", (W, H), BLUE + (255,))
        img.paste(zoomed(cv, p, W, 1000), (0, 0))
        img = Image.composite(Image.new("RGBA", (W, H), DARK + (255,)), img, vgrad(0, 420, 0, 140))
        d0 = ImageDraw.Draw(img); d0.rectangle((0, 1000, W, 1010), fill=SKY)
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); header(lay, k, n, lt)
        tmp = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(tmp)
        y = 1070
        d.text((80, y), num, font=F(44, 900), fill=SKY); y += 70
        qf = F(60 if len(q) < 60 else 52, 800)
        for l in wrap(d, q, qf, W - 160): d.text((80, y), l, font=qf, fill=WHITE); y += int(qf.size * 1.2)
        y += 30
        t2 = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d2 = ImageDraw.Draw(t2)
        for l in wrap(d2, ans, F(42, 500), W - 160): d2.text((80, y), l, font=F(42, 500), fill=SOFT); y += 58
        lay.alpha_composite(fade_layer(tmp, a_in)); lay.alpha_composite(fade_layer(t2, b))
        img.alpha_composite(lay); return img
    # P3: photo + white card
    img = zoomed(cv, p, W, H).convert("RGBA")
    img = Image.composite(Image.new("RGBA", (W, H), DARK + (255,)), img, vgrad(0, 460, 0, 200))
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); header(lay, k, n, lt)
    d = ImageDraw.Draw(lay)
    qf = F(58 if len(q) < 60 else 50, 800); af = F(40, 500)
    ql = wrap(d, q, qf, W - 260); al = wrap(d, ans, af, W - 260)
    ch = 130 + len(ql) * int(qf.size * 1.22) + 30 + len(al) * 56 + 70
    cy = 1620 - ch + int((1 - a_in) * 80)
    card = Image.new("RGBA", (W, H), (0, 0, 0, 0)); cd = ImageDraw.Draw(card)
    cd.rounded_rectangle((70, cy, W - 70, cy + ch), radius=36, fill=WHITE + (246,))
    cd.rounded_rectangle((70, cy, 84, cy + ch), radius=7, fill=SKY)
    y = cy + 60
    cd.text((130, y), num, font=F(40, 900), fill=BLUE); y += 70
    for l in ql: cd.text((130, y), l, font=qf, fill=INK); y += int(qf.size * 1.22)
    y += 30
    t2 = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d2 = ImageDraw.Draw(t2)
    for l in al: d2.text((130, y), l, font=af, fill=GREY); y += 56
    card.alpha_composite(fade_layer(t2, b))
    lay.alpha_composite(fade_layer(with_shadow(card, 18, 90), a_in))
    img.alpha_composite(lay); return img


def end_frame(m, job, cv, lt):
    p = lt / END
    img = zoomed(cv, p, W, H).convert("RGBA")
    img = Image.alpha_composite(img, Image.new("RGBA", (W, H), NAVY + (222,)))
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    lay.alpha_composite(BIGLOGO, ((W - BIGLOGO.width) // 2, 330))
    y = 330 + BIGLOGO.height + 150
    d.text((90, y), job.get("label", "Trajnim"), font=F(46, 700), fill=SKY); y += 80
    for l in wrap(d, job["title"], F(80, 900), W - 180): d.text((90, y), l, font=F(80, 900), fill=WHITE); y += 98
    y += 40
    if job.get("dates"):
        fd = F(52, 800); dw = d.textlength(job["dates"], font=fd)
        d.rounded_rectangle((90, y, 90 + dw + 70, y + 100), radius=50, fill=SKY)
        d.text((125, y + 20), job["dates"], font=fd, fill=NAVY); y += 170
    for l in wrap(d, job.get("cta", ""), F(46, 600), W - 180): d.text((90, y), l, font=F(46, 600), fill=SOFT); y += 62
    y += 10
    if job.get("contact"):
        d.text((90, y), job["contact"], font=F(60, 800), fill=WHITE); y += 80
    for l in wrap(d, job.get("cta_small", ""), F(40, 500), W - 180): d.text((90, y), l, font=F(40, 500), fill=SOFT); y += 54
    img.alpha_composite(fade_layer(lay, ease(lt / 0.6))); return img


VLEAD, VTAIL, MAXLEN = 0.30, 0.45, 39.5


def voice(job, tmp):
    """Despina voice (same as the news Reels), one clip per segment: hook, each fact, closing.
    Returns clips and segment durations; speeds the voice up slightly (max 12%) if over MAXLEN."""
    sys.path.insert(0, str(ROOT / "fabrika"))
    from reel import gemini_tts, duration, run
    import hashlib, shutil
    lines = [job["hook"]["say"]] + [f["say"] for f in job["facts"]] + [job["closing_say"]]
    keep = ROOT / "out/promo/voice" / job["_stem"]; keep.mkdir(parents=True, exist_ok=True)
    clips = []
    for k, text in enumerate(lines):
        # each clip is kept in the repo by text hash: a re-run never asks Gemini again for the same line
        saved = keep / (hashlib.sha1(text.encode()).hexdigest()[:12] + ".wav")
        if not saved.exists():
            gemini_tts(text, saved)
        wav = tmp / f"p{k}.wav"; shutil.copy(saved, wav); clips.append(wav)
    raw = [duration(c) for c in clips]
    pad = (VLEAD + VTAIL) * len(clips)
    tempo = max(1.0, (sum(raw) + pad + 1.5) / MAXLEN)
    if tempo > 1.15:   # the voice is already paid for: render anyway, slightly over, and say so
        print(f"WARNING voice long: {sum(raw) + pad + 1.5:.1f}s, capped speed-up 1.15")
        tempo = 1.15
    if tempo > 1.0:
        for k, c in enumerate(clips):
            fast = c.with_name(c.stem + "f.wav"); run(["ffmpeg", "-y", "-i", str(c), "-af", f"atempo={tempo:.3f}", str(fast)])
            clips[k] = fast
        raw = [duration(c) for c in clips]
    durs = [VLEAD + d + VTAIL for d in raw]
    durs[0] = max(durs[0], 3.0); durs[-1] = max(durs[-1] + 1.5, 4.5)   # closing card stays a moment
    # the screen carries more text than the voice: give each fact time to be read, within MAXLEN
    room = MAXLEN - durs[0] - durs[-1]
    fmin = min(5.8, room / max(1, len(durs) - 2))
    durs[1:-1] = [max(d, fmin) for d in durs[1:-1]]
    print("voice tempo", round(tempo, 3), "segments", [round(d, 2) for d in durs], "total", round(sum(durs), 2))
    return clips, durs


def mix(job, video_silent, clips, durs, out):
    from reel import run
    total = sum(durs); starts, t = [], 0.0
    for d in durs: starts.append(t + VLEAD); t += d
    inputs, parts, labels = [], [], []
    for k, (clip, st) in enumerate(zip(clips, starts)):
        inputs += ["-i", str(clip)]; n = k + 1
        parts.append(f"[{n}:a]adelay={int(st * 1000)}|{int(st * 1000)},aresample=44100[a{n}]"); labels.append(f"[a{n}]")
    music = ROOT / "fabrika/music" / job.get("music", "piano-2.mp3"); mi = len(labels) + 1
    flt = (";".join(parts) + f";{''.join(labels)}amix=inputs={len(labels)}:normalize=0,apad,atrim=0:{total + 4},"
           f"loudnorm=I=-16:TP=-2,asplit=2[vo][sc];"
           f"[{mi}:a]atrim=0:{total + 4},volume=0.10,afade=t=out:st={total - 2}:d=2[m];"
           f"[m][sc]sidechaincompress=threshold=0.02:ratio=6:attack=20:release=400[md];"
           f"[vo][md]amix=inputs=2:normalize=0:duration=first,loudnorm=I=-14:TP=-1.5:LRA=11,atrim=0:{total}[out]")   # pad +4 s: loudnorm eats ~3 s at the end
    m4a = out.with_suffix(".m4a")
    run(["ffmpeg", "-y", "-f", "lavfi", "-i", f"anullsrc=r=44100:cl=stereo:d={total}", *inputs,
         "-stream_loop", "-1", "-i", str(music), "-filter_complex", flt, "-map", "[out]", "-ac", "2", "-ar", "44100", str(m4a)])
    run(["ffmpeg", "-y", "-i", str(video_silent), "-i", str(m4a), "-map", "0:v", "-map", "1:a", "-c:v", "copy",
         "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", str(out)])
    m4a.unlink(); Path(video_silent).unlink()


def render(job, m, out, cvs, durs=None):
    global HOOK, FACT, END
    n = len(job["facts"])
    if durs is None: durs = [HOOK] + [FACT] * n + [END]
    total = sum(durs)
    bounds, t = [], 0.0
    for d in durs: bounds.append((t, t + d)); t += d
    music = ROOT / "fabrika/music" / job.get("music", "piano-2.mp3")
    target = out.with_suffix(".silent.mp4") if job.get("closing_say") else out
    audio = [] if job.get("closing_say") else ["-i", str(music), "-filter_complex",
             f"[1:a]volume=0.22,afade=t=out:st={total - 1.5}:d=1.5[a]", "-map", "0:v", "-map", "[a]", "-shortest",
             "-c:a", "aac", "-b:a", "128k"]
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                          "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", *audio, "-c:v", "libx264", "-preset", "veryfast",
                          "-crf", "20", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(target)], stdin=subprocess.PIPE)
    for i in range(int(total * FPS)):
        t = i / FPS
        s = next((j for j, (a, b) in enumerate(bounds) if a <= t < b), len(bounds) - 1)
        a, b = bounds[s]; lt = t - a
        if s == 0: HOOK = b - a; fr = hook_frame(m, job, cvs[(m, "hook")], lt)
        elif s <= n: FACT = b - a; fr = fact_frame(m, job, s - 1, cvs[(m, s - 1)], lt)
        else: END = b - a; fr = end_frame(m, job, cvs[(m, "end")], lt)
        p.stdin.write(fr.convert("RGB").tobytes())
    p.stdin.close(); p.wait()
    return target


def main(path):
    import tempfile
    job = json.loads(Path(path).read_text(encoding="utf-8"))
    stem = Path(path).stem; cache = {}
    outdir = ROOT / "out/promo"; outdir.mkdir(parents=True, exist_ok=True)
    job["_stem"] = stem
    global TAG
    TAG = job.get("tag", "TRAJNIM")
    # photos first: if Pixabay fails, no voice quota has been spent
    allcvs = {}
    for m in job.get("models", ["P1"]):
        ph = 1000 if m == "P2" else H
        cvs = {(m, "hook"): canvas(photo(job["hook"]["photo"], cache), W, 1060 if m == "P2" else H),
               (m, "end"): canvas(photo(job["end_photo"], cache), W, H)}
        for k, f in enumerate(job["facts"]): cvs[(m, k)] = canvas(photo(f["photo"], cache), W, ph)
        allcvs[m] = cvs
    clips = durs = None
    if job.get("closing_say"):   # voiced promo: one Gemini voice request per new line
        clips, durs = voice(job, Path(tempfile.mkdtemp()))
    for m in job.get("models", ["P1"]):
        cvs = allcvs[m]
        out = outdir / f"{stem}-{m}.mp4"
        target = render(job, m, out, cvs, durs)
        if clips: mix(job, target, clips, durs, out)
        print("rendered", out)
    if clips:   # voice check, same as the news Reels
        script = {"beats": [{"say": job["hook"]["say"]}] + [{"say": f["say"]} for f in job["facts"]],
                  "closing_say": job["closing_say"]}
        sj = Path(tempfile.mkdtemp()) / f"{stem}.json"; sj.write_text(json.dumps(script, ensure_ascii=False))
        from voicecheck import main as vcheck
        vcheck(str(sj), str(outdir / f"{stem}-{job['models'][0]}.mp4"))


if __name__ == "__main__":
    main(sys.argv[1])
