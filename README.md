# bingo-finder-skill-for-crossplay

A Claude skill, `/sweep`, for [NYT Crossplay](https://www.nytimes.com/crossplay). Send it your tiles, a screenshot of the board, or both, and it tells you whether a sweep (a bingo: all seven tiles, +40) is available and what the top plays are worth. **It never tells you the words**, so you can stop hunting for a sweep that isn't there and still find the real ones yourself.

> **No sweep.**
> Top plays: 23, 19, 18, 18, 18.

Hints, leaves, swap advice, checking a word you found and naming the words are all there, but only if you ask.

## Set it up

In a Claude Code session on this repository, `/sweep` is already there: `.claude/skills/sweep` links to the `sweep` folder.

To use it anywhere else, copy the `sweep` folder to `~/.claude/skills/`, or zip it and upload it where you manage your Claude skills. It needs only Python 3 and downloads nothing.

## About the words

Crossplay's own word list belongs to NASPA, so it isn't here. The skill comes with a close match built from open lists. In tests it gave the same answer as Crossplay's list on every sweep, and the same top score about nine times in ten. Most of the differences are newer short words.

If you have a list you're allowed to use, you can swap it in:

```bash
python3 tools/build_data.py --words my-list.txt
```

That copy is for your own use, and git ignores it.

## What's here

- `sweep/SKILL.md`: what Claude reads, including the no-spoiler rules
- `sweep/scripts/sweep.py`: finds and scores every legal play
- `sweep/data/SOURCES.md`: where the words, rules and tile values come from, with licences
- `wordlists/`: the open word lists
- `tools/build_data.py`: rebuilds the word files from them, or from your own list
- `tests/brute_force.py`: checks every move and score against a separate brute-force finder
- `tests/spoiler_scan.py`: checks that the output never gives a word away
- `tests/mock_screenshot.py`: draws practice screenshots for testing board reading

This is a fan project and isn't affiliated with The New York Times or NASPA.
