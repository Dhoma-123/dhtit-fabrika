"""Transcribe a rendered Reel and compare what is heard with the script.

Usage: python fabrika/voicecheck.py jobs/reels/<name>.json out/reels/<name>-A.mp4
Writes out/reels/<name>-voicecheck.json
"""
import json, re, subprocess, sys
from pathlib import Path
import numpy as np


def audio16k(path):
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(path), "-ac", "1", "-ar", "16000",
                          "-f", "s16le", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768


NUM = {"zero": 0, "një": 1, "dy": 2, "tre": 3, "katër": 4, "pesë": 5, "gjashtë": 6,
       "shtatë": 7, "tetë": 8, "nëntë": 9, "dhjetë": 10, "njëmbëdhjetë": 11, "dymbëdhjetë": 12,
       "trembëdhjetë": 13, "katërmbëdhjetë": 14, "pesëmbëdhjetë": 15, "gjashtëmbëdhjetë": 16,
       "shtatëmbëdhjetë": 17, "tetëmbëdhjetë": 18, "nëntëmbëdhjetë": 19, "njëzet": 20, "tridhjetë": 30,
       "dyzet": 40, "pesëdhjetë": 50, "gjashtëdhjetë": 60, "shtatëdhjetë": 70, "tetëdhjetë": 80,
       "nëntëdhjetë": 90, "njëqind": 100}
TENS = {20, 30, 40, 50, 60, 70, 80, 90}


def words(s):
    """Lower-case words; number words become digits, compounds joined ("njëzet e një" -> "21")."""
    s = s.lower().replace("%", " për qind")
    toks = re.findall(r"[a-zçë]+|\d+", s)
    out, i = [], 0
    while i < len(toks):
        w = toks[i]
        if w in NUM:
            v = NUM[w]
            if v in TENS and i + 2 < len(toks) and toks[i + 1] == "e" and NUM.get(toks[i + 2], 99) < 10:
                v += NUM[toks[i + 2]]
                i += 2
            out.append(str(v))
        else:
            out.append(w)
        i += 1
    return out


def found(w, heard):
    """Fuzzy: Whisper spells Albanian loosely, so accept close spellings (not for numbers)."""
    import difflib
    if w.isdigit():
        return w in heard
    return w in heard or bool(difflib.get_close_matches(w, heard, n=1, cutoff=0.72))


def main(job_path, video):
    from faster_whisper import WhisperModel
    job = json.loads(Path(job_path).read_text(encoding="utf-8"))
    script = [b["say"] for b in job["beats"]] + [job.get("closing_say", "")]
    model = WhisperModel("large-v3", device="cpu", compute_type="int8")
    segs, _ = model.transcribe(audio16k(video), language="sq", word_timestamps=False)
    heard = [dict(start=round(s.start, 1), end=round(s.end, 1), text=s.text.strip()) for s in segs]
    want, got = words(" ".join(script)), list(set(words(" ".join(h["text"] for h in heard))))
    missing = [w for w in dict.fromkeys(want) if not found(w, got)]
    nums_script = [w for w in want if w.isdigit()]
    nums_heard = [w for w in words(" ".join(h["text"] for h in heard)) if w.isdigit()]
    rep = dict(video=str(video), word_match=round(1 - len(missing) / max(1, len(set(want))), 2),
               missing_words=missing, forbidden_heard=[w for w in ("ndjekni", "ndjek", "presje") if w in " ".join(h["text"] for h in heard).lower()], numbers_script=nums_script, numbers_heard=nums_heard, heard=heard)
    out = Path(video).with_name(Path(job_path).stem + "-voicecheck.json")
    out.write_text(json.dumps(rep, indent=2, ensure_ascii=False))
    print(json.dumps(rep, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
