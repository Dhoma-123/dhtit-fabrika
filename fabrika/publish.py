"""Send an approved post (Reel or carousel) to the Chamber's Buffer channels.

Usage: python fabrika/publish.py publish/<name>.json
publish file: {"video": "out/reels/<name>-A.mp4"} or {"images": ["out/.../01.jpg", ...]},
              "caption": "...", "targets": ["instagram", "facebook"], "when": "now" | "2026-12-08T11:00", "facebook_link": optional (added on Facebook and LinkedIn, where links are clickable); targets may include "linkedin" once the Chamber's LinkedIn Page is connected in Buffer
Only files Mario has approved go into publish/. Results land in published/<name>.json;
targets already published there are skipped, so re-running is safe.
"""
import json, os, sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo
import requests

ROOT = Path(__file__).resolve().parent.parent
API = "https://api.buffer.com"
TZ = ZoneInfo("Europe/Tirane")
REPO = os.environ.get("GITHUB_REPOSITORY", "Dhoma-123/dhtit-fabrika")
CREDIT = "\n\nFoto: Pixabay"

CREATE = """
mutation($input: CreatePostInput!) {
  createPost(input: $input) {
    ... on PostActionSuccess { post { id dueAt } }
    ... on MutationError { message }
  }
}
"""


def gql(query, variables=None):
    r = requests.post(API, json={"query": query, "variables": variables or {}},
                      headers={"Authorization": f"Bearer {os.environ['BUFFER_API_KEY']}"}, timeout=60)
    r.raise_for_status()
    data = r.json()
    if data.get("errors"):
        raise RuntimeError(json.dumps(data["errors"], ensure_ascii=False))
    return data["data"]


def channels():
    out = {}
    for org in gql("query { account { organizations { id name } } }")["account"]["organizations"]:
        for c in gql("query($o: OrganizationId!) { channels(input: {organizationId: $o}) { id name service } }",
                     {"o": org["id"]})["channels"]:
            out.setdefault(c["service"].lower(), (c["id"], c["name"]))
    return out


def raw_url(path):
    return f"https://raw.githubusercontent.com/{REPO}/main/{path}"


def main(path):
    job = json.loads(Path(path).read_text(encoding="utf-8"))
    name = Path(path).stem
    pub_path = ROOT / "published" / f"{name}.json"
    done = json.loads(pub_path.read_text()) if pub_path.exists() else {}
    chans = channels()
    print("Buffer channels:", {k: v[1] for k, v in chans.items()})
    is_reel = "video" in job
    if is_reel:
        assets = [{"video": {"url": raw_url(job["video"]), "metadata": {"thumbnailOffset": 0}}}]
    else:
        assets = [{"image": {"url": raw_url(p), "metadata": {"altText": job.get("alt", "")}}} for p in job["images"]]
    now = datetime.now(timezone.utc)
    if job.get("when", "now") == "now":
        when = {"mode": "shareNow"}
    else:
        due = datetime.fromisoformat(job["when"]).replace(tzinfo=TZ).astimezone(timezone.utc)
        when = {"mode": "customScheduled", "dueAt": due.strftime("%Y-%m-%dT%H:%M:%S.000Z")}
    failed = False
    for svc in job.get("targets", ["instagram", "facebook", "linkedin"]):
        if done.get(svc, {}).get("buffer_id"):
            print(svc, "already published, skipping")
            continue
        if svc not in chans:
            print(svc, "FAILED: no such channel in Buffer")
            done[svc] = {"error": "no channel"}
            failed = True
            continue
        text = job["caption"] + (("\n" + job["facebook_link"]) if svc in ("facebook", "linkedin") and job.get("facebook_link")
                                 and job["facebook_link"] not in job["caption"] else "")
        inp = {"text": text + CREDIT, "channelId": chans[svc][0], "schedulingType": "automatic",
               "assets": assets, **when}
        if svc == "instagram":
            inp["metadata"] = {"instagram": {"type": "reel" if is_reel else "post", "shouldShareToFeed": True}}
        if svc == "facebook":
            inp["metadata"] = {"facebook": {"type": "reel" if is_reel else "post"}}
        res = None
        for attempt in range(3):
            try:
                res = gql(CREATE, {"input": inp})["createPost"]
                break
            except RuntimeError as e:
                print(svc, "attempt", attempt + 1, "error:", e)
                if attempt == 0 and svc == "facebook":
                    inp.pop("metadata", None)          # older schema: no facebook metadata
                elif inp["mode"] == "shareNow":
                    inp["mode"] = "customScheduled"     # shareNow refused: publish in 3 minutes
                    inp["dueAt"] = (now + timedelta(minutes=3)).strftime("%Y-%m-%dT%H:%M:%S.000Z")
                res = {"message": str(e)}
        if res and "post" in res:
            done[svc] = {"buffer_id": res["post"]["id"], "dueAt": res["post"]["dueAt"]}
            print(svc, "OK, due", res["post"]["dueAt"])
        else:
            done[svc] = {"error": (res or {}).get("message")}
            print(svc, "FAILED:", done[svc]["error"])
            failed = True
    pub_path.parent.mkdir(exist_ok=True)
    pub_path.write_text(json.dumps(done, ensure_ascii=False, indent=2), encoding="utf-8")
    if failed:
        sys.exit(1)


if __name__ == "__main__":
    main(sys.argv[1])
