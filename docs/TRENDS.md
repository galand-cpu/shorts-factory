# Niche Content Intelligence + Trend Audio ($0)

Every day, one researcher per Instagram page. It researches the page's niche (topics, questions, successful creators and formats) and proposes **5–10 content ideas**; the ones that score **7+/10** go to the page's writer **automatically** (owner, 2026-12-23: no manual approval). Each idea cites real sources with links and dates. It also researches audio separately for each page.

**How an idea becomes a video (automatic):** a strict idea editor (free Gemini) marks every idea 1-10 on relevance, hook, originality, evidence and fit. **Every mark must be 7+**, and the idea must match one of the page's **checked facts** (`brand/story/lessons.json`), because the writers never teach a fact that isn't checked. Passing ideas join `data/research/<page>/queue.json` (kept for 10 days). The writer uses the oldest one, each only once, building the script on its angle, hooks and story. The script then still has to pass the writer's own 7/10 editor before it can post. Ideas that fail say why in the report.

## Every feature, labelled

| Feature | Label | How it actually works |
|---|---|---|
| Separate research profile per page (ntm, mot, cpf; new pages automatic) | FULLY AUTOMATED | `pages.json` → `research` per page |
| Niche topic research every day | FULLY AUTOMATED | YouTube Data API, Stack Exchange API, Wikipedia pageviews, Google News RSS, GDELT and Google Trends RSS, all free and official |
| 5–10 content ideas per page, with why, audience, hooks, story and format | FULLY AUTOMATED |
| 7/10 idea editor → straight to the writer (no manual approval) | FULLY AUTOMATED | Free Gemini writes them **only from the day's evidence**. An idea that cites no real evidence item is dropped. If fewer than 5 survive, the list is not padded |
| Avoid repeating published ideas | FULLY AUTOMATED | Compared with every published title (story/explain logs, scripts) and the last 30 days of ideas; similar ones are dropped |
| Source links and research dates | FULLY AUTOMATED | Every evidence item keeps its link, published date and fetch date (`data/research/<page>/evidence/<date>.json`) |
| Verified vs estimate | FULLY AUTOMATED | VERIFIED = a number the source published (views, likes, comments, pageviews, score). COMPUTED = our arithmetic on verified numbers. ESTIMATE = the AI's judgement (relevance, audience) |
| Creators and competitors on YouTube (niche top videos, channel stats over time) | FULLY AUTOMATED | YouTube Data API: public numbers only, capped at 1,200 of the project's free 10,000 daily units |
| Competitors on Instagram (Reels, views, likes, comments) | PARTIALLY AUTOMATED | Business Discovery, after the one-time key update below. It never shows which sound a Reel uses |
| Engagement metrics | FULLY AUTOMATED where a source publishes them | YouTube and Business Discovery give real numbers. News and trend feeds give none, and none are invented |
| Viewer questions | FULLY AUTOMATED | Question sentences in the top comments of the day's most-viewed niche video (YouTube API) and Stack Exchange questions |
| Emerging topics | FULLY AUTOMATED (COMPUTED) | Daily term counts across the evidence; a term is shown once there are 4+ days of history |
| Recurring successful formats | FULLY AUTOMATED (COMPUTED) | Median length and title patterns of the top niche videos |
| Trending audio per page | PARTIALLY AUTOMATED | The Audio API returns a selection of tracks for our accounts (**not the whole library**). App-only sounds come from you through the inbox |
| Manual audio submissions (Instagram app, Edits, TikTok, Snaplytics, competitor Reels) | MANUAL | `data/trends/inbox.csv`, `python -m ci.trends add …`, or tell Claude |
| Rising and declining sounds | FULLY AUTOMATED for API tracks; from your notes for app sounds | Today's trending position vs earlier days (`trending_history.json`), plus inbox rank and history |
| Rights check before attaching music | PARTIALLY AUTOMATED | We only attach tracks the API returned to that account as "authorized for third-party use". The API gives **no business/commercial-use flag** (tested 2026-12-23: each track has only id, title, artist, length, type), so the business page (cpf) never gets Instagram music attached; it keeps its own soundtrack. This is **not** a legal clearance, and attaching stays off until you turn it on |
| Key expiry and permissions | FULLY AUTOMATED check; MANUAL renewal | Every day each Meta key is checked (valid, expiry, data-access expiry, missing permissions), plus the YouTube logins. Problems appear in the report and on your phone. You renew; nothing is assumed to last forever |
| $0 enforcement | FULLY AUTOMATED | `worker/trends/net.py` refuses any host that is not on the free official list before sending. There is no paid fallback. YouTube use is capped |


