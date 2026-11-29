# Vybe (system under test)

A snapshot of the application behind the `vybe-*` entries in `results/`: an LLM DJ agent that picks songs with a tool loop (YouTube Music catalog search, optional Tavily web search), verifies every pick against the catalog and replaces missing ones.

- **Source:** Vybe repo, commit `58ccc0f` (2026-11-29). Only the agent, catalog lookup and logger are copied (`services/agent.py` holds the system prompt and tool loop). The web app, accounts and frontend are left out.
- **Not the exact code of every run.** The runs in `results/` were made between 2026-11-22 and 2026-11-29 on earlier commits of the same agent; each system's `outputs/<system>/_meta.json` lists the commit it ran on (`vybe_git`, `-dirty` means uncommitted changes). The early `vybe-baseline*` runs used a Spotify catalog that no longer exists in this snapshot.
- **Run it:** `pip install -r systems/vybe/requirements.txt`, set `OPENROUTER_API_KEY`, `OPENROUTER_DEFAULT_MODEL` and optionally `TAVILY_API_KEY` (web search on), then use the adapter from the repo root, as shown in `run.py`. `ytmusicapi` needs no login.
- **Settings behind the model comparison:** 10 songs per playlist, one run per case, temperature 0.7, reasoning effort per model as in each `_meta.json`, at most 2 web searches per playlist.
