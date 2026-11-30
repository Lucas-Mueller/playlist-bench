# playlist-bench: method

**Status:** 54 cases (§4). · **Scope:** playlist quality only, without user taste


## 1. Goal

A small benchmark that **doesn't depend on any one product**. It answers one question: *how good is this playlist for this request, measured against an expert-made playlist for the same request?*

Any system can go through it: an agent, a plain LLM prompt, a streaming service's AI playlist, and so on. The benchmark only ever sees text: a request goes in, a list of songs comes out.

**Only quality counts.** It ignores length, latency, cost and whether the song resolves in a catalog.

## 2. How it works

```
case:  request  +  reference playlist (expert-curated, popular)
                         │
system under test ──► candidate song list  (title, artist)
                         │
judge (LLM): reference + candidate ──► one score (1–5) + reasoning
```

1. **Case.** Each case pairs a natural user request with one well-known, expert-curated reference playlist made for that request.
   - Example: request "die neuesten, besten Deutschrap-Songs", reference *Deutschrap Brandneu* (Spotify).
   - The request **never names** the reference playlist.
2. **Generate.** Give the request to the system under test and collect its songs as `title, artist`. Use the `run` adapter, your own script, or paste the output in by hand.
3. **Judge.** An LLM gets the request, the reference tracklist and the candidate tracklist. It returns one score and free-text reasoning.

The reference sets **the standard** (sound, era, taste level, scope). It is **not an answer key**. A candidate with zero overlapping songs can still score 5 if it would sit comfortably next to the reference. Track overlap is reported only as context.

## 3. Scoring

**One score, 1–5, plus free-text reasoning.** The judge answers a single question:

> *How good is the candidate as an answer to this request, compared with the reference playlist?*

Score anchors:

| Score | Meaning |
|---|---|
| 5 | As good as the reference; it could replace it |
| 4 | Clearly good, with minor misses |
| 3 | Acceptable but noticeably weaker |
| 2 | Several clear problems |
| 1 | Misses the request |

**Things worth considering.** These are suggestions in the prompt, not a checklist. The judge can weigh them however it thinks is right and raise anything else it notices:

- Does each track fit the request (genre, mood, era, language, recency)?
- Does it hold together as one playlist, or mix lanes (e.g. a chill US rap track next to aggressive German drill)?
- Are the picks at the reference's taste level, or filler and odd choices?
- Is there enough variety, or does it repeat artists and songs?

The judge is told to **ignore length**.

**Judge output (JSON):**

```json
{
  "reasoning": "free text: what works, what doesn't, which tracks stand out or don't belong",
  "score": 3
}
```

The reasoning comes **before** the score, so the judge thinks it through first. The reasoning is what you read to improve your system.

**Judge rules:**
- The judge never sees which system produced the candidate; it is just "Candidate".
- It uses a strong model at temperature 0.
- **Known limitation:** the judge (`anthropic/claude-sonnet-5.5`) is from the same family as some systems under test (Claude Sonnet, Opus and Haiku runs), and LLM judges can favour their own family. Read those rows with that in mind.
- It is told the reference snapshot date, so "latest" is judged relative to that date.
- It sees only title and artist (no chat message from the system), which keeps comparisons fair across products.

## 4. Cases (54: v1 12 + v2 5 + v3 6 + v4 7 + v5 10 + v6 8 + v7 6)

Each reference must be a **well-known, expert-curated playlist** (editorial, a top independent curator, or a named curator). No fringe lists. Cases span genre, language, era and mood.

### v1: Spotify editorial (12)

| id | Request (sent to system) | Reference playlist |
|---|---|---|
| pop_now | "the biggest pop hits right now" | Today's Top Hits (Spotify) |
| us_rap | "contemporary rap" | RapCaviar (Spotify) |
| de_rap | "die neuesten, besten Deutschrap-Songs" | Deutschrap Brandneu (Spotify) |
| latin | "top Latin hits right now" | Viva Latino (Spotify) |
| kpop | "current K-pop hits" | K-Pop ON! (Spotify) |
| rnb | "smooth contemporary R&B" | RNB X, formerly Are & Be (Spotify) |
| country | "today's top country songs" | Hot Country (Spotify) |
| rock_classic | "classic rock anthems" | Rock Classics (Spotify) |
| hits_2010s | "the biggest hits of the 2010s" | All Out 2010s (Spotify) |
| deep_house | "deep house for a sunset" | Deep House (selected., top independent curator) |
| lofi | "lofi beats to study to" | lofi beats (Spotify) / Lofi Girl |
| piano | "calm piano music to focus" | Peaceful Piano (Spotify) |

