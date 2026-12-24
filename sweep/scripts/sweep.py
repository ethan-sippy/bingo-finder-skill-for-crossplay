#!/usr/bin/env python3
"""Spoiler-safe sweep finder and play benchmark for NYT Crossplay (stdlib only).

The default report is only: is there a sweep, how many, and the top scores. It never contains a
playable word, a word length or the tiles kept, so it is safe for the user to see. Every other
detail needs its own flag.

  sweep.py --rack "AEINRS?"                      rack only
  sweep.py --rack "AEINRS?" --board board.txt    rack + board
  sweep.py --board board.txt                     board only (check + unseen tiles)

board.txt: 15 rows of 15 cells. '.' empty, CAPITAL = tile, lowercase = blank played as that
letter. Spaces between cells are ignored. Rack: '?' = blank.
"""
import argparse, array, gzip, os, random, sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "..", "data")
N = 15
SWEEP = 40
AZ = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
VOWELS = "AEIOU"
VALUES = dict(A=1, B=4, C=3, D=2, E=1, F=4, G=4, H=3, I=1, J=10, K=6, L=2, M=3, N=1, O=1, P=3,
              Q=10, R=1, S=1, T=1, U=2, V=6, W=5, X=8, Y=4, Z=10)
COUNTS = Counter(dict(A=9, B=2, C=2, D=4, E=12, F=2, G=3, H=3, I=8, J=1, K=1, L=4, M=2, N=5, O=8,
                      P=2, Q=1, R=6, S=5, T=6, U=3, V=2, W=2, X=1, Y=2, Z=1))
COUNTS["?"] = 3

_TOP = ["3L . . 3W . . . 2L . . . 3W . . 3L",
        ". 2W . . . . 3L . 3L . . . . 2W .",
        ". . . . 2L . . . . . 2L . . . .",
        "3W . . 2L . . . 2W . . . 2L . . 3W",
        ". . 2L . . 3L . . . 3L . . 2L . .",
        ". . . . 3L . . 2L . . 3L . . . .",
        ". 3L . . . . . . . . . . . 3L .",
        "2L . . 2W . 2L . . . 2L . 2W . . 2L"]
PREM = [r.split() for r in _TOP]
PREM += PREM[6::-1]                       # symmetric top/bottom; the centre has no bonus
LM = [[{"2L": 2, "3L": 3}.get(p, 1) for p in r] for r in PREM]
WM = [[{"2W": 2, "3W": 3}.get(p, 1) for p in r] for r in PREM]

# Leave model: points of future value for tiles kept. Fitted by self-play on Crossplay's own tiles
# ("full" table, github.com/Ali-H-Anjum/crossplay-analyzer, MIT). See data/SOURCES.md.
TILE = dict(A=-.16, B=-.63, C=-1.22, D=-1.31, E=.45, F=-3.68, G=.10, H=-2.80, I=-1.88, J=1.84,
            K=1.90, L=-.05, M=-.54, N=-1.47, O=-2.46, P=-1.43, Q=-9.62, R=-.52, S=4.17, T=-2.03,
            U=-2.68, V=-2.35, W=-1.41, X=.42, Y=-1.58, Z=4.40)
TILE["?"] = 20.55
DUP = dict(A=-4.16, B=-2.78, C=-6.17, D=-5.17, E=-3.66, F=1.59, G=-3.85, H=-4.68, I=-5.88, L=-5.49,
           M=-4.24, N=-6.37, O=-2.85, P=-2.43, R=-7.30, S=-5.70, T=-5.09, U=-5.61, V=-4.83,
           W=-4.18, Y=-3.56)
DUP["?"] = -9.69
BAL = {2: -1.626, 3: -1.933, 4: -2.150, 5: -2.246, 6: -2.530}
PAIR = {"QU": 12.27, "GN": 3.25, "EV": 2.15, "CH": 3.06, "IN": 1.53, "EQ": -2.30, "DE": 1.49,
        "ER": 1.10, "LR": -1.38, "?I": 1.23, "EI": .96, "CG": -2.46, "LN": -1.41, "DT": -1.38}
SHARE = sum(COUNTS[v] for v in VOWELS) / (100 - COUNTS["?"])


