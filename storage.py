"""
storage.py
Simple JSON-file-backed persistence for a cross-session leaderboard.
Kept separate from game_logic.py (rules) and app.py (UI) so persistence
concerns don't leak into either.
"""

import json
import os

LEADERBOARD_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "leaderboard.json")


def load_leaderboard():
    """Return {player_name: {"wins": int, "losses": int, "draws": int}}."""
    if not os.path.exists(LEADERBOARD_FILE):
        return {}
    try:
        with open(LEADERBOARD_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, OSError):
        return {}


def save_leaderboard(data):
    """Write the leaderboard dict to disk. Returns True on success."""
    try:
        with open(LEADERBOARD_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
        return True
    except OSError:
        return False


def record_result(name, result):
    """
    Update `name`'s tally with a single match result.
    result: "win" | "loss" | "draw"
    Returns the updated leaderboard dict.
    """
    if not name:
        return load_leaderboard()

    data = load_leaderboard()
    entry = data.get(name, {"wins": 0, "losses": 0, "draws": 0})

    if result == "win":
        entry["wins"] += 1
    elif result == "loss":
        entry["losses"] += 1
    elif result == "draw":
        entry["draws"] += 1

    data[name] = entry
    save_leaderboard(data)
    return data


def get_sorted_leaderboard(data=None, limit=10):
    """Return the top `limit` players sorted by wins desc, then losses asc."""
    data = data if data is not None else load_leaderboard()
    rows = [
        {"name": name, **stats}
        for name, stats in data.items()
    ]
    rows.sort(key=lambda r: (-r["wins"], r["losses"]))
    return rows[:limit]
