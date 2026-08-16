# 🎮 Connect Four — Finalized Edition (Streamlit)

A complete, polished 2-player Connect Four game with an AI opponent,
match play, animated board, and a persistent leaderboard.

## Features

- **7×6 board**, gravity-based piece drops, full rule set (horizontal /
  vertical / diagonal win detection, draw detection).
- **Human vs Human** or **Human vs Computer**, with a minimax + alpha-beta
  pruning AI at three difficulty levels (Easy / Medium / Hard). The AI
  reliably takes an immediate win and blocks an immediate loss.
- **Match play**: Single Game, Best of 3, or Best of 5 — the match
  continues across rounds until one player reaches the majority of wins.
  Draws replay without counting toward the target.
- **Animated, custom-styled board**: pieces drop in with a bounce, and
  the winning four cells glow/pulse gold.
- **Player names** and a **persistent leaderboard** (`leaderboard.json`)
  that tracks wins/losses/draws by name across sessions.
- **Live match & round stats**: moves this round, time taken for the
  last move, and round elapsed time.
- **New Round** (keeps match score) vs **New Match** (resets scores for
  the same players/settings) vs the sidebar **Start New Match** form
  (change players, opponent type, difficulty, or format).

## Project structure

```
connect-four/
├── app.py               # Streamlit UI — setup, board rendering, game/match flow
├── game_logic.py          # Pure Python rules + minimax AI (no Streamlit dependency)
├── storage.py             # JSON-file-backed persistent leaderboard
├── test_game_logic.py     # Unit tests: all win directions, edge cases, AI sanity checks
├── requirements.txt
└── README.md
```

## Run it locally

```bash
pip install -r requirements.txt
streamlit run app.py
```

Open the URL Streamlit prints (usually http://localhost:8501).

## Run the tests

```bash
python test_game_logic.py
```

or, with pytest:

```bash
pytest test_game_logic.py -v
```

Covers: horizontal/vertical/diagonal wins, full-column rejection, draw
detection, player switching, and three AI sanity checks (takes an
obvious win, blocks an obvious loss, always returns a legal move).

## How it works

- **Board**: a 6×7 2D list (`0` = empty, `1` = Player 1, `2` = Player 2),
  built by `create_board()`.
- **Gravity**: `drop_piece()` scans a column bottom-up via
  `find_empty_row()` and places the piece in the first empty cell.
- **Win detection**: `winning_line()` walks outward from the just-placed
  piece along all 4 axes (horizontal, vertical, both diagonals) and
  returns the connected cells, which the UI uses to highlight the win.
  `board_winner()` does a full-board scan and is used by the AI's search,
  which doesn't always have a single "last move" to check.
- **AI**: `get_ai_move()` runs minimax with alpha-beta pruning
  (`minimax()`), scoring non-terminal boards with a heuristic
  (`score_position()`) that rewards center-column control and
  partially-built lines. Search depth scales with difficulty
  (Easy=2, Medium=4, Hard=5 plies); Easy also plays a random legal move
  ~35% of the time so it's beatable.
- **Match state**: everything (`board`, `current_player`, `winner`,
  `match_wins`, scores, settings) lives in `st.session_state` so it
  survives Streamlit's rerun-on-every-click model. `apply_move()` is the
  single source of truth for placing a piece, checking win/draw, and
  advancing the turn — both human clicks and AI replies go through it.
- **Leaderboard persistence**: `storage.py` reads/writes
  `leaderboard.json` next to the app. A result is recorded once per
  completed match (not per round) via `record_result()`.

## Deploying

1. Push this folder to a GitHub repo.
2. Go to [Streamlit Community Cloud](https://streamlit.io/cloud), connect
   the repo, and point it at `app.py`.
3. You'll get a public URL for the game.

Note: on most free hosting, the local filesystem (and therefore
`leaderboard.json`) is ephemeral and resets on redeploy — swap in a
real database if you need durable leaderboard storage in production.

## Ideas for a future version

Sound effects, an online multiplayer mode (shareable game rooms),
player accounts, an ELO-based ranking system, and a live per-move
countdown timer.
