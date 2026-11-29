"""Adapter: reads one request on stdin, prints one "Artist - Title" per line.

    OPENROUTER_API_KEY=... OPENROUTER_DEFAULT_MODEL=z-ai/glm-5.3-flash TAVILY_API_KEY=... \
    playlist-bench run --system vybe-glm --cmd "python systems/vybe/run.py"

Without TAVILY_API_KEY the agent runs without web search. Run from the repo root.
"""
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from services import agent  # noqa: E402

resp = asyncio.run(agent.initial_playlist("eval_user", sys.stdin.read().strip(), 10))
for s in resp.songs:
    print(f"{s.artist.strip()} - {s.title.strip()}")
