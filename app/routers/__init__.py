# app/routers/__init__.py
# Modul untuk API routers
"""
Routers Module
==============
Mengandungi semua API routers untuk sistem.
"""

from .logs import router as logs_router
from .detection import router as detection_router
from .health import router as health_router
from .auth import router as auth_router
from .blocked_ips import router as blocked_ips_router
from .settings import router as settings_router

__all__ = ["logs_router", "detection_router", "health_router", "auth_router", "blocked_ips_router", "settings_router"]