def leave_value(tiles):
    c = Counter(tiles)
    v = sum(TILE[t] * n + (DUP.get(t, 0) * (n - 1) if n > 1 else 0) for t, n in c.items())
    letters = sum(n for t, n in c.items() if t != "?")
    if letters >= 2:
        vow = sum(c[x] for x in VOWELS)
        v += BAL[min(letters, 6)] * (vow - letters * SHARE) ** 2
    for p, b in PAIR.items():
        if c[p[0]] and c[p[1]]:
            v += b
    return v


# ---------------------------------------------------------------- word graph
def own_list():
    """Path of a list the user built with tools/build_data.py, or None."""
    path = os.path.join(DATA, "my-words.dawg.gz")
    return path if os.path.exists(path) else None


def load_dawg(name="words.dawg.gz"):
    """Root node: {letter: (child node, ends_a_word)}."""
    path = own_list() or os.path.join(DATA, name)
    a = array.array("I")
    with gzip.open(path) as f:
        a.frombytes(f.read())
    if sys.byteorder == "big":
        a.byteswap()
    nodes = {0: {}}
    starts, new = [], True
    for i in range(1, len(a)):
        if new:
            starts.append(i)
            nodes[i] = {}
        new = bool(a[i] >> 6 & 1)
    for s in starts:
        n, i = nodes[s], s
        while True:
            e = a[i]
            n[AZ[e & 31]] = (nodes[e >> 7], bool(e >> 5 & 1))
            if e >> 6 & 1:
                break
            i += 1
    return nodes[a[0]]


def is_word(root, w):
    n, end = root, False
    for ch in w:
        if ch not in n:
            return False
        n, end = n[ch]
    return end


def anagrams(root, rack):
    """Every word using all the tiles in `rack` ('?' = any letter)."""
    left, out = Counter(rack), set()

    def go(n, word, k):
        for ch, (child, end) in n.items():
            t = ch if left[ch] else "?" if left["?"] else None
            if not t:
                continue
            left[t] -= 1
            if k == 1:
                if end:
                    out.add(word + ch)
            else:
                go(child, word + ch, k - 1)
            left[t] += 1
    go(root, "", len(rack))
    return out


# ---------------------------------------------------------------- move generation
class Move:
    __slots__ = ("word", "r", "c", "down", "score", "placed", "leave", "value", "crosses", "opens")

    def cells(self):
        return [(self.r + i, self.c) if self.down else (self.r, self.c + i)
                for i in range(len(self.word))]


