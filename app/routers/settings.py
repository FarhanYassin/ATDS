from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List, Dict, Any
import json

from app.database import get_db
from app.models.settings import SystemSetting
from app.settings.schemas import SystemSettingResponse, SystemSettingCreate, SystemSettingUpdate, SettingCategory, SettingType

router = APIRouter(prefix="/api/settings", tags=["System Settings"])

from app.settings.service import init_default_settings

@router.post("/init", status_code=status.HTTP_201_CREATED)
async def initialize_settings(db: Session = Depends(get_db)):
    """Initialize default system settings if they don't exist."""
    print("Initializing settings...")
    created_count = init_default_settings(db)
    
    if created_count > 0:
        return {"message": f"Initialized {created_count} new settings"}
    
    return {"message": "All default settings already exist"}

@router.get("/", response_model=Dict[str, List[SystemSettingResponse]])
async def get_all_settings(db: Session = Depends(get_db)):
    """Get all settings grouped by category."""
    settings = db.query(SystemSetting).all()
    grouped = {}
    
    for setting in settings:
        if setting.category not in grouped:
            grouped[setting.category] = []
        
        # Process value based on type for response if needed, 
        # but here we return raw string value and let frontend parse based on data_type
        # or we could parse it here.
        # For simplicity, we return as stored string.
        grouped[setting.category].append(setting)
        
    return grouped

@router.get("/{key}", response_model=SystemSettingResponse)
async def get_setting(key: str, db: Session = Depends(get_db)):
    """Get specific setting by key."""
    setting = db.query(SystemSetting).filter(SystemSetting.key == key).first()
    if not setting:
        raise HTTPException(status_code=404, detail="Setting not found")
    return setting

@router.put("/{key}", response_model=SystemSettingResponse)
async def update_setting(key: str, setting_update: SystemSettingUpdate, db: Session = Depends(get_db)):
    """Update specific setting."""
    setting = db.query(SystemSetting).filter(SystemSetting.key == key).first()
    if not setting:
        raise HTTPException(status_code=404, detail="Setting not found")
    
    setting.value = str(setting_update.value)
    if setting_update.description:
        setting.description = setting_update.description
        
    db.commit()
    db.refresh(setting)
    return setting

@router.post("/", response_model=SystemSettingResponse, status_code=status.HTTP_201_CREATED)
async def create_setting(setting: SystemSettingCreate, db: Session = Depends(get_db)):
    """Create new custom setting."""
    exists = db.query(SystemSetting).filter(SystemSetting.key == setting.key).first()
    if exists:
        raise HTTPException(status_code=400, detail="Setting key already exists")
    
    new_setting = SystemSetting(
        category=setting.category,
        key=setting.key,
        value=str(setting.value),
        description=setting.description,
        data_type=setting.data_type
    )
    
    db.add(new_setting)
    db.commit()
    db.refresh(new_setting)
    return new_setting
