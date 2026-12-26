import os
import logging
import subprocess
from typing import Dict, Any, Optional
import requests

logger = logging.getLogger(__name__)

class AlertDispatcher:
    """
    Dispatches high-priority trade signals, politician disclosures,
    and short squeeze alerts to Discord, Telegram, and native macOS Notifications.
    """
    def __init__(
        self,
        discord_webhook_url: Optional[str] = None,
        telegram_bot_token: Optional[str] = None,
        telegram_chat_id: Optional[str] = None
    ):
        self.discord_url = discord_webhook_url or os.getenv("DISCORD_WEBHOOK_URL", "")
        self.telegram_token = telegram_bot_token or os.getenv("TELEGRAM_BOT_TOKEN", "")
        self.telegram_chat_id = telegram_chat_id or os.getenv("TELEGRAM_CHAT_ID", "")

    def dispatch_signal_alert(
        self,
        ticker: str,
        signal: str,
        composite_score: float,
        daily_velocity_pct: float,
        target_exit: float,
        stop_loss: float,
        thesis: str
    ) -> Dict[str, bool]:
        """Sends formatted signal alert across enabled channels."""
        title = f"🚨 STOCKY ALERT: {signal} [{ticker}] (Score: {composite_score:.1f}/100)"
        message = (
            f"**Asset**: {ticker} | **Rating**: {signal}\n"
            f"**Composite Score**: {composite_score:.1f} | **Compounding Velocity**: {daily_velocity_pct:.1f}%/day\n"
            f"🎯 **Target Exit**: ${target_exit:.2f} | 🛡️ **Stop Loss**: ${stop_loss:.2f}\n"
            f"💡 **Thesis**: {thesis}"
        )

        results = {
            "macos": self._send_macos_notification(title, f"{signal} on {ticker} | Target: ${target_exit:.2f}"),
            "discord": self._send_discord(title, message),
            "telegram": self._send_telegram(f"{title}\n\n{message}")
        }
        return results

    def _send_macos_notification(self, title: str, text: str) -> bool:
        """Sends native notification on macOS via osascript."""
        try:
            cmd = f'display notification "{text}" with title "{title}" sound name "Glass"'
            subprocess.run(["osascript", "-e", cmd], check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return True
        except Exception as e:
            logger.debug(f"macOS notification failed: {e}")
            return False

    def _send_discord(self, title: str, body: str) -> bool:
        if not self.discord_url:
            return False
        try:
            payload = {
                "embeds": [{
                    "title": title,
                    "description": body,
                    "color": 65280 if "BUY" in title else 16711680 # Green or Red
                }]
            }
            res = requests.post(self.discord_url, json=payload, timeout=5)
            return res.status_code in [200, 204]
        except Exception:
            return False

    def _send_telegram(self, text: str) -> bool:
        if not self.telegram_token or not self.telegram_chat_id:
            return False
        try:
            url = f"https://api.telegram.org/bot{self.telegram_token}/sendMessage"
            payload = {"chat_id": self.telegram_chat_id, "text": text, "parse_mode": "Markdown"}
            res = requests.post(url, json=payload, timeout=5)
            return res.status_code == 200
        except Exception:
            return False
