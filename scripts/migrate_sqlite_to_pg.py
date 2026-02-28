import os
import sqlite3
from datetime import datetime, timezone
import psycopg
from dotenv import load_dotenv

load_dotenv("/opt/vpnbot/.env")

SQLITE_PATH = "/opt/vpnbot/bot.db"
PG_DSN = os.environ["DATABASE_URL"].replace("postgresql+asyncpg://", "postgresql://")

def parse_dt(s: str) -> datetime:
    # твой sqlite хранит ISO
    # поддержим и "YYYY-MM-DD HH:MM:SS"
    s = (s or "").strip()
    if not s:
        return datetime.now(timezone.utc)
    try:
        dt = datetime.fromisoformat(s)
    except Exception:
        try:
            dt = datetime.strptime(s, "%Y-%m-%d %H:%M:%S")
        except Exception:
            dt = datetime.now(timezone.utc)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt

def main():
    sq = sqlite3.connect(SQLITE_PATH)
    sq.row_factory = sqlite3.Row

    # users
    users = sq.execute("SELECT telegram_id, status, created_at FROM users").fetchall()

    # keys
    keys = sq.execute("""
        SELECT id, telegram_id, title, inbound_id, client_uuid, sub_token, expires_at, created_at, updated_at
        FROM keys
        ORDER BY id ASC
    """).fetchall()

    print(f"sqlite: users={len(users)} keys={len(keys)}")

    with psycopg.connect(PG_DSN) as pg:
        with pg.cursor() as cur:
            # users: (telegram_id unique)
            for u in users:
                cur.execute("""
                    INSERT INTO users (telegram_id, created_at)
                    VALUES (%s, %s)
                    ON CONFLICT (telegram_id) DO NOTHING
                """, (int(u["telegram_id"]), parse_dt(u["created_at"])))

            # keys: нам надо преобразовать sqlite key.id -> postgres keys.key_id (номер ключа внутри пользователя)
            # В твоём sqlite key_id = autoincrement id. В PG мы храним key_id как "порядковый" для user.
            # Сделаем key_id = sqlite id (чтобы проще), и user_id подтянем по telegram_id.
            for k in keys:
                tg = int(k["telegram_id"])
                cur.execute("SELECT id FROM users WHERE telegram_id=%s", (tg,))
                row = cur.fetchone()
                if not row:
                    continue
                user_id = row[0]

                cur.execute("""
                    INSERT INTO keys (user_id, key_id, inbound_id, client_uuid, sub_id, expires_at, created_at, updated_at)
                    VALUES (%s,%s,%s,%s,%s,%s,%s,%s)
                    ON CONFLICT (sub_id) DO NOTHING
                """, (
                    user_id,
                    int(k["id"]),                    # key_id = sqlite.id (стабильно)
                    int(k["inbound_id"] or 0),
                    (k["client_uuid"] or ""),
                    (k["sub_token"] or ""),
                    parse_dt(k["expires_at"]),
                    parse_dt(k["created_at"]),
                    parse_dt(k["updated_at"]),
                ))

        pg.commit()

    print("done")

if __name__ == "__main__":
    main()
