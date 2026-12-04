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


def words(s):
    return re.findall(r"[a-zçë]+", s.lower())


def main(job_path, video):
    from faster_whisper import WhisperModel
    job = json.loads(Path(job_path).read_text(encoding="utf-8"))
    script = [b["say"] for b in job["beats"]] + [job.get("closing_say", "")]
    model = WhisperModel("small", device="cpu", compute_type="int8")
    segs, _ = model.transcribe(audio16k(video), language="sq", word_timestamps=False)
    heard = [dict(start=round(s.start, 1), end=round(s.end, 1), text=s.text.strip()) for s in segs]
    want, got = words(" ".join(script)), set(words(" ".join(h["text"] for h in heard)))
    missing = [w for w in dict.fromkeys(want) if w not in got]
    rep = dict(video=str(video), word_match=round(1 - len(missing) / max(1, len(set(want))), 2),
               missing_words=missing, heard=heard)
    out = Path(video).with_name(Path(job_path).stem + "-voicecheck.json")
    out.write_text(json.dumps(rep, indent=2, ensure_ascii=False))
    print(json.dumps(rep, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
