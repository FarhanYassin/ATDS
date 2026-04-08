# app/detection/detector.py
# Modul untuk real-time threat detection
"""
Threat Detector Module
======================
Engine untuk real-time threat detection.
Menggabungkan feature extraction, model inference, dan alerting.
"""

import asyncio
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional
from collections import deque
from urllib.parse import unquote

from app.logging.storage import LogEntry, log_storage
from app.detection.features import feature_extractor
from app.detection.model import isolation_forest_model
from app.alerting.telegram import telegram_alerter
from app.config import settings


class ThreatDetector:
    """
    Engine untuk real-time threat detection.
    Menggunakan sliding window untuk konteks dan ML model untuk detection.
    """
    
    def __init__(self, window_size: int = 100):
        """
        Inisialisasi ThreatDetector.
        
        Args:
            window_size: Bilangan logs terkini untuk konteks
        """
        self.window_size = window_size
        self.recent_logs: deque = deque(maxlen=window_size)
        self._model_loaded = False
        self._detection_enabled = True
        
        # Counter untuk rate limiting alerts
        self._alert_counts: Dict[str, int] = {}
        self._alert_window_start = datetime.now()
        self._max_alerts_per_window = 500
        self._alert_window_minutes = 5
    
    def is_model_loaded(self) -> bool:
        """Check sama ada model sudah loaded."""
        return isolation_forest_model.is_trained
    
    def enable_detection(self, enable: bool = True):
        """Enable atau disable detection."""
        self._detection_enabled = enable
    
    async def load_model(self) -> bool:
        """Load model dari storage."""
        success = isolation_forest_model.load()
        self._model_loaded = success
        return success
    
    def _retroact_flag_logs(self, logs_to_flag: List[LogEntry], threat_type: str, anomaly_score: float = 1.0):
        """Retroactively update previous logs in the sequence once a threshold is breached."""
        for old_log in logs_to_flag:
            if not old_log.is_anomaly:
                old_log.is_anomaly = True
                old_log.threat_type = threat_type
                old_log.anomaly_score = anomaly_score
                try:
                    log_storage.update_log_anomaly_status(
                        old_log.id,
                        is_anomaly=True,
                        anomaly_score=anomaly_score,
                        threat_type=threat_type
                    )
                except Exception as e:
                    print(f"[Retroactive Update Error] {e}")

    async def detect_single(self, log_entry: LogEntry) -> Dict[str, Any]:
        """
        Detect anomaly untuk satu log entry.
        Uses 2-layer detection:
          Layer 1: Rule-based payload pattern check (always runs first)
          Layer 2: ML-based behavioral anomaly detection
        
        Args:
            log_entry: LogEntry untuk dianalisis
            
        Returns:
            Dictionary dengan detection results
        """
        if not self._detection_enabled:
            return {"is_anomaly": False, "reason": "Detection disabled"}
            
        # Whitelist internal control endpoints
        if log_entry.endpoint == "/detection/train":
             return {"is_anomaly": False, "reason": "Whitelisted endpoint"}
        
        # Track recent logs for behavioral analysis (must be BEFORE Layer 1)
        self.recent_logs.append(log_entry)
        
        # ── LAYER 1: Rule-based payload detection (runs BEFORE ML) ──
        # Catches SQL injection, XSS, path traversal, command injection
        payload_threat = self._check_payload_patterns(log_entry)
        if payload_threat:
            # Override: check if this IP shows scanning behavior
            final_threat = payload_threat
            recent = list(self.recent_logs)
            if recent:
                ip_logs = [l for l in recent if l.ip_address == log_entry.ip_address]
                unique_eps = len(set(l.endpoint for l in ip_logs))
                errors = sum(1 for l in ip_logs if l.status_code >= 400)
                err_rate = errors / len(ip_logs) if ip_logs else 0
                if unique_eps >= 5 and err_rate > 0.5:
                    # Do not override high-severity specific payload attacks
                    if payload_threat not in ["XSS_ATTACK", "SQL_INJECTION", "COMMAND_INJECTION", "PATH_TRAVERSAL"]:
                        final_threat = "SCANNING_ATTACK"
            
            print(f"\n[DETECTOR] PAYLOAD THREAT: {final_threat} | {log_entry.endpoint}")
            return {
                "is_anomaly": True,
                "anomaly_score": 1.0,
                "threshold": settings.anomaly_threshold,
                "threat_type": final_threat,
                "log_id": log_entry.id,
                "ip_address": log_entry.ip_address,
                "endpoint": log_entry.endpoint,
                "timestamp": log_entry.timestamp
            }

        # Check model status before Layer 2
        if not self.is_model_loaded():
            return {"is_anomaly": False, "reason": "Model not loaded"}
        
        # ── LAYER 2: ML-based behavioral detection ──
        
        # Extract features dengan konteks
        features = feature_extractor.extract_single_log_features(
            log_entry,
            list(self.recent_logs)
        )
        
        # Predict
        try:
            predictions, scores = isolation_forest_model.predict(features)
            is_anomaly = bool(predictions[0] == -1)
            anomaly_score = float(scores[0])
            
            # ── Override: Force scanning detection even if ML misses it ──
            # If IP hits >= 5 unique endpoints, it IS an anomaly regardless of score
            recent = list(self.recent_logs)
            recent_ip_logs = [l for l in recent if l.ip_address == log_entry.ip_address]
            unique_recent_eps = len(set(l.endpoint for l in recent_ip_logs))
            if unique_recent_eps >= 5:
                is_anomaly = True
                print(f"[DETECTOR] FORCE ANOMALY: Scanning Pattern Detected ({unique_recent_eps} eps)")
                self._retroact_flag_logs(recent_ip_logs, "SCANNING_ATTACK")
                
            # ── Override: Force brute force detection even if ML misses it ──
            is_login_endpoint = any(kw in log_entry.endpoint.lower() for kw in ['login', 'signin', 'token'])
            if log_entry.status_code in (401, 403) and is_login_endpoint and log_entry.http_method == "POST":
                failed_logins = [l for l in recent if l.ip_address == log_entry.ip_address and l.status_code in (401, 403) and any(kw in (l.endpoint or "").lower() for kw in ['login', 'signin', 'token'])]
                if len(failed_logins) >= 5:
                    is_anomaly = True
                    print(f"[DETECTOR] FORCE ANOMALY: Brute Force Detected ({len(failed_logins)} failed logins)")
                    self._retroact_flag_logs(failed_logins, "BRUTE_FORCE_ATTEMPT")

            # ── Override: Force high frequency anomaly ──
            ip_recent_count = len(recent_ip_logs)
            if ip_recent_count >= 20:
                is_anomaly = True
                print(f"[DETECTOR] FORCE ANOMALY: High Frequency Burst Detected ({ip_recent_count} reqs)")
                self._retroact_flag_logs(recent_ip_logs, "API_ABUSE_HIGH_FREQUENCY")

            # ── Override: Force unauthorized access anomaly ──
            if log_entry.status_code in (401, 403) and not (is_login_endpoint and log_entry.http_method == "POST"):
                unauth_logs = [l for l in recent if l.ip_address == log_entry.ip_address and l.status_code in (401, 403)]
                if len(unauth_logs) >= 3:
                    is_anomaly = True
                    print(f"[DETECTOR] FORCE ANOMALY: Unauthorized Access Detected ({len(unauth_logs)} attempts)")
                    self._retroact_flag_logs(unauth_logs, "UNAUTHORIZED_ACCESS_ATTEMPT")
            
            # Determine behavioral threat type (only when ML says anomaly)
            threat_type = None
            if is_anomaly:
                threat_type = self._determine_threat_type(log_entry, features)
                print(f"[DETECTOR] ML THREAT: {threat_type} | {log_entry.endpoint} | Score: {anomaly_score:.4f}")
            
            return {
                "is_anomaly": is_anomaly,
                "anomaly_score": anomaly_score,
                "threshold": settings.anomaly_threshold,
                "threat_type": threat_type,
                "log_id": log_entry.id,
                "ip_address": log_entry.ip_address,
                "endpoint": log_entry.endpoint,
                "timestamp": log_entry.timestamp
            }
            
        except Exception as e:
            return {
                "is_anomaly": False,
                "error": str(e),
                "reason": "Detection error"
            }
    
    async def detect_batch(self, logs: List[LogEntry]) -> List[Dict[str, Any]]:
        """
        Detect anomalies untuk batch of logs.
        
        Args:
            logs: List of LogEntry objects
            
        Returns:
            List of detection results
        """
        results = []
        for log_entry in logs:
            result = await self.detect_single(log_entry)
            results.append(result)
        return results
    
    async def analyze_logs(self) -> Dict[str, Any]:
        """
        Analisis semua logs dalam storage.
        
        Returns:
            Dictionary dengan analysis results
        """
        if not self.is_model_loaded():
            return {"error": "Model not loaded", "anomalies": []}
        
        # Dapatkan semua logs
        logs = log_storage.get_all_logs()
        
        if not logs:
            return {"total_logs": 0, "anomalies": [], "anomaly_count": 0}
        
        # Extract features
        features_df = feature_extractor.extract_features_from_logs(logs)
        
        if features_df.empty:
            return {"total_logs": len(logs), "anomalies": [], "anomaly_count": 0}
        
        # Get feature columns sahaja (exclude ip_address)
        feature_cols = feature_extractor.FEATURE_COLUMNS
        X = features_df[feature_cols].values
        
        # Predict
        predictions, scores = isolation_forest_model.predict(X)
        
        # Compile results
        anomalies = []
        for i, (pred, score) in enumerate(zip(predictions, scores)):
            if pred == -1:  # Anomaly
                anomalies.append({
                    "ip_address": features_df.iloc[i].get('ip_address', 'unknown'),
                    "anomaly_score": float(score),
                    "features": features_df.iloc[i].to_dict()
                })
        
        return {
            "total_logs": len(logs),
            "total_ips": len(features_df),
            "anomaly_count": len(anomalies),
            "anomaly_percentage": round(len(anomalies) / len(features_df) * 100, 2) if features_df.size > 0 else 0,
            "anomalies": anomalies
        }
    
    def _check_payload_patterns(self, log_entry: LogEntry) -> Optional[str]:
        """
        LAYER 1: Rule-based payload pattern inspection.
        Checks endpoint, query string, and user-agent for malicious patterns.
        
        Returns:
            Threat type string if malicious pattern found, None otherwise.
        """
        endpoint = log_entry.endpoint.lower() if log_entry.endpoint else ""
        query = log_entry.query_string.lower() if getattr(log_entry, 'query_string', None) else ""
        user_agent = log_entry.user_agent.lower() if log_entry.user_agent else ""
        # URL-decode to catch encoded payloads (e.g. %27 = ', %3C = <)
        full_text = unquote(f"{endpoint} {query} {user_agent}")
        
        # ── Command Injection (check FIRST — most specific) ──
        # Must run before SQL/Path Traversal to prevent misclassification
        cmd_patterns = [
            "; rm ", ";rm ", "&& rm ", "| rm ",
            "; cat ", ";cat ", "&& cat ", "| cat ",
            "; ls ", ";ls ", "&& ls ", "| ls ",
            "; wget ", "; curl ", "| sh",
            "; whoami", ";whoami", "| whoami",
            "; id", ";id ",
            "/bin/sh", "/bin/bash",
            "powershell",
            "$(", "`id`", "`whoami`",  # subshell execution
            "& ping", "ping -n",    # network probing
            "&& ping",
        ]
        if any(p in full_text for p in cmd_patterns):
            return "COMMAND_INJECTION"
        
        # ── SQL Injection ──
        sql_patterns = [
            "' or ", "' and ", "1=1", "1 = 1",
            "union select", "union all select",
            "drop table", "drop database",
            "insert into", "delete from",
            "exec(", "execute(",
            "'; --", "' --", "';--", "'--",
            "sleep(", "benchmark(",
            "load_file(", "into outfile",
            "information_schema", "@@version",
            "xp_cmdshell", "xp_cmd",
            "admin'", "admin\"",
        ]
        if any(p in full_text for p in sql_patterns):
            return "SQL_INJECTION"
        
        # ── XSS (Cross-Site Scripting) ──
        xss_patterns = [
            "<script", "</script>", "javascript:",
            "onerror=", "onload=", "onclick=",
            "onfocus=", "onmouseover=",
            "alert(", "prompt(", "confirm(",
            "document.cookie", "document.write",
            "window.location", "eval(",
            "<img src=", "<svg onload",
            "<iframe", "<object",
        ]
        if any(p in full_text for p in xss_patterns):
            return "XSS_ATTACK"
        
        # ── Path Traversal ──
        traversal_patterns = [
            "../", "..\\", "..\\/",
            "%2e%2e%2f", "%2e%2e/", "..%2f",
            "%2e%2e%5c", "..%5c",
            "/etc/passwd", "/etc/shadow",
            "/windows/system32", "c:\\windows",
            "/proc/self", "/dev/null",
            # Sensitive file access (path may be normalized by server)
            "/.env", "/.htaccess", "/.htpasswd",
            "/.git/", "/.svn/",
            "/wp-config", "/web.config",
            "/.aws/", "/.ssh/",
        ]
        if any(p in full_text for p in traversal_patterns):
            return "PATH_TRAVERSAL"
        
        return None
    
    def _determine_threat_type(
        self, 
        log_entry: LogEntry,
        features: Any
    ) -> str:
        """
        LAYER 2: ML-feature-based behavioral threat classification.
        Called only when the ML model flags a request as anomalous.
        
        Args:
            log_entry: Log entry yang anomalous
            features: Extracted features
            
        Returns:
            String describing threat type
        """
        feature_values = features.flatten() if hasattr(features, 'flatten') else features
        
        request_freq = feature_values[0] if len(feature_values) > 0 else 0
        unique_endpoints = feature_values[1] if len(feature_values) > 1 else 0
        error_rate = feature_values[4] if len(feature_values) > 4 else 0
        consecutive_errors = feature_values[9] if len(feature_values) > 9 else 0
        failed_login_ratio = feature_values[10] if len(feature_values) > 10 else 0
        
        print(f"[DEBUG THREAT] Freq={request_freq:.1f} Unique={unique_endpoints} Error={error_rate:.2f} ConsecErr={consecutive_errors}")
        
        status = log_entry.status_code
        endpoint = log_entry.endpoint.lower() if log_entry.endpoint else ""
        method = log_entry.http_method.upper() if log_entry.http_method else ""
        
        # ── Brute Force: POST to login endpoints with 401 (check BEFORE generic 401) ──
        is_login_endpoint = any(kw in endpoint for kw in ['login', 'signin', 'token'])
        if status == 401 and is_login_endpoint and method == "POST":
            return "BRUTE_FORCE_ATTEMPT"
        if failed_login_ratio > 0.3 and is_login_endpoint and method == "POST":
            return "BRUTE_FORCE_ATTEMPT"
        
        # ── Unauthorized / Forbidden Access (after brute force check) ──
        if status == 401:
            return "UNAUTHORIZED_ACCESS_ATTEMPT"
        if status == 403:
            return "FORBIDDEN_ACCESS_ATTEMPT"
        
        # ── Scanning: many unique endpoints + high error rate ──
        if unique_endpoints >= 5 and error_rate > 0.5:
            return "SCANNING_ATTACK"
        # ── Fast Scanning: High freq + multi-endpoint + (high error rate OR consecutive errors) ──
        # We use consecutive_errors to catch scans even when the window is dominated by previous success logs (diluted error_rate)
        if request_freq > 20 and unique_endpoints >= 4 and (error_rate > 0.5 or consecutive_errors >= 2):
            return "SCANNING_ATTACK"

        # ── Known Probe Scanning Fallback ──
        # Catch the first few requests of a scan targeting typical sensitive/admin paths
        # This MUST run before High Frequency Abuse to prevent rapid scanning from being misclassified
        probe_patterns = [
            ".php", ".sql", "id_rsa", "/debug", "/manager", "server-status", 
            "secret", ".json", "/admin", "config", "phpmyadmin"
        ]
        if status in (404, 403, 401) and any(p in endpoint for p in probe_patterns):
            return "SCANNING_ATTACK"

        # ── Scanning fallback: direct check of unique endpoints ──
        # If feature calculation missed it, check raw logs
        recent = list(self.recent_logs)
        unique_eps_count = len(set(l.endpoint for l in recent if l.ip_address == log_entry.ip_address))
        if unique_eps_count >= 5:
            return "SCANNING_ATTACK"
        
        # ── High Frequency Abuse (lowered threshold for burst detection) ──
        if request_freq > 20:
            return "API_ABUSE_HIGH_FREQUENCY"
        
        # ── High Frequency fallback: direct count from recent_logs ──
        # The feature-based request_freq may lag during burst traffic because
        # early requests haven't accumulated enough window data yet.
        # Check raw recent log count from this IP as a safety net.
        ip_recent_count = sum(1 for l in recent if l.ip_address == log_entry.ip_address)
        if ip_recent_count >= 5 and status == 200:
            return "API_ABUSE_HIGH_FREQUENCY"
        
        # ── Brute Force fallback ──
        if error_rate > 0.5 and is_login_endpoint and method == "POST":
            return "BRUTE_FORCE_ATTEMPT"

        # ── Default ──
        return "ABNORMAL_BEHAVIOR_PATTERN"
    
    async def trigger_alert(
        self, 
        log_entry: LogEntry,
        detection_result: Dict[str, Any]
    ):
        """
        Trigger alert bila anomali dikesan.
        Dengan rate limiting untuk elak spam alerts.
        
        Args:
            log_entry: Log entry yang anomalous
            detection_result: Results dari detection
        """
        # Check rate limiting
        if not self._should_send_alert(log_entry.ip_address):
            print(f"[Alert] Rate limited for IP: {log_entry.ip_address}")
            return
        
        # Increment alert count IMMEDIATELY to prevent race conditions
        self._alert_counts[log_entry.ip_address] = \
            self._alert_counts.get(log_entry.ip_address, 0) + 1
        
        # Hantar alert
        try:
            # Count total related detections from recent_logs
            # (includes retroactively flagged entries that didn't trigger alert individually)
            threat_type = detection_result.get('threat_type', 'UNKNOWN')
            total_detected = sum(
                1 for l in self.recent_logs
                if l.ip_address == log_entry.ip_address
                and getattr(l, 'threat_type', None) == threat_type
            )
            # Ensure at least 1 (the current entry)
            total_detected = max(total_detected, 1)

            await telegram_alerter.queue_alert(
                ip_address=log_entry.ip_address,
                endpoint=log_entry.endpoint,
                threat_type=threat_type,
                anomaly_score=detection_result.get('anomaly_score', 0),
                timestamp=log_entry.timestamp,
                additional_info={
                    "http_method": log_entry.http_method,
                    "status_code": log_entry.status_code,
                    "response_time_ms": log_entry.response_time_ms
                },
                total_detected=total_detected
            )
                
        except Exception as e:
            print(f"[Alert Error] Failed to send alert: {str(e)}")
    
    def _should_send_alert(self, ip_address: str) -> bool:
        """
        Check sama ada patut hantar alert (rate limiting).
        
        Args:
            ip_address: IP address untuk check
            
        Returns:
            True jika patut hantar alert
        """
        now = datetime.now()
        
        # Reset window jika sudah expired
        if now - self._alert_window_start > timedelta(minutes=self._alert_window_minutes):
            self._alert_counts.clear()
            self._alert_window_start = now
        
        # Check count for this IP
        current_count = self._alert_counts.get(ip_address, 0)
        return current_count < self._max_alerts_per_window
    
    def get_detection_stats(self) -> Dict[str, Any]:
        """
        Dapatkan statistics untuk detection.
        
        Returns:
            Dictionary dengan detection statistics
        """
        return {
            "model_loaded": self.is_model_loaded(),
            "detection_enabled": self._detection_enabled,
            "recent_logs_count": len(self.recent_logs),
            "window_size": self.window_size,
            "alert_counts": dict(self._alert_counts),
            "model_status": isolation_forest_model.get_status()
        }


# Singleton instance untuk global access
threat_detector = ThreatDetector()
