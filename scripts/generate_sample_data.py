# scripts/generate_sample_data.py
# Script untuk generate sample/dummy data untuk training
"""
Sample Data Generator
=====================
Script ini generate dummy logs untuk training dan testing.
Menghasilkan campuran data normal dan anomalous untuk demo.
"""

import sys
import os
import random
import uuid
from datetime import datetime, timedelta
from pathlib import Path

# Add parent directory to path untuk import modules
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.logging.storage import LogEntry, log_storage


def generate_normal_logs(count: int = 100) -> list:
    """
    Generate logs yang mewakili traffic normal.
    
    Args:
        count: Bilangan logs untuk generate
        
    Returns:
        List of LogEntry objects
    """
    # Normal endpoints
    endpoints = [
        "/api/users",
        "/api/users/1",
        "/api/users/2",
        "/api/data",
        "/health",
        "/",
    ]
    
    # Normal methods
    methods = ["GET", "GET", "GET", "POST"]  # GET lebih kerap
    
    # Normal IPs (simulating different users)
    ips = [
        "192.168.1.100",
        "192.168.1.101",
        "192.168.1.102",
        "10.0.0.50",
        "10.0.0.51",
        "172.16.0.10",
    ]
    
    logs = []
    base_time = datetime.now() - timedelta(hours=2)
    
    for i in range(count):
        # Random time dalam 2 jam lepas
        timestamp = base_time + timedelta(seconds=random.randint(0, 7200))
        
        log = LogEntry(
            id=str(uuid.uuid4()),
            ip_address=random.choice(ips),
            endpoint=random.choice(endpoints),
            http_method=random.choice(methods),
            status_code=random.choices([200, 201, 404], weights=[85, 10, 5])[0],
            timestamp=timestamp.isoformat(),
            response_time_ms=random.uniform(20, 200),  # Normal response time
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/120.0.0.0",
            request_size=random.randint(100, 1000)
        )
        logs.append(log)
    
    return logs


def generate_anomalous_logs(count: int = 20) -> list:
    """
    Generate logs yang mewakili anomali/serangan.
    
    Args:
        count: Bilangan anomalous logs
        
    Returns:
        List of LogEntry objects
    """
    logs = []
    base_time = datetime.now() - timedelta(hours=1)
    
    # Jenis anomali
    anomaly_types = [
        "high_frequency",  # Banyak request dalam masa singkat
        "brute_force",     # Banyak 401 errors
        "scanning",        # Akses endpoints tidak biasa
        "slow_response",   # Response time luar biasa
    ]
    
    attacker_ips = ["10.0.0.99", "45.33.32.156", "185.220.101.1"]
    
    for i in range(count):
        anomaly_type = random.choice(anomaly_types)
        
        if anomaly_type == "high_frequency":
            # Banyak requests dalam masa pendek (semua dalam 1 minit)
            timestamp = base_time + timedelta(seconds=random.randint(0, 60))
            log = LogEntry(
                id=str(uuid.uuid4()),
                ip_address=random.choice(attacker_ips),
                endpoint="/api/data",
                http_method="GET",
                status_code=200,
                timestamp=timestamp.isoformat(),
                response_time_ms=random.uniform(10, 50),
                request_size=random.randint(50, 200)
            )
            
        elif anomaly_type == "brute_force":
            # Banyak failed login attempts
            timestamp = base_time + timedelta(seconds=random.randint(0, 300))
            log = LogEntry(
                id=str(uuid.uuid4()),
                ip_address=random.choice(attacker_ips),
                endpoint="/api/login",
                http_method="POST",
                status_code=random.choices([401, 403], weights=[80, 20])[0],
                timestamp=timestamp.isoformat(),
                response_time_ms=random.uniform(30, 100),
                request_size=random.randint(100, 300)
            )
            
        elif anomaly_type == "scanning":
            # Akses endpoints sensitif atau tidak wujud
            suspicious_endpoints = [
                "/api/admin",
                "/api/config",
                "/api/debug",
                "/.env",
                "/wp-admin",
                "/phpMyAdmin",
                "/api/users/9999",
            ]
            timestamp = base_time + timedelta(seconds=random.randint(0, 600))
            log = LogEntry(
                id=str(uuid.uuid4()),
                ip_address=random.choice(attacker_ips),
                endpoint=random.choice(suspicious_endpoints),
                http_method=random.choice(["GET", "POST", "DELETE"]),
                status_code=random.choices([404, 403, 500], weights=[60, 30, 10])[0],
                timestamp=timestamp.isoformat(),
                response_time_ms=random.uniform(50, 150),
                request_size=random.randint(50, 500)
            )
            
        else:  # slow_response
            # Response time sangat lambat (possible DoS)
            timestamp = base_time + timedelta(seconds=random.randint(0, 3600))
            log = LogEntry(
                id=str(uuid.uuid4()),
                ip_address=random.choice(attacker_ips),
                endpoint="/api/data",
                http_method="GET",
                status_code=200,
                timestamp=timestamp.isoformat(),
                response_time_ms=random.uniform(5000, 15000),  # Sangat lambat
                request_size=random.randint(1000, 5000)
            )
        
        logs.append(log)
    
    return logs


def main():
    """Main function untuk generate sample data."""
    print("=" * 50)
    print("🔄 Generating Sample Data for Training")
    print("=" * 50)
    
    # Clear existing logs
    print("\n📝 Clearing existing logs...")
    log_storage.clear_logs()
    
    # Generate normal logs
    print("\n✅ Generating normal traffic logs...")
    normal_logs = generate_normal_logs(count=200)
    for log in normal_logs:
        log_storage.add_log(log)
    print(f"   Generated {len(normal_logs)} normal logs")
    
    # Generate anomalous logs
    print("\n⚠️  Generating anomalous traffic logs...")
    anomalous_logs = generate_anomalous_logs(count=30)
    for log in anomalous_logs:
        log_storage.add_log(log)
    print(f"   Generated {len(anomalous_logs)} anomalous logs")
    
    # Summary
    stats = log_storage.get_statistics()
    print("\n" + "=" * 50)
    print("📊 Summary")
    print("=" * 50)
    print(f"   Total logs: {stats['total_logs']}")
    print(f"   Unique IPs: {stats['unique_ips']}")
    print(f"   Unique endpoints: {stats['unique_endpoints']}")
    print(f"   Avg response time: {stats['avg_response_time_ms']:.2f} ms")
    print("\n✅ Sample data generated successfully!")
    print("   Run: POST /detection/train to train the model")
    print("=" * 50)


if __name__ == "__main__":
    main()
