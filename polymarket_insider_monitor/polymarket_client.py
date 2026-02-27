from typing import Any, Dict, List, Optional

import requests


DATA_API_BASE = "https://data-api.polymarket.com"


def fetch_recent_trades(
    limit: int = 200,
    offset: int = 0,
    taker_only: bool = True,
    min_timestamp: Optional[int] = None,
) -> List[Dict[str, Any]]:
    """
    Fetch recent trades from Polymarket Data API.

    This uses the public /trades endpoint documented at:
    https://docs.polymarket.com/api-reference/core/get-trades-for-a-user-or-markets
    """
    params: Dict[str, Any] = {
        "limit": limit,
        "offset": offset,
        "takerOnly": "true" if taker_only else "false",
    }
    resp = requests.get(f"{DATA_API_BASE}/trades", params=params, timeout=10)
    resp.raise_for_status()
    trades: List[Dict[str, Any]] = resp.json()

    trades.sort(key=lambda t: int(t.get("timestamp", 0)))

    if min_timestamp is not None:
        trades = [t for t in trades if int(t.get("timestamp", 0)) > min_timestamp]

    return trades


def fetch_closed_positions(
    user: str,
    limit_per_page: int = 50,
    max_positions: int = 200,
) -> List[Dict[str, Any]]:
    """
    Fetch closed positions for a given user (wallet) from Data API.

    Uses /closed-positions endpoint:
    https://docs.polymarket.com/api-reference/core/get-closed-positions-for-a-user
    """
    positions: List[Dict[str, Any]] = []
    offset = 0

    while len(positions) < max_positions:
        remaining = max_positions - len(positions)
        page_limit = min(limit_per_page, remaining)

        params: Dict[str, Any] = {
            "user": user,
            "limit": page_limit,
            "offset": offset,
            "sortBy": "TIMESTAMP",
            "sortDirection": "DESC",
        }

        resp = requests.get(
            f"{DATA_API_BASE}/closed-positions", params=params, timeout=10
        )
        resp.raise_for_status()
        page: List[Dict[str, Any]] = resp.json()

        if not page:
            break

        positions.extend(page)

        if len(page) < page_limit:
            break

        offset += page_limit

    return positions


