# Trimmed copy of Vybe's config.py: only what the agent and catalog need.
import os
import sys
from dotenv import load_dotenv

load_dotenv()

OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY", "")
OPENROUTER_DEFAULT_MODEL = os.getenv("OPENROUTER_DEFAULT_MODEL", "").strip()
# Music catalog: "ytmusic" (ytmusicapi, default) or "youtube" (official Data API, needs YOUTUBE_API_KEY)
VYBE_CATALOG = os.getenv("VYBE_CATALOG", "ytmusic").strip().lower()
YOUTUBE_API_KEY = os.getenv("YOUTUBE_API_KEY", "")
VERBOSE = "--detail" in sys.argv or os.getenv("VYBE_DETAIL") == "1"
