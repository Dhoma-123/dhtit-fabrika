"""Render a DHTIT carousel (cover with photo, explainer slides, closing slide) from a job file.

Usage: python fabrika/carousel.py jobs/<name>.json
Output: out/<name>/<variant>/NN.jpg, one variant per photo query in the job.
"""
import io, json, os, random, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageStat

ROOT = Path(__file__).resolve().parent.parent
W, H = 1080, 1350
NAVY = (14, 32, 60)
CARD = (24, 52, 94)
BLUE = (31, 93, 166)
LIGHT = (150, 190, 235)
SOFT = (210, 222, 238)
MUTED = (150, 168, 192)
WHITE = (255, 255, 255)
GREEN = (120, 210, 160)
GOLD = (244, 200, 66)
FONT = str(ROOT / "assets/fonts/Montserrat.ttf")
CLOSING = "Ndiqni DHTIT për çdo ndryshim që prek biznesin tuaj"
_fc = {}


def F(size, wght=700):
    k = (size, wght)
    if k not in _fc:
        f = ImageFont.truetype(FONT, size)
        f.set_variation_by_axes([wght])
        _fc[k] = f
    return _fc[k]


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
    a = a.resize((width, h), Image.LANCZOS)
    img = Image.new("RGBA", (width, h), WHITE + (0,))
    img.putalpha(a)
    return img


def shadowed(base, layer, radius=8, strength=150):
    """Composite a text/logo layer onto base with a soft dark shadow behind it."""
    sh = Image.new("RGBA", layer.size, (0, 0, 0, 0))
    sh.putalpha(layer.getchannel("A").point(lambda v: min(strength, v)))
    sh = sh.filter(ImageFilter.GaussianBlur(radius))
    base.alpha_composite(sh, (0, 3))
    base.alpha_composite(layer)


# ---------------- photos ----------------
def pixabay(query, used, photo_id=None):
    import requests
    key = os.environ.get("PIXABAY_KEY") or os.environ["PIXABAY_API_KEY"]
    if photo_id:
        hits = requests.get("https://pixabay.com/api/", params=dict(key=key, id=photo_id), timeout=30).json().get("hits", [])
        if hits:
            h = hits[0]
            img = requests.get(h["largeImageURL"], timeout=60)
            img.raise_for_status()
            return Image.open(io.BytesIO(img.content)).convert("RGB"), h
    params = dict(key=key, q=query, image_type="photo", orientation="vertical", safesearch="true",
                  per_page=40, min_width=1080, min_height=1350, order="popular")
    hits = requests.get("https://pixabay.com/api/", params=params, timeout=30).json().get("hits", [])
    if len(hits) < 3:
        params["orientation"] = "all"
        hits = requests.get("https://pixabay.com/api/", params=params, timeout=30).json().get("hits", [])
    hits = [h for h in hits if str(h["id"]) not in used]
    if not hits:
        raise RuntimeError(f"no Pixabay photo for {query!r}")
    h = random.Random(query).choice(hits[:5])
    img = requests.get(h["largeImageURL"], timeout=60)
    img.raise_for_status()
    return Image.open(io.BytesIO(img.content)).convert("RGB"), h


def cover_crop(img):
    r = max(W / img.width, H / img.height)
    img = img.resize((int(img.width * r + 1), int(img.height * r + 1)), Image.LANCZOS)
    x = (img.width - W) // 2
    y = (img.height - H) // 3
    return img.crop((x, y, x + W, y + H))


def gradient_mask(y0, y1, a0, a1):
    m = Image.new("L", (1, H), 0)
    for y in range(H):
        if y < y0:
            v = a0 if y0 > 0 and a0 else 0
        elif y > y1:
            v = a1
        else:
            t = (y - y0) / max(1, (y1 - y0))
            t = t * t * (3 - 2 * t)
            v = a0 + (a1 - a0) * t
        m.putpixel((0, y), int(v))
    return m.resize((W, H))


# ---------------- slides ----------------
def stars(d, cx, cy, r, sr, fill):
    import math
    for k in range(12):
        a = math.pi / 2 - k * math.pi / 6
        x, y = cx + r * math.cos(a), cy - r * math.sin(a)
        pts = []
        for j in range(10):
            b = math.pi / 2 + j * math.pi / 5
            rr = sr if j % 2 == 0 else sr * 0.42
            pts.append((x + rr * math.cos(b), y - rr * math.sin(b)))
        d.polygon(pts, fill=fill)


