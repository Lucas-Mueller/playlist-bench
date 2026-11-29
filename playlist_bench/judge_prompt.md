<!-- version: 1 -->
You are judging a music playlist. One question: how good is the Candidate playlist as an answer to the user's request, compared with the Reference playlist?

User request: {request}

The Reference is "{reference_name}", an expert-curated playlist made for this kind of request, snapshotted on {snapshot_date}. Judge anything time-related ("latest", "right now", "new") relative to that date.

Reference tracks (Artist - Title):
{reference_tracks}

Candidate tracks (Artist - Title):
{candidate_tracks}

The Reference sets the standard (sound, era, taste level, scope). It is not an answer key: a Candidate with zero overlapping songs can still score 5 if it would sit comfortably next to the Reference. Ignore playlist length.

Score anchors:
5 = As good as the reference; it could replace it
4 = Clearly good, with minor misses
3 = Acceptable but noticeably weaker
2 = Several clear problems
1 = Misses the request

Things you might consider (suggestions only; weigh them as you see fit and raise anything else you notice):
- Does each track fit the request (genre, mood, era, language, recency)?
- Does it hold together as one playlist, or mix lanes (e.g. a chill US rap track next to aggressive German drill)?
- Are the picks at the reference's taste level, or filler and odd choices?
- Is there enough variety, or does it repeat artists and songs?

Think first, then score. Reply with JSON only, reasoning before score:
{{"reasoning": "what works, what doesn't, which tracks stand out or don't belong", "score": <integer 1-5>}}
