CREATE TABLE IF NOT EXISTS word (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    word TEXT NOT NULL,
    part_of_speech TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_word ON word(word);
CREATE INDEX IF NOT EXISTS idx_pos ON word(part_of_speech);
