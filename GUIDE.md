# DHTIT fabrika: rules for the daily posts

Social media of Dhoma e Tregtisë dhe Industrisë Tiranë (DHTIT), Instagram + Facebook + LinkedIn (LinkedIn added by Mario on 2026-12-14), run as a "semi-media" for business: newly published laws, decisions, deadlines and economic data, in Albania, the region and the EU. Owner: Mario Bineri (Head of Communications). All rules below were decided by Mario on 2026-12-04.

## The one rule above all
**Nothing is published without Mario's explicit approval.** Every post and Reel is sent to him as a draft; only an approved draft goes to Buffer.

## Sources (check every morning)
- Albania: Fletorja Zyrtare (qbz.gov.al), konsultimipublik.gov.al (draft laws), Kuvendi (parlament.al), Këshilli i Ministrave, Ministria e Financave dhe Ekonomisë, Tatimet (tatime.gov.al), Dogana (dogana.gov.al), Banka e Shqipërisë, INSTAT, AIDA, AKEP / ERE.
- Region: Kosovo, North Macedonia, Montenegro, Serbia (official gazettes, tax and customs), CEFTA. Post only when strong.
- EU: EUR-Lex, Access2Markets, European Commission (Growth Plan, enlargement), EU Delegation in Tirana. Italy and Greece only for big national news.
- Not for now: import-partner countries (Turkey, Germany, China...).

## What gets posted
- **Every item must have a visible link to business**: say which businesses it touches and how. Pure macro news without a business angle is not posted as such; find the angle or skip it.
- **Practical first** (Mario, 2026-12-12, after the POS Reel got very many views): businesses and economists want practical, specific information that touches their daily activity and that the media often miss, more than general economic news. Prefer obligations, deadlines, exemptions, procedures and "what to do now" items (model: `jobs/reels/2026-12-08-pos.json`: deadline, who it applies to, who is exempt, what to do). When researching, look also in the less visible places: Tatimet and Dogana notices/instructions, VKM and ministerial instructions, implementing deadlines of laws already adopted. A general macro or news item comes after these.
- Very important items, directly tied to the Chamber's mission (taxes, VAT, minimum wage, customs, deadlines, EU funds, rules that change how a business operates) → **Reel**. Everything else → **carousel**.
- About 2 posts a day; more when there is more, none when nothing is important.
- Posts are informative and neutral. No opinions on the government or politicians, no politicians' faces. The Chamber's positions stay in Chairman Jaka's own posts, not here.
- Times: drafts ready 08:30, posts at 11:00 and 17:00, second check of sources at 14:00.
- Drafts not approved the same day carry over to the next day (mark any that went stale or were superseded). Weekends: only something very important, still with approval.

## Carousel
1. Cover: Pixabay photo (approved library + EU Audiovisual Service for EU news), bottom shadow (automatic, adaptive), category tag (LIGJ I RI, AFAT, TË DHËNA, BE, RAJONI...), headline, subtitle, source line, white logo top left.
2–3. Explainer slides on navy, only if needed.
Last. Logo + "Ndiqni DHTIT për çdo ndryshim që prek biznesin tuaj" + source.
Renderer: `fabrika/carousel.py`, job in `jobs/<name>.json`.

