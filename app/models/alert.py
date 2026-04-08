from sqlalchemy import Column, Integer, String, Float, DateTime, Text, Boolean, JSON
from app.database import Base
from datetime import datetime

class Alert(Base):
    __tablename__ = "alerts"

    id = Column(Integer, primary_key=True, index=True)
    alert_type = Column(String(50), default="THREAT_DETECTED")
    severity = Column(String(20), default="LOW")
    ip_address = Column(String(50), index=True)
    endpoint = Column(String(255))
    threat_type = Column(String(100))
    anomaly_score = Column(Float)
    message = Column(Text)
    timestamp = Column(DateTime, default=datetime.utcnow)
    is_sent = Column(Boolean, default=False)
    additional_info = Column(JSON, nullable=True)

    def to_dict(self):
        return {
            "id": self.id,
            "alert_type": self.alert_type,
            "severity": self.severity,
            "ip_address": self.ip_address,
            "endpoint": self.endpoint,
            "threat_type": self.threat_type,
            "anomaly_score": self.anomaly_score,
            "message": self.message,
            "timestamp": self.timestamp.isoformat(),
            "is_sent": self.is_sent,
            "additional_info": self.additional_info,
            "sent_at": self.timestamp.isoformat() # For compatibility with frontend
        }
