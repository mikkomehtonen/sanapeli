"""Terminal-based word chain game."""

from __future__ import annotations

import sqlite3
import sys
from pathlib import Path

from sanapeli import db
from sanapeli.word_chain import WordChain, WordChainError

DB_PATH = Path(__file__).resolve().parent.parent.parent / "sanapeli.db"


def _print_banner() -> None:
    print("=" * 50)
    print("  SANAPELI — Finnish Word Chain Game")
    print("=" * 50)
    print()
    print("Rules:")
    print("  - Each word must start with the last 2 letters of the previous word.")
    print("  - Words cannot be reused.")
    print("  - Words must be in the Finnish word database.")
    print("  - Type 'quit' or 'q' to end the game.")
    print("  - Type 'hint' to get a hint.")
    print()


def _play_game(conn: sqlite3.Connection) -> None:
    game = WordChain(conn)

    first_word = input("Enter the first word: ").strip()
    if not first_word:
        print("No word provided. Game cancelled.")
        return

    try:
        game.start_game(first_word)
    except WordChainError as exc:
        print(f"Error: {exc}")
        return

    print(f"Chain starts with: '{first_word}'")
    print()

    while True:
        required = game._required_prefix
        remaining = game.remaining_count()
        print(
            f"Score: {game.score} | Next word must start with '{required}' "
            f"| ({remaining} words match)"
        )

        guess = input("> ").strip().lower()

        if guess in ("quit", "q"):
            print(f"\nGame over! Final score: {game.score}")
            break

        if guess == "hint":
            hint = game.hint
            if hint:
                print(f"Hint: try '{hint}'")
            else:
                print("No hints available.")
            continue

        try:
            game.next_word(guess)
            print(f"  -> '{guess}' is correct!")
        except WordChainError as exc:
            print(f"  -> Error: {exc}")


def main() -> None:
    if not DB_PATH.exists():
        print(f"Error: word database not found at {DB_PATH}", file=sys.stderr)
        sys.exit(1)

    conn = db.get_connection(DB_PATH)
    db.init_db(conn)

    _print_banner()

    try:
        _play_game(conn)
    except (EOFError, KeyboardInterrupt):
        print("\nGame interrupted.")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
