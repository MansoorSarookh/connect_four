"""
game_logic.py
Pure Python game logic for Connect Four — board mechanics, win/draw
detection, and a depth-limited minimax (with alpha-beta pruning) AI
opponent. No Streamlit code lives here, so it can be imported and
tested completely independently of the UI (see test_game_logic.py).
"""

import math
import random

ROWS = 6
COLS = 7
EMPTY = 0
PLAYER1 = 1
PLAYER2 = 2

WINDOW_LENGTH = 4
DEPTH_BY_DIFFICULTY = {"easy": 2, "medium": 4, "hard": 5}


# ----------------------------------------------------------------------
# Board setup / basic moves
# ----------------------------------------------------------------------
def create_board():
    """Return a fresh 6x7 board filled with EMPTY."""
    return [[EMPTY for _ in range(COLS)] for _ in range(ROWS)]


def is_valid_column(board, col):
    """A column is valid if it's in range and its top cell is empty."""
    if col < 0 or col >= COLS:
        return False
    return board[0][col] == EMPTY


def get_valid_columns(board):
    """All columns that can currently accept a piece."""
    return [c for c in range(COLS) if is_valid_column(board, c)]


def find_empty_row(board, col):
    """Search bottom-to-top and return the first empty row in `col`,
    or None if the column is full."""
    for row in range(ROWS - 1, -1, -1):
        if board[row][col] == EMPTY:
            return row
    return None


def drop_piece(board, col, player):
    """
    Attempt to drop `player`'s piece into `col`.
    Returns (success: bool, row: int|None).
    """
    row = find_empty_row(board, col)
    if row is None:
        return False, None
    board[row][col] = player
    return True, row


def switch_player(current_player):
    """Return the other player's number."""
    return PLAYER2 if current_player == PLAYER1 else PLAYER1


def get_piece_symbol(value):
    """Map a cell value to its display emoji (used by non-UI callers/tests)."""
    return {EMPTY: "⚪", PLAYER1: "🔴", PLAYER2: "🟡"}[value]


# ----------------------------------------------------------------------
# Win / draw detection
# ----------------------------------------------------------------------
def _in_bounds(row, col):
    return 0 <= row < ROWS and 0 <= col < COLS


def winning_line(board, row, col, player):
    """
    If placing `player`'s piece at (row, col) completes 4-in-a-row,
    return the list of connected (row, col) cells (length >= 4).
    Otherwise return None. Checks only the 4 axes through (row, col),
    so this is cheap to call right after a move.
    """
    directions = [
        (0, 1),   # horizontal
        (1, 0),   # vertical
        (1, 1),   # diagonal "\"
        (1, -1),  # diagonal "/"
    ]
    for d_row, d_col in directions:
        cells = [(row, col)]

        r, c = row + d_row, col + d_col
        while _in_bounds(r, c) and board[r][c] == player:
            cells.append((r, c))
            r += d_row
            c += d_col

        r, c = row - d_row, col - d_col
        while _in_bounds(r, c) and board[r][c] == player:
            cells.append((r, c))
            r -= d_row
            c -= d_col

        if len(cells) >= 4:
            return cells
    return None


def check_winner(board, row, col, player):
    """Boolean convenience wrapper around winning_line()."""
    return winning_line(board, row, col, player) is not None


def board_winner(board):
    """
    Scan the whole board (cheap — 42 cells) and return the winning
    player (PLAYER1/PLAYER2) if one exists, else None. Used by the AI's
    search, which doesn't always have a "last move" to check locally.
    """
    for r in range(ROWS):
        for c in range(COLS):
            piece = board[r][c]
            if piece != EMPTY and winning_line(board, r, c, piece):
                return piece
    return None


def check_draw(board):
    """Board is a draw if completely full (top row has no empty cell)."""
    return all(cell != EMPTY for cell in board[0])


