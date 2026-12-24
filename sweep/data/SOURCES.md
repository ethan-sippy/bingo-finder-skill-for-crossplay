# Where the data comes from

- **words.dawg.gz**: built by `tools/build_data.py` from two open lists. Words of seven letters and up come from the Wordnik wordlist (github.com/wordnik/wordlist, MIT, licence below). Wordnik's shorter words include many that only British word games allow, so a short word must also be in ENABLE (public domain) or have a longer form in Wordnik. Eleven newer two-letter words, and their plurals where Wordnik has them, are added by hand.
- **board-words.dawg.gz**: all of Wordnik's list, used only to check that a board was read correctly.
- **How close that is**: Crossplay uses NWL2023, a list owned by NASPA, minus some trademark-derived words. NWL2023 isn't included here. Checked against it on 300 self-play positions (seven tiles, no blanks), the open list gave the same yes or no on sweeps every time (22 had one) and the same top score 272 times. It lacks about 2,100 short words and has about 360 that Crossplay doesn't.
- **familiarity.txt.gz**: words of 7+ letters graded by how often they appear in English, using the `wordfreq` Python package by Robyn Speer. This file is shared under CC BY-SA 4.0, as wordfreq's data is. First line is everyday words (Zipf 3+), second is less common (Zipf 2 to 3); everything else is treated as obscure.
- **Board, tile values and counts**: two independent open-source Crossplay solvers that agree exactly (mookiemc/crossplay-solver, Ali-H-Anjum/crossplay-analyzer).
- **Rules** (40-point sweep, a swap or pass uses the turn, one final turn each once the bag is empty, no penalty for leftover tiles): the NYT Help Center's Crossplay page.
- **Leave values** (`TILE`, `DUP`, `BAL`, `PAIR` in scripts/sweep.py): the "full" table in Ali-H-Anjum/crossplay-analyzer, fitted by about a million self-play turns with Crossplay's tiles. Only its 14 strongest letter pairs are published, so weaker pairs count as zero.

## Licence for the leave values

MIT License

Copyright (c) 2026 Ali H. Anjum

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.

## Licence for the Wordnik wordlist

MIT License

Copyright (c) 2020 Wordnik

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
