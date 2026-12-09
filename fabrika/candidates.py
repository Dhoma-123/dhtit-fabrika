"""Make a contact sheet of Pixabay candidates (thumbnails + ids) for photo selection.

Usage: python fabrika/candidates.py requests/<name>.json  -> out/candidates/<name>.jpg
"""
import io, json, os, sys
from pathlib import Path
import requests
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
TW, TH, PER = 240, 360, 6


def main(path):
    req = json.loads(Path(path).read_text(encoding="utf-8"))
    key = os.environ.get("PIXABAY_KEY") or os.environ["PIXABAY_API_KEY"]
    rows = []
    for q in req["queries"]:
        params = dict(key=key, q=q, image_type="photo", orientation="vertical", safesearch="true",
                      per_page=20, min_width=1080, min_height=1600, order="popular")
        hits = requests.get("https://pixabay.com/api/", params=params, timeout=30).json().get("hits", [])[:PER]
        thumbs = []
        for h in hits:
            try:
                im = Image.open(io.BytesIO(requests.get(h["webformatURL"], timeout=60).content)).convert("RGB")
            except Exception as e:  # one bad thumbnail must not stop the sheet
                print("skip", h.get("id"), e)
                continue
            r = max(TW / im.width, TH / im.height)
            im = im.resize((int(im.width * r + 1), int(im.height * r + 1)))
            thumbs.append((im.crop((0, 0, TW, TH)), h["id"]))
        rows.append((q, thumbs))
    font = ImageFont.truetype(str(ROOT / "assets/fonts/Montserrat.ttf"), 22)
    sheet = Image.new("RGB", (PER * TW, len(rows) * (TH + 70)), (20, 20, 20))
    d = ImageDraw.Draw(sheet)
    for i, (q, thumbs) in enumerate(rows):
        y = i * (TH + 70)
        d.text((10, y + 8), q, font=font, fill=(255, 220, 120))
        for j, (im, pid) in enumerate(thumbs):
            sheet.paste(im, (j * TW, y + 40))
            d.rectangle([j * TW, y + 40, j * TW + 130, y + 72], fill=(0, 0, 0))
            d.text((j * TW + 6, y + 44), str(pid), font=font, fill=(255, 255, 255))
    out = ROOT / "out/candidates"
    out.mkdir(parents=True, exist_ok=True)
    sheet.save(out / (Path(path).stem + ".jpg"), quality=85)


if __name__ == "__main__":
    main(sys.argv[1])
