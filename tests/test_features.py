
import requests
import time
import random
import string
import sys

BASE_URL = "http://127.0.0.1:8000"

def print_header(msg):
    print("\n" + "="*60)
    print(f"🚀 {msg}")
    print("="*60)

def generate_random_string(length=8):
    return ''.join(random.choices(string.ascii_letters + string.digits, k=length))

def test_brute_force_high_frequency():
    print_header("Step 1: Testing 'request_count_per_minute' (High Frequency)")
    print("Sending 70 requests in ~5 seconds to trigger request frequency anomaly...")
    
    # Send fast requests
    start_time = time.time()
    for i in range(70):
        try:
            requests.get(f"{BASE_URL}/")
        except:
            pass
        if i % 10 == 0:
            print(f"Sent {i} requests...")
    
    duration = time.time() - start_time
    print(f"✅ Sent 70 requests in {duration:.2f} seconds.")
    print("Expected: Anomaly detected with type 'API_ABUSE_HIGH_FREQUENCY'")

def test_failed_login_ratio():
    print_header("Step 2: Testing 'failed_login_ratio' (Brute Force Login)")
    print("Sending 10 failed login attempts...")
    
    target = "/api/auth/login"
    
    for i in range(10):
        try:
            # Simulate failed login with bad credentials
            payload = {
                "email": f"hacker_{i}@example.com",
                "password": "wrongpassword"
            }
            resp = requests.post(target, json=payload)
            print(f"[{i+1}/10] POST {target} - {resp.status_code}")
        except Exception as e:
            print(f"Error: {e}")
            
    print("✅ Finished login attempts.")
    print("Expected: Anomaly detected with type 'BRUTE_FORCE_ATTEMPT'")

def test_unusual_endpoints():
    print_header("Step 3: Testing 'endpoint_frequency' (Unusual Endpoints)")
    # Note: 'endpoint_frequency' isn't explicitly a single feature in our list but 
    # 'unique_endpoints' and general anomaly detection covers this.
    # Accessing many DIFFERENT rare endpoints triggers 'unique_endpoints' anomalies or 'SCANNING_ATTACK'.
    
    print("Accessing 10 DIFFERENT random endpoints...")
    
    for i in range(10):
        random_endpoint = f"/random/{generate_random_string()}"
        try:
            resp = requests.get(f"{BASE_URL}{random_endpoint}")
            print(f"[{i+1}/10] GET {random_endpoint} - {resp.status_code}")
        except:
            pass
            
    print("✅ Finished accessing random endpoints.")
    print("Expected: Anomaly detected (SCANNING_ATTACK or ABNORMAL_BEHAVIOR)")

def test_scanning_attack():
    print_header("Step 4: Testing 'unique_endpoint_count' (Scanning)")
    print("Already covered partially by Step 3, but let's try strict 404 scanning...")
    
    suspicious_files = ["/admin.php", "/config.xml", "/id_rsa", "/backup.zip", "/users.db"]
    
    for path in suspicious_files:
        try:
            requests.get(f"{BASE_URL}{path}")
            print(f"GET {path}")
        except:
            pass
            
    print("✅ Scan complete.")

def test_heavy_attack():
    print_header("Step 5: Testing 'response_time' (Heavy Attack Logic)")
    # Note: We can't easily force the server to be slow from the client side without a specific endpoint that sleeps.
    # However, if we flood it, it might naturally slow down.
    # This test is harder to simulate without a 'sleep' endpoint in the backend.
    
    print("Skipping explicit response time test as we cannot easily force server latency from client.")
    print("To test this, we would need an endpoint like /test/sleep")

if __name__ == "__main__":
    print("Starting Comprehensive Feature Test...")
    
    # Ensure dependencies
    try:
        import requests
    except ImportError:
        print("Please install requests: pip install requests")
        sys.exit(1)
        
    test_brute_force_high_frequency()
    time.sleep(2)
    test_failed_login_ratio()
    time.sleep(2)
    test_unusual_endpoints()
    time.sleep(2)
    test_scanning_attack()
    
    print_header("Test Cycle Complete")
    print("Please check the Dashboard to verify detection results.")