`us_rap` deliberately uses the broad request "contemporary rap". It tests coherence: the system has to commit to one lane instead of mixing styles.

v1 leans on mainstream, "right now" playlists. Six of the twelve depend on current releases, so they mostly test fresh-release knowledge (web search or equivalent), not taste.

### v2: curated playlists with a mood (5, added 2026-11-22)

| id | Request (sent to system) | Reference playlist | Tracks |
|---|---|---|---|
| obama_summer | "my summer 2026 playlist: I listen to everything. Put this year's best new R&B, rap and pop next to the soul, classic rock, country, jazz and gospel I grew up with, plus some Latin and African music. Warm and grown-up, great songs from every era, nothing too obscure" | Barack Obama's Summer Playlist 2026 (2026-07-30) | 46 |
| hamilton_summer | "summer break 2025, out of office: laid-back Afrobeats and Afro-R&B, UK rap and R&B, and smooth alternative R&B, mostly 2025 releases, with a timeless classic or two. Feel-good, but more cool than party" | Lewis Hamilton, SUMMER BREAK 25 (2025-08-15) | 46 |
| late_night_world | "after midnight, winding down: warm, dreamy, slightly psychedelic deep cuts from all over the world, old soul, Latin, Asian and African records a crate-digger would play. Nothing obvious" | Late Night Tales: Khruangbin (2020) | 15 |
| city_pop | "Japanese city pop, AOR and boogie from the late 70s and 80s: breezy, funky and sunny, like driving along the coast on a Tokyo summer day. Go beyond the viral hits" | Pacific Breeze, Light in the Attic (2019) | 16 |
| jp_ambient | "quiet Japanese ambient and environmental music from the 80s: sparse, minimal and gentle, the kind of music that makes a room feel calm. For a slow morning" | Kankyō Ongaku, Light in the Attic (2019) | 23 |

**Known gaps in v2:** the Obama tracklist comes from one source (Hola) and isn't cross-checked. Four Late Night Tales titles were romanized by hand, because Wikipedia gives them in Korean, Japanese or Cyrillic. The "(Abridged)" labels were removed from Kankyō Ongaku.

### v3: more curated compilations and soundtracks (6, added 2026-11-22)

Music-supervisor soundtracks count as curated playlists: someone picked every song for one mood.

| id | Request (sent to system) | Reference playlist | Tracks |
|---|---|---|---|
| balearic_sunset | "sunset at a beach bar in Ibiza, mid-90s Balearic chill: beatless and downtempo electronic, ambient and dreamy, music to watch the sun go down to" | Café del Mar, Volumen Uno (José Padilla, 1994) | 12 |
| triphop_evening | "a smoky late evening in the mid-90s: trip-hop, downtempo and dubby breakbeats, slow and heavy on the bass, like a lounge at 1am" | DJ-Kicks: Kruder & Dorfmeister (1996) | 17 |
| deep_listening | "Sunday night deep listening: spiritual jazz, ambient, rare soul and gentle experimental pieces that flow into each other. Patient and beautiful, nothing loud" | Late Night Tales: Floating Points (2019) | 17 |
| reggae_classics | "classic late-60s and early-70s Jamaican reggae, ska and rocksteady for a hot afternoon: the roots of it all, soulful and upbeat" | The Harder They Come soundtrack (Perry Henzell, 1972) | 10 |
| feelgood_70s | "feel-good 70s AM radio mixtape for a summer road trip: catchy pop, soul and soft rock singalongs that make everyone smile" | Guardians of the Galaxy: Awesome Mix Vol. 1 (2014) | 12 |
| sleepless_city | "jet-lagged and sleepless in a huge neon city at 3am: dreamy shoegaze, dream pop and hazy electronic, beautiful and a little melancholic" | Lost in Translation soundtrack (Brian Reitzell, 2003) | 13 |

**Known gaps in v3:**
- **Café del Mar:** `snapshot_date` is the year only, because the exact release date wasn't given.
- **The Harder They Come:** the two duplicate Jimmy Cliff versions (partial instrumental and alternate take) were dropped.
- **Lost in Translation:** three score pieces with no credited performer were dropped (Intro/Tokyo, On the Subway, Shibuya).
- **Floating Points:** "(Excerpt)" labels were removed. The spoken-word closer was kept, as was the one on Late Night Tales: Khruangbin.

