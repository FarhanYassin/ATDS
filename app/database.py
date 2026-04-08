# app/database.py
"""
Database Configuration
======================
SQLAlchemy configuration untuk MySQL database connection.
Automatically creates the database if it doesn't exist.
"""

from sqlalchemy import create_engine, text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from app.config import settings
import pymysql

# MySQL connection URL format: mysql+pymysql://user:password@host:port/database
# Contoh: mysql+pymysql://root:password@localhost:3306/atds_db
DATABASE_URL = getattr(settings, 'database_url', None)

if DATABASE_URL is None:
    # Fallback ke nilai default jika tidak ada dalam settings
    DATABASE_URL = "mysql+pymysql://root:@127.0.0.1:3306/atds_db"


def ensure_database_exists():
    """
    Create the database if it doesn't exist.
    Parses the DATABASE_URL to extract connection details.
    """
    try:
        # Parse database URL to extract components
        # Format: mysql+pymysql://user:pass@host:port/dbname
        from urllib.parse import urlparse
        parsed = urlparse(DATABASE_URL)
        
        db_name = parsed.path.lstrip('/')
        host = parsed.hostname or '127.0.0.1'
        port = parsed.port or 3306
        user = parsed.username or 'root'
        password = parsed.password or ''
        
        # Connect without database
        connection = pymysql.connect(
            host=host,
            port=port,
            user=user,
            password=password
        )
        
        with connection.cursor() as cursor:
            cursor.execute(
                f"CREATE DATABASE IF NOT EXISTS `{db_name}` "
                f"CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
            )
        
        connection.close()
        print(f"[OK] Database '{db_name}' ready")
        return True
        
    except Exception as e:
        print(f"[WARNING] Could not ensure database exists: {e}")
        return False


# Ensure database exists before creating engine
ensure_database_exists()

# Create SQLAlchemy engine
engine = create_engine(
    DATABASE_URL,
    pool_pre_ping=True,  # Check connection health
    pool_recycle=3600,   # Recycle connections selepas 1 jam
    echo=False           # Set True untuk debug SQL queries
)

# Session factory
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Base class untuk models
Base = declarative_base()


def get_db():
    """
    Dependency untuk mendapatkan database session.
    Digunakan dengan FastAPI's Depends().
    
    Usage:
        @app.get("/users")
        def get_users(db: Session = Depends(get_db)):
            ...
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db():
    """
    Initialize database tables.
    Dipanggil sekali pada startup untuk create tables jika belum wujud.
    """
    Base.metadata.create_all(bind=engine)
