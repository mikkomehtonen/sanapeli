from __future__ import annotations

import curses
import sqlite3
import sys
import time
from pathlib import Path

from sanapeli import db
from sanapeli.word_chain import WordChain, WordChainError

DB_PATH = Path(__file__).resolve().parent.parent.parent / "sanapeli.db"


def _draw_ui(
    stdscr: curses.window,
    game: WordChain,
    lives: int,
    input_buffer: str,
    required: str,
    game_started: bool = False,
    error_message: str | None = None,
    menu_state: str | None = None,
) -> None:
    """Redraw the entire screen."""
    stdscr.erase()
    h, w = stdscr.getmaxyx()

    if menu_state is not None:
        stdscr.addstr(0, 0, "=" * min(w, 50))
        stdscr.addstr(1, 0, "  SANAPELI — Finnish Word Chain Game")
        stdscr.addstr(2, 0, "=" * min(w, 50))
        y = 4
        stdscr.addstr(y, 0, "Select mode:")
        y += 1
        stdscr.addstr(y, 0, "1. Easy (2 letters)")
        y += 1
        stdscr.addstr(y, 0, "2. Hard (3 letters)")
        y += 2
        if error_message:
            stdscr.addstr(
                y, 0, f"{error_message}", curses.A_BOLD | curses.A_REVERSE
            )
            y += 1
        y += 1
        stdscr.addstr(y, 0, "Type '1' or '2' to select, 'q' to quit.")
        y += 2
        stdscr.addstr(y, 0, "-" * min(w, 50))
        stdscr.refresh()
        return

    # Banner/Header
    stdscr.addstr(0, 0, "=" * min(w, 50))
    stdscr.addstr(1, 0, "  SANAPELI — Finnish Word Chain Game")
    stdscr.addstr(2, 0, "=" * min(w, 50))

    # Rules/Status (offset from top)
    y = 4
    stdscr.addstr(y, 0, f"Score: {game.score} | Lives: {lives}")
    y += 1
    if game_started:
        stdscr.addstr(y, 0, f"Next word must start with: '{required}'")
        y += 1
        stdscr.addstr(y, 0, f"({game.remaining_count()} words match)")
        # Timer bar
        y += 2
        bar_width = 20
        full = "█" * bar_width
        empty = "░" * bar_width

        if game.time_remaining > 0:
            fraction = game.time_remaining / game._time_limit
            filled = round(fraction * bar_width)
            bar = full[:filled] + empty[: bar_width - filled]
            timer_str = f"[{bar}] {game.time_remaining}s"
        else:
            timer_str = "[TIMEOUT]"

        stdscr.addstr(y, 0, f"  {timer_str}")
        y += 2
    else:
        stdscr.addstr(y, 0, "Type any word to start the game.")
        y += 1

    # Error message
    if error_message:
        stdscr.addstr(y, 0, f"{error_message}", curses.A_BOLD | curses.A_REVERSE)
        y += 1

    # Input Area
    y += 2
    stdscr.addstr(y, 0, "Type your word and press Enter:")
    y += 1
    stdscr.addstr(y, 0, "> ", curses.A_BOLD)
    # Ensure we don't write beyond window width
    stdscr.addstr(y, 2, input_buffer[: w - 4])

    # Footer
    y = h - 2
    if y > 6:  # Only show if there is space
        stdscr.addstr(y, 0, "-" * min(w, 50))
        stdscr.addstr(y + 1, 0, "Press 'q' or 'quit' to exit.")

    stdscr.refresh()