**Budget: $0.** There are no paid APIs, subscriptions, trials, credits or scraping platforms. Apify was removed on 2026-12-23 at the owner's request.

Code: `worker/trends/` · daily job: `.github/workflows/trends.yml` (6:40 AM Toronto, free GitHub runner) · data: `data/trends/` (JSON files in the repo) · settings: `brand/trends/pages.json` · tests: `python tests/test_trends.py`

## Sources: what is automatic and what is manual (tested 2026-12-23)

| Source | Retrieved automatically | Needs a person | Permanently free? |
|---|---|---|---|
| **Instagram Audio API** (Meta Graph API) | Yes, working now: the selection of tracks Meta returns to our accounts as "authorized for third-party use" (not the whole library; differs from the app), searched by each page's moods; trending order; attaching a track to our Reel | Nothing | Yes |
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

1. **API music** (automatic): trending tracks plus each mood search, saved in `licensed.json`.
2. **Competitors** (automatic once Business Discovery works): up to 8 accounts. These are the page's `seed_competitors`, plus accounts verified as **in niche, successful and consistent**: 5 or more Reels, median views of 10,000 or more, and not carried by one viral video. Their Reels go into `reels.json` (90 days) and their stats into `creators.json`.
3. **New candidates** (automatic, weekly on Mondays): free Gemini suggests accounts, and each one is checked by Business Discovery before use. Accounts that don't exist, are off-niche or are one-hit are rejected and logged in `candidates.json`.
4. **Manual inbox** (`data/trends/inbox.csv`): sounds you noted. Each one is searched in what the Audio API returns to that page, by title and artist. If found it becomes **attachable**; otherwise it stays "add by hand".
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

## Free research sources (topics)

| Source | What it gives | Verified numbers | Limits |
|---|---|---|---|
| YouTube Data API v3 | most-viewed niche videos (30 days), creators, top comments | views, likes, comments, subscribers | our project's free 10,000 units/day; research uses at most 1,200 |
| Stack Exchange API | popular questions (psychology, engineering) | views, score, answers | 300 requests/day without a key |
| Wikipedia pageviews | interest in niche subjects | daily views | open data |
| Google News RSS | recent headlines with dates and links | none | public feed |
| GDELT | news articles (CanPolymer) | none | often busy; optional |
| Google Trends RSS | today's trending searches, kept only when in niche | none (usually no match) | public feed |

Reddit is **not** used, because its free API needs an approved app and its terms limit commercial use.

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
- A track the API returned is attached **only if that page's `attach_music` is `true`**. Owner turned it on for ntm and mot on 2026-12-23; cpf stays off (business page). If Instagram refuses a track, the Reel posts with its own sound.
- Sounds the API doesn't return come back as a name and link to add by hand in the app.

The track always starts at its beginning, because the API has no start offset. YouTube and Facebook keep our own soundtrack, because Instagram's music rights cover Instagram only.

**Rights, honestly:** "authorized for third-party use" is Meta's label for what the API offers our account. It is not a legal clearance. The API reports no eligibility or commercial-use information, so CanPolymer (a business page) keeps its own soundtrack. Anything else is your call before you switch attaching on.

## Setup

1. **Business Discovery (free, one time).** In Meta's Graph API Explorer, with app *NTM Autopost* and your personal Facebook profile, tick the existing permissions plus **`instagram_manage_insights`**, and also `ads_read` if a Page role came through Business Manager. Generate the token, extend it in the Access Token Debugger, and copy it. Then run `bin\save-meta-token.ps1` once per page:
   - with no options, for Notice the Mind;
   - `-Page CanPolymer -Brand cpf`;
   - `-Page "Unstoppable Steps" -Brand mot`.

   Then update the GitHub secret WORKER_ENV from `config/secrets/worker.env`.
2. Optional: add accounts you admire to `seed_competitors` in `pages.json`.
3. When you're happy with the picks, set `attach_music: true` for a page.