def duotone(img, dark=(10, 24, 48), light=(244, 214, 130)):
    from PIL import ImageOps
    g = ImageOps.autocontrast(img.convert("L"), cutoff=1)
    return ImageOps.colorize(g, dark, light).convert("RGBA")


def circle_text(size, text, font, fill, r):
    """Text written around a circle (stamp), returned as RGBA image."""
    import math
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    c = size / 2
    n = len(text)
    for i, ch in enumerate(text):
        a = -math.pi / 2 + 2 * math.pi * i / n
        g = Image.new("RGBA", (60, 60), (0, 0, 0, 0))
        ImageDraw.Draw(g).text((30, 30), ch, font=font, fill=fill, anchor="mm")
        g = g.rotate(-math.degrees(a) - 90, resample=Image.BICUBIC)
        img.alpha_composite(g, (int(c + r * math.cos(a) - 30), int(c + r * math.sin(a) - 30)))
    return img


def cover(photo, job, style=None):
    base = cover_crop(photo).convert("RGBA")
    if style == "duotone":
        base = duotone(base)
    dark = Image.new("RGBA", (W, H), (6, 14, 28, 255))
    # bottom gradient: transparent around the middle, ~88% dark at the bottom
    base = Image.composite(dark, base, gradient_mask(int(H * 0.30), int(H * 0.78), 0, 230))
    # top gradient for the logo
    top = Image.new("L", (1, H), 0)
    for y in range(320):
        top.putpixel((0, y), int(150 * (1 - y / 320) ** 2))
    base = Image.composite(dark, base, top.resize((W, H)))
    # adaptive: if the text zone is still bright, darken it more
    zone = base.crop((0, int(H * 0.6), W, H)).convert("L")
    lum = ImageStat.Stat(zone).mean[0]
    if lum > 55:
        extra = min(170, int((lum - 55) * 3))
        base = Image.composite(dark, base, gradient_mask(int(H * 0.5), int(H * 0.7), 0, extra))

    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    layer.alpha_composite(white_logo(600), (72, 70))
    d = ImageDraw.Draw(layer)

    lines = wrap(d, job["title"], F(66, 700), W - 144)
    sub = job.get("subtitle")
    y = H - 110 - 34 - (60 if sub else 0) - len(lines) * 80
    tag = job["tag"].upper()
    tw = d.textlength(tag, font=F(30, 700))
    y_tag = y - 86
    y_title = y
    if style == "gold_tag":
        # gold pill with a small ring of stars before the label
        d.rounded_rectangle([72, y_tag, 72 + tw + 44 + 58, y_tag + 56], radius=8, fill=GOLD)
        stars(d, 72 + 36, y_tag + 28, 16, 4.5, NAVY)
        d.text((72 + 66, y_tag + 10), tag, font=F(30, 800), fill=NAVY)
    elif style == "side_bar":
        d.rounded_rectangle([72, y_tag, 72 + tw + 44, y_tag + 56], radius=8, fill=BLUE)
        d.text((94, y_tag + 10), tag, font=F(30, 700), fill=WHITE)
        d.rectangle([0, y_tag - 10, 14, H - 130], fill=GOLD)
    elif style == "corner_badge":
        d.rounded_rectangle([72, y_tag, 72 + tw + 44, y_tag + 56], radius=8, fill=BLUE)
        d.text((94, y_tag + 10), tag, font=F(30, 700), fill=WHITE)
        cx, cy = W - 150, 150
        d.ellipse([cx - 92, cy - 92, cx + 92, cy + 92], fill=(14, 32, 60, 215), outline=GOLD, width=4)
        stars(d, cx, cy - 10, 44, 8, GOLD)
        for i, t in enumerate(["FINANCIM", "BE"]):
            f = F(22, 800)
            d.text((cx - d.textlength(t, font=f) / 2, cy + 50 + i * 0 - (10 if i == 0 else -16)), t, font=f, fill=WHITE)
    elif style == "big_number":
        hero, hl_ = job.get("hero", "10%"), job.get("hero_label", "GRANT BE")
        f = F(300, 800)
        hw = d.textlength(hero, font=f)
        yh = y_tag - 330
        d.text((60, yh), hero, font=f, fill=GOLD)
        d.text((66 + hw + 20, yh + 236), hl_, font=F(40, 800), fill=WHITE)
        d.rounded_rectangle([72, y_tag, 72 + tw + 44, y_tag + 56], radius=8, fill=BLUE)
        d.text((94, y_tag + 10), tag, font=F(30, 700), fill=WHITE)
    elif style == "gold_frame":
        m = 30
        f = F(28, 800)
        t = "  " + tag + "  "
        tl = d.textlength(t, font=f)
        cx = W / 2
        d.line([m, m + 0, cx - tl / 2 - 10, m], fill=GOLD, width=3)
        d.line([cx + tl / 2 + 10, m, W - m, m], fill=GOLD, width=3)
        d.line([W - m, m, W - m, H - m], fill=GOLD, width=3)
        d.line([m, H - m, W - m, H - m], fill=GOLD, width=3)
        d.line([m, m, m, H - m], fill=GOLD, width=3)
        d.text((cx - tl / 2, m - 17), t, font=f, fill=GOLD)
        d.rounded_rectangle([72, y_tag, 72 + tw + 44, y_tag + 56], radius=8, fill=GOLD)
        d.text((94, y_tag + 10), tag, font=F(30, 800), fill=NAVY)
    elif style == "duotone":
        d.rounded_rectangle([72, y_tag, 72 + tw + 44, y_tag + 56], radius=8, fill=GOLD)
        d.text((94, y_tag + 10), tag, font=F(30, 800), fill=NAVY)
    elif style == "stamp":
        d.rounded_rectangle([72, y_tag, 72 + tw + 44, y_tag + 56], radius=8, fill=BLUE)
        d.text((94, y_tag + 10), tag, font=F(30, 700), fill=WHITE)
        size = 300
        st = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        sd = ImageDraw.Draw(st)
        sd.ellipse([8, 8, size - 8, size - 8], outline=GOLD, width=5)
        sd.ellipse([42, 42, size - 42, size - 42], outline=GOLD, width=2)
        st.alpha_composite(circle_text(size, "FINANCIM BE • GRANTE • KREDI • ", F(26, 800), GOLD, 122))
        hero = job.get("hero", "10%")
        sd.text((size / 2, size / 2 - 8), hero, font=F(70, 800), fill=GOLD, anchor="mm")
        sd.text((size / 2, size / 2 + 46), "GRANT", font=F(24, 800), fill=GOLD, anchor="mm")
        st = st.rotate(-12, resample=Image.BICUBIC)
        layer.alpha_composite(st, (W - size - 50, y_tag - size + 30))
    elif style == "kicker":
        k = "FINANCIM  BE   ·   GRANTE  &  KREDI"
        d.text((72, y_tag + 8), k, font=F(30, 800), fill=GOLD)
        d.line([72, y_tag + 52, 72 + d.textlength(k, font=F(30, 800)), y_tag + 52], fill=GOLD, width=3)
    else:
        d.rounded_rectangle([72, y_tag, 72 + tw + 44, y_tag + 56], radius=8, fill=BLUE)
        d.text((94, y_tag + 10), tag, font=F(30, 700), fill=WHITE)
    hl = job.get("title_highlight") if style in ("kicker", "gold_tag", "gold_frame", "duotone") else None
    for ln in lines:
        x = 72
        if hl and hl in ln:
            a, b = ln.split(hl, 1)
            for part, col in ((a, WHITE), (hl, GOLD), (b, WHITE)):
                d.text((x, y), part, font=F(66, 700), fill=col)
                x += d.textlength(part, font=F(66, 700))
        else:
            d.text((x, y), ln, font=F(66, 700), fill=WHITE)
        y += 80
    if sub:
        d.text((72, y + 14), sub, font=F(36, 500), fill=SOFT)
    d.text((72, H - 76), job["source"], font=F(24, 500), fill=MUTED)
    shadowed(base, layer)
    return base.convert("RGB"), lum


