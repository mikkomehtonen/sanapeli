"""Core word chain game logic."""

from __future__ import annotations

import sqlite3

from sanapeli import db


class WordChainError(Exception):
    """Raised when a word in the chain is invalid."""


class WordChain:
    """Manages a single game of word chain.

    Rules
    -----
    - Each new word must start with the last N letters of the previous word (N is 2 for easy, 3 for hard).
    - A word cannot be used twice in the same game.
    - The word must exist in the database.
    """

    _time_limit: int = 15

    def __init__(self, conn: sqlite3.Connection, rule_length: int = 2) -> None:
        self.conn = conn
        self._rule_length = rule_length
        self.chain: list[str] = []
        self._used: set[str] = set()
        self._hint_used: bool = False
        self._time_remaining: float = 0.0

    @property
    def score(self) -> int:
        """Number of words in the chain."""
        return len(self.chain)

    def start_game(self, first_word: str) -> None:
        """Start a new game with *first_word*.

        Raises
        ------
        WordChainError
            If the word is not in the database or too short for the rule.
        """
        if len(first_word) < self._rule_length:
            raise WordChainError(
                f"Word must be at least {self._rule_length} letters long."
            )

        self.chain = [first_word]
        self._used = {first_word.lower()}

        if not db.is_valid_word(self.conn, first_word):
            raise WordChainError(f"'{first_word}' is not in the word database.")

    def next_word(self, word: str) -> str:
        """Validate and append *word* to the chain.

        Returns the word on success.

        Raises
        ------
        WordChainError
            If the word fails any validation rule.
        """
        word_lower = word.lower().strip()

        if not word_lower:
            raise WordChainError("Word cannot be empty.")

        if len(word_lower) < self._rule_length:
            raise WordChainError(
                f"Word must be at least {self._rule_length} letters long."
            )

        if word_lower in self._used:
            raise WordChainError(f"'{word}' has already been used.")

        if not db.is_valid_word(self.conn, word):
            raise WordChainError(f"'{word}' is not in the word database.")

        required = self._required_prefix
        if word_lower[: self._rule_length] != required:
            raise WordChainError(f"'{word}' must start with '{required}'.")

        self.chain.append(word_lower)
        self._used.add(word_lower)
        return word_lower

    @property
    def _required_prefix(self) -> str:
        """Return the N-letter prefix the next word must have."""
        if not self.chain:
            return ""
        last = self.chain[-1]
        return last[-self._rule_length :].lower()

    @property
    def hint(self) -> str | None:
        """Return a random hint word that fits the current required prefix.

        Only one hint is allowed per game. Returns ``None`` once a hint
        has already been used.
        """
        if self._hint_used:
            return None
        self._hint_used = True
        if not self.chain:
            return None
        required = self._required_prefix
        placeholders = ", ".join(["?"] * len(self._used))
        query = f"SELECT word FROM word WHERE word LIKE ? COLLATE NOCASE AND word NOT IN ({placeholders}) LIMIT 1"
        cur = self.conn.execute(query, (required + "%", *self._used))
        row = cur.fetchone()
        return row["word"] if row else None

    @property
    def possible_word(self) -> str | None:
        """Return a random possible word that fits the current required prefix."""
        if not self.chain:
            return None
        required = self._required_prefix
        placeholders = ", ".join(["?"] * len(self._used))
        query = f"SELECT word FROM word WHERE word LIKE ? COLLATE NOCASE AND word NOT IN ({placeholders}) ORDER BY RANDOM() LIMIT 1"
        cur = self.conn.execute(query, (required + "%", *self._used))
        row = cur.fetchone()
        return row["word"] if row else None

    def remaining_count(self) -> int:
        """Return an estimate of how many unused words match the current prefix."""
        if not self.chain:
            return 0
        required = self._required_prefix
        cur = self.conn.execute(
            "SELECT COUNT(*) FROM word WHERE word LIKE ? COLLATE NOCASE",
            (required + "%",),
        )
        res = cur.fetchone()
        return res[0] if res else 0

    def start_timer(self) -> None:
        """Start the turn timer."""
        self._time_remaining = float(self._time_limit)

    @property
    def time_remaining(self) -> int:
        """Seconds remaining in the current timer."""
        return max(0, round(self._time_remaining))

    @property
    def time_expired(self) -> bool:
        """Whether the timer has expired."""
        return self._time_remaining <= 0

    def tick(self, dt: float) -> None:
        """Advance the timer by *dt* seconds."""
        self._time_remaining = max(0, self._time_remaining - dt)
