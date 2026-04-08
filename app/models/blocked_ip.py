from sqlalchemy import Column, String, DateTime, Text, Boolean
from app.database import Base
from datetime import datetime

class BlockedIP(Base):
    __tablename__ = "blocked_ips"

    ip_address = Column(String(50), primary_key=True, index=True)
    reason = Column(Text, nullable=True)
    blocked_at = Column(DateTime, default=datetime.utcnow)
    blocked_by = Column(String(50), default="system")  # system or admin
    is_active = Column(Boolean, default=True)

    def to_dict(self):
        return {
            "ip_address": self.ip_address,
            "reason": self.reason,
            "blocked_at": self.blocked_at.isoformat(),
            "blocked_by": self.blocked_by,
            "is_active": self.is_active
        }
