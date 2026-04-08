# app/models/__init__.py
"""
Database Models
===============
SQLAlchemy models untuk database tables.
"""

from app.models.user import User
from app.models.threat_log import ThreatLog
from app.models.api_log import APILog
from app.models.alert import Alert
from app.models.blocked_ip import BlockedIP
from app.models.settings import SystemSetting

