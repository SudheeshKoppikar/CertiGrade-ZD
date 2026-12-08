CREATE TABLE IF NOT EXISTS mfa_credentials(
 user_id INTEGER PRIMARY KEY REFERENCES users(id),secret_ciphertext TEXT NOT NULL,
 enabled INTEGER NOT NULL DEFAULT 0 CHECK(enabled IN(0,1)),expires_at REAL NOT NULL,
 last_step INTEGER NOT NULL DEFAULT -1,failures INTEGER NOT NULL DEFAULT 0,
 locked_until REAL NOT NULL DEFAULT 0,created_at TEXT NOT NULL);
