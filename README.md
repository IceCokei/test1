# falling blocks

A native Tk desktop falling-block game: a 10x20 board, seven tetrominoes, next-piece
preview, score and line counter. The dark green palette, warm block colours and layout
are original; no external assets.

It uses only the Python standard library `tkinter`. No third-party packages, no HTML.
It needs Python 3.12+ with Tk support and a graphical desktop session. Verified on
Python 3.12.12, Tk 9.0, macOS Aqua.

Start it from the project directory:

```sh
python3 main.py
```

`python3` must point at a build with Tk support. Check first with `python3 -m tkinter`;
it should open a native window.

## keys

Click the game window, then use the keyboard.

| key | action |
| --- | --- |
| Left / Right | move one column |
| Up | rotate clockwise |
| Down | soft drop one row; waits for the next gravity lock at the bottom |
| Space | hard drop and lock immediately |
| P | pause / resume |
| R | restart: clears the board, score and line count |
| Q or Esc | quit; closing the window also works |

While paused or after game over, move, rotate and drop input leaves the board unchanged.
Press R after game over to start again.

## rules and scoring

A piece falls one row every 500 ms. On lock, full lines clear, score is added and the
next piece becomes current. If a new piece collides at its spawn position, the game shows
Game Over. Pieces are drawn independently, so the same piece can repeat.

| lines cleared at once | score added |
| --- | ---: |
| 0 | 0 |
| 1 | 100 |
| 2 | 300 |
| 3 | 500 |
| 4 | 800 |

Soft and hard drops add no score. Gravity is fixed: no levels, sound or saved games.

Rotation uses an explicit four-state table with no wall kick. A rotation blocked by the
wall or a locked piece is rejected.

The best score is stored in `~/.tetris-best.json` and survives a restart. A lower score
never overwrites a higher one.

## verification

Run in a desktop session that can open windows:

```sh
python3 -m unittest discover -s tests -v
python3 -m py_compile main.py tetris/*.py tests/*.py
```

The suite has 31 tests: logic tests, high-score tests, and real Tk key smoke tests with
no skips. The GUI tests share one window, which is closed automatically; they take window
focus while running.

`tetris/game.py` depends only on `random` and holds every rule. `tetris/app.py` does native
Tk drawing, key dispatch and timing. `tetris/highscore.py` reads and writes the best score.
`main.py` is the entry point.
