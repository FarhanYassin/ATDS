from sqlalchemy.orm import Session
from app.models.settings import SystemSetting

DEFAULT_SETTINGS = [
    # General Settings
    {
        "category": "general",
        "key": "app_name",
        "value": "API Threat Detection System",
        "description": "Application display name",
        "data_type": "string"
    },
    {
        "category": "general",
        "key": "maintenance_mode",
        "value": "false",
        "description": "Enable maintenance mode",
        "data_type": "boolean"
    },
    {
        "category": "general",
        "key": "log_retention_days",
        "value": "30",
        "description": "Number of days to keep logs",
        "data_type": "integer"
    },
    
    # Threat Detection Settings
    {
        "category": "threat_detection",
        "key": "enable_anomaly_detection",
        "value": "true",
        "description": "Main toggle for ML detection",
        "data_type": "boolean"
    },
    {
        "category": "threat_detection",
        "key": "request_rate_threshold",
        "value": "100",
        "description": "Max requests per minute before flagging",
        "data_type": "integer"
    },
    {
        "category": "threat_detection",
        "key": "anomaly_score_threshold",
        "value": "-0.5",
        "description": "Isolation Forest score threshold (below this is anomaly)",
        "data_type": "float"
    },
    
    # Alert Configuration
    {
        "category": "alert",
        "key": "enable_telegram_alerts",
        "value": "true",
        "description": "Enable Telegram notifications",
        "data_type": "boolean"
    },
    {
        "category": "alert",
        "key": "telegram_chat_id",
        "value": "",
        "description": "Recipient Chat ID",
        "data_type": "string"
    },
    {
        "category": "alert",
        "key": "alert_cooldown_minutes",
        "value": "15",
        "description": "Minutes between duplicate alerts",
        "data_type": "integer"
    },
    
    # Security Controls
    {
        "category": "security",
        "key": "auto_block_ips",
        "value": "true",
        "description": "Automatically block IPs with high threat score",
        "data_type": "boolean"
    },
    {
        "category": "security",
        "key": "block_duration_minutes",
        "value": "60",
        "description": "Duration to block IP addresses",
        "data_type": "integer"
    },
    {
        "category": "security",
        "key": "whitelisted_ips",
        "value": "[\"127.0.0.1\"]",
        "description": "List of safe IP addresses",
        "data_type": "json"
    }
]

def init_default_settings(db: Session) -> int:
    """
    Initialize default system settings if they don't exist.
    Returns the number of new settings created.
    """
    created_count = 0
    for setting in DEFAULT_SETTINGS:
        exists = db.query(SystemSetting).filter(SystemSetting.key == setting["key"]).first()
        if not exists:
            new_setting = SystemSetting(
                category=setting["category"],
                key=setting["key"],
                value=setting["value"],
                description=setting["description"],
                data_type=setting["data_type"]
            )
            db.add(new_setting)
            created_count += 1
    
    if created_count > 0:
        db.commit()
        
    return created_count
