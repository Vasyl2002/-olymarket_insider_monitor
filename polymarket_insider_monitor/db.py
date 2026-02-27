import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


DB_PATH = Path(__file__).with_name("polymarket_insider.db")


@contextmanager
def get_conn():
    conn = sqlite3.connect(DB_PATH)
    try:
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA synchronous=NORMAL;")
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db() -> None:
    with get_conn() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS trades (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                transaction_hash TEXT NOT NULL,
                outcome_index INTEGER NOT NULL,
                proxy_wallet TEXT NOT NULL,
                side TEXT NOT NULL,
                condition_id TEXT NOT NULL,
                size REAL NOT NULL,
                price REAL NOT NULL,
                timestamp INTEGER NOT NULL,
                title TEXT,
                slug TEXT,
                event_slug TEXT,
                outcome TEXT,
                UNIQUE(transaction_hash, outcome_index)
            );
            """
        )
        conn.execute(
            """
            CREATE INDEX IF NOT EXISTS idx_trades_wallet_ts
            ON trades(proxy_wallet, timestamp);
            """
        )
        conn.execute(
            """
            CREATE INDEX IF NOT EXISTS idx_trades_ts
            ON trades(timestamp);
            """
        )


def trade_exists(transaction_hash: str, outcome_index: int) -> bool:
    with get_conn() as conn:
        cur = conn.execute(
            """
            SELECT 1
            FROM trades
            WHERE transaction_hash = ? AND outcome_index = ?
            LIMIT 1;
            """,
            (transaction_hash, outcome_index),
        )
        return cur.fetchone() is not None


def insert_trade(trade: Dict[str, Any]) -> None:
    with get_conn() as conn:
        conn.execute(
            """
            INSERT OR IGNORE INTO trades (
                transaction_hash,
                outcome_index,
                proxy_wallet,
                side,
                condition_id,
                size,
                price,
                timestamp,
                title,
                slug,
                event_slug,
                outcome
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
            """,
            (
                trade["transactionHash"],
                trade.get("outcomeIndex", 0),
                trade["proxyWallet"],
                trade["side"],
                trade["conditionId"],
                trade["size"],
                trade["price"],
                trade["timestamp"],
                trade.get("title"),
                trade.get("slug"),
                trade.get("eventSlug"),
                trade.get("outcome"),
            ),
        )


def get_wallet_stats(proxy_wallet: str) -> Dict[str, Any]:
    with get_conn() as conn:
        cur = conn.execute(
            """
            SELECT
                COUNT(*) AS trade_count,
                COALESCE(SUM(size), 0) AS total_size,
                COALESCE(AVG(size), 0) AS avg_size
            FROM trades
            WHERE proxy_wallet = ?;
            """,
            (proxy_wallet,),
        )
        row = cur.fetchone()
        if row is None:
            return {
                "trade_count": 0,
                "total_size": 0.0,
                "avg_size": 0.0,
            }
        trade_count, total_size, avg_size = row
        return {
            "trade_count": int(trade_count or 0),
            "total_size": float(total_size or 0.0),
            "avg_size": float(avg_size or 0.0),
        }


def get_last_seen_timestamp() -> Optional[int]:
    with get_conn() as conn:
        cur = conn.execute(
            """
            SELECT MAX(timestamp)
            FROM trades;
            """
        )
        row = cur.fetchone()
        if row is None or row[0] is None:
            return None
        return int(row[0])


def get_recent_trades_for_wallet(
    proxy_wallet: str, limit: int = 20
) -> List[Tuple[Any, ...]]:
    with get_conn() as conn:
        cur = conn.execute(
            """
            SELECT
                transaction_hash,
                outcome_index,
                side,
                condition_id,
                size,
                price,
                timestamp,
                title,
                slug,
                event_slug,
                outcome
            FROM trades
            WHERE proxy_wallet = ?
            ORDER BY timestamp DESC
            LIMIT ?;
            """,
            (proxy_wallet, limit),
        )
        return list(cur.fetchall())

