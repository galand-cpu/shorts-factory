# Competitor research: policy rework (2027-01-02)

Checked against the YouTube API Services Developer Policies (developers.google.com/youtube/terms/developer-policies) on 2027-01-02.
This branch replaces the design in `COMPETITOR-RESEARCH-2026-12-31.md` where the two disagree.

| Policy | First design (PR #55) | Now |
|---|---|---|
| III.E.4 - public statistics stored max 30 days, then refreshed or deleted | 120 daily snapshots; channel "normals" kept 14+ days | every figure carries `reported_on`; a video/channel not refreshed within 30 days is deleted; snapshots kept 30 days |
| III.E.4.h - no new or derived metrics | channel median ("normal"), views/median ratio, views per day, engagement rate, growth between snapshots | none; videos are listed by the view count YouTube reported |
| III.E.2 - no combining data across content owners | ratios built from several videos of a channel and compared across channels | each video keeps its own reported figures |
| III.D.1.c - one API project per API client | extra `videos.list`/`playlistItems` calls for normals | this module makes **0** API calls; the factory's existing searches stay inside their research ceiling in the same project |

What the reports and writers now get, labelled apart:
1. **YouTube performance (reported)** - views, likes, comments exactly as returned, with the date.
2. **Signals (metadata)** - counts of title/length features among those videos, next to our own recent videos. Suggestions to test, not proof.
3. **Not available** - retention, click-through, impressions, watch time, traffic sources, other creators' private analytics.

Still open (separate branch, production code): `worker/trends/breakouts.py` on `main` computes medians, views per day and views per subscriber from API data.
