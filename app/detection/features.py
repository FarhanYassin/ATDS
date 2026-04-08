# app/detection/features.py
# Modul untuk feature extraction daripada log data
"""
Feature Extraction Module
=========================
Mengekstrak features daripada raw log data untuk ML model.
Features termasuk request frequency, endpoint patterns, dan response time anomalies.
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
from collections import defaultdict

from app.logging.storage import LogEntry


class FeatureExtractor:
    """
    Kelas untuk mengekstrak features daripada API logs.
    Features ini akan digunakan untuk train model dan detection.
    """
    
    # Senarai features yang diextract
    FEATURE_COLUMNS = [
        'request_frequency',       # Bilangan request per minit
        'unique_endpoints',        # Bilangan endpoint unik dalam window
        'avg_response_time',       # Purata response time
        'std_response_time',       # Standard deviation response time
        'error_rate',              # Peratusan error (4xx/5xx)
        'request_size_avg',        # Purata saiz request
        'method_diversity',        # Kepelbagaian HTTP methods
        'hour_of_day',             # Jam dalam hari (0-23)
        'is_off_hours',            # Flag untuk waktu luar pejabat
        'consecutive_errors',      # Bilangan error berturut-turut
        'failed_login_ratio',      # Ratio failed login attempts
    ]
    
    def __init__(self, time_window_minutes: int = 5):
        """
        Inisialisasi FeatureExtractor.
        
        Args:
            time_window_minutes: Tempoh window untuk aggregate features
        """
        self.time_window = timedelta(minutes=time_window_minutes)
    
    def extract_features_from_logs(
        self, 
        logs: List[LogEntry],
        for_training: bool = True
    ) -> pd.DataFrame:
        """
        Ekstrak features daripada list of logs.
        Group by IP address untuk detect anomali per client.
        
        Args:
            logs: List of LogEntry objects
            for_training: True jika untuk training (aggregate per IP)
            
        Returns:
            DataFrame dengan features untuk setiap IP/window
        """
        if not logs:
            return pd.DataFrame(columns=self.FEATURE_COLUMNS)
        
        # Convert logs ke DataFrame
        log_data = [log.model_dump() for log in logs]
        df = pd.DataFrame(log_data)
        
        # Parse timestamps
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        
        # Group by IP address dan extract features
        features_list = []
        
        for ip_address, ip_group in df.groupby('ip_address'):
            ip_features = self._extract_ip_features(ip_group)
            ip_features['ip_address'] = ip_address
            features_list.append(ip_features)
        
        features_df = pd.DataFrame(features_list)
        
        return features_df
    
    def extract_single_log_features(
        self, 
        log_entry: LogEntry,
        recent_logs: List[LogEntry]
    ) -> np.ndarray:
        """
        Ekstrak features untuk satu log entry dengan konteks logs terkini.
        Digunakan untuk real-time detection.
        
        Args:
            log_entry: Log entry semasa
            recent_logs: Logs terkini untuk konteks
            
        Returns:
            numpy array dengan features
        """
        # Filter logs untuk IP yang sama
        same_ip_logs = [
            log for log in recent_logs 
            if log.ip_address == log_entry.ip_address
        ]
        
        # Tambah log entry semasa - FIX: log_entry is likely already in recent_logs if passed from detector
        # We should only append if it's NOT in the list.
        # However, for efficiency, let's assume the caller handles history.
        # But wait, detector.py does: recent_logs.append(log_entry) THEN calls this.
        # So it IS already in 'recent_logs'.
        # We need to be careful not to duplicate it.
        
        # If we use log IDs to dedupe? Or just assume recent_logs is the full context including current.
        # checking the detector code:
        # self.recent_logs.append(log_entry)
        # features = feature_extractor.extract_single_log_features(log_entry, list(self.recent_logs))
        
        # So recent_logs DOES contain log_entry.
        # We should NOT append it again.
        pass
        
        # Convert ke DataFrame
        log_data = [log.model_dump() for log in same_ip_logs]
        df = pd.DataFrame(log_data)
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        
        # Extract features
        features = self._extract_ip_features(df)
        
        # Return sebagai numpy array (ikut urutan FEATURE_COLUMNS)
        feature_values = [features.get(col, 0) for col in self.FEATURE_COLUMNS]
        return np.array(feature_values).reshape(1, -1)
    
    def _extract_ip_features(self, df: pd.DataFrame) -> Dict[str, float]:
        """
        Ekstrak features untuk satu IP address.
        
        Args:
            df: DataFrame dengan logs untuk satu IP
            
        Returns:
            Dictionary dengan feature values
        """
        features = {}
        
        # 1. Request frequency (per minit jika ada masa)
        if len(df) > 1:
            time_span = (df['timestamp'].max() - df['timestamp'].min()).total_seconds()
            if time_span > 0:
                features['request_frequency'] = len(df) / (time_span / 60)
            else:
                features['request_frequency'] = float(len(df))
        else:
            features['request_frequency'] = 1.0
        
        # 2. Unique endpoints
        features['unique_endpoints'] = float(df['endpoint'].nunique())
        
        # 3. Average response time
        features['avg_response_time'] = df['response_time_ms'].mean()
        
        # 4. Standard deviation response time
        features['std_response_time'] = df['response_time_ms'].std() if len(df) > 1 else 0.0
        
        # 5. Error rate (4xx dan 5xx)
        error_count = len(df[df['status_code'] >= 400])
        features['error_rate'] = error_count / len(df) if len(df) > 0 else 0.0
        
        # 6. Average request size
        features['request_size_avg'] = df['request_size'].mean() if 'request_size' in df.columns else 0.0
        
        # 7. Method diversity (entropy-like measure)
        method_counts = df['http_method'].value_counts()
        features['method_diversity'] = float(len(method_counts))
        
        # 8. Hour of day (dari log terakhir)
        last_timestamp = df['timestamp'].iloc[-1]
        features['hour_of_day'] = float(last_timestamp.hour)
        
        # 9. Is off hours (luar waktu pejabat 9am-6pm)
        hour = last_timestamp.hour
        features['is_off_hours'] = 1.0 if (hour < 9 or hour > 18) else 0.0
        
        # 10. Consecutive errors
        features['consecutive_errors'] = self._count_consecutive_errors(df)
        
        # 11. Failed login ratio
        features['failed_login_ratio'] = self._calculate_failed_login_ratio(df)
        
        if features.get('failed_login_ratio', 0) > 0:
             print(f"[FEATURE DEBUG] IP: {df['ip_address'].iloc[0] if not df.empty else 'N/A'} | Failed Login Ratio: {features['failed_login_ratio']}")
        
        return features
    
    def _count_consecutive_errors(self, df: pd.DataFrame) -> float:
        """
        Kira bilangan error berturut-turut di hujung sequence.
        
        Args:
            df: DataFrame dengan logs
            
        Returns:
            Bilangan consecutive errors
        """
        sorted_df = df.sort_values('timestamp', ascending=False)
        consecutive = 0
        
        for _, row in sorted_df.iterrows():
            if row['status_code'] >= 400:
                consecutive += 1
            else:
                break
        
        return float(consecutive)

    def _calculate_failed_login_ratio(self, df: pd.DataFrame) -> float:
        """
        Kira ratio failed login attempts.
        
        Args:
            df: DataFrame dengan logs
            
        Returns:
            Ratio failed login attempts (0.0 - 1.0)
        """
        # Filter request ke endpoint login/auth
        login_requests = df[df['endpoint'].str.contains('login|auth', case=False, na=False)]
        
        if len(login_requests) == 0:
            return 0.0
            
        # Kira failed login (401/403)
        failed_logins = len(login_requests[login_requests['status_code'].isin([401, 403])])
        
        return failed_logins / len(login_requests)
    
    def get_feature_names(self) -> List[str]:
        """Return senarai nama features."""
        return self.FEATURE_COLUMNS.copy()


# Singleton instance untuk global access
feature_extractor = FeatureExtractor()
