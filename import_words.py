#!/usr/bin/env python3
"""Import words from nykysuomensanalista2024.txt into sanapeli.db."""

import sqlite3
import sys

DB_PATH = "sanapeli.db"
WORD_LIST = "nykysuomensanalista2024.txt"


def main():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    # Apply schema
    with open("schema.sql") as f:
        cur.executescript(f.read())

    total = 0
    skipped = 0

    with open(WORD_LIST, encoding="utf-8") as f:
        for line_num, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue

            # Split on tab
            parts = line.split("\t")

            # Format: "number: word<TAB>homonymia<TAB>pos<TAB>declension"
            word_field = parts[0]  # e.g. "1: 3D-tulostin"

            # Strip leading "number: " prefix if present
            if ":" in word_field:
                colon_idx = word_field.index(":")
                word = word_field[colon_idx + 1:].strip()
            else:
                word = word_field.strip()

            # Part of speech is the third tab-separated field (index 2)
            if len(parts) < 3 or not parts[2].strip():
                skipped += 1
                continue

            pos = parts[2].strip()
            cur.execute("INSERT INTO word (word, part_of_speech) VALUES (?, ?)", (word, pos))
            total += 1

    conn.commit()

    # Verify
    cur.execute("SELECT COUNT(*) FROM word")
    db_count = cur.fetchone()[0]

    cur.execute("SELECT part_of_speech, COUNT(*) FROM word GROUP BY part_of_speech ORDER BY COUNT(*) DESC")
    pos_counts = cur.fetchall()

    print(f"Imported {total} words, skipped {skipped} (empty POS)")
    print(f"Database contains {db_count} words")
    print("\nWords by part of speech:")
    for pos, count in pos_counts:
        print(f"  {pos:40s}  {count:>8,}")

    conn.close()


if __name__ == "__main__":
    main()
