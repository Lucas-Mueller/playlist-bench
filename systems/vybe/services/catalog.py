"""Catalog lookups for the agent.

Two backends, picked by `VYBE_CATALOG`:
- `ytmusic` (default): YouTube Music's internal API via ytmusicapi. No key, but unofficial.
- `youtube`: the official YouTube Data API v3 (`YOUTUBE_API_KEY`). search.list costs 100 of
  the 10,000 daily quota units, so about 100 uncached searches a day.
Both return the same raw shape, so scoring, live filtering and caching are shared.

Each track carries an `_item` (name, artists, videoId, thumbnail, duration, album) for the
agent's scoring and the YouTube player.
"""
import asyncio
import html
import re
import threading
import unicodedata
from functools import lru_cache
from typing import Optional

import httpx
from ytmusicapi import YTMusic

import config

_SEARCH_LIMIT = 5
_CONCURRENCY = asyncio.Semaphore(4)
_local = threading.local()

_BRACKETS = re.compile(r"\[[^\]]*\]|\((?:feat|ft|featuring|with)\b[^)]*\)|\([^)]*remaster[^)]*\)", re.I)
_DASH_SUFFIX = re.compile(r"\s+-\s+(?:.*remaster.*|(?:feat|ft|featuring)\b.*)$", re.I)


class CatalogUnavailable(Exception):
    """YouTube Music is unreachable."""


def _client() -> YTMusic:
    if not hasattr(_local, "client"):
        _local.client = YTMusic()
    return _local.client


def _norm(text: str) -> str:
    """Lowercase, drop accents, remaster/feat/bracket noise and punctuation."""
    text = unicodedata.normalize("NFKD", text or "")
    text = "".join(c for c in text if not unicodedata.combining(c)).lower()
    text = _BRACKETS.sub(" ", text)
    text = _DASH_SUFFIX.sub("", text)
    text = re.sub(r"[^\w\s]", " ", text)
    return " ".join(text.split())


def _words_contain(a: str, b: str) -> bool:
    return f" {a} " in f" {b} " or f" {b} " in f" {a} "


def _score_track(track: dict, expected_title: str, expected_artist: str) -> int:
    """Score a catalog result. 0 = reject (artist or title doesn't match),
    2 = normalized-partial title match, 3 = exact title match."""
    ea = _norm(expected_artist)
    if not any(
        (na := _norm(a["name"])) and ea and (na == ea or _words_contain(na, ea))
        for a in track["artists"]
    ):
        return 0
    if track["name"].lower() == expected_title.lower():
        return 3
    et, tt = _norm(expected_title), _norm(track["name"])
    if not et or not tt:
        return 0
    if et == tt:
        return 3
    if _words_contain(et, tt):
        return 2
    return 0


def _plain(query: str) -> str:
    """Strip field operators the model may add: track:"x" artist:"y" -> x y."""
    return " ".join(re.sub(r'\b(?:track|artist|album|year):', " ", query).replace('"', " ").split())


def _duration(r: dict) -> int:
    if isinstance(r.get("duration_seconds"), int):
        return r["duration_seconds"]
    secs = 0
    for part in (r.get("duration") or "").split(":"):
        secs = secs * 60 + (int(part) if part.isdigit() else 0)
    return secs


def _track(r: dict) -> dict:
    artists = [a["name"] for a in r.get("artists") or [] if a.get("name")]
    thumbs = r.get("thumbnails") or []
    thumb = max(thumbs, key=lambda t: t.get("width", 0))["url"] if thumbs else ""
    thumb = re.sub(r"=w\d+-h\d+", "=w544-h544", thumb)
    album = (r.get("album") or {}).get("name") or ""
    return {
        "title": r["title"],
        "artist": ", ".join(artists),
        "year": str(r.get("year") or ""),
        "_item": {
            "name": r["title"],
            "artists": [{"name": a} for a in artists],
            "videoId": r["videoId"],
            "thumbnail": thumb,
            "duration": _duration(r),
            "album": album,
        },
    }


# "(Live)", "- Live at ...", album "Live At The London Palladium" -- but not "Live and Let Die".
_LIVE_TITLE = re.compile(r"[(\[-]\s*live\b", re.I)
_LIVE_ALBUM = re.compile(r"^live\b|[(\[-]\s*live\b|\blive (?:at|in|from|on)\b", re.I)


