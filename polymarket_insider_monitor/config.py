import os
from dataclasses import dataclass

from dotenv import load_dotenv


load_dotenv()


@dataclass
class Settings:
    telegram_bot_token: str
    telegram_chat_id: str
    poll_interval_seconds: int = 10
    min_big_trade_size: float = 5000.0
    new_address_max_previous_trades: int = 3
    min_score_to_alert: int = 60
    min_success_rate_for_alert: float = 0.7


def get_settings() -> Settings:
    bot_token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
    chat_id = os.getenv("TELEGRAM_CHAT_ID", "").strip()

    if not bot_token or not chat_id:
        raise RuntimeError(
            "TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID must be set in environment or .env file"
        )

    poll_interval = int(os.getenv("POLL_INTERVAL_SECONDS", "10"))
    min_big_trade_size = float(os.getenv("MIN_BIG_TRADE_SIZE", "5000"))
    new_addr_max_prev = int(os.getenv("NEW_ADDRESS_MAX_PREVIOUS_TRADES", "3"))
    min_score_to_alert = int(os.getenv("MIN_SCORE_TO_ALERT", "60"))
    min_success_rate_for_alert = float(os.getenv("MIN_SUCCESS_RATE_FOR_ALERT", "0.7"))

    return Settings(
        telegram_bot_token=bot_token,
        telegram_chat_id=chat_id,
        poll_interval_seconds=poll_interval,
        min_big_trade_size=min_big_trade_size,
        new_address_max_previous_trades=new_addr_max_prev,
        min_score_to_alert=min_score_to_alert,
        min_success_rate_for_alert=min_success_rate_for_alert,
    )

