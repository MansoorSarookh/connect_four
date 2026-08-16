"""
app.py
Finalized Streamlit UI for Connect Four.

Features:
- Human vs Human OR Human vs Computer (minimax AI, 3 difficulty levels)
- Match formats: Single Game / Best of 3 / Best of 5
- Custom-styled animated board (piece-drop animation, glowing winning line)
- Player names, live match score, round/move statistics
- Persistent cross-session leaderboard (storage.py)

All game rules live in game_logic.py; this file only wires user
interaction to st.session_state and renders the UI.
"""

import time

import streamlit as st

from game_logic import (
    ROWS,
    COLS,
    PLAYER1,
    PLAYER2,
    create_board,
    is_valid_column,
    drop_piece,
    winning_line,
    check_draw,
    switch_player,
    get_ai_move,
)
from storage import record_result, get_sorted_leaderboard

st.set_page_config(page_title="Connect Four", page_icon="🎮", layout="centered")

PLAYER_EMOJI = {PLAYER1: "🔴", PLAYER2: "🟡"}
MATCH_FORMAT_TARGET = {"single": 1, "bo3": 2, "bo5": 3}
MATCH_FORMAT_LABEL = {"single": "Single Game", "bo3": "Best of 3", "bo5": "Best of 5"}


# ----------------------------------------------------------------------
# Styling — injected once
# ----------------------------------------------------------------------
st.markdown(
    """
    <style>
    .cf-board {
        display: grid;
        grid-template-columns: repeat(7, 1fr);
        gap: 8px;
        background: linear-gradient(160deg, #1a56c4, #0b3d91);
        padding: 14px;
        border-radius: 18px;
        box-shadow: 0 10px 28px rgba(0,0,0,0.35);
        max-width: 560px;
        margin: 4px auto 0 auto;
    }
    .cf-cell {
        aspect-ratio: 1 / 1;
        border-radius: 50%;
        box-shadow: inset 0 3px 6px rgba(0,0,0,0.35);
    }
    .cf-empty {
        background: radial-gradient(circle at 32% 28%, #f6f8fa, #c9ced4 75%);
    }
    .cf-p1 {
        background: radial-gradient(circle at 32% 28%, #ff8a80, #d32f2f 75%);
    }
    .cf-p2 {
        background: radial-gradient(circle at 32% 28%, #fff59d, #f9a825 75%);
    }
    .cf-drop {
        animation: cf-drop-anim 0.45s cubic-bezier(.5,-0.3,.7,1.3);
    }
    @keyframes cf-drop-anim {
        0%   { transform: translateY(-320px) scale(0.85); opacity: 0.5; }
        70%  { transform: translateY(6px); }
        100% { transform: translateY(0); opacity: 1; }
    }
    .cf-win {
        box-shadow: 0 0 0 4px #ffd54f, 0 0 18px 6px rgba(255,213,79,0.85),
                    inset 0 3px 6px rgba(0,0,0,0.35);
        animation: cf-pulse 1s ease-in-out infinite;
    }
    @keyframes cf-pulse {
        0%, 100% { filter: brightness(1); }
        50%      { filter: brightness(1.25); }
    }
    </style>
    """,
    unsafe_allow_html=True,
)


# ----------------------------------------------------------------------
# Game / match state management
# ----------------------------------------------------------------------
def start_new_round():
    st.session_state.board = create_board()
    st.session_state.current_player = PLAYER1
    st.session_state.winner = None
    st.session_state.winning_cells = None
    st.session_state.game_over = False
    st.session_state.error_message = None
    st.session_state.last_move = None
    st.session_state.round_start_time = time.time()
    st.session_state.last_move_timestamp = time.time()
    st.session_state.last_move_duration = None
    st.session_state.total_moves = 0


def start_new_match(p1_name, p2_name, opponent_type, ai_difficulty, match_format):
    st.session_state.player_names = {PLAYER1: p1_name, PLAYER2: p2_name}
    st.session_state.opponent_type = opponent_type  # "human" | "ai"
    st.session_state.ai_difficulty = ai_difficulty  # "easy" | "medium" | "hard"
    st.session_state.match_format = match_format  # "single" | "bo3" | "bo5"
    st.session_state.match_target = MATCH_FORMAT_TARGET[match_format]
    st.session_state.match_wins = {PLAYER1: 0, PLAYER2: 0}
    st.session_state.round_draws = 0
    st.session_state.match_over = False
    st.session_state.match_winner = None
    start_new_round()


def _finalize_round_scoring(player_won):
    """Update match_wins / draws, and if the match has concluded, write
    the result to the persistent leaderboard exactly once."""
    names = st.session_state.player_names
    if player_won is not None:
        if st.session_state.match_wins[player_won] >= st.session_state.match_target:
            st.session_state.match_over = True
            st.session_state.match_winner = player_won
            loser = switch_player(player_won)
            record_result(names[player_won], "win")
            record_result(names[loser], "loss")
    else:
        # Draws don't count toward a multi-game match target; only a
        # drawn "Single Game" match ends the match outright.
        if st.session_state.match_format == "single":
            st.session_state.match_over = True
            st.session_state.match_winner = None
            record_result(names[PLAYER1], "draw")
            record_result(names[PLAYER2], "draw")


