# app/routers/logs.py
# Endpoints untuk log management
"""
Logs Router
===========
Endpoints untuk melihat dan menguruskan API logs.
"""

from fastapi import APIRouter, Query, HTTPException
from datetime import datetime
from typing import Dict, Any, List, Optional

from app.logging.storage import log_storage, LogEntry
# Need to import SessionLocal from somewhere or use log_storage's if exposed, 
# but log_storage uses apidata.database.
# Let's import from app.database since log_storage imports it locally
from app.database import SessionLocal
from sqlalchemy import func, extract, desc
from app.models.api_log import APILog

router = APIRouter(prefix="/logs", tags=["Logs"])


@router.get("")
async def get_logs(
    page: int = Query(default=1, ge=1, description="Muka surat (pagination)"),
    limit: int = Query(default=10, ge=1, le=1000, description="Bilangan log per muka surat"),
    ip_address: Optional[str] = Query(default=None, description="Filter by IP address")
) -> Dict[str, Any]:
    """
    Dapatkan API logs dengan pagination.
    """
    try:
        offset = (page - 1) * limit
        
        if ip_address:
            # Note: IP filtering currently does not support DB-level pagination in storage
            # For now, we fetch all and slice in memory (not efficient for huge datasets but works for now)
            # Todo: support exclude_internal for IP query too
            all_logs = log_storage.get_logs_by_ip(ip_address)
            
            # Filter internal logs by default just like get_all_logs
            exclude_internal = True
            if exclude_internal:
                all_logs = [l for l in all_logs if not l.is_internal]

            total_logs = len(all_logs)
            
            # Sort newest first
            all_logs.sort(key=lambda x: x.timestamp, reverse=True)
            
            # Slice
            logs = all_logs[offset : offset + limit]
        else:
            # By default, exclude internal logs to avoid cluttering the view with health checks
            # unless explicitly asked to include them (which we haven't exposed yet, but defaulting to exclude is safer for UI)
            exclude_internal = True 
            
            total_logs = log_storage.get_total_logs_count(exclude_internal=exclude_internal)
            logs = log_storage.get_all_logs(limit=limit, offset=offset, exclude_internal=exclude_internal)
            
            logs.reverse()

        return {
            "total": total_logs,
            "page": page,
            "limit": limit,
            "total_pages": (total_logs + limit - 1) // limit,
            "returned": len(logs),
            "filter": {"ip_address": ip_address} if ip_address else None,
            "logs": [log.model_dump() for log in logs]
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error retrieving logs: {str(e)}")


@router.get("/activity")
async def get_activity_stats(
    interval: str = Query(default="30m", description="Interval aggregation (1h or 30m)")
) -> Dict[str, Any]:
    """
    Get aggregated activity stats (requests vs threats) for the last 24 hours.
    """
    try:
        from datetime import timedelta
        end_time = datetime.now()
        start_time = end_time - timedelta(hours=24)
        
        # Get logs from DB for efficiency
        # Ideally we should use SQL aggregation, but for now fetching recent logs and processing is OK for small scale
        # Or better: use SQL group by
        
        # We will use SessionLocal directly
        db = SessionLocal()
        logs = []
        try:
            from app.models.api_log import APILog
            query = db.query(APILog.timestamp, APILog.is_anomaly).filter(
                APILog.timestamp >= start_time,
                APILog.timestamp <= end_time
            ).order_by(APILog.timestamp.asc()) # ASC for timeline
            
            logs = query.all()
        finally:
            db.close()
            
        # Aggregate
        # Create time buckets
        buckets = {}
        curr = start_time
        delta_min = 30 if interval == "30m" else 60
        
        # Round start time to nearest interval
        curr = curr.replace(second=0, microsecond=0)
        if delta_min == 30:
            minute = curr.minute
            if minute < 30: curr = curr.replace(minute=0)
            else: curr = curr.replace(minute=30)
        else:
            curr = curr.replace(minute=0)
            
        while curr <= end_time + timedelta(minutes=delta_min):
            buckets[curr] = {"requests": 0, "threats": 0}
            curr += timedelta(minutes=delta_min)
            
        # Fill buckets
        for log in logs:
            # Find bucket
            t = log.timestamp
            t_bucket = t.replace(second=0, microsecond=0)
            if delta_min == 30:
                if t_bucket.minute < 30: t_bucket = t_bucket.replace(minute=0)
                else: t_bucket = t_bucket.replace(minute=30)
            else:
                t_bucket = t_bucket.replace(minute=0)
                
            if t_bucket in buckets:
                buckets[t_bucket]["requests"] += 1
                if log.is_anomaly:
                    buckets[t_bucket]["threats"] += 1
                    
        # Format for Chart.js
        labels = []
        requests_data = []
        threats_data = []
        
        sorted_keys = sorted(buckets.keys())
        for k in sorted_keys:
            if k > end_time: continue # Don't show future
            
            labels.append(k.strftime("%I:%M %p")) # 02:30 PM
            requests_data.append(buckets[k]["requests"])
            threats_data.append(buckets[k]["threats"])
            
        return {
            "labels": labels,
            "requests": requests_data,
            "threats": threats_data
        }
        
    except Exception as e:
        print(f"Error generating activity stats: {e}")
        # Return empty structure on error
        return {"labels": [], "requests": [], "threats": []}


@router.get("/threat-logs")
async def get_threat_logs(
    page: int = Query(default=1, ge=1, description="Muka surat"),
    limit: int = Query(default=10, ge=1, le=1000, description="Bilangan logs per muka surat")
) -> Dict[str, Any]:
    """
    Dapatkan Threat Logs sahaja dengan pagination.
    """
    try:
        offset = (page - 1) * limit
        total_logs = log_storage.get_total_threat_logs_count()
        logs = log_storage.get_threat_logs(limit=limit, offset=offset)
        
        # Storage returns Ascending. We want Descending (Newest first).
        logs.reverse()
        
        return {
            "total": total_logs,
            "page": page,
            "limit": limit,
            "total_pages": (total_logs + limit - 1) // limit,
            "returned": len(logs),
            "logs": [log.model_dump() for log in logs]
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error retrieving threat logs: {str(e)}")


@router.get("/stats")
async def get_log_statistics() -> Dict[str, Any]:
    """
    Dapatkan statistik ringkas untuk API logs.
    
    Returns:
        Dictionary dengan pelbagai statistik
        
    Example Response:
    ```json
    {
        "total_logs": 1500,
        "unique_ips": 45,
        "unique_endpoints": 12,
        "avg_response_time_ms": 125.5,
        "anomaly_count": 23,
        "status_code_distribution": {
            "200": 1200,
            "404": 150,
            "500": 50
        }
    }
    ```
    """
    try:
        stats = log_storage.get_statistics()
        return {
            "timestamp": datetime.now().isoformat(),
            **stats
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting statistics: {str(e)}")



@router.get("/dashboard/stats")
async def get_dashboard_stats() -> Dict[str, Any]:
    """
    Get aggregated statistics for the dashboard.
    """
    try:
        stats = log_storage.get_statistics()
        total_requests = stats.get("total_logs", 0)
        threats_detected = stats.get("anomaly_count", 0)
        
        # Get blocked ips count
        db = SessionLocal()
        try:
            from app.models.blocked_ip import BlockedIP
            blocked_ips = db.query(BlockedIP).filter(BlockedIP.is_active == True).count()
        except Exception:
            blocked_ips = 0
        finally:
            db.close()
        
        return {
            "total_requests": total_requests,
            "threats_detected": threats_detected,
            "blocked_ips": blocked_ips, 
            "alert_status": "Connected"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting dashboard stats: {str(e)}")

@router.get("/recent")
async def get_recent_logs(
    minutes: int = Query(default=5, ge=1, le=60, description="Tempoh dalam minit"),
    limit: int = Query(default=5, ge=1, le=20)
) -> Dict[str, Any]:
    """
    Dapatkan logs dalam tempoh terkini.
    
    Args:
        minutes: Berapa minit kebelakang untuk diambil
        
    Returns:
        Dictionary dengan recent logs
    """
    try:
        end_time = datetime.now()
        from datetime import timedelta
        start_time = end_time - timedelta(minutes=minutes)
        
        logs = log_storage.get_logs_by_timerange(start_time, end_time)
        
        return {
            "time_range": {
                "start": start_time.isoformat(),
                "end": end_time.isoformat(),
                "minutes": minutes
            },
            "count": len(logs),
            "logs": [log.model_dump() for log in logs]
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting recent logs: {str(e)}")


@router.get("/anomalies")
async def get_anomaly_logs() -> Dict[str, Any]:
    """
    Dapatkan hanya logs yang ditandakan sebagai anomali.
    
    Returns:
        Dictionary dengan anomaly logs
        
    Example Response:
    ```json
    {
        "count": 5,
        "anomalies": [
            {
                "id": "uuid-here",
                "ip_address": "10.0.0.5",
                "endpoint": "/api/admin",
                "is_anomaly": true,
                "anomaly_score": -0.72
            }
        ]
    }
    ```
    """
    try:
        all_logs = log_storage.get_all_logs()
        anomalies = [log for log in all_logs if log.is_anomaly]
        
        return {
            "total_logs": len(all_logs),
            "anomaly_count": len(anomalies),
            "anomalies": [log.model_dump() for log in anomalies]
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error getting anomalies: {str(e)}")


@router.delete("/clear")
async def clear_logs() -> Dict[str, str]:
    """
    Padam semua logs.
    Gunakan dengan berhati-hati!
    
    Returns:
        Confirmation message
    """
    try:
        log_storage.clear_logs()
        return {"message": "All logs cleared successfully", "status": "success"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error clearing logs: {str(e)}")


@router.get("/analytics/traffic_monthly")
def get_traffic_monthly() -> Dict[str, Any]:
    """
    Get monthly traffic statistics for the current year.
    Used for the Analytics page bar chart.
    """
    db = SessionLocal()
    try:
        current_year = datetime.now().year
        
        # Group by month
        results = db.query(
            extract('month', APILog.timestamp).label('month'),
            func.count(APILog.id).label('count')
        ).filter(
            extract('year', APILog.timestamp) == current_year
        ).group_by('month').all()
        
        # Format for Chart.js
        # Initialize all 12 months with 0
        months_data = {i: 0 for i in range(1, 13)}
        
        for r in results:
            month_idx = int(r.month)
            months_data[month_idx] = r.count
            
        month_names = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
        
        return {
            "labels": month_names,
            "data": [months_data[i] for i in range(1, 13)],
            "year": current_year
        }
    except Exception as e:
        print(f"Error getting monthly traffic: {e}")
        return {"labels": [], "data": [], "year": datetime.now().year}
    finally:
        db.close()


@router.get("/analytics/threat_distribution")
def get_threat_distribution() -> Dict[str, Any]:
    """
    Get threat distribution statistics.
    Used for the Analytics page donut chart.
    """
    db = SessionLocal()
    try:
        # Group by threat_type for anomalies
        results = db.query(
            APILog.threat_type,
            func.count(APILog.id).label('count')
        ).filter(
            APILog.is_anomaly == True
        ).group_by(APILog.threat_type).all()
        
        labels = []
        data = []
        
        for r in results:
            threat_name = r.threat_type or "Unknown"
            labels.append(threat_name)
            data.append(r.count)
            
        return {
            "labels": labels,
            "data": data
        }
    except Exception as e:
        print(f"Error getting threat distribution: {e}")
        return {"labels": [], "data": []}
    finally:
        db.close()

