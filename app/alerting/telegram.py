# app/alerting/telegram.py
# Modul untuk Telegram webhook integration
"""
Telegram Alerter Module
=======================
Menghantar alert melalui Telegram Bot API.
Supports batched/aggregated notifications to avoid spam.
"""

import httpx
import asyncio
from datetime import datetime
from typing import Dict, Any, Optional, List
from pydantic import BaseModel

from app.config import settings
from app.database import SessionLocal
from app.models.alert import Alert

class AlertPayload(BaseModel):
    """
    Model untuk alert payload.
    """
    alert_type: str = "THREAT_DETECTED"
    severity: str = "HIGH"
    ip_address: str
    endpoint: str
    threat_type: str
    anomaly_score: float
    timestamp: str
    message: str
    additional_info: Optional[Dict[str, Any]] = None


class _BatchEntry:
    """Internal container for a pending batch of alerts."""
    __slots__ = ("ip_address", "threat_type", "endpoints", "scores",
                 "first_timestamp", "last_timestamp", "count",
                 "total_detected", "additional_infos", "timer_handle")

    def __init__(self, ip_address: str, threat_type: str, endpoint: str,
                 anomaly_score: float, timestamp: str,
                 additional_info: Optional[Dict[str, Any]] = None,
                 total_detected: int = 1):
        self.ip_address = ip_address
        self.threat_type = threat_type
        self.endpoints: List[str] = [endpoint]
        self.scores: List[float] = [anomaly_score]
        self.first_timestamp = timestamp
        self.last_timestamp = timestamp
        self.count = 1
        self.total_detected = total_detected
        self.additional_infos: List[Optional[Dict[str, Any]]] = [additional_info]
        self.timer_handle: Optional[asyncio.TimerHandle] = None

    def add(self, endpoint: str, anomaly_score: float, timestamp: str,
            additional_info: Optional[Dict[str, Any]] = None,
            total_detected: int = 0):
        self.endpoints.append(endpoint)
        self.scores.append(anomaly_score)
        self.last_timestamp = timestamp
        self.count += 1
        if total_detected > self.total_detected:
            self.total_detected = total_detected
        self.additional_infos.append(additional_info)


