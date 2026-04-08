
import requests
import time
import random
import sys

BASE_URL = "http://127.0.0.1:8000"

def print_header(msg):
    print("\n" + "="*50)
    print(f"*** {msg}")
    print("="*50)

def generate_normal_traffic(count=30):
    print_header("Step 1: Generating NORMAL traffic...")
    print(f"Sending {count} normal requests to establish baseline...")
    
    endpoints = ["/", "/health", "/docs", "/openapi.json"]
    
    # Generate random IPs to simulate multiple users (needed for training)
    # Model needs at least 10 unique IPs
    ips = [f"192.168.1.{i}" for i in range(10, 25)]
    
    for i in range(count):
        endpoint = random.choice(endpoints)
        ip = random.choice(ips)
        headers = {"X-Forwarded-For": ip}
        
        try:
            resp = requests.get(f"{BASE_URL}{endpoint}", headers=headers)
            print(f"[{i+1}/{count}] GET {endpoint} from {ip} - {resp.status_code}")
        except Exception as e:
            print(f"Error: {e}")
        time.sleep(0.1) # Slight delay

def train_model():
    print_header("Step 2: Training ML Model...")
    try:
        resp = requests.post(f"{BASE_URL}/detection/train")
        if resp.status_code == 200:
            print("*** Model trained successfully!")
            print(resp.json())
        else:
            print(f"*** Training failed: {resp.status_code} - {resp.text}")
    except Exception as e:
        print(f"*** Error calling train endpoint: {e}")

def trigger_scanning_attack():
    print_header("Step 3: Simulating SCANNING ATTACK (Anomalies)...")
    print("Sending consecutive 404 requests to trigger 'SCANNING_ATTACK'...")
    
    # Random non-existent endpoints
    suspicious_paths = [
        "/admin.php", "/wp-login.php", "/.env", "/backup.sql", 
        "/api/v1/secret", "/shell", "/cmd.exe", "/etc/passwd"
    ]
    
    for i, path in enumerate(suspicious_paths):
        try:
            resp = requests.get(f"{BASE_URL}{path}")
            print(f"[{i+1}/{len(suspicious_paths)}] GET {path} - {resp.status_code}")
            
            # Check if alert simulated
            if resp.status_code == 404:
                print("   -> 404 Not Found (Contributing to Error Rate)")
        except Exception as e:
            print(f"Error: {e}")
        time.sleep(0.2)

def trigger_unauthorized_access():
    print_header("Step 4: Simulating UNAUTHORIZED ACCESS...")
    
    # Assuming these endpoints exist and are protected
    # Note: If they don't exist, they might return 404. 
    # Let's try to hit an endpoint that requires auth if we know one, 
    # or just rely on the detector logic for 401s if the app returns them.
    # Based on routers/auth.py, /api/auth/me requires auth.
    
    target = "/api/auth/me"
    print(f"Accessing protected endpoint {target} without token...")
    
    try:
        resp = requests.get(f"{BASE_URL}{target}")
        print(f"GET {target} - {resp.status_code}")
        if resp.status_code == 401:
            print("   -> 401 Unauthorized (Should trigger UNAUTHORIZED_ACCESS_ATTEMPT)")
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    print("Starting Anomaly Simulation Script...")
    
    # 1. Normal Traffic (to ensure model has data)
    generate_normal_traffic(30)
    
    # 2. Train Model (Crucial because previous model was deleted/invalidated)
    train_model()
    
    # 3. Trigger Anomalies
    trigger_scanning_attack()
    trigger_unauthorized_access()
    
    print_header("Simulation Complete!")
    print("Check the Dashboard or Threat Logs to see the detected anomalies.")
