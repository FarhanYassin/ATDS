import sys
import os
import json
from pathlib import Path

# Add project root to path
sys.path.append(str(Path(__file__).parent.parent))

from app.database import SessionLocal, init_db
from app.models.threat_log import ThreatLog
from app.logging.storage import log_storage, LogEntry
from datetime import datetime

def migrate_logs():
    print("Starting log migration from JSON to MySQL...")
    
    # Ensure tables exist
    init_db()
    
    # Load logs from JSON
    # We use _load_logs method directly or just read the file manually to be safe
    json_path = log_storage.log_file
    if not json_path.exists():
        print(f"No JSON log file found at {json_path}")
        return

    try:
        with open(json_path, 'r', encoding='utf-8') as f:
            json_logs = json.load(f)
    except Exception as e:
        print(f"Error reading JSON logs: {e}")
        return

    print(f"Found {len(json_logs)} logs in JSON file.")
    
    db = SessionLocal()
    try:
        # Get existing IDs from DB to avoid duplicates
        existing_ids = {id_ for id_, in db.query(ThreatLog.id).all()}
        
        new_logs = []
        for log in json_logs:
            if log['id'] not in existing_ids:
                # Create ThreatLog object
                db_log = ThreatLog(
                    id=log['id'],
                    ip_address=log['ip_address'],
                    endpoint=log['endpoint'],
                    http_method=log['http_method'],
                    status_code=log['status_code'],
                    timestamp=datetime.fromisoformat(log.get('timestamp')),
                    response_time_ms=log.get('response_time_ms', 0),
                    user_agent=log.get('user_agent'),
                    request_size=log.get('request_size', 0),
                    is_anomaly=log.get('is_anomaly', False),
                    anomaly_score=log.get('anomaly_score')
                )
                new_logs.append(db_log)
        
        if new_logs:
            print(f"Migrating {len(new_logs)} new logs to database...")
            # Insert in batches if too many
            batch_size = 100
            for i in range(0, len(new_logs), batch_size):
                batch = new_logs[i:i+batch_size]
                db.add_all(batch)
                db.commit()
                print(f"Migrated batch {i}-{i+len(batch)}")
            print("Migration completed successfully!")
        else:
            print("All logs already exist in database.")
            
    except Exception as e:
        print(f"Error during migration: {e}")
        db.rollback()
    finally:
        db.close()

if __name__ == "__main__":
    migrate_logs()
