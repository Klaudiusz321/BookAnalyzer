/**
 * Local SQLite database layer — replaces Supabase for local development.
 * Uses better-sqlite3 (synchronous, file-based).
 *
 * The database file is stored at <project-root>/local.db
 */
import Database from "better-sqlite3";
import path from "path";

const DB_PATH = path.join(process.cwd(), "local.db");

let _db: Database.Database | null = null;

export function getDb(): Database.Database {
  if (!_db) {
    _db = new Database(DB_PATH);
    _db.pragma("journal_mode = WAL");
    _db.pragma("foreign_keys = ON");
    initSchema(_db);
  }
  return _db;
}

function initSchema(db: Database.Database) {
  db.exec(`
    CREATE TABLE IF NOT EXISTS users (
      id          TEXT PRIMARY KEY,
      email       TEXT,
      created_at  TEXT DEFAULT (datetime('now'))
    );

    CREATE TABLE IF NOT EXISTS subscriptions (
      id          INTEGER PRIMARY KEY AUTOINCREMENT,
      user_id     TEXT NOT NULL REFERENCES users(id),
      plan        TEXT NOT NULL DEFAULT 'free',
      started_at  TEXT DEFAULT (datetime('now')),
      expires_at  TEXT
    );

    CREATE TABLE IF NOT EXISTS activities (
      id          TEXT PRIMARY KEY,
      user_id     TEXT NOT NULL REFERENCES users(id),
      action      TEXT NOT NULL,
      target      TEXT,
      status      TEXT,
      details     TEXT, -- JSON string
      created_at  TEXT DEFAULT (datetime('now'))
    );
  `);

  // Seed a default local user if none exists
  const count = db.prepare("SELECT COUNT(*) as c FROM users").get() as { c: number };
  if (count.c === 0) {
    db.prepare("INSERT INTO users (id, email) VALUES (?, ?)").run(
      "local-dev-user",
      "dev@localhost"
    );
    db.prepare(
      "INSERT INTO subscriptions (user_id, plan, started_at) VALUES (?, ?, datetime('now'))"
    ).run("local-dev-user", "premium");
  }
}

// ── Query helpers ───────────────────────────────────────────────────

export function getUser(userId: string) {
  const db = getDb();
  return db.prepare("SELECT * FROM users WHERE id = ?").get(userId) as
    | { id: string; email: string; created_at: string }
    | undefined;
}

export function getUserPlan(userId: string): "free" | "premium" {
  const db = getDb();
  const row = db
    .prepare(
      `SELECT plan, expires_at FROM subscriptions
       WHERE user_id = ? ORDER BY started_at DESC LIMIT 1`
    )
    .get(userId) as { plan: string; expires_at: string | null } | undefined;

  if (!row) return "free";
  const active = !row.expires_at || new Date(row.expires_at) > new Date();
  return row.plan === "premium" && active ? "premium" : "free";
}

export function insertActivity(input: {
  id: string;
  user_id: string;
  action: string;
  target?: string | null;
  status?: string | null;
  details?: Record<string, unknown> | null;
}) {
  const db = getDb();
  db.prepare(
    `INSERT INTO activities (id, user_id, action, target, status, details)
     VALUES (?, ?, ?, ?, ?, ?)`
  ).run(
    input.id,
    input.user_id,
    input.action,
    input.target ?? null,
    input.status ?? null,
    input.details ? JSON.stringify(input.details) : null
  );
}

export function getActivities(userId: string, limit = 20) {
  const db = getDb();
  const rows = db
    .prepare(
      `SELECT * FROM activities WHERE user_id = ? ORDER BY created_at DESC LIMIT ?`
    )
    .all(userId, limit) as Array<{
    id: string;
    user_id: string;
    action: string;
    target: string | null;
    status: string | null;
    details: string | null;
    created_at: string;
  }>;

  return rows.map((r) => ({
    ...r,
    details: r.details ? JSON.parse(r.details) : null,
  }));
}