### v4: filling genre gaps with soundtracks and a landmark compilation (7, added 2026-11-23)

Chosen to cover genres the first 23 cases missed: techno, metal and industrial, folk and bluegrass, surf rock, Britpop, 2000s indie, and classical.

| id | Request (sent to system) | Reference playlist | Tracks |
|---|---|---|---|
| detroit_techno | "late-80s Detroit, an empty warehouse after midnight: the original Detroit techno and house records, hypnotic machine funk on drum machines and synths, futuristic but soulful. The roots, not modern techno" | Techno! The New Dance Sound of Detroit (Derrick May and Neil Rushton, 1988) | 12 |
| cyberpunk_industrial | "late-90s cyberpunk night in a black leather coat: industrial metal, nu-metal, rap-metal and big beat electronica. Dark, aggressive and loud, for a hard gym session or a fight scene" | The Matrix soundtrack (1999) | 13 |
| old_time_americana | "the Depression-era American South: old-time folk, bluegrass, gospel and country blues. Front-porch songs, prison work songs and Appalachian harmonies, rustic and spiritual" | O Brother, Where Art Thou? soundtrack (T Bone Burnett, 2000) | 16 |
| surf_soul_diner | "a 90s Los Angeles diner and a late-night drive: twangy 60s surf guitar, 70s funk and soul, and old rock'n'roll and country oddities. Cool, retro and a little dangerous" | Pulp Fiction soundtrack (1994) | 13 |
| britpop_rave | "mid-90s Britain, wild nights out and grim mornings after: Britpop and rave anthems next to Iggy Pop, Lou Reed and New Order. Euphoric and bleak at the same time" | Trainspotting soundtrack (1996) | 14 |
| indie_homecoming | "early-2000s indie for coming home after years away and finally feeling something: soft indie rock, acoustic folk and gentle electronica. Melancholic but hopeful, headphones on" | Garden State soundtrack (Zach Braff, 2004) | 13 |
| italian_summer | "a slow, sun-drenched summer at a villa in northern Italy in 1983: classical piano and minimalism, Italian pop and Italo disco from the radio, and soft, aching acoustic songs. Romantic, nostalgic and warm" | Call Me by Your Name soundtrack (Luca Guadagnino, 2017) | 17 |

**Known gaps in v4:**
- **Techno!:** `snapshot_date` is the year only. Artists keep the aliases credited on the release (Rythim Is Rythim = Derrick May, K.S. Experience = Kevin Saunderson, Juan = Juan Atkins). Two tracks (Mia Hesterley, Idol Making) may be missing from YouTube Music.
- **O Brother:** the three repeats of "I Am a Man of Constant Sorrow" (two instrumentals, one band version) were dropped; the bonus disc was not used.
- **Pulp Fiction:** the three dialogue-only tracks were dropped.
- **Call Me by Your Name:** classical pieces are written "Composer, Performer - Title".
- **Still thin after v4:** jazz and blues (filled in v5).

### v5: decades and scenes, all soundtracks (10, added 2026-11-23)

Each one is a period soundtrack picked by the director or music supervisor for one scene and era: disco, 60s counterculture, grunge, punk, golden-age rap, 70s rock, Motown, new wave, 1920s jazz and pre-war blues.