## "FINANCIM BE" (Mario, 2026-12-14)
Rubric on EU funding for businesses (grants, credit lines with EU grant/guarantee, calls).
- Only opportunities that are open now and confirmed by an official source (EU Delegation/EEAS, Commission, EIB, EBRD, WBIF, Albanian agency such as AIDA, or the implementing bank's own page). No media-only items. No figure or condition the official source does not state; when terms (interest, maturity, deadline) are only given by the bank, say "pyesni bankën", never invent them.
- The bank's name may be stated; never its phone, email or other contacts (must not look like marketing). Put the official source link in the caption ("Më shumë të dhëna... te linku më poshtë") and as facebook_link.
- Design (chosen option G): `"tag": "FINANCIM BE"`, `"cover_style": "duotone"` (navy/gold duotone cover photo, gold tag, `title_highlight` in gold), the other slides get the same photo blurred and darkened as background, gold headings/values and "FINANCIM BE · n/N" top right. Pin the approved photo with `"photo_ids": [<pixabay id>]`.
- Slides: 2 Çfarë ofrohet (amount, grant %) · 3 Kush dhe për çfarë · 4 Si të aplikoni (where, what to ask, deadline or "nuk ka afat të shpallur") · closing. Title starts with the money: "Grant BE deri në 10% + kredi për ...".

## Reel (style A, approved)
- 9:16, 25–40 s. Every beat has its own photo with slow zoom, big text over the bottom shadow; logo + progress bar on top; closing card as in the carousel.
- Voice: **Gemini "Despina"**, normal pace (not Riko, not hyped). Quiet, serious background music, very low.
- **The voice explains more than the screen shows**: the screen carries the key line of each beat; the voice adds the context, who is affected, from when, and what to do. Real added value for the viewer, not a read-out of the screen.
- No sound effect per movement.
- **Numbers in the voice script are written in words, the way people say them: decimals with "pikë", never "presje"** (2,3% → "dy pikë tre për qind"; on screen it stays 2,3%). Acronyms written as spoken ("TVSH" → "tëvëshë").
- **"Ndiqni", never "Ndjekni"** (closing line). The voice must read the script word for word; the voice check flags "ndjek" and "presje".
- Keep every Reel under 40 s: about 110–140 characters of script per beat, 4 beats + the closing line.
- Before Mario sees it: facts checked against the official source; audio transcribed and compared to the script; timing of text vs voice; pronunciation of numbers and acronyms (3,5%, TVSH, DHTIT).
Renderer: `fabrika/reel.py`, job in `jobs/reels/<name>.json`.

## Caption (very important)
Precise explanation, not a teaser:
1. What happened, with the numbers and the date it takes effect.
2. **Which businesses it touches** (name the sectors / types of business).
3. **What the impact is** for them (costs, obligations, deadlines, opportunities).
4. What they can do or watch next, when there is something concrete.
5. Source (official institution + document); on Facebook add the link.
6. 3–4 fixed hashtags: #DHTIT #Biznesi #Shqipëria #Ekonomia.

## Photos
- Only from the approved library or Pixabay candidates Mario would accept; EU Audiovisual Service photos for EU news.
- No visible brands or logos, no children, no politicians, no photos from news portals, no AI-generated photos.
- `fabrika/candidates.py` (`requests/<name>.json`) makes a contact sheet with Pixabay ids to choose from.

## Brand
Blue #1F5DA6 (from the logo), navy #0E203C, Montserrat. Name: "Dhoma e Tregtisë dhe Industrisë Tiranë" (never "e Tiranës"). Logo: `assets/logo.png`.

## Secrets (GitHub → Settings → Secrets → Actions)
PIXABAY_KEY (set), GEMINI_API_KEY, BUFFER_API_KEY (the Chamber's own Buffer account, connected to its Instagram and Facebook).

## Daily routine (scheduled task, every morning ~06:45 Tirana; second check ~13:45 on weekdays)
1. `git pull`. Read this guide, `planned/` (notes for upcoming days) and the pending drafts: any `jobs/**.json` from earlier days that has no `publish/<name>.json` and no `rejected/<name>.txt`. Offer pending drafts again (rule: carry over), flagging anything stale or superseded.
2. Research the sources above for what was published since the last run (WebSearch / WebFetch). **Also check every morning for EU funding opportunities for businesses** (Mario, 2026-12-14): EU Delegation/EEAS Albania, EIB and EBRD press releases for Albania, WBIF, AIDA (aida-smefinance.gov.al), EU Funding & Tenders portal, IPARD status; propose a "FINANCIM BE" post when a new, officially confirmed, open opportunity appears. Verify every figure against the official document (Fletorja Zyrtare, VKM, institution page). If the final official text is not available, say so in the draft and do not present proposals as law.
3. Pick at most what deserves posting: usually 2 items (11:00 and 17:00), more only when there is more, none when nothing is important. Weekends: only something very important. Every item needs a visible business angle.
4. Photos: push a `requests/<date>-<slug>.json` to get a contact sheet, look at it, choose ids that follow the photo rules.
5. Build: Reel → `jobs/reels/<date>-<slug>.json` (renders + voice check run in GitHub Actions; output `out/reels/<name>-A.mp4` and `-voicecheck.json`). Carousel → `jobs/<date>-<slug>.json` (output `out/<name>/v1/NN.jpg`, one variant per photo query: use ONE query). Push, wait for the bot commit, pull.
   - Each Reel render spends Gemini voice quota (shared limits): render once, fix the script before pushing, never re-push a reel job just to retry visuals. At most 2 Reels a day.
   - Check every Reel before showing it: frames (start, each beat, ending), duration (< 40 s), voice check (all numbers heard as in the script, `forbidden_heard` empty). Fix and re-render only if something is wrong.
6. Send Mario the drafts in Albanian: the files (SendUserFile), the caption, the official source, and the proposed slot (11:00 / 17:00). Ask for "po", "jo" or changes.
7. On "po": write `publish/<name>.json` with `"when": "<date>T11:00"` (or 17:00; if the slot has passed, the next free slot, or `"now"` if Mario says so), push, check `published/log.txt` for OK on instagram, facebook and linkedin. On "jo": write `rejected/<name>.txt` with his reason. On changes: edit, re-render (carousels freely; reels only if the change needs it), show again.

### Job formats
Carousel `jobs/<name>.json`: tag, title, subtitle, source, source_short, photo_queries [one], photo_ids? [pixabay id to pin the photo], cover_style? ("duotone" for FINANCIM BE), title_highlight?, slides [{heading, rows [{value, label, down?}], note}].
Reel `jobs/reels/<name>.json`: styles ["A"], music, source_short, closing_say, beats [{photo (Pixabay id), tag?, big, small, say}].
Publish `publish/<name>.json`: video or images (repo paths), caption, targets ["instagram","facebook","linkedin"], when, facebook_link? (official source link, added on Facebook and LinkedIn).