def apply_move(col):
    """Drop a piece for the CURRENT player into `col`. Returns True if a
    piece was actually placed."""
    if st.session_state.game_over or st.session_state.match_over:
        return False

    board = st.session_state.board
    if not is_valid_column(board, col):
        st.session_state.error_message = f"⚠️ Column {col + 1} is full. Choose another column."
        return False

    player = st.session_state.current_player
    success, row = drop_piece(board, col, player)
    if not success:
        st.session_state.error_message = f"⚠️ Column {col + 1} is full. Choose another column."
        return False

    st.session_state.error_message = None
    now = time.time()
    st.session_state.last_move_duration = now - st.session_state.last_move_timestamp
    st.session_state.last_move_timestamp = now
    st.session_state.last_move = (row, col)
    st.session_state.total_moves += 1

    win_cells = winning_line(board, row, col, player)
    if win_cells:
        st.session_state.winner = player
        st.session_state.winning_cells = win_cells
        st.session_state.game_over = True
        st.session_state.match_wins[player] += 1
        _finalize_round_scoring(player_won=player)
        return True

    if check_draw(board):
        st.session_state.winner = None
        st.session_state.winning_cells = None
        st.session_state.game_over = True
        st.session_state.round_draws += 1
        _finalize_round_scoring(player_won=None)
        return True

    st.session_state.current_player = switch_player(player)
    return True


def handle_move(col):
    """Callback for a column button: applies the human's move, then lets
    the AI reply immediately if it's now the AI's turn."""
    moved = apply_move(col)
    if not moved:
        return

    if (
        not st.session_state.game_over
        and not st.session_state.match_over
        and st.session_state.opponent_type == "ai"
        and st.session_state.current_player == PLAYER2
    ):
        ai_col = get_ai_move(
            st.session_state.board,
            ai_player=PLAYER2,
            human_player=PLAYER1,
            difficulty=st.session_state.ai_difficulty,
        )
        if ai_col is not None:
            apply_move(ai_col)


def reset_match():
    """Restart the match with identical settings (scores back to zero)."""
    start_new_match(
        st.session_state.player_names[PLAYER1],
        st.session_state.player_names[PLAYER2],
        st.session_state.opponent_type,
        st.session_state.ai_difficulty,
        st.session_state.match_format,
    )


# ----------------------------------------------------------------------
# Board rendering
# ----------------------------------------------------------------------
def render_board_html(board, winning_cells, last_move):
    win_set = set(winning_cells) if winning_cells else set()
    cells = []
    for r in range(ROWS):
        for c in range(COLS):
            value = board[r][c]
            classes = ["cf-cell"]
            if value == PLAYER1:
                classes.append("cf-p1")
            elif value == PLAYER2:
                classes.append("cf-p2")
            else:
                classes.append("cf-empty")
            if (r, c) in win_set:
                classes.append("cf-win")
            if last_move == (r, c):
                classes.append("cf-drop")
            cells.append(f'<div class="{" ".join(classes)}"></div>')
    return f'<div class="cf-board">{"".join(cells)}</div>'


# ----------------------------------------------------------------------
# First-run initialization
# ----------------------------------------------------------------------
if "board" not in st.session_state:
    start_new_match("Player 1", "Player 2", "human", "medium", "single")


# ----------------------------------------------------------------------
# Sidebar — game setup + leaderboard
# ----------------------------------------------------------------------
with st.sidebar:
    st.header("⚙️ Game Setup")

    opponent_choice = st.radio(
        "Opponent",
        ["Human", "Computer"],
        index=0 if st.session_state.opponent_type == "human" else 1,
    )

    with st.form("setup_form"):
        p1_name_input = st.text_input(
            "Player 1 name (🔴)", value=st.session_state.player_names[PLAYER1]
        )

        if opponent_choice == "Human":
            p2_name_input = st.text_input(
                "Player 2 name (🟡)",
                value=st.session_state.player_names[PLAYER2]
                if st.session_state.opponent_type == "human"
                else "Player 2",
            )
            ai_difficulty_input = "medium"
        else:
            p2_name_input = "Computer"
            ai_difficulty_input = st.select_slider(
                "AI difficulty",
                options=["easy", "medium", "hard"],
                value=st.session_state.ai_difficulty,
            )

        match_format_choice = st.radio(
            "Match format",
            ["Single Game", "Best of 3", "Best of 5"],
            index=["single", "bo3", "bo5"].index(st.session_state.match_format),
        )

        submitted = st.form_submit_button("🆕 Start New Match", use_container_width=True)

    if submitted:
        format_map = {"Single Game": "single", "Best of 3": "bo3", "Best of 5": "bo5"}
        start_new_match(
            p1_name_input.strip() or "Player 1",
            p2_name_input.strip() or "Player 2",
            "ai" if opponent_choice == "Computer" else "human",
            ai_difficulty_input,
            format_map[match_format_choice],
        )

    st.divider()
    st.subheader("🏆 Leaderboard")
    leaderboard_rows = get_sorted_leaderboard(limit=8)
    if leaderboard_rows:
        st.table(
            [
                {"Player": r["name"], "W": r["wins"], "L": r["losses"], "D": r["draws"]}
                for r in leaderboard_rows
            ]
        )
    else:
        st.caption("No completed matches yet — finish a match to appear here!")

    st.divider()
    st.header("How to Play")
    st.markdown(
        """
        1. Player 1 (🔴) always starts.
        2. Click a column to drop your piece.
        3. Pieces fall to the lowest empty spot.
        4. Players alternate turns.
        5. Connect 4 — horizontally, vertically,
           or diagonally — to win the round.
        6. A full board with no winner is a draw.
        7. In **Best of 3 / 5**, keep playing rounds
           until someone reaches the majority.
        """
    )