def themed_bg(photo):
    """FINANCIM BE theme: the cover's navy/gold duotone photo, blurred and darkened, as slide background."""
    bg = duotone(cover_crop(photo)).filter(ImageFilter.GaussianBlur(10))
    return Image.alpha_composite(bg, Image.new("RGBA", (W, H), (8, 20, 42, 200)))


def navy_slide(page, total, bg=None, label=None):
    img = bg.copy() if bg is not None else Image.new("RGBA", (W, H), NAVY + (255,))
    img.alpha_composite(white_logo(420), (72, 64))
    d = ImageDraw.Draw(img)
    s = f"{page}/{total}"
    if label:
        s = f"{label}  ·  {s}"
        d.text((W - 72 - d.textlength(s, font=F(28, 700)), 76), s, font=F(28, 700), fill=GOLD)
    else:
        d.text((W - 72 - d.textlength(s, font=F(28, 600)), 76), s, font=F(28, 600), fill=MUTED)
    return img, d


def explainer(slide, page, total, source, bg=None, label=None):
    img, d = navy_slide(page, total, bg, label)
    gold = bg is not None
    y = 250
    d.text((72, y), slide["heading"].upper(), font=F(34, 700), fill=GOLD if gold else LIGHT)
    y += 90
    for row in slide["rows"]:
        color = GREEN if row.get("down") else (GOLD if gold else WHITE)
        d.text((66, y), row["value"], font=F(130, 800), fill=color)
        y += 160
        for ln in wrap(d, row["label"], F(46, 600), W - 144):
            d.text((72, y), ln, font=F(46, 600), fill=WHITE)
            y += 58
        y += 50
    if slide.get("note"):
        d.line([72, y, 300, y], fill=GOLD if gold else BLUE, width=4)
        y += 30
        for ln in wrap(d, slide["note"], F(36, 500), W - 144):
            d.text((72, y), ln, font=F(36, 500), fill=SOFT)
            y += 50
    d.text((72, H - 76), source, font=F(24, 500), fill=MUTED)
    return img.convert("RGB")