# ----------------------------------------------------------------------
# AI opponent — heuristic scoring + minimax with alpha-beta pruning
# ----------------------------------------------------------------------
def _evaluate_window(window, piece):
    opponent = PLAYER2 if piece == PLAYER1 else PLAYER1
    score = 0
    piece_count = window.count(piece)
    empty_count = window.count(EMPTY)
    opp_count = window.count(opponent)

    if piece_count == 4:
        score += 100
    elif piece_count == 3 and empty_count == 1:
        score += 5
    elif piece_count == 2 and empty_count == 2:
        score += 2

    if opp_count == 3 and empty_count == 1:
        score -= 4
    return score


def score_position(board, piece):
    """Heuristic value of `board` from `piece`'s point of view."""
    score = 0

    # Prefer the center column (more winning lines pass through it).
    center_col = [board[r][COLS // 2] for r in range(ROWS)]
    score += center_col.count(piece) * 3

    # Horizontal windows
    for r in range(ROWS):
        row_array = board[r]
        for c in range(COLS - 3):
            score += _evaluate_window(row_array[c:c + 4], piece)

    # Vertical windows
    for c in range(COLS):
        col_array = [board[r][c] for r in range(ROWS)]
        for r in range(ROWS - 3):
            score += _evaluate_window(col_array[r:r + 4], piece)

    # Diagonal "\" windows
    for r in range(ROWS - 3):
        for c in range(COLS - 3):
            window = [board[r + i][c + i] for i in range(4)]
            score += _evaluate_window(window, piece)

    # Diagonal "/" windows
    for r in range(ROWS - 3):
        for c in range(COLS - 3):
            window = [board[r + 3 - i][c + i] for i in range(4)]
            score += _evaluate_window(window, piece)

    return score


def minimax(board, depth, alpha, beta, maximizing, ai_player, human_player):
    """
    Depth-limited minimax with alpha-beta pruning.
    Returns (best_col, score) from ai_player's perspective.
    """
    valid_cols = get_valid_columns(board)
    winner = board_winner(board)
    terminal = winner is not None or not valid_cols

    if depth == 0 or terminal:
        if terminal:
            if winner == ai_player:
                return None, 1_000_000
            elif winner == human_player:
                return None, -1_000_000
            else:
                return None, 0  # draw (or no more moves)
        return None, score_position(board, ai_player)

    # Search center-out — improves alpha-beta pruning efficiency.
    ordered_cols = sorted(valid_cols, key=lambda c: abs(c - COLS // 2))

    best_col = ordered_cols[0]
    if maximizing:
        value = -math.inf
        for col in ordered_cols:
            row = find_empty_row(board, col)
            board[row][col] = ai_player
            _, new_score = minimax(board, depth - 1, alpha, beta, False, ai_player, human_player)
            board[row][col] = EMPTY
            if new_score > value:
                value = new_score
                best_col = col
            alpha = max(alpha, value)
            if alpha >= beta:
                break
        return best_col, value
    else:
        value = math.inf
        for col in ordered_cols:
            row = find_empty_row(board, col)
            board[row][col] = human_player
            _, new_score = minimax(board, depth - 1, alpha, beta, True, ai_player, human_player)
            board[row][col] = EMPTY
            if new_score < value:
                value = new_score
                best_col = col
            beta = min(beta, value)
            if alpha >= beta:
                break
        return best_col, value


def get_ai_move(board, ai_player, human_player, difficulty="medium"):
    """
    Choose a column for the AI to play.
    difficulty: "easy" | "medium" | "hard" — controls search depth,
    and "easy" additionally plays a random legal move part of the time
    so it doesn't feel unbeatable.
    """
    valid_cols = get_valid_columns(board)
    if not valid_cols:
        return None

    if difficulty == "easy" and random.random() < 0.35:
        return random.choice(valid_cols)

    depth = DEPTH_BY_DIFFICULTY.get(difficulty, 4)
    col, _ = minimax(board, depth, -math.inf, math.inf, True, ai_player, human_player)
    return col if col is not None else random.choice(valid_cols)
