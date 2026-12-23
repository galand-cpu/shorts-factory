# Instagram Trend Intelligence Engine

One trend researcher per Instagram page. It studies successful creators **in that page's niche only**, tracks the audio they use and what is rising or worn out, and gives the factory a ranked, licensed track for each Reel before it posts.

Code: `worker/trends/` · daily job: `.github/workflows/trends.yml` (6:40 AM Toronto) · data and reports: `data/trends/<page>/` · settings: `brand/trends/pages.json` · tests: `tests/test_trends.py`

## Pages

A page is researched when its Instagram keys exist: `IG_USER_ID` (Notice the Mind) or `IG_USER_ID_<BRAND>`. As of 2026-12-23:

| page | Instagram | niche | music role |
|---|---|---|---|
| ntm | @noticethemind | psychology: everyday facts and biases, stick figures | quiet background under the voice (18%) |
| mot | @theunstoppablesteps | motivation: almost wordless stick-figure films | main track over the film's own sound (45% / 85%) |
| cpf | @canpolymer | manufacturing: plastics, resin sourcing, factory stories | quiet background |

**Adding a page:** save its Instagram keys (`bin/save-meta-token.ps1 -Brand <brand>`). On the next daily run it is found automatically, and a profile is written into `pages.json` from its brand description (`ABOUT` in `worker/trends/pages.py`, or the free AI). Check the profile once and add `seed_competitors` you already know.

## Sources

| source | what | cost |
|---|---|---|
| Instagram Audio API (official) | licensed music for the page's moods, and what is trending now. **Only these tracks can be attached to our Reels.** | free |
| Apify `apify/instagram-reel-scraper` | recent Reels of the page's competitors: views, likes, comments, date, caption, audio (`musicInfo`) | about $2.60 per 1,000 Reels |
| Apify `data-slayer/instagram-search-reels` | Reels for a niche keyword: finds new creators | about $2.50 per 1,000 |
| Apify `khadinakbar/instagram-audio-scraper` | sounds: Reels using them now, trend rank now and before | sound rows a few tenths of a cent each |

The two tools named in the request ("Instagram Reels Trend Finder" and "Instagram Trending Audio Scraper") don't exist on the Apify Store under those names. These are the closest well-run matches (checked 2026-12-23: run success 99.7–100%, no login, public data only).

## Money: no surprise charges

- Apify's **Free plan** includes $5 a month and **pauses at the limit**. It cannot bill overage.
- The engine refuses to run on any paid Apify plan unless `APIFY_PAID_OK` is set.
- Its own budget is `budget.monthly_usd` = **$4.00**, below the free credit. Spending is logged in `data/trends/_spend.json`.
- Every Apify run carries `maxTotalChargeUsd` (Apify enforces it) and `maxItems`.
- Before each run, the account's real usage is read from Apify, and the engine stops at 95% of the account limit.
- Each page gets **one** paid job per day, rotating: competitors, then discovery, then sounds. Results are cached for 20 hours. About 3 pages × ~$0.04 a day comes to roughly $3.60 a month.
- No `APIFY_TOKEN` means Apify is skipped. Research continues on the free official source.

## Daily output per page (`data/trends/<page>/`)

- `reports/<date>.md` contains:
  - the top 10 audio opportunities;
  - emerging sounds;
  - the most-used sounds among successful competitors;
  - oversaturated sounds to avoid;
  - the best competitor Reels;
  - formats and hooks (patterns only, never their words).
- `latest.json` holds the same report in machine-readable form; the factory reads it.
- `reels.json` keeps 90 days of Reels.
- `creators.json` scores each creator on consistency (median views × hit rate × sample size), with an `in_niche` flag.
- `sounds.json` keeps sound history (Reels using each sound, by day).
- `licensed.json` lists the attachable tracks seen.

**Rules applied:**
- **Niche guard:** a creator counts only when most of their captions use the page's niche words. A viral gaming account never teaches the psychology page.
- **Consistency over one viral hit:** competitors need 3 or more Reels in the sample and at least 40% of them above the page's median.
- **Emerging:** growing 3% or more a day, or rising in trend rank, while still under 300k Reels.
- **Oversaturated:** 1.5M or more Reels, or used by 60% or more of the page's competitors.
- Other creators' "original audio" (usually their voice) is reported but **never** recommended for attaching.

## Before a video posts

`worker/app.py` `_post_due_reels` calls `trends.recommend(page, ...)`:

1. It takes the page's ranked audio plus a live licensed search for its mood.
2. It drops oversaturated tracks, original audio, songs used in the last 10 posts, and tracks shorter than the video.
3. It sets the role and volumes: background for voice videos, primary for wordless films.
4. It returns up to 3 options. Each is either `attach: true` (licensed: Instagram's `audio_configuration`) or a name and link to add by hand. If nothing fits, it returns nothing, so music is never forced.

The recommendation is saved on the job as `ig_audio_rec`. **The track is attached only when that page's `attach_music` is `true` in `pages.json`**, which needs the owner's approval. Every page starts at `false`.

The track always starts at its beginning, because the API has no start offset. Instagram can't preview a Reel with attached audio. YouTube and Facebook always keep our own soundtrack, because Instagram's library is licensed for Instagram only.

## Setup

1. Create a free Apify account at apify.com. Use the Free plan; it has no card and can't be charged.
2. Copy the API token (Settings, then API & Integrations), then run `powershell -ExecutionPolicy Bypass -File bin\save-apify-token.ps1` in canpolymer-factory. It reads the token from the clipboard, never prints it, and saves the GitHub secret `APIFY_TOKEN`.
3. To turn on automatic music for a page, set `"attach_music": true` for that page.

Tests: `python tests/test_trends.py` runs offline, with fake Apify and Instagram replies.