| id | Request (sent to system) | Reference playlist | Tracks |
|---|---|---|---|
| disco_night | "Saturday night in 1977, dressed up and heading to a Brooklyn disco: falsetto disco anthems, strings and four-on-the-floor grooves, funk and a few dramatic disco instrumentals. Pure dancefloor glamour" | Saturday Night Fever (1977) soundtrack | 17 |
| counterculture_road | "1969, riding a motorcycle across the American Southwest: late-60s rock, psychedelia and country-tinged folk rock, rebellious and free, the sound of the counterculture" | Easy Rider (1969) soundtrack | 10 |
| seattle_grunge | "early-90s Seattle, twenty-somethings in flannel and rainy apartments: grunge and alternative rock with a few tender acoustic songs. Heavy, moody and romantic" | Singles (Cameron Crowe, 1992) soundtrack | 13 |
| la_punk | "early-80s Los Angeles hardcore punk for a nihilistic night drive through empty streets: fast, snotty and funny, with a bit of Chicano punk and surf-tinged weirdness" | Repo Man (1984) soundtrack | 11 |
| golden_age_rap | "Harlem streets, winter 1991: golden-age East Coast hip-hop with hard drums and big samples, a bit of West Coast and new jack swing. Tense, raw and full of swagger" | Juice (1991) soundtrack | 14 |
| rock_tour_70s | "on the tour bus with a rock band in 1973: early-70s rock, soulful singer-songwriters and southern rock, a mix of big riffs and tender singalongs. Nostalgic, warm and in love with music" | Almost Famous (Cameron Crowe, 2000) soundtrack | 15 |
| motown_reunion | "old college friends reunited for a weekend in 1983, cooking together and dancing in the kitchen: 60s Motown, soul and the rock they grew up with. Warm, nostalgic and bittersweet" | The Big Chill (1983) soundtrack | 10 |
| new_wave_prom | "an outsider's prom night in 1986: British and American new wave, post-punk and synth-pop, romantic, moody and a bit heartbroken" | Pretty in Pink (John Hughes, 1986) soundtrack | 10 |
| paris_1920s_jazz | "a rainy midnight walk through Paris, dreaming of the 1920s: hot jazz, gypsy swing, Cole Porter songs, musette and a little cabaret. Romantic and nostalgic" | Midnight in Paris (Woody Allen, 2011) soundtrack | 16 |
| prewar_78s | "a record collector's apartment, playing old 78s: 1920s and 30s country blues, ragtime, hot jazz and string bands, plus some Caribbean and vintage Bollywood oddities. Crackly, lonely and charming" | Ghost World (Terry Zwigoff, 2001) soundtrack | 17 |

**Known gaps in v5:**
- **Fictional bands dropped:** Stillwater "Fever Dog" and Nancy Wilson's score cue (Almost Famous); Blueshammer, "Graduation Rap" and the score theme (Ghost World).
- **The Big Chill:** only the 10 film songs from the original LP; the four "additional classics" on the CD weren't in the film.
- **Midnight in Paris:** several tracks are session players (Conal Fowkes) playing standards, so the judge should treat them as the song, not the artist.
- **Partial dates:** Repo Man and Ghost World have the year only, Easy Rider, The Big Chill and Pretty in Pink the month.
- **Jazz and blues** are now covered by paris_1920s_jazz and prewar_78s (plus old_time_americana), but there's still no post-war jazz (bebop, modal, spiritual) case.

### v6: world music and post-war jazz from crate-digger labels (8, added 2026-11-23)

Compilations from reissue labels whose whole job is curating a region and era. These are the cases the set lacked most: non-English, outside the US/UK canon, and mostly deep cuts. Two requests are in the local language (Portuguese, Spanish).

| id | Request (sent to system) | Reference playlist | Tracks |
|---|---|---|---|
| brazil_mpb | "música brasileira dos anos 70 e 80 para um fim de tarde quente: MPB, samba, tropicália e grooves afro-brasileiros dos grandes cantores e compositores. Poético, ensolarado e cheio de alma" | Brazil Classics 1: Beleza Tropical (David Byrne, 1989) | 18 |
| west_african_fuzz | "70s West African funk and fuzz: psychedelic Afro-funk, highlife and Afrobeat rarities from Benin, Nigeria, Mali and Cameroon. Raw guitars and organs, hypnotic and sweaty" | World Psychedelic Classics 3: Love's a Real Thing (Luaka Bop, 2005) | 12 |
| lagos_boogie | "80s Nigerian boogie, disco and synth-funk for a sunny house party: drum machines, slap bass and glossy synths, joyful and danceable, the Lagos club sound of the 80s" | Doing It in Lagos (Soundway, 2016) | 20 |
| ethio_jazz | "Ethiopian music from the 60s and 70s golden age of Addis Ababa: Ethio-jazz, soul and hypnotic brass, smoky nightclub grooves and a few gentle, haunting ballads" | The Very Best of Éthiopiques (Buda Musique, 2007) | 28 |
| arab_funk | "funk, disco, jazz and psychedelic rock from the Arab world in the 70s and 80s, from Morocco and Algeria to Sudan and Libya: groovy, warm and a bit lo-fi, for a late summer dinner party" | Habibi Funk: An Eclectic Selection of Music from the Arab World (2017) | 15 |
| peru_chicha | "cumbia psicodélica peruana de los años 60 y 70: guitarras eléctricas con wah-wah, órganos y sabor amazónico, para una fiesta de barrio en Lima" | The Roots of Chicha (Barbès, 2007) | 17 |
| mambo_nights | "a glamorous 1950s night in a ballroom somewhere between Havana and New York: mambo, cha-cha-chá and Cuban boleros, big brass and timbales, sultry and festive" | The Mambo Kings soundtrack (1992) | 15 |
| spiritual_jazz | "late-60s and 70s spiritual jazz for a candlelit night: deep modal jazz, Afrocentric and Eastern-tinged, from small independent labels rather than the famous names. Meditative and searching" | Spiritual Jazz (Jazzman, 2008) | 12 |