# ----------------------------------------------------------------------
# Main area
# ----------------------------------------------------------------------
names = st.session_state.player_names
st.title("🎮 Connect Four")
opponent_label = "🤖 Computer" if st.session_state.opponent_type == "ai" else f"{PLAYER_EMOJI[PLAYER2]} {names[PLAYER2]}"
st.markdown(
    f"### {PLAYER_EMOJI[PLAYER1]} {names[PLAYER1]}  vs  {opponent_label}"
    f"&nbsp;&nbsp;·&nbsp;&nbsp;_{MATCH_FORMAT_LABEL[st.session_state.match_format]}_"
)

# Match progress / scoreboard
score_cols = st.columns(3)
score_cols[0].metric(f"{PLAYER_EMOJI[PLAYER1]} {names[PLAYER1]}", st.session_state.match_wins[PLAYER1])
score_cols[1].metric(f"{PLAYER_EMOJI[PLAYER2]} {names[PLAYER2]}", st.session_state.match_wins[PLAYER2])
score_cols[2].metric("Draws", st.session_state.round_draws)

if st.session_state.match_format != "single" and not st.session_state.match_over:
    st.caption(f"First to **{st.session_state.match_target}** round wins takes the match.")

st.divider()

# Banners
if st.session_state.match_over:
    if st.session_state.match_winner is not None:
        w = st.session_state.match_winner
        st.success(f"🏆 **{PLAYER_EMOJI[w]} {names[w]} WINS THE MATCH!** 🏆")
    else:
        st.info("🤝 The match ended in a draw!")
elif st.session_state.game_over:
    if st.session_state.winner is not None:
        w = st.session_state.winner
        st.success(f"🎉 {PLAYER_EMOJI[w]} {names[w]} wins this round!")
    else:
        st.info("🤝 This round is a draw!")
else:
    current = st.session_state.current_player
    turn_label = (
        "🤖 Computer is thinking..."
        if st.session_state.opponent_type == "ai" and current == PLAYER2
        else f"**Current Turn:** {PLAYER_EMOJI[current]} {names[current]}"
    )
    st.markdown(turn_label)

if st.session_state.error_message:
    st.warning(st.session_state.error_message)

# Column-select buttons
buttons_disabled = st.session_state.game_over or st.session_state.match_over
button_cols = st.columns(COLS)
for col in range(COLS):
    with button_cols[col]:
        st.button(
            f"{col + 1}\n⬇️",
            key=f"col_btn_{col}",
            on_click=handle_move,
            args=(col,),
            disabled=buttons_disabled,
            use_container_width=True,
        )

# Board
st.markdown(
    render_board_html(
        st.session_state.board, st.session_state.winning_cells, st.session_state.last_move
    ),
    unsafe_allow_html=True,
)

# Stats row
st.divider()
stat_cols = st.columns(3)
stat_cols[0].metric("Moves this round", st.session_state.total_moves)
last_move_secs = st.session_state.last_move_duration
stat_cols[1].metric("Last move took", f"{last_move_secs:.1f}s" if last_move_secs is not None else "—")
elapsed = time.time() - st.session_state.round_start_time
stat_cols[2].metric("Round elapsed", f"{int(elapsed // 60)}m {int(elapsed % 60)}s")

# Round / match controls
st.divider()
control_cols = st.columns(2)
with control_cols[0]:
    st.button(
        "▶️ New Round",
        on_click=start_new_round,
        use_container_width=True,
        disabled=not st.session_state.game_over or st.session_state.match_over,
    )
with control_cols[1]:
    st.button("🔄 New Match (reset scores)", on_click=reset_match, use_container_width=True)
