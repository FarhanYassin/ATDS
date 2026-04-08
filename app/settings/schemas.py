from pydantic import BaseModel, Field
from typing import Optional, Any
from datetime import datetime
from enum import Enum

class SettingCategory(str, Enum):
    GENERAL = "general"
    THREAT_DETECTION = "threat_detection"
    ALERT = "alert"
    SECURITY = "security"

class SettingType(str, Enum):
    STRING = "string"
    INTEGER = "integer"
    FLOAT = "float"
    BOOLEAN = "boolean"
    JSON = "json"
    LIST = "list"

class SystemSettingBase(BaseModel):
    category: SettingCategory
    key: str = Field(..., min_length=1, max_length=100)
    value: Any
    description: Optional[str] = None
    data_type: SettingType = SettingType.STRING

class SystemSettingCreate(SystemSettingBase):
    pass

class SystemSettingUpdate(BaseModel):
    value: Any
    description: Optional[str] = None

class SystemSettingResponse(SystemSettingBase):
    id: int
    updated_at: datetime

    class Config:
        from_attributes = True

# Example Request Body for Documentation
class ExampleSetting(BaseModel):
    key: str = "frequency_threshold"
    value: int = 100
    category: str = "threat_detection"
    description: str = "Max requests per minute"
    data_type: str = "integer"
