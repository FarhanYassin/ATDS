# scripts/create_database.py
"""
Database Creation Script
========================
Creates the MySQL database if it doesn't exist.
Run this once before starting the application.
"""

import pymysql
from pymysql.cursors import DictCursor

# Database configuration - match your .env settings
DB_HOST = "127.0.0.1"
DB_PORT = 3306
DB_USER = "root"
DB_PASSWORD = ""  # Empty password for XAMPP default
DB_NAME = "atds_db"


def create_database():
    """Create the database if it doesn't exist."""
    try:
        # Connect without specifying a database
        connection = pymysql.connect(
            host=DB_HOST,
            port=DB_PORT,
            user=DB_USER,
            password=DB_PASSWORD,
            cursorclass=DictCursor
        )
        
        with connection.cursor() as cursor:
            # Create database if not exists
            cursor.execute(f"CREATE DATABASE IF NOT EXISTS `{DB_NAME}` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
            print(f"✅ Database '{DB_NAME}' created successfully (or already exists)")
            
            # Show all databases
            cursor.execute("SHOW DATABASES")
            databases = cursor.fetchall()
            print("\n📋 Available databases:")
            for db in databases:
                db_name = db.get('Database', list(db.values())[0])
                marker = "  👉" if db_name == DB_NAME else "    "
                print(f"{marker} {db_name}")
        
        connection.close()
        print(f"\n✅ Done! You can now start the application.")
        return True
        
    except pymysql.err.OperationalError as e:
        print(f"❌ Error connecting to MySQL: {e}")
        print("\n💡 Make sure:")
        print("   1. XAMPP MySQL is running")
        print("   2. Username and password are correct")
        return False
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        return False


if __name__ == "__main__":
    print("=" * 50)
    print("🗄️  Creating ATDS Database")
    print("=" * 50)
    print(f"   Host: {DB_HOST}:{DB_PORT}")
    print(f"   User: {DB_USER}")
    print(f"   Database: {DB_NAME}")
    print("=" * 50 + "\n")
    
    create_database()