def _run_game_loop(
    stdscr: curses.window, conn: sqlite3.Connection, rule_length: int | None
) -> None:
    """The main interactive loop using curses."""
    menu_state: str | None = None
    if rule_length is None:
        menu_state = "difficulty"

    game = WordChain(conn, rule_length=rule_length if rule_length else 2)
    lives = 3
    input_buffer = ""
    last_time = time.monotonic()

    game_started = False

    curses.curs_set(0)
    stdscr.nodelay(True)
    stdscr.timeout(50)  # 50ms polling rate

    # Tracking for optimized redraw
    last_drawn_input = ""
    last_drawn_seconds = -1
    last_drawn_lives = -int(0)
    last_drawn_score = -1
    last_drawn_required = ""
    last_drawn_error: str | None = None
    error_message: str | None = None
    error_time: float = 0.0

    utf8_buf = bytearray()

    def _is_continuation(b: int) -> bool:
        return 0x80 <= b <= 0xBF

    def _decode_utf8() -> str | None:
        try:
            return utf8_buf.decode("utf-8")
        except UnicodeDecodeError:
            return None

    while True:
        if menu_state is not None:
            current_time = time.monotonic()
            ch = stdscr.getch()
            if ch in (ord("q"), ord("Q"), ord("x"), ord("X")):
                break
            if ch == ord("1"):
                menu_state = None
                game = WordChain(conn, rule_length=2)
                input_buffer = ""
            elif ch == ord("2"):
                menu_state = None
                game = WordChain(conn, rule_length=3)
                input_buffer = ""
            elif ch in (10, 13, curses.KEY_ENTER):
                word = input_buffer.strip()
                if word == "1":
                    menu_state = None
                    game = WordChain(conn, rule_length=2)
                    input_buffer = ""
                elif word == "2":
                    menu_state = None
                    game = WordChain(conn, rule_length=3)
                    input_buffer = ""
                else:
                    error_message = "Please type '1' or '2'."
                    error_time = current_time
                    input_buffer = ""
            elif ch in (curses.KEY_BACKSPACE, 127, 8, ord("\b")):
                input_buffer = input_buffer[:-1]
                utf8_buf.clear()
            else:
                if _is_continuation(ch):
                    utf8_buf.append(ch)
                    decoded = _decode_utf8()
                    if decoded is not None:
                        input_buffer += decoded
                        utf8_buf.clear()
                else:
                    if utf8_buf:
                        utf8_buf.clear()
                    if 0 <= ch <= 0x10FFFF:
                        utf8_buf.append(ch)
                        decoded = _decode_utf8()
                        if decoded is not None:
                            input_buffer += decoded
                            utf8_buf.clear()

            _draw_ui(
                stdscr,
                game,
                lives,
                input_buffer,
                "ANY",
                False,
                error_message,
                menu_state,
            )

            if error_message and current_time - error_time > 3:
                error_message = None

            if menu_state is not None:
                continue
            # Fall through to game loop below

        current_time = time.monotonic()
        dt = current_time - last_time
        last_time = current_time
        game.tick(dt)

        # Auto-clear error after 3 seconds
        if error_message and current_time - error_time > 3:
            error_message = None

        # Handle input
        try:
            ch = stdscr.getch()
        except Exception:
            ch = -int(0)

        if ch != -int(0):
            if ch in (ord("q"), ord("Q"), ord("x"), ord("X")):
                break
            # Handle Enter (Enter key can be \r or \n)
            elif ch in (10, 13, curses.KEY_ENTER):
                word = input_buffer.strip().lower()
                if not word:
                    input_buffer = ""
                    continue

                try:
                    if not game_started:
                        game.start_game(word)
                        game_started = True
                        game.start_timer()
                    else:
                        game.next_word(word)

                    # Successful word - reset timer for next turn
                    game.start_timer()
                    input_buffer = ""
                    if game_started and game.remaining_count() == 0:
                        break
                except WordChainError as e:
                    lives -= 1
                    error_message = str(e)
                    error_time = current_time
                    input_buffer = ""
                    if lives == 0:
                        break
                    game.start_timer()
                except Exception as e:
                    lives -= 1
                    error_message = str(e)
                    error_time = current_time
                    input_buffer = ""
                    if lives == 0:
                        break
                    game.start_timer()

            # Handle Backspace
            elif ch in (curses.KEY_BACKSPACE, 127, 8, ord("\b")):
                input_buffer = input_buffer[:-1]
                utf8_buf.clear()

            # Handle UTF-8 multi-byte characters
            else:
                if _is_continuation(ch):
                    utf8_buf.append(ch)
                    decoded = _decode_utf8()
                    if decoded is not None:
                        input_buffer += decoded
                        utf8_buf.clear()
                else:
                    if utf8_buf:
                        utf8_buf.clear()
                    if 0 <= ch <= 0x10FFFF:
                        utf8_buf.append(ch)
                        decoded = _decode_utf8()
                        if decoded is not None:
                            input_buffer += decoded
                            utf8_buf.clear()

        # Check for timeout
        if game_started and game.time_expired:
            lives -= 1
            error_message = "Timeout!"
            error_time = current_time
            game.start_timer()  # Reset timer for the next turn
            if lives == 0:
                break

        required = game._required_prefix if game_started else "ANY"

        # Optimized redraw check
        current_seconds = game.time_remaining
        if (
            input_buffer != last_drawn_input
            or current_seconds != last_drawn_seconds
            or lives != last_drawn_lives
            or game.score != last_drawn_score
            or required != last_drawn_required
            or error_message != last_drawn_error
        ):
            _draw_ui(
                stdscr, game, lives, input_buffer, required, game_started, error_message
            )

            last_drawn_input = input_buffer
            last_drawn_seconds = current_seconds
            last_drawn_lives = lives
            last_drawn_score = game.score
            last_drawn_required = required
            last_drawn_error = error_message

    # Final screen before exiting
    stdscr.clear()
    h, w = stdscr.getmaxyx()
    stdscr.addstr(0, 0, "GAME OVER")
    stdscr.addstr(2, 0, f"Final Score: {game.score}")
    y = 4
    if game.chain:
        chain_str = " -> ".join(game.chain)
        line_width = max(40, w - 2)
        for i in range(0, len(chain_str), line_width):
            stdscr.addstr(y, 0, chain_str[i : i + line_width])
            y += 1
    answer = game.possible_word
    if answer:
        stdscr.addstr(y, 0, f"Answer: {answer}")
    stdscr.refresh()
    curses.curs_set(1)
    stdscr.nodelay(False)
    stdscr.getch()


def _play_game(conn: sqlite3.Connection, rule_length: int | None) -> None:
    curses.wrapper(lambda stdscr: _run_game_loop(stdscr, conn, rule_length))


def main() -> None:
    if not DB_PATH.exists():
        print(f"Error: word database not found at {DB_PATH}", file=sys.stderr)
        sys.exit(1)

    conn = db.get_connection(DB_PATH)
    db.init_db(conn)

    try:
        _play_game(conn, rule_length=None)
    except (EOFError, KeyboardInterrupt):
        print("\nGame interrupted.")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
