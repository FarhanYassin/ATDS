from datetime import datetime
from sqlalchemy import Column, String, Text, Boolean, DateTime, Integer
from app.database import Base

class SystemSetting(Base):
    __tablename__ = "system_settings"

    id = Column(Integer, primary_key=True, index=True)
    category = Column(String(50), index=True, nullable=False)  # general, threat, alert, security
    key = Column(String(100), unique=True, index=True, nullable=False)
    value = Column(Text, nullable=True)  # Store as string/JSON
    description = Column(String(255), nullable=True)
    data_type = Column(String(20), default="string")  # string, int, bool, json, list
    
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def __repr__(self):
        return f"<SystemSetting(key={self.key}, value={self.value})>"