def generate(root, board, rack):
    """Every legal play. When a blank could stand on several squares it goes where it costs least."""
    have = Counter(rack)
    moves, seen = [], set()
    empty = not any(ch != "." for row in board for ch in row)

    for down in (False, True):
        g = [list(x) for x in zip(*board)] if down else board
        lm = [list(x) for x in zip(*LM)] if down else LM
        wm = [list(x) for x in zip(*WM)] if down else WM
        # cross-checks: allowed letters and existing score for the perpendicular word
        check = [[None] * N for _ in range(N)]
        for r in range(N):
            for c in range(N):
                if g[r][c] != ".":
                    continue
                a = r
                while a > 0 and g[a - 1][c] != ".":
                    a -= 1
                b = r
                while b < N - 1 and g[b + 1][c] != ".":
                    b += 1
                if a == b:
                    continue
                pre = "".join(g[i][c] for i in range(a, r))
                post = "".join(g[i][c] for i in range(r + 1, b + 1))
                n, ok = root, set()
                for ch in pre.upper():
                    n = n[ch][0] if ch in n else {}
                for ch, (child, end) in n.items():
                    if (is_word(child, post.upper()) if post else end):
                        ok.add(ch)
                pts = sum(VALUES[x] for x in pre + post if x.isupper())
                check[r][c] = (ok, pts, pre.upper(), post.upper())

        for r in range(N):
            row, chk = g[r], check[r]
            anchors = [c for c in range(N) if row[c] == "." and (
                (empty and r == 7 and c == 7) or chk[c] or
                (c > 0 and row[c - 1] != ".") or (c < N - 1 and row[c + 1] != "."))]

            def record(word, end):
                start = end - len(word)
                new = [(c, word[c - start]) for c in range(start, end) if row[c] == "."]
                if not new:
                    return
                at = lambda c: (c, r) if down else (r, c)
                key = (frozenset((at(c), ch) for c, ch in new))
                if key in seen:
                    return
                seen.add(key)
                mult = 1
                for c, _ in new:
                    mult *= wm[r][c]
                total = sum(VALUES[row[c]] for c in range(start, end)
                            if row[c] != "." and row[c].isupper()) * mult
                gain, crosses = [], []
                for c, ch in new:
                    k = chk[c]
                    w = lm[r][c] * mult
                    if k:
                        w += lm[r][c] * wm[r][c]
                        total += k[1] * wm[r][c]
                        crosses.append(k[2] + ch + k[3])
                    gain.append((VALUES[ch] * w, c, ch))
                need, used, blanks = Counter(ch for _, ch in new), Counter(), set()
                for ch, k in need.items():
                    used[ch] = min(k, have[ch])
                    if k > have[ch]:
                        used["?"] += k - have[ch]
                        cheapest = sorted(q for q in gain if q[2] == ch)
                        blanks.update(c for _, c, _ in cheapest[:k - have[ch]])
                total += sum(p for p, c, _ in gain if c not in blanks)
                if len(new) == 7:
                    total += SWEEP
                m = Move()
                m.word, m.down, m.score, m.crosses = word, down, total, crosses
                m.r, m.c = at(start)
                m.placed = {at(c): (ch.lower() if c in blanks else ch) for c, ch in new}
                m.leave = "".join(sorted((have - used).elements()))
                moves.append(m)

            def right(c, n, end, word, anchor):
                """Extend from column c; `word` so far ends just before c."""
                if c < N and row[c] != ".":
                    ch = row[c].upper()
                    if ch in n:
                        right(c + 1, n[ch][0], n[ch][1], word + ch, anchor)
                    return
                if end and c > anchor and len(word) > 1:
                    record(word, c)
                if c == N:
                    return
                allowed = chk[c][0] if chk[c] else None
                for ch, (child, e) in n.items():
                    if allowed is not None and ch not in allowed:
                        continue
                    t = ch if left[ch] else "?" if left["?"] else None
                    if t:
                        left[t] -= 1
                        right(c + 1, child, e, word + ch, anchor)
                        left[t] += 1

            def left_part(word, n, limit, anchor):
                right(anchor, n, False, word, anchor)
                if limit == 0:
                    return
                for ch, (child, _) in n.items():
                    t = ch if left[ch] else "?" if left["?"] else None
                    if t:
                        left[t] -= 1
                        left_part(word + ch, child, limit - 1, anchor)
                        left[t] += 1

            left, prev = Counter(have), -1
            for a in anchors:
                if a > 0 and row[a - 1] != ".":
                    s = a
                    while s > 0 and row[s - 1] != ".":
                        s -= 1
                    n, word = root, "".join(row[s:a]).upper()
                    for ch in word:
                        n = n[ch][0] if ch in n else {}
                    right(a, n, False, word, a)
                else:
                    left_part("", root, a - prev - 1, a)
                prev = a
    return moves


# ---------------------------------------------------------------- board reading and checks
def read_board(path):
    text = sys.stdin.read() if path == "-" else open(path).read()
    rows = [l.replace(" ", "").replace("\t", "") for l in text.splitlines() if l.strip()]
    bad = [f"row {i + 1} has {len(r)} cells" for i, r in enumerate(rows) if len(r) != N]
    if len(rows) != N or bad:
        sys.exit("BOARD FORMAT: need 15 rows of 15 cells; got %d rows. %s" % (len(rows), "; ".join(bad)))
    for i, r in enumerate(rows):
        for ch in r:
            if ch != "." and not (ch.isascii() and ch.isalpha()):
                sys.exit(f"BOARD FORMAT: row {i + 1} has the character {ch!r}; use '.', A-Z or a-z")
    return [list(r) for r in rows]


