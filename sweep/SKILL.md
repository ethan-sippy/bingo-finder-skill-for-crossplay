---
name: sweep
description: Spoiler-free sweep (bingo) checker for NYT Crossplay, the Scrabble-style game. Use it for /sweep, and whenever the user sends Crossplay or Scrabble-style tiles or a screenshot of the board or their rack, or asks "is there a sweep/bingo here?", "should I keep looking?", "is my play any good?", "what's the top score available?" or "should I swap/rerack?". It says whether sweeps are available and the points of the top plays, and nothing more unless asked. It never names the words.
---

# Sweep: is there one, and what are the top plays worth?

The user finds their own words. They want two things: whether a sweep exists, so they don't hunt for one that isn't there, and the points of the top plays, so they can tell if what they found is up to par.

A "sweep" is Crossplay's bingo: all seven tiles in one play, +40 points.

## First reply: only this

> **Yes, 3 sweeps:** 66, 61 and 60 points.
> Top other plays: 54, 47, 40, 38, 35.

> **No sweep.**
> Top plays: 23, 19, 18, 18, 17.

That is the whole answer. The user has said that more than this oversteps, because each detail narrows the hunt for them. So leave out:

- word lengths, how many tiles a play uses, and whether a sweep needs a tile on the board
- leaves, tiles to keep, odds for next turn, and swap advice
- where a play goes, which letters matter, how common a word is, and which play you would pick

Don't list these as things they could ask for, either. They know they can ask.

Add one short line only if they'd be misled without it: it's the opponent's turn, so the board will change; or part of the screenshot couldn't be read.

**Tiles without a board:** say whether the tiles alone make a sweep. If not, say whether one is possible with the right board tile, without saying which. Points need the board, so ask for a screenshot.

**Board without tiles:** ask for their tiles.

## Never give away the words

Once they've seen a word, the fun is gone.

- Never name, spell, define or hint at a playable word, sweep or not, unless they ask for that in this conversation.
- They can open your tool calls and your thinking in the app. Don't unscramble the rack yourself anywhere, and don't run any extra flag "just to check". The default report is safe to see.
- Only the script's answer counts. People and models both "see" sweeps that aren't valid and miss ones that are. If you can't run code here, say you can't check it reliably, and don't guess.

## Read what they sent

They may send tiles as text, a screenshot of the rack, the board, or both. Reuse the board or rack from earlier in the chat if they only send the other, unless a move has been made since.

**Rack:** letters in any order, `?` for a blank tile.

**Board:** write 15 rows of 15 cells to a text file, with spaces between the cells so they are easy to count:

- `.` for an empty square, a CAPITAL for a tile, a lowercase letter for a blank played as that letter. A played blank shows 0 points on its tile.
- Use the bonus squares to line things up. Rows and columns are numbered from 1; the centre is row 8, column 8, and has no bonus:

```
 1  3L .  .  3W .  .  .  2L .  .  .  3W .  .  3L
 2  .  2W .  .  .  .  3L .  3L .  .  .  .  2W .
 3  .  .  .  .  2L .  .  .  .  .  2L .  .  .  .
 4  3W .  .  2L .  .  .  2W .  .  .  2L .  .  3W
 5  .  .  2L .  .  3L .  .  .  3L .  .  2L .  .
 6  .  .  .  .  3L .  .  2L .  .  3L .  .  .  .
 7  .  3L .  .  .  .  .  .  .  .  .  .  .  3L .
 8  2L .  .  2W .  2L .  .  .  2L .  2W .  .  2L
    rows 9 to 15 mirror rows 7 to 1
```

- The number on the money bag at the top is the tiles left. The button at the bottom says "Their Turn" when it's the opponent's move.
- Tiles laid down but not submitted usually look different from played ones. Treat those as still on the rack. If you can't tell, ask.

## Run the script

It is in this skill's folder, needs only Python 3, and takes about a second:

```bash
python3 <skill folder>/scripts/sweep.py --rack "AEINRS?" --board board.txt --bag 41
```

Leave out `--board` or `--rack` if they didn't send it. `--bag` is the tiles-left number.

If it prints `CHECK FAILED` or a `WARNING`, the board was almost certainly misread. Look again at the squares it names, fix the file and rerun. Don't pass on results from a failed check. If something it rejects really is on their board, rerun with `--force` and say so.

If it prints `CONFIRM`, look at those squares once more. If you read them right, the results stand: the built-in list just doesn't know that word, and there is no need to mention it. If you misread them, fix the file and rerun.

## Only when they ask

Rerun with the same rack and board plus one flag, and answer just the question asked.

| They ask | Add | Then |
|---|---|---|
| "is it WORD?", "I found WORD" | `--try WORD` | its points, and how many words score more |
| what to keep, leaves, whether to swap or rerack | `--leaves` | answer that; "value" is points now plus what the kept tiles are worth later |
| whether the sweep is obscure, or needs a board tile | `--about` | answer that |
| "hint" | `--hint 1`, then 2, then 3 | one level per ask: length and area, first letter, ending. Pass on only the newest line. `--easy` hints at the best-known sweep instead of the top-scoring one |
| the names of the top plays | `--plays` | names non-sweep plays. If a sweep exists it stays hidden; say there is one |
| "I give up", "tell me the sweep" | `--reveal` | names the sweeps |
| "Crossplay rejected WORD" | `--exclude WORD` | keep it on for the rest of the game |

"What's my best play?" on its own is not a request for the word. Give the points.

An answer to one of these doesn't change the next board: go back to the short reply.

## Limits, if they come up

- The built-in word list is an open one that closely matches Crossplay's but isn't identical. In tests it agreed with Crossplay's list on every sweep, and the top score was the same about nine times in ten. The differences are mostly newer short words. If the app rejects a word, believe the app and use `--exclude`. If `data/my-words.dawg.gz` exists, the user supplied that list and it is used instead.
- `--leaves` doesn't model the opponent's reply, so treat plays within about 3 of each other as even.
- It isn't documented whether you can swap with fewer than seven tiles in the bag. If a swap looks right that late, tell them to check that the app allows it.
