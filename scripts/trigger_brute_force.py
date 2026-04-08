import requests
import time
import random

BASE_URL = "http://127.0.0.1:8000"

def trigger_brute_force():
    print("Triggering Brute Force Attempt...")
    ip = f"192.168.1.{random.randint(50, 200)}"
    headers = {"X-Forwarded-For": ip}
    
    # 1. First, make some normal requests to establish baseline (if needed) but our model is already trained hopefully.
    # Actually, detector needs model loaded.
    
    # Check if model loaded
    try:
        resp = requests.get(f"{BASE_URL}/detection/status")
        print(f"Model Status: {resp.json().get('model_loaded')}")
    except Exception as e:
        print(f"Server not reachable: {e}")
        return

    # 2. Simulate Brute Force: High failure rate on login
    endpoints = ["/api/login", "/auth/token", "/admin/login"]
    
    for i in range(20):
        endpoint = random.choice(endpoints)
        try:
            # Send 401 Unauthorized by using bad credentials (simulated)
            # In real app we hit endpoint, but here we just need to log it. 
            # The logging middleware logs status code. 
            # We need the backend to return 401. 
            # Since we don't have actual auth logic, the backend probably returns 404 or 200.
            # Wait, logging middleware captures response status_code.
            # If backend returns 404, detector sees 404.
            # Detector logic: if failed_login_ratio > 0.3 -> BRUTE_FORCE
            # failed_login_ratio is calculated from feature extractor.
            
            # To force a specific status code for testing, maybe we can use a mock endpoint or just rely on 404s being errors?
            # Feature extractor counts 401, 403 as failed logins.
            # If we can't easily generate 401s, we might struggle to trigger "BRUTE_FORCE" specifically unless we have an auth endpoint.
            # Let's check main.py or routers for an endpoint that returns 401.
            
            resp = requests.post(f"{BASE_URL}{endpoint}", headers=headers, json={"username": "admin", "password": "wrong"})
            print(f"Request {i+1}: {resp.status_code}")
        except Exception as e:
            print(f"Error: {e}")
        time.sleep(0.05)

if __name__ == "__main__":
    trigger_brute_force()
