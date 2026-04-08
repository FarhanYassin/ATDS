# app/logging/storage.py
# Modul untuk penyimpanan dan pengurusan log
"""
Log Storage Module
==================
Menguruskan penyimpanan log ke fail JSON dan operasi CRUD untuk log entries.
Menyediakan interface untuk simpan, retrieve, dan query logs.
"""

import json
import os
from datetime import datetime
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field
from pathlib import Path
import threading

from app.config import settings
from app.database import SessionLocal
from app.models.threat_log import ThreatLog
from app.models.api_log import APILog


class LogEntry(BaseModel):
    """
    Model untuk satu entry log request API.
    Mengandungi semua maklumat yang diperlukan untuk analisis.
    """
    id: str = Field(..., description="Unique ID untuk log entry")
    ip_address: str = Field(..., description="IP address client")
    endpoint: str = Field(..., description="Endpoint yang diakses")
    http_method: str = Field(..., description="HTTP method (GET, POST, dll)")
    status_code: int = Field(..., description="HTTP status code response")
    timestamp: str = Field(..., description="Masa request dalam ISO format")
    response_time_ms: float = Field(..., description="Masa response dalam milliseconds")
    user_agent: Optional[str] = Field(default=None, description="User agent browser/client")
    request_size: Optional[int] = Field(default=0, description="Saiz request dalam bytes")
    query_string: Optional[str] = Field(default=None, description="Query string dari URL")
    is_internal: Optional[bool] = Field(default=False, description="Internal/test traffic flag")
    is_anomaly: Optional[bool] = Field(default=None, description="Status anomali (jika sudah dianalisis)")
    threat_type: Optional[str] = Field(default=None, description="Jenis ancaman (jika ada)")
    anomaly_score: Optional[float] = Field(default=None, description="Skor anomali dari ML model")


