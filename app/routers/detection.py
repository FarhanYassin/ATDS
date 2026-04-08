# app/routers/detection.py
# Endpoints untuk ML detection dan training
"""
Detection Router
================
Endpoints untuk train model, run detection, dan check status.
"""

from fastapi import APIRouter, HTTPException, BackgroundTasks
from pydantic import BaseModel, Field
from datetime import datetime
from typing import Dict, Any, List, Optional

from app.detection.detector import threat_detector
from app.detection.model import isolation_forest_model
from app.detection.features import feature_extractor
from app.logging.storage import log_storage, LogEntry
from app.alerting.telegram import telegram_alerter

router = APIRouter(prefix="/detection", tags=["Detection"])


class TrainingRequest(BaseModel):
    """Request body untuk training model."""
    use_stored_logs: bool = Field(
        default=True, 
        description="Guna logs dari storage untuk training"
    )
    contamination: float = Field(
        default=0.1, 
        ge=0.01, 
        le=0.5,
        description="Jangkaan peratusan anomali (0.01-0.5)"
    )


class ManualDetectionRequest(BaseModel):
    """Request body untuk manual detection."""
    ip_address: str = Field(..., description="IP address untuk dianalisis")
    endpoint: str = Field(..., description="Endpoint untuk dianalisis")
    http_method: str = Field(default="GET", description="HTTP method")
    status_code: int = Field(default=200, description="Status code")
    response_time_ms: float = Field(default=100.0, description="Response time dalam ms")


@router.get("/status")
async def get_detection_status() -> Dict[str, Any]:
    """
    Dapatkan status detection system.
    
    Returns:
        Dictionary dengan status detection dan model
        
    Example Response:
    ```json
    {
        "model_loaded": true,
        "detection_enabled": true,
        "model_status": {
            "is_trained": true,
            "training_date": "2024-01-30T10:00:00",
            "training_samples": 500,
            "feature_count": 10
        }
    }
    ```
    """
    return threat_detector.get_detection_stats()


