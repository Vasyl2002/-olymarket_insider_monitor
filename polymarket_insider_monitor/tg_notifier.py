from typing import Any, Dict, Optional

import requests

from config import Settings


def _format_success_rate(success_rate: Optional[float]) -> str:
    if success_rate is None:
        return "N/A (нет закрытых позиций)"
    return f"{success_rate * 100:.1f}%"


def send_trade_alert(
    settings: Settings,
    trade: Dict[str, Any],
    wallet_stats: Dict[str, Any],
    score: int,
    reasons: Dict[str, Any],
    success_rate: Optional[float] = None,
) -> None:
    proxy_wallet = trade.get("proxyWallet")
    title = trade.get("title") or trade.get("name") or "<no title>"
    event_slug = trade.get("eventSlug") or ""
    market_slug = trade.get("slug") or ""
    outcome = trade.get("outcome") or ""
    side = trade.get("side")
    size = float(trade.get("size", 0.0) or 0.0)
    price = float(trade.get("price", 0.0) or 0.0)
    timestamp = int(trade.get("timestamp", 0) or 0)
    coef = reasons.get("coef")

    trade_count_before = wallet_stats.get("trade_count", 0)

    lines = [
        "🚨 *Подозрительная ставка на Polymarket*",
        "",
        f"*Score:* `{score}`",
        "",
        f"*Кошелёк:* `{proxy_wallet}`",
        f"*Событие:* {title}",
    ]

    if event_slug:
        lines.append(f"*Event slug:* `{event_slug}`")
    if market_slug:
        lines.append(f"*Market slug:* `{market_slug}`")

    lines.extend(
        [
            f"*Outcome / side:* `{outcome}` / `{side}`",
            f"*Размер:* `{size}`",
            f"*Цена (prob):* `{price:.4f}`",
        ]
    )

    if coef is not None:
        lines.append(f"*Коэфф:* `{coef:.3f}`")

    lines.append(f"*Время (unix):* `{timestamp}`")
    lines.append("")
    lines.append(f"*Всего трейдов адреса (до этой):* `{trade_count_before}`")
    lines.append(f"*Условный win‑rate:* `{_format_success_rate(success_rate)}`")

    if event_slug:
        lines.append("")
        lines.append(f"[Открыть событие](https://polymarket.com/event/{event_slug})")
    elif market_slug:
        lines.append("")
        lines.append(f"[Открыть маркет](https://polymarket.com/event/{market_slug})")

    if reasons:
        lines.append("")
        lines.append("*Факторы скоринга:*")
        for key, val in reasons.items():
            lines.append(f"- `{key}`: `{val}`")

    text = "\n".join(lines)

    url = f"https://api.telegram.org/bot{settings.telegram_bot_token}/sendMessage"
    payload = {
        "chat_id": settings.telegram_chat_id,
        "text": text,
        "parse_mode": "Markdown",
        "disable_web_page_preview": True,
    }

    resp = requests.post(url, json=payload, timeout=10)
    resp.raise_for_status()

