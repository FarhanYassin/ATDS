import sys
import os
sys.path.append(os.getcwd())

from app.database import SessionLocal, engine
from app.models.alert import Alert
from sqlalchemy import text

def clear_alerts():
    print("Clearing all alerts from database...")
    db = SessionLocal()
    try:
        # Delete all records from alerts table
        num_deleted = db.query(Alert).delete()
        db.commit()
        print(f"Successfully deleted {num_deleted} alerts.")
        
        # Optional: Reset ID counter (for MySQL/MariaDB)
        # db.execute(text("ALTER TABLE alerts AUTO_INCREMENT = 1"))
        # db.commit()
        
    except Exception as e:
        print(f"Error clearing alerts: {e}")
        db.rollback()
    finally:
        db.close()

if __name__ == "__main__":
    confirm = input("Are you sure you want to delete ALL alerts? (y/n): ")
    if confirm.lower() == 'y':
        clear_alerts()
    else:
        print("Operation cancelled.")
