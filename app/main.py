# app/main.py
# Main FastAPI application
"""
Main Application
================
FastAPI application utama untuk Real-Time API Threat Detection System.
Menggabungkan semua routers, middleware, dan configuration.
"""

# Force reload - updated config
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from contextlib import asynccontextmanager
from pathlib import Path
import time

from app.config import settings
from app.logging.middleware import LoggingMiddleware
from app.detection.detector import threat_detector
from app.routers import logs_router, detection_router, health_router, auth_router, blocked_ips_router, settings_router

# ...

# Include routers

from app.database import init_db, engine, SessionLocal
from app.settings.service import init_default_settings
import app.models  # Import models to register them with Base
from app.models.user import User


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Lifespan context manager untuk startup dan shutdown events.
    Digunakan untuk initialize resources bila app start
    dan cleanup bila app shutdown.
    """
    # === STARTUP ===
    print("=" * 50)
    print(f"🚀 Starting {settings.app_name}")
    print(f"   Environment: {settings.app_env}")
    print(f"   Debug Mode: {settings.debug}")
    print("=" * 50)
    
    # Cuba load model jika wujud
    try:
        loaded = await threat_detector.load_model()
        if loaded:
            print("✅ ML Model loaded successfully")
        else:
            print("⚠️  No trained model found. Train via POST /detection/train")
    except Exception as e:
        print(f"⚠️  Could not load model: {str(e)}")
    
    # Initialize database tables
    try:
        init_db()
        print("✅ Database tables initialized")
        
        # Initialize Default Settings
        db = SessionLocal()
        try:
            count = init_default_settings(db)
            if count > 0:
                print(f"✅ Initialized {count} new system settings")
        finally:
            db.close()
            
    except Exception as e:
        print(f"⚠️  Database initialization error: {str(e)}")
        print("   Make sure MySQL is running and database exists")
    
    print("✅ Application started successfully")
    print(f"🌐 Landing Page: http://127.0.0.1:{settings.port}/")
    print(f"📖 API Docs: http://127.0.0.1:{settings.port}/docs")
    print("=" * 50)
    
    yield  # App runs here
    
    # === SHUTDOWN ===
    print("\n" + "=" * 50)
    print("🛑 Shutting down application...")
    print("✅ Cleanup completed")
    print("=" * 50)


# Cipta FastAPI app
app = FastAPI(
    title=settings.app_name,
    description="""
# Real-Time API Threat Detection System

Sistem untuk mengesan ancaman API secara real-time menggunakan Machine Learning.

## Features

- 📊 **Logging** - Merekod semua request API secara automatik
- 🤖 **ML Detection** - Menggunakan Isolation Forest untuk anomaly detection
- 🚨 **Alerting** - Hantar alert melalui Telegram bila ancaman dikesan
- 📈 **Statistics** - Statistik dan analisis logs

## Quick Start

1. Generate sample data dengan membuat beberapa requests
2. Train model: `POST /detection/train`
3. System akan auto-detect anomalies
4. Check alerts: `GET /detection/alerts`

## Threat Types Detected

