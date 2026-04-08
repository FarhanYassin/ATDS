# app/logging/middleware.py
# Middleware untuk merekod setiap request API secara real-time
"""
Logging Middleware
==================
FastAPI middleware yang merekod setiap request API secara automatik.
Mengumpul maklumat seperti IP, endpoint, method, status code, dan response time.
"""

import time
import uuid
from datetime import datetime
from typing import Callable
from fastapi import Request, Response
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.types import ASGIApp

from app.logging.storage import LogEntry, log_storage
from app.detection.detector import threat_detector


class LoggingMiddleware(BaseHTTPMiddleware):
    """
    Middleware untuk merekod request API secara real-time.
    Setiap request akan dicatat dengan maklumat lengkap.
    """
    
    def __init__(self, app: ASGIApp, enable_detection: bool = True):
        """
        Inisialisasi middleware.
        
        Args:
            app: ASGI application
            enable_detection: Aktifkan real-time detection (default: True)
        """
        super().__init__(app)
        self.enable_detection = enable_detection
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """
        Proses setiap request dan rekod log.
        
        Args:
            request: FastAPI Request object
            call_next: Fungsi untuk panggil handler seterusnya
            
        Returns:
            Response object
        """
        # Catat masa mula request
        start_time = time.perf_counter()
        
        # Dapatkan IP address client
        # Sokong proxy dengan check X-Forwarded-For header
        ip_address = self._get_client_ip(request)
        
        # Kira masa response dalam milliseconds
        response_time_ms = (time.perf_counter() - start_time) * 1000
        
        # ── BLOCKED IP ENFORCEMENT ──
        # Get blocked IPs from DB (this is relatively fast, but we cache it for 10 seconds)
        blocked_ips = self._get_cached_blocked_ips()
        
        if ip_address in blocked_ips:
            # Skip logging for static/docs
            if self._should_skip_logging(request.url.path):
                return JSONResponse(status_code=403, content={"error": "IP is blocked"})
            
            # Create a 403 response
            response = JSONResponse(
                status_code=403,
                content={"error": "Access denied. Your IP has been blocked."}
            )
            response_time_ms = (time.perf_counter() - start_time) * 1000
            
            # Log this directly as an anomaly
            query_string = str(request.url.query) if request.url.query else None
            user_agent = request.headers.get("user-agent", "unknown")
            is_internal = self._is_internal_traffic(request, ip_address, user_agent)
            
            log_entry = LogEntry(
                id=str(uuid.uuid4()),
                ip_address=ip_address,
                endpoint=request.url.path,
                http_method=request.method,
                status_code=403,
                timestamp=datetime.now().isoformat(),
                response_time_ms=round(response_time_ms, 2),
                user_agent=user_agent,
                request_size=int(request.headers.get("content-length", 0)),
                query_string=query_string,
                is_internal=is_internal,
                is_anomaly=True,
                anomaly_score=1.0,
                threat_type="BLOCKED_IP_REJECTED"
            )
            log_storage.add_log(log_entry)
            
            # We don't perform full ML detection on blocked IPs, we already know they are a threat.
            return response
            
        # Proses request normal jika tidak diblock
        response = await call_next(request)
        response_time_ms = (time.perf_counter() - start_time) * 1000
        
        # Skip logging untuk endpoint tertentu (static files, docs, dll)
        if self._should_skip_logging(request.url.path):
            return response
        
        # Detect internal/test traffic
        user_agent = request.headers.get("user-agent", "unknown")
        is_internal = self._is_internal_traffic(request, ip_address, user_agent)
        
        # Capture query string for payload inspection
        query_string = str(request.url.query) if request.url.query else None
        
        # Cipta log entry
        log_entry = LogEntry(
            id=str(uuid.uuid4()),
            ip_address=ip_address,
            endpoint=request.url.path,
            http_method=request.method,
            status_code=response.status_code,
            timestamp=datetime.now().isoformat(),
            response_time_ms=round(response_time_ms, 2),
            user_agent=user_agent,
            request_size=int(request.headers.get("content-length", 0)),
            query_string=query_string,
            is_internal=is_internal
        )
        
        # Simpan log entry
        log_storage.add_log(log_entry)
        
        # Real-time detection — skip for internal/test traffic
        # Also skip successful auth (login/register returning 200/201) — only
        # failed auth (401) should go through detection for brute-force catching
        is_successful_auth = (
            request.url.path.startswith("/api/auth/") and
            request.method == "POST" and
            response.status_code in (200, 201)
        )
        
        # Check if path is frontend page (not threat checked)
        is_frontend = self._should_skip_detection_for_path(request.url.path)
        
        if self.enable_detection and not is_internal and not is_frontend and not is_successful_auth:
            await self._perform_detection(log_entry)
        
        return response
    
    def _is_internal_traffic(self, request: Request, ip: str, user_agent: str) -> bool:
        """
        Detect internal or test traffic that should not be threat-detected.
        
        Checks:
            - X-Internal-Test header
            - ThreatTestScript user-agent
            - Monitoring endpoints (/health, /detection/alerts)
        """
        # Check X-Internal-Test header
        if request.headers.get("x-internal-test") == "1":
            return True
        
        # Check test script user-agent
        if "ThreatTestScript" in user_agent:
            return True
        
        # Monitoring/health endpoints are always internal (HIDDEN from logs)
        path = request.url.path.lower()
        internal_paths = [
            "/health", "/detection/alerts", "/detection/status",
            # Internal API (polling)
            "/logs",
            # Block/Unblock IP actions (not user-facing traffic)
            "/api/blocked-ips",
        ]
        if any(path.startswith(mp) for mp in internal_paths):
            return True
        
        return False
    
    def _should_skip_detection_for_path(self, path: str) -> bool:
        """Helper to determine if path should be skipped for threat detection only."""
        path = path.lower()
        # Frontend pages — show in logs but don't threat-detect
        frontend_paths = [
            "/dashboard", "/threat-logs", "/login", "/settings",
            "/blocked-ips", "/alerts", "/analytics", "/edit-profile",
            "/telegram-config", "/ml-models", "/api-monitor",
            "/api/blocked-ips",
            "/api/telegram"
        ]
        return any(path.startswith(fp) for fp in frontend_paths)
        
        return False
    
    def _get_client_ip(self, request: Request) -> str:
        """
        Dapatkan IP address sebenar client.
        Sokong reverse proxy dengan X-Forwarded-For header.
        
        Args:
            request: FastAPI Request object
            
        Returns:
            IP address string
        """
        # Check X-Forwarded-For header (untuk reverse proxy)
        forwarded_for = request.headers.get("x-forwarded-for")
        if forwarded_for:
            # Ambil IP pertama dalam chain
            return forwarded_for.split(",")[0].strip()
        
        # Check X-Real-IP header
        real_ip = request.headers.get("x-real-ip")
        if real_ip:
            return real_ip
        
        # Fallback ke client host
        if request.client:
            return request.client.host
        
        return "unknown"
    
    def _should_skip_logging(self, path: str) -> bool:
        """
        Tentukan sama ada path patut di-skip dari logging.
        
        Args:
            path: URL path
            
        Returns:
            True jika patut di-skip
        """
        # Only skip docs & static assets (not logged at all)
        skip_paths = [
            "/docs",
            "/redoc", 
            "/openapi.json",
            "/favicon.ico",
            "/static",
        ]
        
        for skip_path in skip_paths:
            if path.startswith(skip_path):
                return True
        
        return False
    
    async def _perform_detection(self, log_entry: LogEntry):
        """
        Lakukan real-time threat detection untuk log entry.
        
        Args:
            log_entry: LogEntry untuk dianalisis
        """
        try:
            # Perform detection (checks handled internally)
            result = await threat_detector.detect_single(log_entry)
            
            # Kemaskini log dengan status anomali
            if result.get('is_anomaly'):
                print(f"[Detection] Anomaly detected for {log_entry.id}. Updating DB...")
                log_storage.update_log_anomaly_status(
                    log_entry.id,
                    is_anomaly=True,
                    anomaly_score=result.get('anomaly_score', 0),
                    threat_type=result.get('threat_type')
                )
                
                # Trigger alert jika anomali dikesan
                await threat_detector.trigger_alert(log_entry, result)
        except Exception as e:
            # Log error tapi jangan ganggu request normal
            print(f"[Detection Error] {str(e)}")

    def _get_cached_blocked_ips(self) -> set:
        """
        Fetch blocked IPs from the database and cache them for 10 seconds.
        Returns a set of IP strings for fast O(1) lookups.
        """
        now = time.time()
        
        # Initialize cache if missing
        if not hasattr(self, '_blocked_ips_cache'):
            self._blocked_ips_cache = set()
            self._blocked_ips_cache_time = 0
            
        # Refresh cache every 10 seconds
        if now - self._blocked_ips_cache_time > 10:
            try:
                from app.database import SessionLocal
                from app.models.blocked_ip import BlockedIP
                db = SessionLocal()
                try:
                    active_blocks = db.query(BlockedIP.ip_address).filter(BlockedIP.is_active == True).all()
                    self._blocked_ips_cache = {ip[0] for ip in active_blocks}
                    self._blocked_ips_cache_time = now
                finally:
                    db.close()
            except Exception as e:
                print(f"[Middleware Error] Could not fetch blocked IPs: {e}")
                
        return getattr(self, '_blocked_ips_cache', set())