def check_board(known, board, rack):
    """(problems that mean a misread, words not in `known`, tiles not seen yet)."""
    out, unknown = [], []
    tiles = [(r, c) for r in range(N) for c in range(N) if board[r][c] != "."]
    if tiles:
        if board[7][7] == ".":
            out.append("the centre square (row 8, column 8) is empty: the whole board may be shifted")
        todo, group = [tiles[0]], {tiles[0]}
        while todo:
            r, c = todo.pop()
            for q in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):
                if q not in group and 0 <= q[0] < N and 0 <= q[1] < N and board[q[0]][q[1]] != ".":
                    group.add(q)
                    todo.append(q)
        if len(group) < len(tiles):
            loose = [t for t in tiles if t not in group]
            small = loose if len(loose) <= len(group) else sorted(group)
            out.append("tiles not connected to the rest at " +
                       ", ".join(f"row {r + 1} col {c + 1}" for r, c in small[:6]))
    for down in (False, True):
        g = [list(x) for x in zip(*board)] if down else board
        for i, row in enumerate(g):
            s = "".join(row).upper()
            j = 0
            while j < N:
                if s[j] == ".":
                    j += 1
                    continue
                k = j
                while k < N and s[k] != ".":
                    k += 1
                if k - j > 1 and not is_word(known, s[j:k]):
                    where = (f"column {i + 1}, rows {j + 1}-{k}" if down else
                             f"row {i + 1}, columns {j + 1}-{k}")
                    unknown.append(f"{s[j:k]} ({where})")
                j = k
    seen = Counter(ch if ch.isupper() else "?" for r, c in tiles for ch in board[r][c]) + Counter(rack)
    over = [f"{t} x{n} (only {COUNTS[t]} exist)" for t, n in sorted(seen.items()) if n > COUNTS[t]]
    if over:
        out.append("too many of: " + ", ".join(over))
    return out, unknown, COUNTS - seen


# ---------------------------------------------------------------- helpers for the report
def familiarity():
    with gzip.open(os.path.join(DATA, "familiarity.txt.gz"), "rt") as f:
        a, b = f.read().split("\n")
    fam, unc = set(a.split()), set(b.split())
    return lambda w: 0 if w in fam else 1 if w in unc else 2


LEVEL = ["an everyday word", "a less common word", "an obscure word most players won't know"]


def sweep_odds(root, keeps, unseen, trials=1500, seed=7):
    """Chance that each keep, topped up to seven from the unseen tiles, holds a 7-letter word."""
    sevens = set()

    def go(n, w):
        for ch, (child, end) in n.items():
            if len(w) == 6:
                if end:
                    sevens.add("".join(sorted(w + ch)))
            else:
                go(child, w + ch)
    go(root, "")
    one = {s[:i] + s[i + 1:] for s in sevens for i in range(7)}
    pool, out = list(unseen.elements()), {}
    for keep in keeps:
        k = 7 - len(keep)
        if len(pool) < k:
            continue
        rng, hit = random.Random(seed), 0
        for _ in range(trials):
            hand = list(keep) + rng.sample(pool, k)
            b = hand.count("?")
            s = "".join(sorted(x for x in hand if x != "?"))
            if b == 0:
                hit += s in sevens
            elif b == 1:
                hit += s in one
            else:
                hit += any("".join(sorted(s + x)) in one for x in AZ) if b == 2 else 1
        out[keep] = hit / trials
    return out


def keeps_of(rack):
    ks = {""}
    for t in rack:
        ks |= {"".join(sorted(k + t)) for k in ks}
    return [k for k in ks if len(k) < len(rack)]


def opens_triple(board, m):
    """True if the play leaves a tile touching an empty 3W square nothing touched before."""
    placed = set(m.placed)
    for r, c in placed:
        for q in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):
            if 0 <= q[0] < N and 0 <= q[1] < N and PREM[q[0]][q[1]] == "3W" \
                    and board[q[0]][q[1]] == "." and q not in placed:
                near = ((q[0] + 1, q[1]), (q[0] - 1, q[1]), (q[0], q[1] + 1), (q[0], q[1] - 1))
                if not any(0 <= a < N and 0 <= b < N and board[a][b] != "." for a, b in near):
                    return True
    return False


def area(m):
    cs = m.cells()
    r, c = sum(x for x, _ in cs) / len(cs), sum(y for _, y in cs) / len(cs)
    v = "top" if r < 5 else "bottom" if r > 9 else "middle"
    h = "left" if c < 5 else "right" if c > 9 else "centre"
    return "centre" if (v, h) == ("middle", "centre") else f"{v} {h}"


def describe(m):
    word = "".join(m.placed.get(q, ch) for q, ch in zip(m.cells(), m.word))
    s = f"{word}  {m.score} pts, {'down' if m.down else 'across'} from row {m.r + 1}, column {m.c + 1}"
    if m.crosses:
        s += ", also making " + ", ".join(m.crosses)
    return s


