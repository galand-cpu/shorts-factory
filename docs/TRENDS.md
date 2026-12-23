# Instagram Trend Intelligence Engine ($0)

One trend researcher per Instagram page. It studies successful creators **in that page's niche only**, keeps a database of their Reels and of the sounds seen around the niche, and gives the factory a ranked track for each Reel before it posts.

**Budget: $0.** There are no paid APIs, subscriptions, trials, credits or scraping platforms. Apify was removed on 2026-12-23 at the owner's request.

Code: `worker/trends/` · daily job: `.github/workflows/trends.yml` (6:40 AM Toronto, free GitHub runner) · data: `data/trends/` (JSON files in the repo) · settings: `brand/trends/pages.json` · tests: `python tests/test_trends.py`

## Sources: what is automatic and what is manual (tested 2026-12-23)

| Source | Retrieved automatically | Needs a person | Permanently free? |
|---|---|---|---|
| **Instagram Audio API** (Meta Graph API) | Yes, working now: music licensed for third-party use, searched by each page's moods; what's trending; attaching a track to our Reel | Nothing | Yes |
| **Business Discovery** (Meta Graph API) | Yes, after one key update: any public business/creator account's recent posts, with views, likes, comments, caption, date and link | One-time: re-issue the page keys with `instagram_manage_insights` (setup step 1). **It never says which sound a Reel uses.** | Yes |
| **Hashtag Search** (Meta Graph API) | **Not used.** It needs Meta's app review, and Meta only allows it for your own hashtag campaigns, brand sentiment or contests, not competitor research | – | Free, but not approved for this use |
| **Instagram Edits / the Instagram app** (trending audio) | No: there is no API | Look at Audio → Trending on the phone and note sounds in the inbox | Yes |
| **TikTok Creative Center** (trending songs) | No: there is no API for it, and TikTok's terms forbid "automated scripts to collect information" | Look at the chart (filter: approved for business use) and note songs | Yes |
| **Snaplytics** daily Instagram audio chart | No: there is no API or feed, and its terms forbid "spidering, crawling, or scraping" | Look at instagram-trending.snaplytics.io and note sounds with their links | Yes (no signup) |
| **Song used in a competitor's Reel** | No free API gives it | Open the Reel link from the report and note its sound | Yes |
| **Free Gemini** (the cloud n8n route already in use) | Yes: hook patterns from captions, weekly competitor suggestions (each verified by Business Discovery), profiles for new pages | Nothing | Yes (free tier, no billing) |

Nothing marked manual is pretended to be automatic. Every finding in the data says where it came from (`sources`).

## Pages

A page is researched when its Instagram keys exist: `IG_USER_ID` (Notice the Mind) or `IG_USER_ID_<BRAND>`.

| Page | Instagram | Niche | Music role |
|---|---|---|---|
| ntm | @noticethemind | psychology: everyday facts and biases | quiet background under the voice (18%) |
| mot | @theunstoppablesteps | motivation: almost wordless stick-figure films | main track over the film's own sound (45% / 85%) |
| cpf | @canpolymer | manufacturing: plastics, resin, factory stories | quiet background |

**Adding a page:** save its keys (`bin/save-meta-token.ps1 -Page "<Page name>" -Brand <brand>`). The next daily run finds it and writes its profile into `pages.json`. Every page keeps its own competitors, Reels, sounds, reports and recommendations. Niches never mix: a creator counts only when most of their captions use that page's niche words.

## What runs every day, per page

1. **Licensed music** (automatic): trending tracks plus each mood search, saved in `licensed.json`.
2. **Competitors** (automatic once Business Discovery works): up to 8 accounts. These are the page's `seed_competitors`, plus accounts verified as **in niche, successful and consistent**: 5 or more Reels, median views of 10,000 or more, and not carried by one viral video. Their Reels go into `reels.json` (90 days) and their stats into `creators.json`.
3. **New candidates** (automatic, weekly on Mondays): free Gemini suggests accounts, and each one is checked by Business Discovery before use. Accounts that don't exist, are off-niche or are one-hit are rejected and logged in `candidates.json`.
4. **Manual inbox** (`data/trends/inbox.csv`): sounds you noted. Each one is looked up in Instagram's licensed library by title and artist. If found it becomes **attachable**; otherwise it stays "add by hand".
5. **Analysis:**
   - *recurring*: seen in 2 or more sources, on 2 or more days, or in 2 or more competitor Reels;
   - *emerging*: first seen within 7 days, and rising in rank or in 2 or more sources;
   - *oversaturated*: 1.5M or more Reels, or 14 or more days on the charts.
6. **Report** `data/trends/<page>/reports/<date>.md`:
   - top 10 audio opportunities;
   - emerging sounds;
   - recurring sounds;
   - sounds to avoid;
   - best competitor Reels;
   - hooks and formats (patterns only, never their words);
   - the 5-minute manual checklist with links;
   - the run log.

## The manual inbox

Add rows to `data/trends/inbox.csv`, or tell Claude in chat and it adds them:

```
date,page,source,sound,artist,link,rank,uses,note
2026-12-24,all,snaplytics,Golden Hour,JVKE,https://www.instagram.com/reels/audio/123/,4,950K,
2026-12-24,mot,tiktok_cc,Some Song,Artist,,12,,approved for business
```

`page` = ntm, mot, cpf, or all. `source` = edits, instagram_app, tiktok_cc, snaplytics, competitor_reel, other. Or from a terminal: `python -m ci.trends add mot snaplytics "Golden Hour" "JVKE" "<link>" 4 950K`.

## Before a video posts (manual approval built in)

`worker/app.py` `_post_due_reels` calls `trends.recommend(page, ...)`:

- It ranks the page's audio and drops oversaturated tracks, other people's original audio, songs used in the last 10 posts, and tracks shorter than the video.
- It sets the role: background for voice videos, main track for wordless films.
- It returns up to 3 options, or **none if nothing fits**. Music is never forced.
- The recommendation is saved on the job (`ig_audio_rec`).
- A licensed track is attached **only if that page's `attach_music` is `true`**. All pages start at `false`, and turning one on is the owner's decision.
- Sounds that aren't licensed come back as a name and link to add by hand in the app.

The track always starts at its beginning, because the API has no start offset. YouTube and Facebook keep our own soundtrack, because Instagram's library is licensed for Instagram only.

## Setup

1. **Business Discovery (free, one time).** In Meta's Graph API Explorer, with app *NTM Autopost* and your personal Facebook profile, tick the existing permissions plus **`instagram_manage_insights`**, and also `ads_read` if a Page role came through Business Manager. Generate the token, extend it in the Access Token Debugger, and copy it. Then run `bin\save-meta-token.ps1` once per page:
   - with no options, for Notice the Mind;
   - `-Page CanPolymer -Brand cpf`;
   - `-Page "Unstoppable Steps" -Brand mot`.

   Then update the GitHub secret WORKER_ENV from `config/secrets/worker.env`.
2. Optional: add accounts you admire to `seed_competitors` in `pages.json`.
3. When you're happy with the picks, set `attach_music: true` for a page.