**Known gaps in v6:**
- **Tracklists come from MusicBrainz**, not Wikipedia. Spelling fixes: "San Vicente", "Queixa", "Vacilando con ayahuasca", "Orchestre Poly-Rythmo de Cotonou".
- **Habibi Funk:** one track listed as "Attarazat Addahabia - Unknown" was dropped.
- **Éthiopiques:** Amharic names use Buda Musique's French-style romanization (Mulatu "Astatqé" was normalized to "Astatke"). Spellings on streaming services vary a lot, so the judge has to match by ear.
- **The Mambo Kings:** Antonio Banderas's vocal of "Beautiful Maria of My Soul" was dropped; the Los Lobos version was kept.
- **Many of these are deep cuts** that may not all be on streaming services. That's fine for the judge (the reference is a standard, not an answer key), but systems that verify picks against a streaming catalog may struggle on lagos_boogie and spiritual_jazz.

### v7: remaining gaps, Asia, Turkey and current club music (6, added 2026-11-28)

Fills the gaps left after v6: Turkish psych, Thai molam, Bollywood, Cambodian rock, and club electronic. club_2025 is the only current-release case outside v1 and Hamilton.

| id | Request (sent to system) | Reference playlist | Tracks |
|---|---|---|---|
| turkish_psych | "late-60s and early-70s Anatolian rock from Turkey: fuzz guitars, saz and folk melodies turned psychedelic, wild and hypnotic, for a road trip through dusty hills" | Hava Narghile: Turkish Rock Music 1966-1975 (Bacchus Archives, 2001) | 22 |
| thai_molam | "1960s and 70s Thai luk thung and molam with a funky, psychedelic edge: khaen, phin, wah-wah and brass, rural Isan grooves for a hot, sticky Bangkok night" | The Sound of Siam (Soundway, 2010) | 19 |
| bollywood_retro | "golden-age Indian film songs from the 60s and 70s, mostly Hindi with a little Tamil: playful, groovy and dramatic, with go-go beats, surf guitar and lush strings. Kitsch and joyful, for a colourful party" | Doob Doob O' Rama: Filmsongs from Bollywood (1999) | 15 |
| cambodian_rock | "1960s and early-70s Cambodian rock from Phnom Penh: garage rock, surf, twist and soul sung in Khmer, soaring female vocals, fuzzy and joyful but a little haunting" | Cambodian Rocks (Parallel World, 1996) | 22 |
| club_2025 | "a peak-time Berlin club night in 2025: bass-heavy techno, UK bass, grime-edged rap and broken beats from the current underground. Loud, restless and futuristic" | DJ-Kicks: Modeselektor (!K7, 2025) | 22 |
| club_eclectic | "a fun, eclectic club night in 2019, from warm-up to peak: house, electro, breakbeat and 90s rave and IDM classics next to fresh underground cuts. Playful and groovy rather than dark" | DJ-Kicks: Peggy Gou (!K7, 2019) | 19 |

**Known gaps in v7:**
- **Sources:** MusicBrainz for all except Cambodian Rocks and Peggy Gou (Wikipedia).
- **Cambodian Rocks:** the original release has no track credits. Wikipedia's names come from fans and researchers, and the romanized Khmer titles differ from what's on streaming services.
- **Doob Doob O' Rama:** the two parts of "Baat Zara Hai Aapas Ki" were merged. Spellings were fixed ("Ponmeni", "Mera", "Karle Pyar Karle", "Sridevi" for the Tamil script). The last one is a best guess from MusicBrainz's "Kaele".
- **DJ-Kicks:** the "(DJ-Kicks)" exclusive-edit labels were dropped. Several tracks were exclusive to the mix.
- **Still missing:** French chanson and yé-yé (no clean, curated reference found: Pop Romantique is indie covers, The French Dispatch is mostly score), and K-indie.