@router.post("/train")
async def train_model(
    request: TrainingRequest = TrainingRequest()
) -> Dict[str, Any]:
    """
    Train ML model untuk anomaly detection.
    
    Menggunakan logs yang ada dalam storage untuk train
    Isolation Forest model.
    
    Args:
        request: Training configuration
        
    Returns:
        Dictionary dengan training results
        
    Example Request:
    ```json
    {
        "use_stored_logs": true,
        "contamination": 0.1
    }
    ```
    
    Example Response:
    ```json
    {
        "status": "success",
        "training_samples": 500,
        "anomaly_count_in_training": 50,
        "anomaly_percentage": 10.0,
        "training_date": "2024-01-30T10:00:00",
        "feature_count": 10
    }
    ```
    """
    try:
        # Dapatkan logs
        logs = log_storage.get_all_logs()
        
        if len(logs) < 10:
            raise HTTPException(
                status_code=400,
                detail=f"Perlukan sekurang-kurangnya 10 logs untuk training. "
                       f"Sekarang ada {len(logs)} logs."
            )
        
        # Extract features
        features_df = feature_extractor.extract_features_from_logs(logs)
        
        if features_df.empty:
            raise HTTPException(
                status_code=400,
                detail="Tidak dapat extract features dari logs."
            )
        
        # Get feature columns sahaja
        feature_cols = feature_extractor.get_feature_names()
        X = features_df[feature_cols]
        
        # Update contamination jika provided
        isolation_forest_model.contamination = request.contamination
        
        # Train model
        result = isolation_forest_model.train(X, feature_names=feature_cols)
        
        # Save model
        isolation_forest_model.save()
        
        # Ensure detector knows model is loaded
        await threat_detector.load_model()
        
        return {
            **result,
            "message": "Model trained and saved successfully"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Training error: {str(e)}")


@router.post("/detect")
async def manual_detection(
    request: ManualDetectionRequest
) -> Dict[str, Any]:
    """
    Run manual detection untuk satu entry.
    
    Berguna untuk testing atau check specific patterns.
    
    Args:
        request: Detection request dengan log data
        
    Returns:
        Detection result
        
    Example Request:
    ```json
    {
        "ip_address": "192.168.1.100",
        "endpoint": "/api/admin",
        "http_method": "POST",
        "status_code": 401,
        "response_time_ms": 50
    }
    ```
    
    Example Response:
    ```json
    {
        "is_anomaly": true,
        "anomaly_score": -0.65,
        "threat_type": "UNAUTHORIZED_ACCESS_ATTEMPT",
        "threshold": -0.5
    }
    ```
    """
    if not threat_detector.is_model_loaded():
        # Cuba load model
        loaded = await threat_detector.load_model()
        if not loaded:
            raise HTTPException(
                status_code=400,
                detail="Model belum dilatih. Sila gunakan /detection/train dahulu."
            )
    
    try:
        import uuid
        
        # Cipta log entry
        log_entry = LogEntry(
            id=str(uuid.uuid4()),
            ip_address=request.ip_address,
            endpoint=request.endpoint,
            http_method=request.http_method,
            status_code=request.status_code,
            timestamp=datetime.now().isoformat(),
            response_time_ms=request.response_time_ms
        )
        
        # Run detection
        result = await threat_detector.detect_single(log_entry)
        
        return result
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Detection error: {str(e)}")


@router.post("/analyze")
async def analyze_all_logs() -> Dict[str, Any]:
    """
    Analisis semua logs yang ada untuk detect anomalies.
    
    Returns:
        Analysis results dengan senarai anomalies
        
    Example Response:
    ```json
    {
        "total_logs": 500,
        "total_ips": 45,
        "anomaly_count": 12,
        "anomaly_percentage": 26.67,
        "anomalies": [
            {
                "ip_address": "10.0.0.5",
                "anomaly_score": -0.72,
                "features": {...}
            }
        ]
    }
    ```
    """
    if not threat_detector.is_model_loaded():
        loaded = await threat_detector.load_model()
        if not loaded:
            raise HTTPException(
                status_code=400,
                detail="Model belum dilatih. Sila gunakan /detection/train dahulu."
            )
    
    try:
        result = await threat_detector.analyze_logs()
        return result
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Analysis error: {str(e)}")


@router.post("/load-model")
async def load_model() -> Dict[str, Any]:
    """
    Load model dari storage.
    
    Returns:
        Load status
    """
    try:
        success = await threat_detector.load_model()
        
        if success:
            return {
                "status": "success",
                "message": "Model loaded successfully",
                "model_status": isolation_forest_model.get_status()
            }
        else:
            return {
                "status": "not_found",
                "message": "No trained model found. Please train the model first."
            }
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Load error: {str(e)}")


@router.post("/test-alert")
async def test_alert() -> Dict[str, Any]:
    """
    Test alerting system dengan dummy alert.
    
    Returns:
        Alert test result
    """
    try:
        # Create a dummy alert for testing
        result = await telegram_alerter.send_alert(
            ip_address="127.0.0.1",
            endpoint="/test-alert",
            threat_type="MANUAL_TEST_ALERT",
            anomaly_score=-0.8,
            timestamp=datetime.now().isoformat(),
            additional_info={"note": "This is a manual test alert triggered by admin"}
        )
        return {
            "status": "test_sent",
            "result": result
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Alert test error: {str(e)}")


@router.get("/alerts")
async def get_sent_alerts(
    limit: int = 10
) -> Dict[str, Any]:
    """
    Dapatkan senarai alerts yang telah dihantar.
    
    Args:
        limit: Bilangan maksimum alerts
        
    Returns:
        List of sent alerts
    """
    alerts = telegram_alerter.get_sent_alerts(limit=limit)
    return {
        "count": len(alerts),
        "alerts": alerts
    }

@router.delete("/alerts/clear")
async def clear_all_alerts() -> Dict[str, Any]:
    """
    Padam semua rekod alert dari database.
    
    Returns:
        Status pemadaman
    """
    try:
        result = telegram_alerter.clear_all_alerts()
        if result.get("status") == "error":
            raise HTTPException(status_code=500, detail=result.get("message"))
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to clear alerts: {str(e)}")
