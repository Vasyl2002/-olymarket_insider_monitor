from dataclasses import dataclass
from typing import Any, Dict

from config import Settings


@dataclass
class WalletContext:
    trade_count_before: int
    total_size_before: float
    avg_size_before: float


@dataclass
class TradeScore:
    score: int
    reasons: Dict[str, Any]


def score_trade(
    trade: Dict[str, Any],
    wallet_ctx: WalletContext,
    settings: Settings,
) -> TradeScore:
    size = float(trade.get("size", 0.0) or 0.0)
    price = float(trade.get("price", 0.0) or 0.0)
    side = str(trade.get("side", "")).upper()

    score = 0
    reasons: Dict[str, Any] = {}

    is_big = size >= settings.min_big_trade_size
    if is_big:
        score += 30
        reasons["big_trade"] = {
            "size": size,
            "threshold": settings.min_big_trade_size,
        }

    if wallet_ctx.trade_count_before <= settings.new_address_max_previous_trades:
        score += 25
        reasons["newish_wallet"] = {
            "previous_trades": wallet_ctx.trade_count_before,
            "max_previous_for_new": settings.new_address_max_previous_trades,
        }

    if (
        wallet_ctx.trade_count_before > settings.new_address_max_previous_trades
        and is_big
        and wallet_ctx.avg_size_before > 0
    ):
        size_vs_avg = size / wallet_ctx.avg_size_before
        if size_vs_avg >= 2.0:
            score += 20
            reasons["size_vs_avg"] = {
                "size": size,
                "avg_size_before": wallet_ctx.avg_size_before,
                "ratio": size_vs_avg,
            }

    if 0.05 <= price <= 0.35 or 0.65 <= price <= 0.95:
        score += 15
        reasons["non_trivial_price"] = {
            "price": price,
        }

    if side in {"BUY", "SELL"} and 0 < price < 1:
        if side == "BUY":
            coef = 1.0 / price
        else:
            coef = 1.0 / (1.0 - price)
        reasons["coef"] = coef

    score = max(0, min(100, score))
    return TradeScore(score=score, reasons=reasons)