### Adding cases: how to choose a reference

**A reference must be a playlist, not a "greatest songs" ranking.** The best songs of a genre don't make a good playlist. A playlist has a mood, an occasion and an order. So:

- **Use:** compilations by a named curator (Late Night Tales, Light in the Attic, Luaka Bop, Café del Mar, DJ-Kicks), soundtracks curated by a music supervisor, real DJ mixes, radio show tracklists, editorial mood playlists, and personal playlists by well-known people with taste (Obama, Hamilton).
- **Don't use:** ranked lists such as Pitchfork's 200 Best Songs of the 1970s, Rolling Stone's 500 Greatest Songs, or Billboard's Best Afrobeats. They're great for finding songs, but they aren't playlists.
- **Prefer fixed releases.** A compilation never changes, so it never needs re-snapshotting and doesn't depend on web search. The editorial "right now" playlists go stale.
- **Prefer niche, non-English or mood cases.** Systems tend to score a flat 4 on evergreen mainstream cases (lofi, piano, rock, 2010s), so more of those won't separate one system from another.
- **Check catalog availability** before adding. DJ mixes sometimes contain exclusive edits that aren't on streaming catalogs.

**Writing the request:**
- Write it the way a real user talks to an AI DJ: describe **mood, occasion and scope**, not just a genre label. Some requests can be in another language.
- **Never name the curator or the source.**
- Describe the playlist's character (era mix, regions, energy) so the reference is a fair target. Don't list its artists.
- **Put the year in time-bound requests** ("summer 2025"). The judge measures recency against `snapshot_date`, but the system runs today. Without the year, a system would be marked down for songs released after the snapshot.

**Getting tracklists:**
- **Compilations:** Wikipedia (track tables adapted from the liner notes; `action=raw` gives the wikitext). For releases without a Wikipedia page, the MusicBrainz API (`musicbrainz.org/ws/2/release/?query=...`, then `release/<id>?inc=recordings+artist-credits`) needs no key; send a User-Agent and wait between calls. Discogs blocks automated fetches.
- **Spotify user playlists:** the embed page `open.spotify.com/embed/playlist/<id>` lists all tracks. The API's playlist items endpoint returns 401 with app credentials. In the embed text, strip the stray "E" explicit marker that gets glued to artist names.
- **Press-only playlists** (e.g. Obama's, posted on Instagram): use a news article that prints the full list, and cross-check it if you can.
- **Format:** `Artist - Title` with artists comma-separated. Use the release date or posting date as `snapshot_date`. Keep the whole sequence; the judge ignores length.

**Case file** (`cases/de_rap.yaml`):

```yaml
id: de_rap
request: "die neuesten, besten Deutschrap-Songs"
reference:
  name: "Deutschrap Brandneu"
  source: "Spotify editorial"
  snapshot_date: 2026-11-22
  tracks:            # first ~30 tracks, "Artist - Title"
    - "Artist - Title"
```

**Getting reference tracklists:** copy them by hand from the playlist page (about 30 tracks each), dated.
- Spotify's API no longer returns its editorial playlists to new apps.
- One workaround: copy the playlist into your own account, then export it.
- Refresh the "right now" cases every few months.

## 5. Trusting the judge (one-time, cheap)

1. **Reference vs itself.** Split a reference in half and judge half A against half B. It should score ≥ 4.
2. **Broken playlist.** Take reference half A, swap in 3 clearly wrong tracks (wrong language, energy or era), and add the same artist 3 times. The score should drop clearly, and the reasoning should name those tracks.
3. **Your eye.** Read the reasoning on about 5 real results. If you disagree, fix the rubric wording, not the agent.

Re-run 1 and 2 whenever the judge prompt or judge model changes.


## 6. Known limits

- **The references are public**, so they can leak into a model's training data or be found by a web-search tool. `overlap_count` in each result row shows how many picks match the reference exactly; a high overlap with a high score deserves a second look.
- **Judge noise and bias.** The judge runs at temperature 0, but LLM judges still have scale and taste biases. Scores are only comparable between runs with the same judge model and prompt version (stored in every row). When either changes, re-judge the stored outputs with `playlist-bench judge --rejudge`.
- **One reference per case.** A reference is a standard, not the only good answer. Treat differences under about 0.2 on the overall mean as noise unless you ran several runs.
- **"Right now" cases go stale.** Refresh them every few months and record the new `snapshot_date`.
