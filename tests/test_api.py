# tests/test_api.py
# Basic API tests
"""
API Tests
=========
Unit tests untuk API endpoints.
Menggunakan pytest dan httpx untuk testing.
"""

import pytest
from fastapi.testclient import TestClient
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.main import app


client = TestClient(app)


class TestHealthEndpoints:
    """Tests untuk health check endpoints."""
    
    def test_health_check(self):
        """Test basic health check."""
        response = client.get("/health")
        assert response.status_code == 200
        
        data = response.json()
        assert data["status"] == "healthy"
        assert "app_name" in data
        assert "timestamp" in data
    
    def test_detailed_health_check(self):
        """Test detailed health check."""
        response = client.get("/health/detailed")
        assert response.status_code == 200
        
        data = response.json()
        assert "detection_stats" in data
        assert "configuration" in data


class TestRootEndpoints:
    """Tests untuk root endpoints."""
    
    def test_root(self):
        """Test root endpoint."""
        response = client.get("/")
        assert response.status_code == 200
        
        data = response.json()
        assert "message" in data
        assert "version" in data


class TestLogEndpoints:
    """Tests untuk log endpoints."""
    
    def test_get_logs(self):
        """Test get logs endpoint."""
        response = client.get("/logs")
        assert response.status_code == 200
        
        data = response.json()
        assert "total" in data
        assert "logs" in data
        assert isinstance(data["logs"], list)
    
    def test_get_logs_with_limit(self):
        """Test get logs with limit parameter."""
        response = client.get("/logs?limit=10")
        assert response.status_code == 200
        
        data = response.json()
        assert len(data["logs"]) <= 10
    
    def test_get_log_statistics(self):
        """Test log statistics endpoint."""
        response = client.get("/logs/stats")
        assert response.status_code == 200
        
        data = response.json()
        assert "total_logs" in data
        assert "unique_ips" in data
        assert "avg_response_time_ms" in data


class TestDetectionEndpoints:
    """Tests untuk detection endpoints."""
    
    def test_detection_status(self):
        """Test detection status endpoint."""
        response = client.get("/detection/status")
        assert response.status_code == 200
        
        data = response.json()
        assert "model_loaded" in data
        assert "detection_enabled" in data
    
    def test_manual_detection_without_model(self):
        """Test manual detection tanpa model trained."""
        response = client.post("/detection/detect", json={
            "ip_address": "192.168.1.100",
            "endpoint": "/api/test",
            "http_method": "GET",
            "status_code": 200,
            "response_time_ms": 50.0
        })
        
        # Boleh jadi 400 (no model) atau 200 (if model exists)
        assert response.status_code in [200, 400]


class TestSampleEndpoints:
    """Tests untuk sample API endpoints."""
    
    def test_get_users(self):
        """Test get users endpoint."""
        response = client.get("/api/users")
        assert response.status_code == 200
        
        data = response.json()
        assert "users" in data
        assert len(data["users"]) > 0
    
    def test_get_user_by_id(self):
        """Test get user by ID."""
        response = client.get("/api/users/1")
        assert response.status_code == 200
        
        data = response.json()
        assert data["id"] == 1
    
    def test_get_user_not_found(self):
        """Test get user yang tidak wujud."""
        response = client.get("/api/users/999")
        assert response.status_code == 404
    
    def test_login_success(self):
        """Test successful login."""
        response = client.post("/api/login", json={
            "username": "admin",
            "password": "password123"
        })
        assert response.status_code == 200
        
        data = response.json()
        assert data["status"] == "success"
        assert "token" in data
    
    def test_login_failure(self):
        """Test failed login."""
        response = client.post("/api/login", json={
            "username": "admin",
            "password": "wrong_password"
        })
        assert response.status_code == 401
    
    def test_admin_forbidden(self):
        """Test admin endpoint returns forbidden."""
        response = client.get("/api/admin")
        assert response.status_code == 403


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