class LogStorage:
    """
    Kelas untuk menguruskan penyimpanan log.
    Menggunakan JSON file untuk persistence (sesuai untuk demo/FYP).
    Thread-safe dengan locking mechanism.
    """
    
    def __init__(self, storage_path: Optional[str] = None):
        """
        Inisialisasi LogStorage.
        
        Args:
            storage_path: Path ke folder penyimpanan log
        """
        self.storage_path = Path(storage_path or settings.log_storage_path)
        self.log_file = self.storage_path / "api_logs.json"
        self._lock = threading.Lock()
        
        # Cipta folder jika belum wujud
        self._ensure_storage_exists()
    
    def _ensure_storage_exists(self):
        """Pastikan folder penyimpanan wujud."""
        self.storage_path.mkdir(parents=True, exist_ok=True)
        
        # Cipta fail log kosong jika belum wujud
        if not self.log_file.exists():
            self._save_logs([])
    
    def _load_logs(self) -> List[Dict[str, Any]]:
        """Load semua logs dari fail JSON."""
        try:
            with open(self.log_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        except (json.JSONDecodeError, FileNotFoundError):
            return []
    
    def _save_logs(self, logs: List[Dict[str, Any]]):
        """Simpan logs ke fail JSON."""
        with open(self.log_file, 'w', encoding='utf-8') as f:
            json.dump(logs, f, indent=2, ensure_ascii=False)
    
    def add_log(self, log_entry: LogEntry) -> LogEntry:
        """
        Tambah satu log entry baru.
        Thread-safe operation.
        
        Args:
            log_entry: LogEntry object untuk disimpan
            
        Returns:
            LogEntry yang telah disimpan
        """
        with self._lock:
            logs = self._load_logs()
            logs.append(log_entry.model_dump())
            
            # Hadkan bilangan log entries (FIFO)
            if len(logs) > settings.max_log_entries:
                logs = logs[-settings.max_log_entries:]
            
            self._save_logs(logs)
            
        # Save to MySQL
        db = SessionLocal()
        try:
            # 1. Save to APILog (All logs)
            api_log = APILog(
                id=log_entry.id,
                ip_address=log_entry.ip_address,
                endpoint=log_entry.endpoint,
                http_method=log_entry.http_method,
                status_code=log_entry.status_code,
                timestamp=datetime.fromisoformat(log_entry.timestamp),
                response_time_ms=log_entry.response_time_ms,
                user_agent=log_entry.user_agent,
                request_size=log_entry.request_size,
                is_anomaly=log_entry.is_anomaly,
                is_internal=log_entry.is_internal,
                threat_type=log_entry.threat_type,
                anomaly_score=log_entry.anomaly_score
            )
            db.add(api_log)
            
            # 2. If anomaly, save to ThreatLog
            if log_entry.is_anomaly:
                threat_log = ThreatLog(
                    id=log_entry.id,
                    ip_address=log_entry.ip_address,
                    endpoint=log_entry.endpoint,
                    http_method=log_entry.http_method,
                    status_code=log_entry.status_code,
                    timestamp=datetime.fromisoformat(log_entry.timestamp),
                    response_time_ms=log_entry.response_time_ms,
                    user_agent=log_entry.user_agent,
                    request_size=log_entry.request_size,
                    is_anomaly=log_entry.is_anomaly,
                    threat_type=log_entry.threat_type,
                    anomaly_score=log_entry.anomaly_score
                )
                db.add(threat_log)
                print(f"[SQL] Inserted Threat Log: {log_entry.id}")

            db.commit()
        except Exception as e:
            print(f"Error saving log to database: {e}")
        finally:
            db.close()
        
        return log_entry
    
    def get_all_logs(self, limit: Optional[int] = None, offset: int = 0, exclude_internal: bool = False) -> List[LogEntry]:
        """
        Dapatkan semua log entries.
        
        Args:
            limit: Hadkan bilangan log yang dipulangkan
            offset: Skip bilangan log pertama (pagination)
            exclude_internal: Filter out internal logs
            
        Returns:
            List of LogEntry objects
        """
        # Try fetching from DB first (APILog)
        db = SessionLocal()
        try:
            query = db.query(APILog)
            
            if exclude_internal:
                query = query.filter(APILog.is_internal == False)
                # Also filter by known internal prefixes if is_internal flag is not reliable
                # But for now assuming is_internal is set correctly or user relies on it
                # To be improved: Add list of internal prefixes to filter out in SQL if needed
            
            query = query.order_by(APILog.timestamp.desc())
            
            if limit:
                query = query.limit(limit)
            if offset:
                query = query.offset(offset)
            
            db_logs = query.all()

            if not db_logs and not exclude_internal:
                # Check if table is truly empty
                # Only fallback if there was an actual error, not just empty table.
                # If we are here, query executed successfully and returned empty list.
                # So we should return empty list.
                pass
            
            results = [LogEntry(**log.to_dict()) for log in db_logs]
            return sorted(results, key=lambda x: x.timestamp)
            
        except Exception as e:
            if "DB result empty" not in str(e):
                print(f"Error reading from DB: {e}. Falling back to JSON.")
                
            with self._lock:
                logs = self._load_logs()
            
            if exclude_internal:
                logs = [l for l in logs if not l.get('is_internal')]
            
            if limit:
                # If offset is provided without DB, manual slicing
                start = offset
                end = offset + limit
                logs = logs[start:end]
            elif offset:
                 logs = logs[offset:]
            
            return [LogEntry(**log) for log in logs]
        finally:
            db.close()
    
    def get_logs_by_ip(self, ip_address: str) -> List[LogEntry]:
        """
        Dapatkan logs berdasarkan IP address.
        
        Args:
            ip_address: IP address untuk filter
            
        Returns:
            List of LogEntry objects
        """
        db = SessionLocal()
        try:
            db_logs = db.query(APILog).filter(APILog.ip_address == ip_address).all()
            return [LogEntry(**log.to_dict()) for log in db_logs]
        except Exception as e:
            print(f"Error reading DB: {e}")
            with self._lock:
                logs = self._load_logs()
            
            filtered = [log for log in logs if log.get('ip_address') == ip_address]
            return [LogEntry(**log) for log in filtered]
        finally:
            db.close()
    
    def get_logs_by_timerange(
        self, 
        start_time: datetime, 
        end_time: datetime
    ) -> List[LogEntry]:
        """
        Dapatkan logs dalam julat masa tertentu.
        
        Args:
            start_time: Masa mula
            end_time: Masa tamat
            
        Returns:
            List of LogEntry objects
        """
        db = SessionLocal()
        try:
            db_logs = db.query(APILog).filter(
                APILog.timestamp >= start_time,
                APILog.timestamp <= end_time
            ).all()
            return [LogEntry(**log.to_dict()) for log in db_logs]
        except:
            with self._lock:
                logs = self._load_logs()
            
            filtered = []
            for log in logs:
                log_time = datetime.fromisoformat(log.get('timestamp', ''))
                if start_time <= log_time <= end_time:
                    filtered.append(log)
            
            return [LogEntry(**log) for log in filtered]
        finally:
            db.close()
    
    def get_total_logs_count(self, exclude_internal: bool = False) -> int:
        """Get total number of logs."""
        db = SessionLocal()
        try:
            query = db.query(APILog)
            if exclude_internal:
                query = query.filter(APILog.is_internal == False)
            return query.count()
        except Exception as e:
            print(f"Error counting logs in DB: {e}")
            with self._lock:
                logs = self._load_logs()
                if exclude_internal:
                    return len([l for l in logs if not l.get('is_internal')])
                return len(logs)
        finally:
            db.close()
            
    def get_total_threat_logs_count(self) -> int:
        """Get total number of threat logs."""
        db = SessionLocal()
        try:
            return db.query(ThreatLog).count()
        except:
            return 0
        finally:
            db.close()

    def get_statistics(self) -> Dict[str, Any]:
        """
        Dapatkan statistik ringkas untuk logs.
        
        Returns:
            Dictionary dengan pelbagai statistik
        """
        db = SessionLocal()
        try:
            total_logs = db.query(APILog).count()
            
            if total_logs == 0:
                return {
                    "total_logs": 0, "unique_ips": 0, "unique_endpoints": 0,
                    "avg_response_time_ms": 0, "anomaly_count": 0, "status_code_distribution": {}
                }
            
            from sqlalchemy import func
            unique_ips = db.query(func.count(func.distinct(APILog.ip_address))).scalar()
            unique_endpoints = db.query(func.count(func.distinct(APILog.endpoint))).scalar()
            avg_response_time = db.query(func.avg(APILog.response_time_ms)).scalar() or 0
            anomaly_count = db.query(APILog).filter(APILog.is_anomaly == True).count()
            
            # Status code distribution
            status_counts = db.query(APILog.status_code, func.count(APILog.status_code)).group_by(APILog.status_code).all()
            status_codes = {str(code): count for code, count in status_counts}
            
            return {
                "total_logs": total_logs,
                "unique_ips": unique_ips,
                "unique_endpoints": unique_endpoints,
                "avg_response_time_ms": round(float(avg_response_time), 2),
                "anomaly_count": anomaly_count,
                "status_code_distribution": status_codes
            }
            
        except Exception as e:
            # Fallback to JSON logic
            print(f"DB Error: {e}")
            with self._lock:
                logs = self._load_logs()
            
            if not logs:
                return {
                    "total_logs": 0,
                    "unique_ips": 0,
                    "unique_endpoints": 0,
                    "avg_response_time_ms": 0,
                    "anomaly_count": 0,
                    "status_code_distribution": {}
                }
            
            # Kira statistik
            unique_ips = set()
            unique_endpoints = set()
            total_response_time = 0
            anomaly_count = 0
            status_codes = {}
            
            for log in logs:
                unique_ips.add(log.get('ip_address'))
                unique_endpoints.add(log.get('endpoint'))
                total_response_time += log.get('response_time_ms', 0)
                
                if log.get('is_anomaly'):
                    anomaly_count += 1
                
                status = str(log.get('status_code', 'unknown'))
                status_codes[status] = status_codes.get(status, 0) + 1
            
            return {
                "total_logs": len(logs),
                "unique_ips": len(unique_ips),
                "unique_endpoints": len(unique_endpoints),
                "avg_response_time_ms": round(total_response_time / len(logs), 2),
                "anomaly_count": anomaly_count,
                "status_code_distribution": status_codes
            }
        finally:
            db.close()
    
    def clear_logs(self):
        """Padam semua logs (untuk testing/reset)."""
        db = SessionLocal()
        try:
            db.query(ThreatLog).delete()
            db.query(APILog).delete()
            db.commit()
        except:
            pass
        finally:
            db.close()
            
        with self._lock:
            self._save_logs([])
    
    def update_log_anomaly_status(
        self, 
        log_id: str, 
        is_anomaly: bool, 
        anomaly_score: float,
        threat_type: Optional[str] = None
    ):
        """
        Kemaskini status anomali untuk log entry tertentu.
        
        Args:
            log_id: ID log entry
            is_anomaly: Status anomali
            anomaly_score: Skor anomali dari model
            threat_type: Jenis ancaman (optional)
        """
        db = SessionLocal()
        try:
            # Update APILog
            db_log = db.query(APILog).filter(APILog.id == log_id).first()
            if db_log:
                db_log.is_anomaly = is_anomaly
                db_log.anomaly_score = anomaly_score
                if threat_type:
                    db_log.threat_type = threat_type
                db.add(db_log)
                
                # Sync ThreatLog
                if is_anomaly:
                    # Check if exists in ThreatLog
                    threat_entry = db.query(ThreatLog).filter(ThreatLog.id == log_id).first()
                    if not threat_entry:
                        # Insert
                        threat_log = ThreatLog(
                            id=db_log.id,
                            ip_address=db_log.ip_address,
                            endpoint=db_log.endpoint,
                            http_method=db_log.http_method,
                            status_code=db_log.status_code,
                            timestamp=db_log.timestamp,
                            response_time_ms=db_log.response_time_ms,
                            user_agent=db_log.user_agent,
                            request_size=db_log.request_size,
                            is_anomaly=True,
                            threat_type=threat_type,
                            anomaly_score=anomaly_score
                        )
                        db.add(threat_log)
                    else:
                        threat_entry.is_anomaly = True
                        threat_entry.anomaly_score = anomaly_score
                        if threat_type:
                            threat_entry.threat_type = threat_type
                else:
                    # Remove from ThreatLog if exists
                    db.query(ThreatLog).filter(ThreatLog.id == log_id).delete()

                db.commit()
            else:
                print(f"Warning: Log {log_id} not found in APILog for update.")
        except Exception as e:
            print(f"Error updating log anomaly status: {e}")
            db.rollback()
        finally:
            db.close()
            
        with self._lock:
            logs = self._load_logs()
            
            for log in logs:
                if log.get('id') == log_id:
                    log['is_anomaly'] = is_anomaly
                    log['anomaly_score'] = anomaly_score
                    if threat_type:
                        log['threat_type'] = threat_type
                    break
            
            self._save_logs(logs)

    def get_threat_logs(self, limit: Optional[int] = None, offset: int = 0) -> List[LogEntry]:
        """
        Dapatkan Threat Logs sahaja (dari table threat_logs).
        """
        db = SessionLocal()
        try:
            query = db.query(ThreatLog).order_by(ThreatLog.timestamp.desc())
            if limit:
                query = query.limit(limit)
            if offset:
                query = query.offset(offset)
            
            db_logs = query.all()
            results = [LogEntry(**log.to_dict()) for log in db_logs]
            return sorted(results, key=lambda x: x.timestamp) # Probably better to sort descending in return usually, but keeping consistent
        except Exception as e:
            print(f"Error fetching threat logs: {e}")
            return []
        finally:
            db.close()


# Singleton instance untuk global access
log_storage = LogStorage()