def closing(source, bg=None):
    img = bg.copy() if bg is not None else Image.new("RGBA", (W, H), NAVY + (255,))
    logo = white_logo(900)
    img.alpha_composite(logo, ((W - logo.width) // 2, 470))
    d = ImageDraw.Draw(img)
    y = 470 + logo.height + 110
    if bg is not None:
        d.line([W / 2 - 90, y - 55, W / 2 + 90, y - 55], fill=GOLD, width=4)
    for ln in wrap(d, CLOSING, F(54, 700), 880):
        d.text(((W - d.textlength(ln, font=F(54, 700))) / 2, y), ln, font=F(54, 700), fill=WHITE)
        y += 72
    s = "Burimi: " + source
    d.text(((W - d.textlength(s, font=F(28, 500))) / 2, H - 120), s, font=F(28, 500), fill=MUTED)
    return img.convert("RGB")


def main(path):
    job = json.loads(Path(path).read_text(encoding="utf-8"))
    name = Path(path).stem
    total = 2 + len(job.get("slides", []))
    used, report = set(), []
    for i, q in enumerate(job["photo_queries"], 1):
        outdir = ROOT / "out" / name / f"v{i}"
        outdir.mkdir(parents=True, exist_ok=True)
        ids = job.get("photo_ids", [])
        photo, hit = pixabay(q, used, ids[i - 1] if i <= len(ids) else None)
        used.add(str(hit["id"]))
        img, lum = cover(photo, job, job.get("cover_style"))
        img.save(outdir / "01.jpg", quality=92)
        for st in job.get("cover_options", []):
            cover(photo, job, st)[0].save(outdir / f"cover-{st}.jpg", quality=92)
        bg = themed_bg(photo) if job.get("cover_style") == "duotone" else None
        label = job["tag"].upper() if bg is not None else None
        for k, s in enumerate(job.get("slides", []), 2):
            explainer(s, k, total, job["source"], bg, label).save(outdir / f"{k:02d}.jpg", quality=92)
        closing(job["source_short"], bg).save(outdir / f"{total:02d}.jpg", quality=92)
        report.append(dict(variant=f"v{i}", query=q, pixabay_id=hit["id"], page=hit.get("pageURL"),
                           author=hit.get("user"), text_zone_luminance=round(lum, 1)))
    (ROOT / "out" / name / "photos.json").write_text(json.dumps(report, indent=2, ensure_ascii=False))
    print(json.dumps(report, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main(sys.argv[1])