class TelegramAlerter:
    """
    Kelas untuk menghantar alert melalui Telegram Bot API.
    Supports batched notifications — threats from the same IP + type
    are aggregated into a single message with payload count.
    """

    # How long to wait (seconds) after the LAST queued alert before flushing
    BATCH_FLUSH_DELAY = 5.0
    
    def __init__(
        self,
        bot_token: Optional[str] = None,
        chat_id: Optional[str] = None
    ):
        """
        Inisialisasi Telegram alerter.
        
        Args:
            bot_token: Telegram Bot Token
            chat_id: Target Chat ID
        """
        self.bot_token = bot_token or settings.telegram_bot_token
        self.chat_id = chat_id or settings.telegram_chat_id
        self._enabled = True

        # Batching state  — key: (ip_address, threat_type) → _BatchEntry
        self._pending_batches: Dict[tuple, _BatchEntry] = {}
    
    @property
    def api_url(self):
        return f"https://api.telegram.org/bot{self.bot_token}/sendMessage"
    
    def enable(self, enabled: bool = True):
        """Enable atau disable alerting."""
        self._enabled = enabled
    
    def is_enabled(self) -> bool:
        """Check sama ada alerting enabled."""
        return self._enabled

    async def check_connection(self) -> Dict[str, Any]:
        """Check connection to Telegram API."""
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                url = f"https://api.telegram.org/bot{self.bot_token}/getMe"
                response = await client.get(url)
                
                if response.status_code == 200:
                    data = response.json()
                    bot_info = data.get("result", {})
                    return {
                        "status": "success",
                        "connected": True,
                        "bot_name": bot_info.get("first_name", "Unknown"),
                        "username": bot_info.get("username", "Unknown"),
                    }
                else:
                    return {
                        "status": "error",
                        "connected": False,
                        "message": f"Telegram API Error: {response.text}"
                    }
        except Exception as e:
            return {
                "status": "error",
                "connected": False,
                "message": str(e)
            }

    # ── Batched / aggregated alert (used by detector) ──────────
    async def queue_alert(
        self,
        ip_address: str,
        endpoint: str,
        threat_type: str,
        anomaly_score: float,
        timestamp: str,
        additional_info: Optional[Dict[str, Any]] = None,
        total_detected: int = 0
    ) -> Dict[str, Any]:
        """
        Queue an alert for batched sending.
        Threats from the same IP + threat_type are aggregated into
        a single Telegram message showing total payload count.
        """
        if not self._enabled:
            return {"status": "disabled", "message": "Alerting is disabled"}

        key = (ip_address, threat_type)

        if key in self._pending_batches:
            batch = self._pending_batches[key]
            batch.add(endpoint, anomaly_score, timestamp, additional_info, total_detected)
            # Cancel the previous timer and start a new one (debounce)
            if batch.timer_handle is not None:
                batch.timer_handle.cancel()
        else:
            batch = _BatchEntry(ip_address, threat_type, endpoint,
                                anomaly_score, timestamp, additional_info,
                                total_detected)
            self._pending_batches[key] = batch

        # Schedule flush after BATCH_FLUSH_DELAY seconds of silence
        loop = asyncio.get_event_loop()
        batch.timer_handle = loop.call_later(
            self.BATCH_FLUSH_DELAY,
            lambda k=key: asyncio.ensure_future(self._flush_batch(k))
        )

        # Save individual record to database (for history / dashboard)
        self._save_alert_to_db(
            ip_address=ip_address,
            endpoint=endpoint,
            threat_type=threat_type,
            anomaly_score=anomaly_score,
            timestamp=timestamp,
            additional_info=additional_info,
            is_sent=True  # will be sent via batch
        )

        return {"status": "queued", "batch_count": batch.count}

    async def _flush_batch(self, key: tuple):
        """Send the aggregated notification for a batch and clean up."""
        batch = self._pending_batches.pop(key, None)
        if batch is None:
            return

        message = self._format_batch_message(batch)

        result = await self._send_telegram(message)
        print(f"[Telegram Batch] Sent {batch.count}x {batch.threat_type} from {batch.ip_address} → {result.get('status')}")

    # ── Direct single alert (used by test endpoint) ───────────
    async def send_alert(
        self,
        ip_address: str,
        endpoint: str,
        threat_type: str,
        anomaly_score: float,
        timestamp: str,
        additional_info: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Hantar alert terus (tanpa batching).
        Used for test messages and direct API calls.
        """
        if not self._enabled:
            return {"status": "disabled", "message": "Alerting is disabled"}
            
        # Format message untuk Telegram
        message = self._format_alert_message(
            ip_address=ip_address,
            endpoint=endpoint,
            threat_type=threat_type,
            anomaly_score=anomaly_score,
            timestamp=timestamp,
            additional_info=additional_info
        )
        
        # Hantar ke Telegram
        result = await self._send_telegram(message)
        
        # Simpan ke Database
        self._save_alert_to_db(
            ip_address=ip_address,
            endpoint=endpoint,
            threat_type=threat_type,
            anomaly_score=anomaly_score,
            timestamp=timestamp,
            additional_info=additional_info,
            is_sent=result.get("status") in ["success", "simulated"]
        )
        
        return result

    # ── DB helper ─────────────────────────────────────────────
    def _save_alert_to_db(
        self,
        ip_address: str,
        endpoint: str,
        threat_type: str,
        anomaly_score: float,
        timestamp: str,
        additional_info: Optional[Dict[str, Any]],
        is_sent: bool
    ):
        """Save a single alert record to the database."""
        try:
            severity = self._determine_severity(anomaly_score)
            message = self._format_alert_message(
                ip_address=ip_address,
                endpoint=endpoint,
                threat_type=threat_type,
                anomaly_score=anomaly_score,
                timestamp=timestamp,
                additional_info=additional_info
            )

            db = SessionLocal()
            ts = timestamp
            if isinstance(ts, str):
                try:
                    ts = datetime.fromisoformat(ts)
                except ValueError:
                    ts = datetime.now()

            alert_entry = Alert(
                alert_type="THREAT_DETECTED",
                severity=severity,
                ip_address=ip_address,
                endpoint=endpoint,
                threat_type=threat_type,
                anomaly_score=anomaly_score,
                message=message,
                timestamp=ts,
                is_sent=is_sent,
                additional_info=additional_info
            )
            db.add(alert_entry)
            db.commit()
            db.refresh(alert_entry)
            db.close()
        except Exception as e:
            print(f"[Alert DB Error] Failed to save alert: {str(e)}")

    # ── Message formatters ────────────────────────────────────
    def _format_batch_message(self, batch: _BatchEntry) -> str:
        """
        Format aggregated batch message for Telegram (HTML).
        Shows total payload count, all targeted endpoints, and summary.
        """
        # Use the worst (lowest) score for severity
        worst_score = min(batch.scores)
        severity = self._determine_severity(worst_score)
        severity_emoji = "🔴" if severity == "CRITICAL" else "🟠" if severity == "HIGH" else "🟡"

        # Unique endpoints targeted
        unique_endpoints = list(dict.fromkeys(batch.endpoints))  # preserve order, dedupe

        message = f"<b>{severity_emoji} API THREAT ALERT {severity_emoji}</b>\n\n"
        message += f"<b>Severity:</b> {severity}\n"
        message += f"<b>Threat Type:</b> {batch.threat_type}\n"
        # Use total_detected (from detector's recent_logs) if available,
        # otherwise fall back to batch.count
        display_count = max(batch.total_detected, batch.count)
        message += f"<b>📊 Payloads Sent:</b> <code>{display_count}</code>\n"
        message += "━━━━━━━━━━━━━━━━━━━━━━━\n"
        message += f"📍 <b>Details:</b>\n"
        message += f"• IP: <code>{batch.ip_address}</code>\n"

        # Show all unique endpoints targeted
        if len(unique_endpoints) == 1:
            message += f"• Endpoint: <code>{unique_endpoints[0]}</code>\n"
        else:
            message += f"• Endpoints Targeted ({len(unique_endpoints)}):\n"
            for ep in unique_endpoints[:10]:  # cap at 10 to avoid too-long message
                ep_display = ep if len(ep) <= 45 else ep[:42] + "..."
                message += f"  ↳ <code>{ep_display}</code>\n"
            if len(unique_endpoints) > 10:
                message += f"  ↳ <i>...and {len(unique_endpoints) - 10} more</i>\n"

        message += f"• Worst Score: <code>{worst_score:.4f}</code>\n"
        message += f"• First Seen: <code>{batch.first_timestamp}</code>\n"
        message += f"• Last Seen: <code>{batch.last_timestamp}</code>\n"

        message += "\n⚠️ <b>Action Required:</b> Investigate immediately."
        
        return message

    def _format_alert_message(
        self,
        ip_address: str,
        endpoint: str,
        threat_type: str,
        anomaly_score: float,
        timestamp: str,
        additional_info: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        Format single message untuk Telegram (HTML).
        """
        severity = self._determine_severity(anomaly_score)
        severity_emoji = "🔴" if severity == "CRITICAL" else "🟠" if severity == "HIGH" else "🟡"
        
        message = f"<b>{severity_emoji} API THREAT ALERT {severity_emoji}</b>\n\n"
        message += f"<b>Severity:</b> {severity}\n"
        message += f"<b>Threat Type:</b> {threat_type}\n"
        message += "━━━━━━━━━━━━━━━━━━━━━━━\n"
        message += f"📍 <b>Details:</b>\n"
        message += f"• IP: <code>{ip_address}</code>\n"
        message += f"• Endpoint: <code>{endpoint}</code>\n"
        message += f"• Score: <code>{anomaly_score:.4f}</code>\n"
        message += f"• Time: <code>{timestamp}</code>\n"
        
        if additional_info:
            message += "\n📋 <b>Additional Info:</b>\n"
            for key, value in additional_info.items():
                val_str = str(value)
                val_str = val_str.replace("<", "&lt;").replace(">", "&gt;")
                message += f"• {key}: <code>{val_str}</code>\n"
        
        message += "\n⚠️ <b>Action Required:</b> Investigate immediately."
        
        return message
    
    def _determine_severity(self, anomaly_score: float) -> str:
        if anomaly_score < -0.5:
            return "CRITICAL"
        elif anomaly_score < -0.3:
            return "HIGH"
        elif anomaly_score < -0.1:
            return "MEDIUM"
        else:
            return "LOW"
    
    async def _send_telegram(self, message: str) -> Dict[str, Any]:
        """
        Hantar message ke Telegram API.
        """
        # Check if config is dummy
        if "your_bot_token" in self.bot_token or not self.bot_token or "demo_token" in self.bot_token:
             print(f"[Telegram Alert - DEMO] {message}")
             return {
                 "status": "simulated", 
                 "message": "Demo mode - Please configure TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID"
             }

        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                data = {
                    "chat_id": self.chat_id,
                    "text": message,
                    "parse_mode": "HTML"
                }
                response = await client.post(self.api_url, json=data)
                
                if response.status_code == 200:
                    return {"status": "success", "response": response.json()}
                else:
                    print(f"[Telegram Error] {response.status_code} - {response.text}")
                    return {
                        "status": "error", 
                        "code": response.status_code, 
                        "body": response.text
                    }
        except Exception as e:
            print(f"[Telegram Exception] {str(e)}")
            return {"status": "error", "message": str(e)}

    def get_sent_alerts(self, limit: int = 10) -> List[Dict[str, Any]]:
        """
        Dapatkan senarai alerts yang telah dihantar dari database.
        """
        db = SessionLocal()
        try:
            # Query alerts
            alerts = db.query(Alert).order_by(Alert.timestamp.desc()).limit(limit).all()
            
            result = []
            for alert in alerts:
                # Structure payload to match frontend expectation
                # Frontend accesses: alert.payload.threat_type, alert.payload.ip_address, alert.payload.severity
                payload = {
                    "alert_type": alert.alert_type,
                    "severity": alert.severity,
                    "ip_address": alert.ip_address,
                    "endpoint": alert.endpoint,
                    "threat_type": alert.threat_type,
                    "anomaly_score": alert.anomaly_score,
                    "timestamp": alert.timestamp.isoformat() if alert.timestamp else None,
                    "message": alert.message,
                    "additional_info": alert.additional_json() if hasattr(alert, 'additional_json') else alert.additional_info
                }
                
                result.append({
                    "payload": payload,
                    "sent_at": alert.timestamp.isoformat() if alert.timestamp else None,
                    "status": "success" if alert.is_sent else "failed"
                })
                
            return result
        except Exception as e:
            print(f"[Alert DB Error] Failed to retrieve alerts: {str(e)}")
            return []
        finally:
            db.close()

    def clear_all_alerts(self) -> Dict[str, Any]:
        """
        Padam semua rekod alert dari database.
        """
        db = SessionLocal()
        try:
            # Delete all alert records
            num_deleted = db.query(Alert).delete()
            db.commit()
            return {"status": "success", "message": f"{num_deleted} alerts cleared successfully"}
        except Exception as e:
            db.rollback()
            print(f"[Alert DB Error] Failed to clear alerts: {str(e)}")
            return {"status": "error", "message": str(e)}
        finally:
            db.close()

# Singleton instance
telegram_alerter = TelegramAlerter()
