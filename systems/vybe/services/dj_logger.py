from rich.console import Console
from config import VERBOSE

_c = Console()


def log_tool_call(i: int, cap: int, name: str, args: dict, result: str):
    """Log a tool call with iteration, name, key argument, and result summary."""
    if not VERBOSE:
        return

    key_arg = args.get("query", "") if name == "search_web" else ""
    n_lines = len([line for line in result.split("\n") if line.strip()])
    label = "results" if name == "search_web" else "items"

    line = f"  [bold cyan][{i}/{cap}][/] [cyan]{name}[/]([yellow]{key_arg}[/]) [dim]→ {n_lines} {label}[/]"
    _c.print(line)


def log_agent_response(dj_response):
    """Log agent's final response with picked songs count and message preview."""
    if not VERBOSE:
        return

    n_songs = len(dj_response.songs)
    message = dj_response.message
    if len(message) > 60:
        message = message[:57] + "..."

    line = f"  [green]✓[/] picked {n_songs} songs  [dim]· \"{message}\"[/]"
    _c.print(line)
