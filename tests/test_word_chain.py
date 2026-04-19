"""Tests for sanapeli.word_chain."""

import sqlite3
import pytest

from sanapeli import db
from sanapeli.word_chain import WordChain, WordChainError


@pytest.fixture()
def conn() -> sqlite3.Connection:
    """Return a connection to an in-memory test database."""
    c = sqlite3.connect(":memory:")
    c.row_factory = sqlite3.Row
    db.init_db(c)
    # Seed the database with words used in tests
    test_words = [
        ("auto", "noun"),
        ("talo", "noun"),
        ("lobbailla", "noun"),
        ("laadukas", "noun"),
        ("ovi", "noun"),
    ]
    c.executemany("INSERT INTO word (word, part_of_speech) VALUES (?, ?)", test_words)
    c.commit()
    yield c
    c.close()


@pytest.fixture()
def game(conn: sqlite3.Connection) -> WordChain:
    """Return a fresh WordChain instance."""
    return WordChain(conn)


def test_start_game_valid_word(game: WordChain) -> None:
    game.start_game("auto")
    assert game.score == 1
    assert "auto" in game.chain


def test_start_game_invalid_word(game: WordChain) -> None:
    with pytest.raises(WordChainError, match="not in the word database"):
        game.start_game("xyzzyqwert")


def test_next_word_wrong_prefix(game: WordChain) -> None:
    game.start_game("auto")  # ends with 'to'
    with pytest.raises(WordChainError, match="must start with 'to'"):
        game.next_word("ovi")


def test_next_word_correct_prefix(game: WordChain) -> None:
    game.start_game("talo")  # ends with 'lo'
    result = game.next_word("lobbailla")
    assert result == "lobbailla"
    assert game.score == 2


def test_cannot_repeat_word(game: WordChain) -> None:
    game.start_game("talo")
    game.next_word("lobbailla")
    with pytest.raises(WordChainError, match="already been used"):
        game.next_word("talo")


def test_hint_returns_matching_word(game: WordChain) -> None:
    game.start_game("talo")  # ends with 'lo'
    hint = game.hint
    assert hint is not None
    assert hint.lower().startswith("lo")


def test_hint_can_only_be_used_once(game: WordChain) -> None:
    game.start_game("talo")
    game.hint
    assert game.hint is None


def test_empty_input_raises(game: WordChain) -> None:
    game.start_game("talo")
    with pytest.raises(WordChainError, match="cannot be empty"):
        game.next_word("")


def test_score_increments(game: WordChain) -> None:
    game.start_game("talo")
    game.next_word("lobbailla")
    game.next_word("laadukas")
    assert game.score == 3


def test_word_too_short(game: WordChain) -> None:
    """Test that words shorter than rule_length raise an error."""
    with pytest.raises(WordChainError, match="at least 2 letters long"):
        game.start_game("a")


def test_custom_rule_length(conn: sqlite3.Connection) -> None:
    """Test that a custom rule_length works."""
    game = WordChain(conn, rule_length=3)
    game.start_game("talo")
    with pytest.raises(WordChainError, match="must start with 'alo'"):
        game.next_word("lobbailla")


def test_timer_starts_at_limit(game: WordChain) -> None:
    game.start_timer()
    assert game.time_remaining == game._time_limit


def test_timer_not_expired_after_start(game: WordChain) -> None:
    game.start_timer()
    assert game.time_expired is False


def test_timer_expires_after_tick(game: WordChain) -> None:
    game.start_timer()
    game.tick(float(game._time_limit) + 1)
    assert game.time_remaining == 0
    assert game.time_expired is True


def test_time_remaining_decrements(game: WordChain) -> None:
    game.start_timer()
    game.tick(5)
    assert game.time_remaining == game._time_limit - 5


def test_timer_clamped_at_zero(game: WordChain) -> None:
    game.start_timer()
    game.tick(float(game._time_limit) + 10)
    assert game.time_remaining == 0
    assert game.time_expired is True


def test_timer_resets_after_start_timer(game: WordChain) -> None:
    game.start_timer()
    game.tick(float(game._time_limit))
    assert game.time_expired is True
    game.start_timer()
    assert game.time_remaining == game._time_limit
    assert game.time_expired is False