def _is_live(r: dict) -> bool:
    return bool(_LIVE_TITLE.search(r.get("title") or "") or _LIVE_ALBUM.search((r.get("album") or {}).get("name") or ""))


_YT_API = "https://www.googleapis.com/youtube/v3"
_VIDEO_NOISE = re.compile(r"\s*[(\[][^)\]]*\b(?:official|video|audio|lyrics?|visuali[sz]er|hd|4k)\b[^)\]]*[)\]]", re.I)
_ISO_DURATION = re.compile(r"PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?")


def _iso_seconds(value: str) -> int:
    m = _ISO_DURATION.fullmatch(value or "")
    return sum(int(n or 0) * f for n, f in zip(m.groups(), (3600, 60, 1))) if m else 0


def _data_api_raw(item: dict, details: dict) -> dict:
    """Map a Data API search result to the ytmusicapi raw shape.
    Art Tracks come from "<Artist> - Topic" channels; other uploads are often "Artist - Title"."""
    sn = item["snippet"]
    title, channel = html.unescape(sn["title"]), html.unescape(sn["channelTitle"])
    if channel.endswith(" - Topic"):
        artist = channel[: -len(" - Topic")]
    elif " - " in title:
        artist, title = title.split(" - ", 1)
    else:
        artist = re.sub(r"\s*VEVO$", "", channel)
    thumbs = sn.get("thumbnails") or {}
    return {
        "title": _VIDEO_NOISE.sub("", title).strip(),
        "artists": [{"name": artist.strip()}],
        "videoId": item["id"]["videoId"],
        "year": "",
        "duration_seconds": _iso_seconds(details.get("contentDetails", {}).get("duration")),
        "album": None,
        "thumbnails": [{"url": t["url"], "width": t.get("width", 0)} for t in thumbs.values()],
    }


def _data_api_search(query: str) -> list[dict]:
    if not config.YOUTUBE_API_KEY:
        raise RuntimeError("YOUTUBE_API_KEY is not set")
    key = config.YOUTUBE_API_KEY
    with httpx.Client(timeout=10) as http:
        r = http.get(f"{_YT_API}/search", params={
            "part": "snippet", "q": query, "type": "video", "videoCategoryId": "10",
            "maxResults": _SEARCH_LIMIT, "key": key,
        })
        r.raise_for_status()
        items = [i for i in r.json().get("items", []) if i.get("id", {}).get("videoId")]
        if not items:
            return []
        r = http.get(f"{_YT_API}/videos", params={
            "part": "contentDetails,status", "id": ",".join(i["id"]["videoId"] for i in items), "key": key,
        })
        r.raise_for_status()
    details = {v["id"]: v for v in r.json().get("items", [])}
    # Only embeddable videos can play in our player; videos.list costs 1 unit.
    return [_data_api_raw(i, details[i["id"]["videoId"]]) for i in items
            if details.get(i["id"]["videoId"], {}).get("status", {}).get("embeddable")]


def _ytmusic_search(query: str) -> list[dict]:
    return _client().search(query, filter="songs", limit=_SEARCH_LIMIT)


@lru_cache(maxsize=2048)
def _search_sync(query: str) -> tuple:
    results = _data_api_search(query) if config.VYBE_CATALOG == "youtube" else _ytmusic_search(query)
    want_live = re.search(r"\blive\b", query, re.I) is not None
    return tuple(
        _track(r) for r in results
        if r.get("videoId") and r.get("title") and (want_live or not _is_live(r))
    )


async def search(query: str) -> list[dict]:
    q = _plain(query)
    if not q:
        return []
    async with _CONCURRENCY:
        try:
            return list(await asyncio.to_thread(_search_sync, q))
        except Exception as e:
            raise CatalogUnavailable(f"Music catalog ({config.VYBE_CATALOG}) unavailable: {e}") from e


def format_track(t: dict) -> str:
    return f"{t['artist']} - {t['title']}" + (f" ({t['year']})" if t["year"] else "")


async def verify(title: str, artist: str) -> Optional[dict]:
    """Return the best title+artist match across one or two queries, or None."""
    best, best_score = None, 1
    for q in (f"{artist} {title}", title):
        for t in await search(q):
            score = _score_track(t["_item"], _norm(title), _norm(artist))
            if score > best_score:
                best, best_score = t, score
        if best_score >= 3:
            break
    return best
