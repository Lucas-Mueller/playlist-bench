"""Judge self-check. Run after changing the judge prompt or model: playlist-bench sanity <case_id>

1. Half of the reference judged against the other half: expect >= 4.
2. The same half with 3 off-topic tracks and 3 by one artist swapped in: expect a clear drop.
"""
from .common import load_cases
from .judge import judge_call


def run(case_id: str) -> None:
    cases = load_cases()
    case = cases[case_id]
    tracks = case["reference"]["tracks"]
    half = len(tracks) // 2
    a, b = tracks[:half], tracks[half:2 * half]

    out = judge_call(case, a, reference=b)
    print(f"[1] half A vs half B (expect >= 4): {out['score']}\n{out['reasoning']}\n")

    other_id = next(c for c in cases if c != case_id and cases[c].get("genre") != case.get("genre"))
    wrong = cases[other_id]["reference"]["tracks"][:3]
    artist = max((t.split(" - ")[0] for t in a), key=lambda x: sum(t.startswith(x + " - ") for t in a))
    same_artist = [t for t in a if t.startswith(artist + " - ")][:1] * 3
    out = judge_call(case, wrong + a[3:] + same_artist, reference=b)
    print(f"[2] broken: 3 tracks from '{other_id}' + 3x '{artist}' (expect clear drop): {out['score']}\n{out['reasoning']}")
