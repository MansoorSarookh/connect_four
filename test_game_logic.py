"""
test_game_logic.py
Covers board mechanics, all four win directions, full-column/draw edge
cases, and sanity checks for the minimax AI (it must take an immediate
win and block an immediate opponent win).
"""

from game_logic import (
    ROWS,
    COLS,
    PLAYER1,
    PLAYER2,
    create_board,
    is_valid_column,
    drop_piece,
    winning_line,
    check_winner,
    check_draw,
    switch_player,
    get_ai_move,
)


def play(board, moves):
    """Play a list of (col, player) moves, return the last (row, col, player)."""
    last = None
    for col, player in moves:
        success, row = drop_piece(board, col, player)
        assert success, f"move to col {col} should have succeeded"
        last = (row, col, player)
    return last


def test_horizontal_win():
    board = create_board()
    row, col, player = play(board, [(0, PLAYER1), (1, PLAYER1), (2, PLAYER1), (3, PLAYER1)])
    assert check_winner(board, row, col, player) is True
    assert len(winning_line(board, row, col, player)) >= 4


def test_vertical_win():
    board = create_board()
    row, col, player = play(board, [(0, PLAYER1), (0, PLAYER1), (0, PLAYER1), (0, PLAYER1)])
    assert check_winner(board, row, col, player) is True


def test_diagonal_down_right_win():
    board = create_board()
    moves = [
        (0, PLAYER1),
        (1, PLAYER2), (1, PLAYER1),
        (2, PLAYER2), (2, PLAYER2), (2, PLAYER1),
        (3, PLAYER2), (3, PLAYER2), (3, PLAYER2), (3, PLAYER1),
    ]
    row, col, player = play(board, moves)
    assert player == PLAYER1
    assert check_winner(board, row, col, player) is True


def test_diagonal_up_right_win():
    board = create_board()
    moves = [
        (3, PLAYER1),
        (2, PLAYER2), (2, PLAYER1),
        (1, PLAYER2), (1, PLAYER2), (1, PLAYER1),
        (0, PLAYER2), (0, PLAYER2), (0, PLAYER2), (0, PLAYER1),
    ]
    row, col, player = play(board, moves)
    assert player == PLAYER1
    assert check_winner(board, row, col, player) is True


def test_full_column_rejected():
    board = create_board()
    for _ in range(ROWS):
        success, _ = drop_piece(board, 0, PLAYER1)
        assert success
    assert is_valid_column(board, 0) is False
    success, row = drop_piece(board, 0, PLAYER2)
    assert success is False
    assert row is None


def test_draw_detection():
    pattern = [
        [1, 2, 1, 2, 1, 2, 1],
        [2, 1, 2, 1, 2, 1, 2],
        [1, 2, 1, 2, 1, 2, 1],
        [2, 1, 2, 1, 2, 1, 2],
        [1, 2, 1, 2, 1, 2, 1],
        [2, 1, 2, 1, 2, 1, 2],
    ]
    board = [row[:] for row in pattern]
    assert check_draw(board) is True


def test_switch_player():
    assert switch_player(PLAYER1) == PLAYER2
    assert switch_player(PLAYER2) == PLAYER1


def test_ai_takes_immediate_win():
    board = create_board()
    play(board, [(0, PLAYER2), (1, PLAYER2), (2, PLAYER2)])
    col = get_ai_move(board, ai_player=PLAYER2, human_player=PLAYER1, difficulty="hard")
    assert col == 3


def test_ai_blocks_immediate_loss():
    board = create_board()
    play(board, [(0, PLAYER1), (1, PLAYER1), (2, PLAYER1)])
    col = get_ai_move(board, ai_player=PLAYER2, human_player=PLAYER1, difficulty="hard")
    assert col == 3


def test_ai_returns_valid_column_on_empty_board():
    board = create_board()
    for difficulty in ["easy", "medium", "hard"]:
        col = get_ai_move(board, ai_player=PLAYER2, human_player=PLAYER1, difficulty=difficulty)
        assert 0 <= col < COLS


if __name__ == "__main__":
    tests = [
        test_horizontal_win,
        test_vertical_win,
        test_diagonal_down_right_win,
        test_diagonal_up_right_win,
        test_full_column_rejected,
        test_draw_detection,
        test_switch_player,
        test_ai_takes_immediate_win,
        test_ai_blocks_immediate_loss,
        test_ai_returns_valid_column_on_empty_board,
    ]
    for t in tests:
        t()
        print(f"✅ {t.__name__} passed")
    print(f"\nAll {len(tests)} tests passed!")
