from sqlalchemy import Column, String, Integer, Float, Boolean, DateTime, Text
from app.database import Base
from datetime import datetime

class APILog(Base):
    __tablename__ = "api_logs"

    id = Column(String(50), primary_key=True, index=True)
    ip_address = Column(String(50), index=True)
    endpoint = Column(String(255))
    http_method = Column(String(10))
    status_code = Column(Integer)
    timestamp = Column(DateTime, default=datetime.utcnow)
    response_time_ms = Column(Float)
    user_agent = Column(Text, nullable=True)
    request_size = Column(Integer, default=0)
    is_anomaly = Column(Boolean, default=False)
    is_internal = Column(Boolean, default=False)
    threat_type = Column(String(50), nullable=True)
    anomaly_score = Column(Float, nullable=True)

    def to_dict(self):
        return {
            "id": self.id,
            "ip_address": self.ip_address,
            "endpoint": self.endpoint,
            "http_method": self.http_method,
            "status_code": self.status_code,
            "timestamp": self.timestamp.isoformat(),
            "response_time_ms": self.response_time_ms,
            "user_agent": self.user_agent,
            "request_size": self.request_size,
            "is_anomaly": self.is_anomaly,
            "is_internal": self.is_internal,
            "threat_type": self.threat_type,
            "anomaly_score": self.anomaly_score
        }
