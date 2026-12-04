# DHTIT fabrika: rules for the daily posts

Social media of Dhoma e Tregtisë dhe Industrisë Tiranë (DHTIT), Instagram + Facebook, run as a "semi-media" for business: newly published laws, decisions, deadlines and economic data, in Albania, the region and the EU. Owner: Mario Bineri (Head of Communications). All rules below were decided by Mario on 2026-12-04.

## The one rule above all
**Nothing is published without Mario's explicit approval.** Every post and Reel is sent to him as a draft; only an approved draft goes to Buffer.

## Sources (check every morning)
- Albania: Fletorja Zyrtare (qbz.gov.al), konsultimipublik.gov.al (draft laws), Kuvendi (parlament.al), Këshilli i Ministrave, Ministria e Financave dhe Ekonomisë, Tatimet (tatime.gov.al), Dogana (dogana.gov.al), Banka e Shqipërisë, INSTAT, AIDA, AKEP / ERE.
- Region: Kosovo, North Macedonia, Montenegro, Serbia (official gazettes, tax and customs), CEFTA. Post only when strong.
- EU: EUR-Lex, Access2Markets, European Commission (Growth Plan, enlargement), EU Delegation in Tirana. Italy and Greece only for big national news.
- Not for now: import-partner countries (Turkey, Germany, China...).

## What gets posted
- **Every item must have a visible link to business**: say which businesses it touches and how. Pure macro news without a business angle is not posted as such; find the angle or skip it.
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
