import pymysql
from app.config import settings
from urllib.parse import urlparse

def migrate():
    print("Migrating database to V2 (Adding threat_type column)...")
    
    # Parse DB URL
    db_url = settings.database_url or "mysql+pymysql://root:@127.0.0.1:3306/atds_db"
    parsed = urlparse(db_url)
    
    connection = pymysql.connect(
        host=parsed.hostname or '127.0.0.1',
        port=parsed.port or 3306,
        user=parsed.username or 'root',
        password=parsed.password or '',
        database=parsed.path.lstrip('/')
    )
    
    try:
        with connection.cursor() as cursor:
            # Check if column exists in threat_logs
            print("Checking threat_logs table...")
            cursor.execute("SHOW COLUMNS FROM threat_logs LIKE 'threat_type'")
            if not cursor.fetchone():
                print("Adding threat_type to threat_logs...")
                cursor.execute("ALTER TABLE threat_logs ADD COLUMN threat_type VARCHAR(50) DEFAULT NULL AFTER is_anomaly")
            else:
                print("threat_type already exists in threat_logs.")

            # Check if column exists in api_logs
            print("Checking api_logs table...")
            cursor.execute("SHOW COLUMNS FROM api_logs LIKE 'threat_type'")
            if not cursor.fetchone():
                print("Adding threat_type to api_logs...")
                cursor.execute("ALTER TABLE api_logs ADD COLUMN threat_type VARCHAR(50) DEFAULT NULL AFTER is_anomaly")
            else:
                print("threat_type already exists in api_logs.")
                
        connection.commit()
        print("Migration successful!")
        
    except Exception as e:
        print(f"Migration failed: {e}")
    finally:
        connection.close()

if __name__ == "__main__":
    migrate()
