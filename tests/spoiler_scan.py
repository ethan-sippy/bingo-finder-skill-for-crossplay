"""The default report must never give a word away, and extra flags must never name a sweep.

    python3 tests/spoiler_scan.py [seed]
"""
import contextlib
import functools
import io
import os
import re
import sys
import tempfile

import brute_force  # puts sweep/scripts on the path
import sweep as S

LABELS = set("CHECK OK SWEEP YES NO WORD WORDS POINTS TOP OTHER PLAYS LEGAL PLAY".split())


def run(*args):
    sys.argv = ["sweep.py", *args]
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        S.main()
    return out.getvalue()


def main():
    seed = int(sys.argv[1]) if len(sys.argv) > 1 else 1
    S.load_dawg = functools.lru_cache(None)(S.load_dawg)     # load once
    S.familiarity = functools.lru_cache(None)(S.familiarity)
    root = S.load_dawg()
    S.sweep_odds = lambda *a, **k: {}                        # numbers only, and slow
    positions = brute_force.play_positions(seed, 8)
    with_sweep = [p for p in positions if p[2]]
    without = [p for p in positions if not p[2]][::6]
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, "board.txt")
        for rows, rack, has_sweep, _ in with_sweep + without:
            with open(path, "w") as f:
                f.write("\n".join(rows))
            base = ("--rack", rack, "--board", path)
            moves = S.generate(root, [list(r) for r in rows], rack)
            sweeps = {m.word for m in moves if len(m.placed) == 7}
            words = {m.word for m in moves} | {w for m in moves for w in m.crosses}
            report = run(*base)
            assert ("SWEEP: YES" in report) == bool(sweeps) == has_sweep, report
            assert not (set(re.findall(r"\b[A-Z]{2,}\b", report)) - LABELS) & words, report
            assert not re.search(r"keep|letter|value|chance|swap keeps|obscure|everyday", report, re.I), report
            best = {}
            for m in moves:
                if len(m.placed) < 7:
                    best[m.word] = max(best.get(m.word, 0), m.score)
            if best:
                shown = [int(x) for x in re.findall(r"\d+", report.split("POINTS:")[-1])]
                assert shown == sorted(best.values(), reverse=True)[:5], report
            extra = "".join(run(*base, *f) for f in (["--hint", "3"], ["--hint", "3", "--easy"],
                                                     ["--plays"], ["--leaves"], ["--about"]))
            assert not any(re.search(rf"\b{w}\b", extra, re.I) for w in sweeps), "a sweep was named"
    print(f"no spoilers: {len(with_sweep)} positions with a sweep, {len(without)} without")


if __name__ == "__main__":
    main()
