#!/usr/bin/env python3
"""Rebuild the word files in sweep/data/. They are already in the repository, so you only need
this to change the words. Nothing is downloaded.

    python3 tools/build_data.py                    from the open lists in wordlists/
    python3 tools/build_data.py --words list.txt   from your own list, one word per line

Your own list goes to sweep/data/my-words.dawg.gz, which the skill then uses instead. Git ignores
that file, because the list may not be yours to publish.

The first form also regrades how common each word is, if `wordfreq` is installed.
"""
import argparse
import array
import gzip
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LISTS = os.path.join(ROOT, "wordlists")
OUT = os.path.join(ROOT, "sweep", "data")

# Two-letter words that American word games have added since ENABLE was compiled.
NEW_TWOS = set("DA EW FE GI KI OI OK PO QI TE ZA".split())


def read_words(path):
    with open(path, encoding="utf-8") as f:
        words = {line.split()[0].strip('"').upper() for line in f if line.strip()}
    return {w for w in words if w.isascii() and w.isalpha() and 2 <= len(w) <= 15}


ENDINGS = "S ES ED ER ERS ING INGS LIKE LESS NESS IER IEST LY ISH".split()


def wordnik():
    return read_words(os.path.join(LISTS, "wordnik-20210729.txt"))


def word_list():
    """Words allowed as plays.

    Wordnik's list is close to Crossplay's from seven letters up. Its shorter words include many that
    only British word games allow, so a short word also has to be in ENABLE, an American list, or have
    a longer form of seven or more letters in Wordnik (GLOOPED vouches for GLOOP).
    """
    every = wordnik()
    enable = read_words(os.path.join(LISTS, "enable1.txt"))
    long = {w for w in every if len(w) >= 7}

    def vouched(w):
        forms = [w + e for e in ENDINGS] + ([w[:-1] + "ING", w[:-1] + "INGS"] if w.endswith("E") else [])
        return len(w) > 2 and any(f in long for f in forms)

    short = {w for w in every - long if w in enable or vouched(w)}
    plurals = {w + "S" for w in NEW_TWOS - {"OI"}} & every
    return sorted(long | short | NEW_TWOS | plurals)


def write_gz(name, data):
    with gzip.GzipFile(os.path.join(OUT, name), "wb", 9, mtime=0) as f:
        f.write(data)


def build_dawg(words):
    """Trie with identical branches merged, one 32-bit number per edge:
    letter (5 bits), ends a word (1), last edge of its node (1), child index (the rest)."""
    root = {}
    for w in words:
        n = root
        for ch in w:
            n = n.setdefault(ch, {})
        n["$"] = True
    seen, edges = {}, [0]

    def pack(n):
        es = tuple((ord(ch) - 65, "$" in n[ch], pack(n[ch])) for ch in sorted(k for k in n if k != "$"))
        if not es:
            return 0
        if es not in seen:
            seen[es] = len(edges)
            edges.extend(l | e << 5 | (j == len(es) - 1) << 6 | c << 7 for j, (l, e, c) in enumerate(es))
        return seen[es]

    edges[0] = pack(root)
    a = array.array("I", edges)
    if sys.byteorder == "big":
        a.byteswap()
    return a.tobytes()


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--words", help="your own word list, one word per line")
    a = p.parse_args()
    if a.words:
        words = sorted(read_words(a.words))
        write_gz("my-words.dawg.gz", build_dawg(words))
        print(f"done: {len(words)} words, private to this copy")
        return
    words = word_list()
    write_gz("words.dawg.gz", build_dawg(words))
    write_gz("board-words.dawg.gz", build_dawg(sorted(wordnik() | set(words))))
    print(f"done: {len(words)} words")
    try:
        from wordfreq import zipf_frequency
    except ImportError:
        print("kept the existing familiarity grades (install wordfreq to redo them)")
        return
    everyday, uncommon = [], []
    for w in words:
        if len(w) >= 7:
            z = zipf_frequency(w.lower(), "en")
            if z >= 2:
                (everyday if z >= 3 else uncommon).append(w)
    write_gz("familiarity.txt.gz", (" ".join(everyday) + "\n" + " ".join(uncommon)).encode())


if __name__ == "__main__":
    main()
