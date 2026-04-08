# app/routers/health.py
# Endpoint untuk health check
"""
Health Check Router
===================
Endpoint untuk memeriksa status kesihatan sistem.
"""

from fastapi import APIRouter
from datetime import datetime
from typing import Dict, Any

from app.config import settings
from app.detection.detector import threat_detector

router = APIRouter(tags=["Health"])


@router.get("/health")
async def health_check() -> Dict[str, Any]:
    """
    Health check endpoint.
    
    Memeriksa status sistem dan komponen utama.
    
    Returns:
        Dictionary dengan status kesihatan sistem
        
    Example Response:
    ```json
    {
        "status": "healthy",
        "app_name": "API Threat Detection System",
        "environment": "development",
        "timestamp": "2024-01-30T10:00:00",
        "components": {
            "logging": "operational",
            "detection": "operational",
            "alerting": "operational"
        }
    }
    ```
    """
    # Check komponen utama
    model_loaded = threat_detector.is_model_loaded()
    
    return {
        "status": "healthy",
        "app_name": settings.app_name,
        "environment": settings.app_env,
        "timestamp": datetime.now().isoformat(),
        "version": "1.0.0",
        "components": {
            "logging": "operational",
            "detection": "operational" if model_loaded else "model_not_loaded",
            "alerting": "operational"
        },
        "model_loaded": model_loaded
    }


@router.get("/health/detailed")
async def detailed_health_check() -> Dict[str, Any]:
    """
    Detailed health check dengan lebih banyak maklumat.
    
    Returns:
        Dictionary dengan status terperinci
    """
    detection_stats = threat_detector.get_detection_stats()
    
    return {
        "status": "healthy",
        "app_name": settings.app_name,
        "environment": settings.app_env,
        "debug_mode": settings.debug,
        "timestamp": datetime.now().isoformat(),
        "detection_stats": detection_stats,
        "configuration": {
            "anomaly_threshold": settings.anomaly_threshold,
            "log_storage_path": settings.log_storage_path,
            "max_log_entries": settings.max_log_entries
        }
    }
