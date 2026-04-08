# app/alerting/__init__.py
# Modul untuk alerting dan notifications
"""
Alerting Module
===============
Modul ini menguruskan penghantaran alert bila anomali dikesan.
Menyokong Telegram Bot API dan boleh dikembangkan untuk channel lain.
"""

from .telegram import TelegramAlerter

__all__ = ["TelegramAlerter"]