- `API_ABUSE_HIGH_FREQUENCY` - Request terlalu kerap
- `BRUTE_FORCE_ATTEMPT` - Percubaan brute force
- `SCANNING_ATTACK` - Scan attack pattern
- `UNAUTHORIZED_ACCESS_ATTEMPT` - Percubaan akses unauthorized
- `ABNORMAL_BEHAVIOR_PATTERN` - Corak tidak normal
    """,
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc"
)

# Add CORS middleware
# Penting untuk development dan bila frontend di domain berbeza
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Dalam production, hadkan ke domain specific
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Add logging middleware
# Middleware ini akan capture semua requests
app.add_middleware(LoggingMiddleware, enable_detection=True)


# Include routers
app.include_router(health_router)
app.include_router(logs_router)
app.include_router(detection_router)
app.include_router(auth_router)
app.include_router(blocked_ips_router)
app.include_router(settings_router)
from app.routers.telegram import router as telegram_router
app.include_router(telegram_router)

# === Frontend Static Files ===
# Get the frontend directory path
FRONTEND_DIR = Path(__file__).parent.parent / "frontend"

# Mount static files (CSS, JS)
app.mount("/static", StaticFiles(directory=FRONTEND_DIR), name="static")


# === Frontend Routes ===

@app.get("/", tags=["Frontend"], include_in_schema=False)
async def landing_page():
    """Serve the landing page."""
    return FileResponse(FRONTEND_DIR / "index.html")


def _serve_html(filename: str):
    """Serve an HTML file with no-cache headers to prevent stale content."""
    filepath = FRONTEND_DIR / filename
    return FileResponse(
        filepath,
        headers={"Cache-Control": "no-cache, no-store, must-revalidate", "Pragma": "no-cache"}
    )


@app.get("/login", tags=["Frontend"], include_in_schema=False)
async def login_page():
    """Serve the login page."""
    return _serve_html("login.html")


@app.get("/dashboard", tags=["Frontend"], include_in_schema=False)
async def dashboard_page():
    """Serve the dashboard page."""
    return _serve_html("dashboard.html")


@app.get("/threat-logs", tags=["Frontend"], include_in_schema=False)
async def threat_logs_page():
    """Serve the threat logs page."""
    return _serve_html("threat_logs.html")


@app.get("/api-monitor", tags=["Frontend"], include_in_schema=False)
async def api_monitor_page():
    """Serve the API monitor page."""
    return _serve_html("api_monitor.html")


@app.get("/blocked-ips", tags=["Frontend"], include_in_schema=False)
async def blocked_ips_page():
    return _serve_html("blocked_ips.html")


@app.get("/alerts", tags=["Frontend"], include_in_schema=False)
async def alerts_page():
    return _serve_html("alerts.html")


@app.get("/analytics", tags=["Frontend"], include_in_schema=False)
async def analytics_page():
    return _serve_html("analytics.html")


@app.get("/settings", tags=["Frontend"], include_in_schema=False)
async def settings_page():
    return _serve_html("settings.html")


@app.get("/edit-profile", tags=["Frontend"], include_in_schema=False)
async def edit_profile_page():
    return _serve_html("edit_profile.html")


@app.get("/telegram-config", tags=["Frontend"], include_in_schema=False)
async def telegram_config_page():
    return _serve_html("telegram_config.html")


# @app.get("/ml-models", tags=["Frontend"], include_in_schema=False)
# async def ml_models_page():
#     return _serve_html("ml_models.html")


# === API Root ===

@app.get("/api", tags=["Root"])
async def api_root():
    """
    API Root endpoint.
    
    Returns:
        Welcome message dan info
    """
    return {
        "message": f"Welcome to {settings.app_name}",
        "version": "1.0.0",
        "docs": "/docs",
        "health": "/health"
    }


@app.get("/api/users", tags=["Sample API"])
async def get_users():
    """
    Sample endpoint - Get users.
    Contoh endpoint untuk simulate normal API.
    """
    return {
        "users": [
            {"id": 1, "name": "Ahmad"},
            {"id": 2, "name": "Siti"},
            {"id": 3, "name": "Ali"}
        ]
    }


@app.get("/api/users/{user_id}", tags=["Sample API"])
async def get_user(user_id: int):
    """
    Sample endpoint - Get specific user.
    """
    users = {
        1: {"id": 1, "name": "Ahmad", "email": "ahmad@example.com"},
        2: {"id": 2, "name": "Siti", "email": "siti@example.com"},
        3: {"id": 3, "name": "Ali", "email": "ali@example.com"}
    }
    
    if user_id in users:
        return users[user_id]
    return JSONResponse(status_code=404, content={"error": "User not found"})


@app.post("/api/login", tags=["Sample API"])
async def login(request: Request):
    """
    Sample login endpoint.
    Berguna untuk simulate brute force attempts.
    """
    try:
        body = await request.json()
        username = body.get("username", "")
        password = body.get("password", "")
        
        # Simple demo auth
        if username == "admin" and password == "password123":
            return {"status": "success", "token": "demo_token_xyz"}
        else:
            return JSONResponse(
                status_code=401, 
                content={"error": "Invalid credentials"}
            )
    except:
        return JSONResponse(
            status_code=400,
            content={"error": "Invalid request body"}
        )


@app.get("/api/admin", tags=["Sample API"])
async def admin_endpoint():
    """
    Protected admin endpoint.
    Akses unauthorized akan trigger alert.
    """
    return JSONResponse(
        status_code=403,
        content={"error": "Admin access required"}
    )


@app.get("/api/data", tags=["Sample API"])
async def get_data():
    """
    Sample data endpoint.
    """
    import random
    # Simulate variable response time
    time.sleep(random.uniform(0.01, 0.1))
    return {"data": [1, 2, 3, 4, 5], "timestamp": time.time()}


# === Error Handlers ===

@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """
    Global exception handler.
    Catch semua unhandled exceptions.
    """
    return JSONResponse(
        status_code=500,
        content={
            "error": "Internal server error",
            "detail": str(exc) if settings.debug else "An error occurred"
        }
    )


# === Run dengan uvicorn ===
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug
    )
