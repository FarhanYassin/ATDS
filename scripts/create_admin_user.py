# scripts/create_admin_user.py
"""
Create Admin User Script
========================
Creates or updates admin user with properly hashed password.
"""

import pymysql
from passlib.context import CryptContext

# Password hashing - must match the one in app/auth/service.py
pwd_context = CryptContext(schemes=["sha256_crypt"], deprecated="auto")

# Database configuration
DB_HOST = "127.0.0.1"
DB_PORT = 3306
DB_USER = "root"
DB_PASSWORD = ""  # Empty for XAMPP
DB_NAME = "atds_db"

# User to create/update
USER_EMAIL = "superadmin@atds.com"
USER_USERNAME = "superadmin"
USER_PASSWORD = "pass123"  # Plain text - will be hashed
USER_FULLNAME = "Super Admin"


def create_admin_user():
    """Create or update admin user with hashed password."""
    try:
        # Hash the password
        hashed_password = pwd_context.hash(USER_PASSWORD)
        print(f"✅ Password hashed successfully")
        print(f"   Hash: {hashed_password[:50]}...")
        
        # Connect to database
        connection = pymysql.connect(
            host=DB_HOST,
            port=DB_PORT,
            user=DB_USER,
            password=DB_PASSWORD,
            database=DB_NAME,
            cursorclass=pymysql.cursors.DictCursor
        )
        
        with connection.cursor() as cursor:
            # Check if user exists
            cursor.execute("SELECT * FROM users WHERE email = %s", (USER_EMAIL,))
            existing_user = cursor.fetchone()
            
            if existing_user:
                # Update existing user's password
                cursor.execute(
                    "UPDATE users SET hashed_password = %s WHERE email = %s",
                    (hashed_password, USER_EMAIL)
                )
                print(f"✅ Updated password for existing user: {USER_EMAIL}")
            else:
                # Create new user
                cursor.execute(
                    """
                    INSERT INTO users (email, username, hashed_password, full_name, is_active, is_admin)
                    VALUES (%s, %s, %s, %s, %s, %s)
                    """,
                    (USER_EMAIL, USER_USERNAME, hashed_password, USER_FULLNAME, True, True)
                )
                print(f"✅ Created new admin user: {USER_EMAIL}")
        
        connection.commit()
        connection.close()
        
        print("\n" + "=" * 50)
        print("🎉 User ready! You can now login with:")
        print(f"   Email: {USER_EMAIL}")
        print(f"   Password: {USER_PASSWORD}")
        print("=" * 50)
        
        return True
        
    except Exception as e:
        print(f"❌ Error: {e}")
        return False


if __name__ == "__main__":
    print("=" * 50)
    print("👤 Creating/Updating Admin User")
    print("=" * 50 + "\n")
    create_admin_user()