def gives_away(word, sweep):
    """A play that is the sweep word, part of it, or built on it would spoil the hunt."""
    return word in sweep and len(word) >= 5 or sweep in word


def top_scores(moves, n=5):
    """Best score of each different word, highest first."""
    best = {}
    for m in moves:
        best[m.word] = max(best.get(m.word, 0), m.score)
    return ", ".join(map(str, sorted(best.values(), reverse=True)[:n]))


def plural(n, s):
    return f"{n} {s}" + ("" if n == 1 else "s")


def hint_lines(level, word, m=None, count=0):
    out = [f"hint 1: it is {len(word)} letters long" + (
        f" and runs {'down' if m.down else 'across'}, around the {area(m)} of the board"
        if m else "")]
    if level >= 2:
        out.append(f"hint 2: it starts with {word[0]}")
    if level >= 3:
        out.append(f"hint 3: it ends with {word[-2:]}" +
                   (f" and starts at row {m.r + 1}, column {m.c + 1}" if m else ""))
    return out


# ---------------------------------------------------------------- modes
def rack_only(root, rack, a):
    fam = familiarity()
    unseen = COUNTS - Counter(rack)
    if len(rack) == 7:
        words = sorted(anagrams(root, rack) - a.exclude, key=lambda w: (fam(w), w))
        if a.guess:
            print(f"GUESS: {'yes, that is a sweep with these tiles' if a.guess in words else 'no, that is not a sweep with these tiles alone'}")
            return
        if a.hint and words:
            print("\n".join(hint_lines(a.hint, words[0])))
            return
        if a.reveal:
            print("SWEEPS (spoiler):", ", ".join(words) or "none in these seven tiles")
            return
        if not (a.about or a.leaves):
            print("SWEEP IN THESE TILES ALONE:", f"YES, {plural(len(words), 'word')}" if words else "NO")
            if not words:
                fits = any(ch in w for ch in AZ for w in anagrams(root, rack + ch) - a.exclude)
                print("SWEEP WITH THE RIGHT BOARD TILE:", "possible" if fits else "no")
            print("Points need the board.")
            return
        if a.about and words:
            print(f"SWEEPS: the easiest is {LEVEL[fam(words[0])]}")
        by = {}
        if a.about and rack.count("?") < 2:
            for ch in AZ:
                w = [x for x in anagrams(root, rack + ch) - a.exclude if ch in x]
                if w:
                    by[ch] = min(fam(x) for x in w)
        if by:
            easy = [c for c, f in by.items() if f < 2]
            hard = [c for c, f in by.items() if f == 2]
            print("  8-letter sweep possible through a board tile:",
                  " ".join(easy) or "-", f"(obscure only: {' '.join(hard)})" if hard else "")
        elif a.about and rack.count("?") < 2:
            print("  8-letter sweep through a board tile: none with any single letter")
        elif a.about:
            print("  8-letter sweeps not listed: with two blanks nearly every letter works")
    else:
        print(f"SWEEP: NO (a sweep needs seven tiles, this rack has {len(rack)})")
    if not a.leaves:
        return
    ks = sorted(((leave_value(k), k) for k in keeps_of(rack) if k), reverse=True)
    best = []
    for size in range(1, min(6, len(rack) - 1) + 1):
        best.append(next(((v, k) for v, k in ks if len(k) == size)))
    odds = sweep_odds(root, [k for _, k in best], unseen)
    print("BEST TILES TO KEEP, by how many (value; chance of holding a 7-letter sweep next turn)")
    for v, k in best:
        print(f"  {len(k)}: {k:<7}{v:+6.1f}  {odds.get(k, 0):4.0%}")
    if len(rack) == 7 and words:
        print("SWAP: not with a sweep in hand, unless it won't fit on the board")
        return
    v, k = max([(0.0, "")] + ks)
    typical = sorted(x for x, y in ks if len(y) in (2, 3, 4)) or [0]
    print(f"SWAP: best swap keeps {k or 'nothing'} (value {v:+.1f}). As a rule of thumb, any play worth about "
          f"{max(5, round(v - typical[len(typical) // 2]))}+ points beats swapping.")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--rack", default="", help="your tiles, ? for a blank")
    p.add_argument("--board", help="board file, or - for stdin")
    p.add_argument("--bag", type=int, help="tiles left in the bag as the app shows it (default: worked out)")
    p.add_argument("--hint", type=int, choices=(1, 2, 3), help="spoiler: 1 length/area, 2 first letter, 3 ending")
    p.add_argument("--easy", action="store_true", help="with --hint: hint at the easiest sweep, not the best")
    p.add_argument("--plays", action="store_true", help="spoiler: name the best non-sweep plays")
    p.add_argument("--reveal", action="store_true", help="spoiler: name the sweeps")
    p.add_argument("--about", action="store_true",
                   help="detail: do the sweeps need board tiles, and how well known are they")
    p.add_argument("--leaves", action="store_true", help="detail: tiles to keep, and whether to swap")
    p.add_argument("--try", dest="guess", default="", help="check a word the user found")
    p.add_argument("--exclude", default="", help="comma-separated words Crossplay has rejected")
    p.add_argument("--force", action="store_true", help="carry on although the board check found problems")
    a = p.parse_args()
    a.exclude = {w.strip().upper() for w in a.exclude.split(",") if w.strip()}
    a.guess = a.guess.strip().upper()
    rack = a.rack.upper().replace(" ", "").replace(",", "").replace("_", "?").replace("*", "?")
    if any(t not in COUNTS for t in rack) or len(rack) > 7:
        sys.exit("RACK FORMAT: up to seven letters, ? for a blank")
    if not rack and not a.board:
        sys.exit("give --rack, --board or both")
    root = load_dawg()

    if not a.board:
        over = [t for t, n in Counter(rack).items() if n > COUNTS[t]]
        if over:
            sys.exit(f"CHECK FAILED: more {', '.join(over)} than Crossplay has; re-read the tiles")
        return rack_only(root, "".join(sorted(rack)), a)

    board = read_board(a.board)
    problems, unknown, unseen = check_board(load_dawg("board-words.dawg.gz"), board, rack)
    if own_list() or problems:   # an exact list, or a board that is wrong anyway: treat as misread
        problems += [f"{w} is not a word" for w in unknown]
        unknown = []
    if problems:
        print("CHECK FAILED: the board or rack was probably misread" if not a.force else
              "CHECK found problems (continuing because of --force)")
        for x in problems:
            print("  -", x)
        if not a.force:
            sys.exit(2)
    left = sum(unseen.values())
    on = sum(ch != "." for r in board for ch in r)
    bag = a.bag if a.bag is not None else max(0, left - 7)
    print(f"CHECK {'OK' if not problems else 'SKIPPED'}: {on} tiles on the board, {len(rack)} on your rack, "
          f"{bag} left in the bag")
    if unknown:
        print("  CONFIRM these are really on the board; they aren't in the built-in list: " + "; ".join(unknown))
    if a.bag and rack and a.bag not in (left, left - 7):
        print(f"  WARNING: the app says {a.bag} left but this board implies {left - 7}; "
              f"a tile was probably missed or added, so re-read the board")
    if not rack:
        print(f"UNSEEN TILES ({left}):", " ".join(f"{t}{n}" for t, n in sorted(unseen.items())))
        print("No rack given: sweeps and plays need your tiles.")
        return

    fam = familiarity()
    moves = [m for m in generate(root, board, rack)
             if m.word not in a.exclude and not a.exclude.intersection(m.crosses)]
    for m in moves:
        m.value = m.score + (leave_value(m.leave) if bag else 0)
    moves.sort(key=lambda m: (-m.value, -m.score))
    sweeps = [m for m in moves if len(m.placed) == 7]
    others = [m for m in moves if len(m.placed) < 7]
    words = {}
    for m in sorted(sweeps, key=lambda m: -m.score):
        words.setdefault(m.word, m)
    swap = max([(leave_value(k), k) for k in keeps_of(rack) if len(rack) - len(k) <= bag] or [(None, "")],
               key=lambda x: -1e9 if x[0] is None else x[0])

    if a.guess:
        mine = max((m for m in moves if m.word == a.guess), key=lambda m: m.score, default=None)
        if not mine:
            print(f"GUESS: {a.guess} is {'a valid word but does not fit here with these tiles' if is_word(root, a.guess) and a.guess not in a.exclude else 'not in the word list'}")
            return
        better = len({m.word for m in moves if m.score > mine.score} - {mine.word})
        print(f"GUESS: {a.guess} plays for {mine.score}{', and it is a sweep' if len(mine.placed) == 7 else ''}")
        print("  Nothing scores more." if not better else
              f"  {plural(better, 'word')} score{'s' if better == 1 else ''} more; the top is "
              f"{max(m.score for m in moves)}.")
        if len(mine.placed) < 7 and sweeps:
            print("  There is still a sweep to find.")
        return
    if a.hint:
        if sweeps:
            m = min(words.values(), key=lambda m: (fam(m.word) if a.easy else 0, -m.score))
            print("\n".join(hint_lines(a.hint, m.word, m)))
        else:
            print("NO SWEEP to hint at")
        return
    if a.reveal:
        print(f"SWEEPS (spoiler), {plural(len(words), 'word')}:")
        for m in list(words.values())[:12]:
            print("  " + describe(m) + f"  [{LEVEL[fam(m.word)]}]")
        if not words:
            print("  none")
        return
    if a.plays:
        if sweeps:
            print("Note: there is a sweep. It is not named, and plays that would give it away are left out.")
        print("TOP NON-SWEEP PLAYS BY POINTS (names the words):")
        shown = set()
        for m in sorted(others, key=lambda m: -m.score):
            if m.word not in shown and not any(gives_away(w, s) for w in [m.word] + m.crosses for s in words):
                shown.add(m.word)
                print("  " + describe(m))
            if len(shown) == 5:
                break
        return

    if a.about:
        if not sweeps:
            print("NO SWEEP to describe")
            return
        inrack = sum(len(w) == 7 for w in words)
        print(f"SWEEPS: {inrack} using only your seven tiles, {len(words) - inrack} that also run through "
              "tiles on the board")
        for i, m in enumerate(list(words.values())[:5], 1):
            print(f"  {i}. {m.score} pts, {LEVEL[fam(m.word)]}")
        return
    if not a.leaves:
        # ---- default report: yes/no, how many, and points. Nothing else.
        if sweeps:
            print(f"SWEEP: YES, {plural(len(words), 'word')}")
            print(f"SWEEP POINTS: {top_scores(sweeps)}")
            if others:
                print(f"TOP OTHER PLAYS, POINTS: {top_scores(others)}")
        else:
            print("SWEEP: NO")
            print(f"TOP PLAYS, POINTS: {top_scores(others)}" if others else "NO LEGAL PLAY: swap or pass")
        return

    # ---- --leaves: tiles kept and swaps, still without words
    if sweeps:
        print("There is a sweep, which uses every tile. The rest is for non-sweep plays.")
    if not moves:
        print("PLAYS: none legal; swap or pass")
    top, shown = [], set()
    for m in others:
        if m.word not in shown:
            shown.add(m.word)
            top.append(m)
        if len(top) == 3:
            break
    odds = sweep_odds(root, {m.leave for m in top} | {swap[1]}, unseen) if bag >= 7 else {}
    if top:
        print("BEST PLAYS (words hidden; value = points + worth of tiles kept)")
    for i, m in enumerate(top, 1):
        print(f"  {i}. {m.score} pts with {plural(len(m.placed), 'tile')}, value {m.value:.0f}"
              + (f", keeps {m.leave or 'nothing'}" if bag else "")
              + (f" ({odds[m.leave]:.0%} chance of a 7-letter sweep next turn)" if m.leave in odds else "")
              + (", opens a triple-word square for them" if opens_triple(board, m) else ""))
    if top:
        hi = max(others, key=lambda m: m.score)
        if hi.score > top[0].score:
            print(f"  highest raw score available is {hi.score}, but its leftover tiles rate worse")
    if bag == 0:
        print("SWAP: not possible, the bag is empty. Final turns: only points count, leftover tiles cost nothing.")
    elif swap[0] is not None:
        gap = (top[0].value if top else 0) - swap[0]
        k = swap[1] or "nothing"
        verdict = "NO" if gap >= 3 else "CLOSE" if gap > -3 else "YES"
        print(f"SWAP: {verdict}. Best swap keeps {k} (value {swap[0]:.0f}"
              + (f", {odds[swap[1]]:.0%} chance of a 7-letter sweep next turn" if swap[1] in odds else "")
              + f"); the best play is {'ahead' if gap >= 0 else 'behind'} by {abs(gap):.0f}")
        if bag < 7:
            print("  the bag is low: check that the app still lets you swap")


if __name__ == "__main__":
    main()
