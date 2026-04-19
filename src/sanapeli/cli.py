from __future__ import annotations

import sqlite3
import sys
from pathlib import Path

from sanapeli import db
from sanapeli.word_chain import WordChain, WordChainError

DB_PATH = Path(__file__).resolve().parent.parent.parent / "sanapeli.db"


def _print_banner(rule_length: int) -> None:
    print("=" * 50)
    print("  SANAPELI — Finnish Word Chain Game")
    print("=" * 50)
    print()
    print("Rules:")
    print(
        f"  - Each word must start with the last {rule_length} letters of the previous word."
    )
    print("  - Words cannot be reused.")
    print("  - Words must be in the Finnish word database.")
    print("  - Type 'quit' or 'q' to end the game.")
    print("  - Type 'hint' to get a hint.")
    print()


def _play_game(conn: sqlite3.Connection, rule_length: int) -> None:
    game = WordChain(conn, rule_length=rule_length)
    lives = 3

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

    while lives > 0:
        required = game._required_prefix
        remaining = game.remaining_count()
        print(
            f"Score: {game.score} | Lives: {lives} | Next word must start with '{required}' "
            f"| ({remaining} words match)"
        )

        guess = input("> ").strip().lower()

        if guess in ("quit", "q"):
            print(f"\nGame over! Final score: {game.score}")
            if word := game.possible_word:
                print(f"A possible word was: '{word}'")
            return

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
            lives -= 1
            print(f"  -> Error: {exc}")
            if lives == 0:
                print("\nNo more lives left! Game over.")
                print(f"Final score: {game.score}")
                if word := game.possible_word:
                    print(f"A possible word was: '{word}'")
            else:
                print(f"Lives remaining: {lives}")

    return


def main() -> None:
    if not DB_PATH.exists():
        print(f"Error: word database not found at {DB_PATH}", file=sys.stderr)
        sys.exit(1)

    conn = db.get_connection(DB_PATH)
    db.init_db(conn)

    print("Select mode:")
    print("1. Easy (2 letters)")
    print("2. Hard (3 letters)")
    choice = input("> ").strip()

    rule_length = 3 if choice == "2" else 2

    _print_banner(rule_length)

    try:
        _play_game(conn, rule_length)
    except (EOFError, KeyboardInterrupt):
        print("\nGame interrupted.")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
