# YouTube competitor research - build results (2026-12-31)

Branch `yt-competitors`. Extends the existing daily top-video study (`worker/trends/breakouts.py`, run for all 7 channels by
`trends.yml` at 6:40 AM Toronto). The Creative Commons research, the production pipelines and the existing libraries are unchanged.

## What was added
- **Discovery tracking**: every channel and video the niche searches return gets a first-seen date, so each cycle's new ones are known. No duplicates (keyed by channel id / video id).
- **Each competitor channel's normal**: median views of its last 15 uploads that are more than 7 days old. It comes from the channel's public RSS feed (0 API units), or from 1-unit API calls only when the feed fails. Up to 12 channels per channel per day; each is re-measured every 14 days.
- **Breakouts judged against that normal** (views / the channel's own median, 3x or more, channel normal of 1,000+ views), shown with upload age, views per day, engagement and length. Raw view counts alone are never called success.
- **Recent uploads**: the last of the 3 existing searches per study now covers the last 30 days instead of 2 years (same number of searches).
- **New channels each cycle**: up to 3 search phrases learned from breakout titles join each channel's search rotation.
- **History**: a dated snapshot per cycle (`data/research/<channel>/history/<date>.json`, 120 kept). Title and length features that breakouts over-use are marked *repeatedly successful* (3 of the last 5 cycles) or *fading* (2+ earlier cycles, none of the last 3).
- **Three improvements to test**: built only from measured numbers, each with its evidence. Candidates: formats that breakouts over-use, a keyword from breakout titles, length in our own format, title length, and pace from this channel's Creative Commons references. They go to the writers through `breakouts.text()`, which all 4 writer paths already call.
- **Identity guard**: a Shorts-only channel is never told to go long, a pace gap of 2x or more (a different format) is not suggested, and the channel's own length is never listed as a repeat.
- **After production** (`worker/learning/applied.py`): each published video is checked against the snapshot its writer saw, the latest one saved before the video's `created` time. The checks measure the title, the real duration and the script lines per minute. Anything that can't be measured is stored as null, never guessed. Once 72-hour views exist, videos that used a recommendation are compared with those that didn't; below 4 videos on each side it says "not enough data yet". Any recommendation that hasn't helped is marked lower priority in the writer block.
- **Daily report per channel**: `data/research/<channel>/reports/<date>.md`, with the 6 sections asked for.

## API usage and quota protection
- The research ceiling is **unchanged**: `YT_UNITS_PER_DAY` 1,200 + `EXTRA_UNITS` 900 = 2,100 units a day, of the Google project's free 10,000. Every new API call checks it first.
- The new module also has its own cap: **30 units per channel per day**.
- Channel normals come from **public RSS feeds first: 0 units**. In the laptop run: 0 API units for 238 channel normals.
- Searches: **no extra 100-unit searches**. The 30-day window replaced one of the 3 existing searches.
- If YouTube answers `quotaExceeded`, research marks its whole share as spent, and no research call runs again that day.
- Today's real research use before this change: 1,543 units. The expected extra is 0 to about 60 units a day, only when feeds fail.

## Test output (tests/test_competitors.py)
```
1. seven separate histories ok: ntm 10 channels, mot 10 channels, cpf 10 channels, lab 10 channels, tmrw 10 channels, orbit 10 channels, acorn 10 channels
2. normals ok: 10 channels measured; breakouts [('NTM Creator 0', 40.0), ('NTM Creator 2', 13.3), ('NTM Creator 4', 8.0), ('NTM Creator 6', 5.7), ('NTM Creator 8', 4.4)]
3. discovery ok: competitors: 1 new channel(s), 1 new video(s) today; 11 channels tracked
4. quota ok: 0 calls past the ceiling (2100 units), <= 30 units per page per day, quotaExceeded stops research
5. crash safety ok: discovery saved before the API calls
6. applied ok: {'question': True, 'topic:ntm': False, 'topic:hidden': False}
7. effect ok: used in 1 of 2 videos it was suggested for; not enough 72-hour views yet to judge
8. reports ok: ntm/reports/2027-01-21.md, mot/reports/2027-01-20.md, cpf/reports/2027-01-20.md, lab/reports/2027-01-20.md, tmrw/reports/2027-01-20.md, orbit/reports/2027-01-01.md, acorn/reports/2027-01-01.md
9. writer block ok: each channel's prompt has only its own competitors
10. public feeds ok: normals from RSS, 0 API units, fresh uploads excluded (median 4500 )
11. identity ok: a Shorts channel is never pushed long; a different-format pace is not suggested; own length never listed as a repeat
12. retries ok: a failed feed waits 3 days
ALL COMPETITOR TESTS PASS
```

Full suite: 18 of 18 pass (the 17 existing tests + test_competitors).

## Sample reports (real public data, laptop run 2026-12-31, 0 API units)
Made from main's real study libraries and the channels' public feeds; written to a temp folder, not to the repo.

### Notice the Mind - competitor research 2026-12-31

Public YouTube metadata only (titles, views, likes, comments, lengths, upload dates, channel sizes). Other creators' videos are not downloaded, so nothing here is about their visuals, narration or music.

#### New channels discovered
0 today (83 tracked in total)

#### New videos discovered
0 today (117 tracked in total)

#### Videos analysed
70 videos compared with their own channel's normal (40 channels have a measured normal: median of their last 15 uploads older than 7 days)

#### Most interesting findings
- [The Psychological Horror Hidden Inside The Panopticon 😳🔒 #shorts](https://www.youtube.com/watch?v=_ihghltSrZc) - Ak Facts Yt: 6,208,112 views = 100x+ their usual 23,995; 27 days old, 97 s, engagement 0.00%
- [How Patrick Jane Spots Liars](https://www.youtube.com/watch?v=uEQbz6EPgrk) - HP: 7,147,852 views = 100x+ their usual 15,088; 37 days old, 75 s, engagement 2.09%
- [Office body language (Look confident & dominating)](https://www.youtube.com/watch?v=UJ1jksjtVFk) - SantwinderSinghWaraich: 82,847,668 views = 100x+ their usual 54,776; 475 days old, 14 s, engagement 0.69%
- [This Reverse Psychology Trick Actually Worked 😂💊 #Shorts](https://www.youtube.com/watch?v=sViOq3Fmr1A) - Silent Mood : 18,270,550 views = 100x+ their usual 1,807; 164 days old, 21 s, engagement 0.41%
- [10 Psychology Tricks That Make You Difficult to Manipuate](https://www.youtube.com/watch?v=BGqgrUKdr1s) - Abhasa - Mental Health: 10,872,311 views = 100x+ their usual 98,959; 128 days old, 43 s, engagement 1.98%
- recent: [Make Them Miss You! 🔥 #shorts #DarkPsychology #MindGames](https://www.youtube.com/watch?v=HZF-30Hghxs) - MINDCONTROLFX: 82.2x their normal in 24 days
- history: 1 cycle(s) recorded (trends need 5+ cycles)

#### Three practical improvements to test
1. Test the word 'dark' in the title or topic, where it is true for the video (our own angle and facts) - 'dark' is in 12 of the 63 competitor breakouts; in none of our last 37 videos
2. Test titles of about 10 words - competitor breakouts' titles: median 10 words; ours: 7

#### Topics and formats to avoid repeating
- titles opening with 'Why ...': 18 of our last 27 - vary the opening
- recent titles: Why Spilling Coffee Makes You Likable | Why Being Ignored Literally Hurts | Did Your Question Just Rewrite Your Memory? | Why You Fall for the Compromise Trick | Why You Judge Strangers in 2 Seconds | Why People Look Away While Talking

### Unstoppable Steps - competitor research 2026-12-31

Public YouTube metadata only (titles, views, likes, comments, lengths, upload dates, channel sizes). Other creators' videos are not downloaded, so nothing here is about their visuals, narration or music.

#### New channels discovered
0 today (100 tracked in total)

#### New videos discovered
0 today (114 tracked in total)

#### Videos analysed
45 videos compared with their own channel's normal (32 channels have a measured normal: median of their last 15 uploads older than 7 days)

#### Most interesting findings
- [They All Walked Over Him... Then They Call Him Selfish. #reality   #animation](https://www.youtube.com/watch?v=_gygRLgkpIQ) - Blame Animation: 66,760,274 views = 100x+ their usual 29,079; 4 days old, 41 s, engagement 0.83%
- [They All Walked Over Him #motivation #mindset #boundaries #selfrespect #selfimpr](https://www.youtube.com/watch?v=vwNZPPng43s) - Unbent Animated: 32,598,728 views = 100x+ their usual 40,465; 7 days old, 37 s, engagement 0.56%
- [Motivation vs Discipline vs Obsession: Who Digs Out Of The Bear Cave First 🐻 #mo](https://www.youtube.com/watch?v=iFmr4i2EAB4) - DeepThought Animation: 56,634,982 views = 100x+ their usual 189,373; 18 days old, 36 s, engagement 0.61%
- [Talent vs Motivation vs Discipline #shorts #discipline #motivation](https://www.youtube.com/watch?v=NO1dkOTUp8Y) - Mind Frame: 49,284,881 views = 100x+ their usual 60,564; 18 days old, 22 s, engagement 0.58%
- [Mom Holds Your Hand. Dad Holds...](https://www.youtube.com/watch?v=5eMe-rxFWL4) - Past Present Future Loop: 17,939,859 views = 100x+ their usual 33,938; 7 days old, 38 s, engagement 1.68%
- history: 1 cycle(s) recorded (trends need 5+ cycles)

#### Three practical improvements to test
1. Test the word 'motivation' in the title or topic, where it is true for the video (our own angle and facts) - 'motivation' is in 8 of the 43 competitor breakouts; in none of our last 28 videos
2. Test a length near 36 s - median length of the 36 competitor breakouts in our format: 36 s; ours: 18 s
3. Test titles of about 9 words - competitor breakouts' titles: median 9 words; ours: 6

#### Topics and formats to avoid repeating
- 'grows' is in 3 of our last 28 titles
- 'dark' is in 3 of our last 28 titles
- recent titles: Why the trash can is full before the win | Scrolling vs Skipping | The 365-Day Shift | Hidden Growth vs Visible Proof | Your Shoulders Grew Stronger | Your Quiet Work Compounding | Only You Can Take That First Step

### CanPolymer - competitor research 2026-12-31

Public YouTube metadata only (titles, views, likes, comments, lengths, upload dates, channel sizes). Other creators' videos are not downloaded, so nothing here is about their visuals, narration or music.

#### New channels discovered
0 today (83 tracked in total)

#### New videos discovered
0 today (98 tracked in total)

#### Videos analysed
42 videos compared with their own channel's normal (35 channels have a measured normal: median of their last 15 uploads older than 7 days)

#### Most interesting findings
- [Car suspension rubbers: the making unveiled!](https://www.youtube.com/watch?v=h4vfQ2AhS6Y) - Fast workers: 76,495,795 views = 100x+ their usual 1,728; 622 days old, 29 s, engagement 0.93%
- [Recycling Waste Plastic to Make Red Pellets](https://www.youtube.com/watch?v=wxU1zm2r3XA) - Low Budget Process: 2,073,905 views = 100x+ their usual 19,693; 17 days old, 44 s, engagement 0.56%
- [How Plastic Pellets Are Made | Waste Plastic Recycling Process In Factory](https://www.youtube.com/watch?v=NUSJDuiYCCQ) - Low Budget Process: 2,161,710 views = 100x+ their usual 19,693; 20 days old, 22 s, engagement 0.33%
- [3D printing waste is recycled into filament, with precise color control#filament](https://www.youtube.com/watch?v=2oQWLiyBDyA) - 3DPANY: 22,645,866 views = 100x+ their usual 48,014; 282 days old, 57 s, engagement 1.69%
- [🇮🇳 Tiranga Colour Plastic Sui Injection Moulding Processing #independenceday # #](https://www.youtube.com/watch?v=YLtXdo8_w5U) - AI GYAN HINDI CHENAL : 8,048,494 views = 100x+ their usual 37,194; 105 days old, 11 s, engagement 0.80%
- history: 1 cycle(s) recorded (trends need 5+ cycles)

#### Three practical improvements to test
1. Test the word 'waste' in the title or topic, where it is true for the video (our own angle and facts) - 'waste' is in 12 of the 42 competitor breakouts; in none of our last 35 videos
2. Test titles of about 10 words - competitor breakouts' titles: median 10 words; ours: 7
3. Test the word 'recycling' in the title or topic, where it is true for the video (our own angle and facts) - 'recycling' is in 10 of the 42 competitor breakouts; in none of our last 35 videos

#### Topics and formats to avoid repeating
- 'resin' is in 6 of our last 25 titles
- 'hdpe' is in 4 of our last 25 titles
- 'melt' is in 4 of our last 25 titles
- recent titles: What is melt flow index (MFI)? Explained for resin | How to read a resin COA and why it differs from a  | LDPE vs HDPE for Blown Film: Key Processing Differ | How to Store Polyethylene Resin and Prevent Degrad | How to Read a Polymer Technical Data Sheet Correct | Melt Flow for Injection, Blow Molding & Film

### The Mind Lab - competitor research 2026-12-31

Public YouTube metadata only (titles, views, likes, comments, lengths, upload dates, channel sizes). Other creators' videos are not downloaded, so nothing here is about their visuals, narration or music.

#### New channels discovered
0 today (58 tracked in total)

#### New videos discovered
0 today (71 tracked in total)

#### Videos analysed
43 videos compared with their own channel's normal (37 channels have a measured normal: median of their last 15 uploads older than 7 days)

#### Most interesting findings
- [What Really Happens Inside Your Body After You Take Antibiotics? 💊🦠#YouTubeShort](https://www.youtube.com/watch?v=G_ZdvyccHc8) - SyncNexis Anatomy : 48,926,103 views = 100x+ their usual 26,350; 130 days old, 29 s, engagement 1.04%
- [Why Your Fingers Can Never Actually Touch 🫥#science #facts](https://www.youtube.com/watch?v=aQvq4ajH_oM) - MORGAR | Human History: 13,822,566 views = 100x+ their usual 26,354; 83 days old, 11 s, engagement 0.71%
- [How Does a Chicken Make an Egg? The Incredible Process 🥚 #science #chicken #egg ](https://www.youtube.com/watch?v=6Ij0mL5vmM8) - EcoplanturUSA: 17,154,259 views = 100x+ their usual 1,117; 107 days old, 41 s, engagement 1.04%
- [How Does a Chick Develop Inside an Egg? 🐣 | 21 Days Explained](https://www.youtube.com/watch?v=BffIITO6VRM) - AiEngineer: 20,856,387 views = 100x+ their usual 1,475; 140 days old, 51 s, engagement 1.22%
- [How Test Tube Babies Are Made? #ivf #pregnancy #shorts](https://www.youtube.com/watch?v=R6bxnMwamSA) - Health Cartoons: 54,193,109 views = 100x+ their usual 10,962; 399 days old, 113 s, engagement 2.21%
- recent: [You Can't Build This Animal](https://www.youtube.com/watch?v=YL7qMlHJgoc) - Who Built It?: 71.9x their normal in 17 days
- history: 1 cycle(s) recorded (trends need 5+ cycles)

#### Three practical improvements to test
1. Test the word 'animation' in the title or topic, where it is true for the video (our own angle and facts) - 'animation' is in 5 of the 38 competitor breakouts; in none of our last 35 videos
2. Test the word 'weird' in the title or topic, where it is true for the video (our own angle and facts) - 'weird' is in 3 of the 38 competitor breakouts; in none of our last 35 videos

#### Topics and formats to avoid repeating
- titles opening with 'Why ...': 33 of our last 35 - vary the opening
- 'brain' is in 7 of our last 35 titles
- 'loves' is in 4 of our last 35 titles
- 'feel' is in 3 of our last 35 titles
- recent titles: Why You Love Things You Built Yourself | Why You Cannot Process 2 Tasks at Once | Why You Secretly Think You Are Better Than Everyon | Why Healthy Friction Makes Relationships Unbreakab | Why You Check Your Phone for 1 Reward | Why Can't You Stop Checking Your Phone?

### Tomorrow Explained - competitor research 2026-12-31

Public YouTube metadata only (titles, views, likes, comments, lengths, upload dates, channel sizes). Other creators' videos are not downloaded, so nothing here is about their visuals, narration or music.

#### New channels discovered
0 today (57 tracked in total)

#### New videos discovered
0 today (74 tracked in total)

#### Videos analysed
54 videos compared with their own channel's normal (39 channels have a measured normal: median of their last 15 uploads older than 7 days)

#### Most interesting findings
- ["We can Time Travel to the Future, But Not The Past" - NeildeGrasse](https://www.youtube.com/watch?v=0BUdGmL7O_A) - MindKnowledgePower: 18,662,456 views = 100x+ their usual 4,651; 62 days old, 42 s, engagement 3.39%
- [MIT Explains the 12 Possible Endings for AI](https://www.youtube.com/watch?v=FLcrvMfHUJM) - Species | Documenting AGI: 19,141,363 views = 100x+ their usual 22,884; 277 days old, 2145 s, engagement 1.30%
- [Why We Can Travel to the Future But Not the Past #timetravel #astrophysics #bria](https://www.youtube.com/watch?v=AfknJaZbDXk) - THE IDEA BEHIND: 6,109,789 views = 100x+ their usual 1,395; 98 days old, 168 s, engagement 1.46%
- [How the internet actually works](https://www.youtube.com/watch?v=TrwST7qDyPA) - Broch Builds: 4,819,241 views = 100x+ their usual 1,288; 80 days old, 127 s, engagement 4.24%
- [Time Travel Possible? 🤔 #space #shorts #universe #solarsystem  #physics](https://www.youtube.com/watch?v=WC61hEFt7uk) - Galactic Mysteries : 4,908,153 views = 100x+ their usual 46,858; 108 days old, 22 s, engagement 1.74%
- history: 1 cycle(s) recorded (trends need 5+ cycles)

#### Three practical improvements to test
1. Test the word 'travel' in the title or topic, where it is true for the video (our own angle and facts) - 'travel' is in 4 of the 51 competitor breakouts; in none of our last 28 videos
2. Test about 7 lines (shots) a minute - this channel's Creative Commons references cut 7.3 times a minute; our last 28 videos: 13.8 lines a minute
3. Test the word 'space' in the title or topic, where it is true for the video (our own angle and facts) - 'space' is in 4 of the 51 competitor breakouts; in none of our last 28 videos

#### Topics and formats to avoid repeating
- 'computers' is in 3 of our last 28 titles
- recent titles: The Future of Heavy Lifting | Stealth Aircraft Are Invisible. Until Now. | You Can Now Grow Walls Out of Living Mushrooms | When Millions of Drones Fill Your Suburb | Why Flying YOU to Mars Is Almost IMPOSSIBLE | Why Your Earbuds Are Ditching Magnets

### Little Orbit - competitor research 2026-12-31

Public YouTube metadata only (titles, views, likes, comments, lengths, upload dates, channel sizes). Other creators' videos are not downloaded, so nothing here is about their visuals, narration or music.

#### New channels discovered
0 today (59 tracked in total)

#### New videos discovered
0 today (70 tracked in total)

#### Videos analysed
33 videos compared with their own channel's normal (27 channels have a measured normal: median of their last 15 uploads older than 7 days)

#### Most interesting findings
- [Winter Clothes for Kids ❄️🧥 #english  #kids  #preschool  #learning  #cartoon](https://www.youtube.com/watch?v=OpapHLHAs_c) - Kidshire: 2,186,474,015 views = 100x+ their usual 647,683; 296 days old, 22 s, engagement 0.46%
- [Baby Lala is sharing his food with Farm Animals | Good Manners for kids](https://www.youtube.com/watch?v=CvUw-xwfC8U) - Lalafun - Nursery Rhymes: 3,073,413,679 views = 100x+ their usual 857,431; 555 days old, 17 s, engagement 0.56%
- [Slippery Color Slides Song! 🌈 | Fun Learning for Kids #diva  #kidssongs #shorts](https://www.youtube.com/watch?v=jXDEpWY7aIE) - Lagu Kita: 1,050,050,693 views = 100x+ their usual 1,818,517; 314 days old, 21 s, engagement 0.52%
- [Magic Color Eggs | Learn Colors for Kids #Shorts #kidshorts](https://www.youtube.com/watch?v=vFYBhXduLnE) - Nono Kids TV: 205,758,083 views = 100x+ their usual 4,806; 71 days old, 75 s, engagement 0.97%
- [Bath Song Part 1 Telugu Shorts | Baby Ronnie | Minnu and Mintu Telugu Nursery Rh](https://www.youtube.com/watch?v=qTHpKwGTtMw) - Videogyan Telugu - Nursery Rhymes & Kids Songs: 1,672,415,257 views = 100x+ their usual 5,575; 669 days old, 18 s, engagement 0.39%
- history: 1 cycle(s) recorded (trends need 5+ cycles)

#### Three practical improvements to test
1. Test the word 'kids' in the title or topic, where it is true for the video (our own angle and facts) - 'kids' is in 24 of the 33 competitor breakouts; in none of our last 3 videos
2. Test titles of about 11 words - competitor breakouts' titles: median 11 words; ours: 5
3. Test the word 'cartoon' in the title or topic, where it is true for the video (our own angle and facts) - 'cartoon' is in 15 of the 33 competitor breakouts; in none of our last 3 videos

#### Topics and formats to avoid repeating
- recent titles: Captain Zoomi and the Great Snow Melt | The Secret Reef Builders | Bolt and the Sleeping Seed

### Acorn Lane Pals - competitor research 2026-12-31

Public YouTube metadata only (titles, views, likes, comments, lengths, upload dates, channel sizes). Other creators' videos are not downloaded, so nothing here is about their visuals, narration or music.

#### New channels discovered
0 today (61 tracked in total)

#### New videos discovered
0 today (75 tracked in total)

#### Videos analysed
42 videos compared with their own channel's normal (28 channels have a measured normal: median of their last 15 uploads older than 7 days)

#### Most interesting findings
- [Winter Clothes for Kids ❄️🧥 #english  #kids  #preschool  #learning  #cartoon](https://www.youtube.com/watch?v=OpapHLHAs_c) - Kidshire: 2,186,474,015 views = 100x+ their usual 647,683; 296 days old, 22 s, engagement 0.46%
- [Baby Lala is sharing his food with Farm Animals | Good Manners for kids](https://www.youtube.com/watch?v=CvUw-xwfC8U) - Lalafun - Nursery Rhymes: 3,073,413,679 views = 100x+ their usual 857,466; 555 days old, 17 s, engagement 0.56%
- [Nose Mess? Fixed! 🤧✨ Kids Learn Hygiene #kids #learning](https://www.youtube.com/watch?v=ujWNf4uhraA) - The Knewies: 1,221,054,244 views = 100x+ their usual 39,493; 352 days old, 15 s, engagement 0.54%
- [Slippery Color Slides Song! 🌈 | Fun Learning for Kids #diva  #kidssongs #shorts](https://www.youtube.com/watch?v=jXDEpWY7aIE) - Lagu Kita: 1,050,072,117 views = 100x+ their usual 1,818,517; 314 days old, 21 s, engagement 0.52%
- [LEARN ARABIC NUMBER ‼️✨#shorts #education #kids #kidslearning #preschool #learni](https://www.youtube.com/watch?v=nWYkLCch_VA) - Pixel ART: 298,127,469 views = 100x+ their usual 102,634; 100 days old, 21 s, engagement 0.38%
- history: 1 cycle(s) recorded (trends need 5+ cycles)

#### Three practical improvements to test
1. Test the word 'animals' in the title or topic, where it is true for the video (our own angle and facts) - 'animals' is in 11 of the 34 competitor breakouts; in none of our last 14 videos
2. Test titles of about 11 words - competitor breakouts' titles: median 11 words; ours: 5
3. Test the word 'song' in the title or topic, where it is true for the video (our own angle and facts) - 'song' is in 9 of the 34 competitor breakouts; in none of our last 14 videos

#### Topics and formats to avoid repeating
- 'otis' is in 3 of our last 14 titles
- 'bramble' is in 3 of our last 14 titles
- recent titles: Puddle and the Toy Train | Hazel and the Helping Paws | Granny Moss and the Big Hug | Otis Welcomes Sleepy Bramble | 🥚 Who HATCHES from Eggs? #kids #learning | 🦆 DRY DUCKS | #kids #learning

## Example: a recommendation reaching the writer, and the check after production
The real writer function for Unstoppable Steps (`worker/writer.py` `_working("mot")`) run on the sample research. The block below is inside its prompt:
```
COMPETITOR BREAKOUTS IN THIS CHANNEL'S NICHE (videos far above their OWN channel's normal, public YouTube data, 2026-12-31):
- "They All Walked Over Him... Then They Call Him Selfish. #reality   #animation" (Blame Animation): 100x+ its channel's usual views, 4 days old, 41 s
- "They All Walked Over Him #motivation #mindset #boundaries #selfrespect #selfimpr" (Unbent Animated): 100x+ its channel's usual views, 7 days old, 37 s
- "Motivation vs Discipline vs Obsession: Who Digs Out Of The Bear Cave First 🐻 #mo" (DeepThought Animation): 100x+ its channel's usual views, 18 days old, 36 s
- "Talent vs Motivation vs Discipline #shorts #discipline #motivation" (Mind Frame): 100x+ its channel's usual views, 18 days old, 22 s
- "Mom Holds Your Hand. Dad Holds..." (Past Present Future Loop): 100x+ its channel's usual views, 7 days old, 38 s
IMPROVEMENTS TO TEST (measured; use one or two only where they fit this channel's own rules and style):
1. Test the word 'motivation' in the title or topic, where it is true for the video (our own angle and facts) - 'motivation' is in 8 of the 43 competitor breakouts; in none of our last 28 videos
2. Test a length near 36 s - median length of the 36 competitor breakouts in our format: 36 s; ours: 18 s
3. Test titles of about 9 words - competitor breakouts' titles: median 9 words; ours: 6

```
The check `applied.py` runs after production, shown on the latest real Unstoppable Steps video (written before this research existed, so this shows the measurement, not an effect):
```
   latest real video: 2026-12-31-1843-mot | "Only You Can Take That First Step" | 21.1 s | 1 lines
   check: {'topic:motivation': False, 'length': False, 'title_words': True}
```
- **topic:motivation** false: the title doesn't contain the word.
- **length** false: 21.1 s is not within 30% of 36 s.
- **title_words** true: 7 words is within 2 of 9.

All 7 real writer prompts contain their own block, and none contains another channel's breakouts:
```
== ntm: real writer prompt 12,287 chars | competitor block present: True | other channels' breakouts in it: none
== mot: real writer prompt 12,258 chars | competitor block present: True | other channels' breakouts in it: none
== cpf: real writer prompt 7,784 chars | competitor block present: True | other channels' breakouts in it: none
== lab: real writer prompt 9,271 chars | competitor block present: True | other channels' breakouts in it: none
== tmrw: real writer prompt 9,707 chars | competitor block present: True | other channels' breakouts in it: none
== orbit: real writer prompt 13,053 chars | competitor block present: True | other channels' breakouts in it: none
== acorn: real writer prompt 9,872 chars | competitor block present: True | other channels' breakouts in it: none
```

## Limitations
- **Other creators' videos**: nothing is downloaded, watched or listened to (YouTube's Terms). So their hooks, first seconds, narration delivery, animation, editing rhythm, music and sound aren't analysed. Those are studied only in Creative Commons videos and our own, as before. For competitors, the hook is judged only by its title and thumbnail, and the story by its title, length and topic.
- **Captions** of other creators aren't read: the API only gives captions to the video's owner.
- **Kids shows**: full scripts exist only in 14-day workflow artifacts. Their checks use titles only (length and pace are recorded as null). The written-at time is estimated from the run schedule: Acorn is written at 7:40 PM the day before publishing, Little Orbit on its history date.
- **The research a video saw** is the latest daily snapshot saved before its `created` time. That matches the writer prompt, because research changes once a day. The prompt itself isn't logged.
- **Trends** (repeatedly successful / fading) need 5+ daily cycles before they say anything.
- **The effect on views** needs 4+ of our videos on each side with 72-hour views, so about 1 to 3 weeks per channel.
- **Keywords** come from titles and are sometimes broad ("kids", "animation"). They are worded as "where it is true for the video", and the writer keeps its own rules.
- **Feeds**: some channels' feeds fail (27 to 40 normals per channel in the laptop run, out of 40 tried each). A failed feed is retried after 3 days, or measured through the API within the caps.
- **Quota by project**: research calls use the first available YouTube login. Which Google Cloud project each login belongs to can't be seen from the laptop (the logins are GitHub secrets). The guarantee is that research stays within 2,100 units a day on whichever project it uses.
- **Not yet run in the cloud.** Nothing here has run in GitHub Actions. After approval and merge, the first real cycle runs in the 6:40 AM trends run.
