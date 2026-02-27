import time
from typing import Any, Dict, Optional

from config import get_settings
from db import (
    get_last_seen_timestamp,
    get_recent_trades_for_wallet,
    get_wallet_stats,
    init_db,
    insert_trade,
    trade_exists,
)
from insider_scoring import WalletContext, score_trade
from polymarket_client import fetch_recent_trades, fetch_closed_positions
from tg_notifier import send_trade_alert


def _compute_success_rate(proxy_wallet: str, before_timestamp: int) -> Optional[float]:
    """
    Считает win-rate адреса по закрытым позициям до момента текущей ставки.

    Определение "успешной" ставки: closed position с realizedPnl > 0.
    """
    try:
        closed_positions = fetch_closed_positions(proxy_wallet, limit_per_page=50, max_positions=200)
    except Exception as e:
        print(f"Failed to fetch closed positions for {proxy_wallet}: {e}")
        return None

    relevant = [
        p
        for p in closed_positions
        if int(p.get("timestamp", 0) or 0) < before_timestamp
    ]

    if not relevant:
        return None

    wins = 0
    for p in relevant:
        realized_pnl = float(p.get("realizedPnl", 0.0) or 0.0)
        if realized_pnl > 0:
            wins += 1

    total = len(relevant)
    if total == 0:
        return None

    return wins / total


def process_new_trades(settings) -> None:
    last_ts = get_last_seen_timestamp()
    trades = fetch_recent_trades(limit=500, offset=0, taker_only=True, min_timestamp=last_ts)

    if not trades:
        return

    for trade in trades:
        tx_hash = trade.get("transactionHash")
        outcome_index = int(trade.get("outcomeIndex", 0) or 0)
        if not tx_hash:
            continue

        if trade_exists(tx_hash, outcome_index):
            continue

        insert_trade(trade)

        proxy_wallet = trade.get("proxyWallet")
        if not proxy_wallet:
            continue

        wallet_stats = get_wallet_stats(proxy_wallet)

        wallet_ctx = WalletContext(
            trade_count_before=wallet_stats["trade_count"],
            total_size_before=wallet_stats["total_size"],
            avg_size_before=wallet_stats["avg_size"],
        )

        scored = score_trade(trade, wallet_ctx, settings)

        if scored.score < settings.min_score_to_alert:
            continue

        timestamp = int(trade.get("timestamp", 0) or 0)
        success_rate = _compute_success_rate(proxy_wallet, timestamp)

        # если win-rate известен и ниже порога — не алертим
        if (
            success_rate is not None
            and success_rate < settings.min_success_rate_for_alert
        ):
            continue

        send_trade_alert(
            settings=settings,
            trade=trade,
            wallet_stats=wallet_stats,
            score=scored.score,
            reasons=scored.reasons,
            success_rate=success_rate,
        )


def main() -> None:
    settings = get_settings()
    init_db()

    print("Polymarket Insider Monitor started.")
    print(f"Polling every {settings.poll_interval_seconds} seconds.")

    while True:
        try:
            process_new_trades(settings)
        except KeyboardInterrupt:
            print("Interrupted by user.")
            break
        except Exception as e:
            print(f"Error in processing loop: {e}")

        time.sleep(settings.poll_interval_seconds)


if __name__ == "__main__":
    main()

