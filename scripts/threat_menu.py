
import requests
import time
import random
import string
import sys
import threading
import os

BASE_URL = "http://127.0.0.1:8000"

# ── ANSI Colors & Styles ──────────────────────────────────────
BOLD      = "\033[1m"
DIM       = "\033[2m"
ITALIC    = "\033[3m"
RESET     = "\033[0m"
# Colors
RED       = "\033[91m"
GREEN     = "\033[92m"
YELLOW    = "\033[93m"
BLUE      = "\033[94m"
MAGENTA   = "\033[95m"
CYAN      = "\033[96m"
WHITE     = "\033[97m"
GRAY      = "\033[90m"
# Backgrounds
BG_RED    = "\033[41m"
BG_GREEN  = "\033[42m"
BG_YELLOW = "\033[43m"
BG_BLUE   = "\033[44m"
BG_CYAN   = "\033[46m"

# ── Box Drawing Characters ────────────────────────────────────
TL = "\u250c"  # top-left
TR = "\u2510"  # top-right
BL = "\u2514"  # bottom-left
BR = "\u2518"  # bottom-right
H  = "\u2500"  # horizontal
V  = "\u2502"  # vertical
T  = "\u252c"  # top tee
B  = "\u2534"  # bottom tee
ML = "\u251c"  # mid-left
MR = "\u2524"  # mid-right

WIDTH = 56

def clear_screen():
    os.system('cls' if os.name == 'nt' else 'clear')

def box_top():
    return f"{CYAN}{TL}{H * WIDTH}{TR}{RESET}"

def box_bot():
    return f"{CYAN}{BL}{H * WIDTH}{BR}{RESET}"

def box_mid():
    return f"{CYAN}{ML}{H * WIDTH}{MR}{RESET}"

def box_line(text, align="left"):
    # Strip ANSI for length calc
    import re
    clean = re.sub(r'\033\[[0-9;]*m', '', text)
    pad = WIDTH - len(clean)
    if align == "center":
        left_pad = pad // 2
        right_pad = pad - left_pad
        return f"{CYAN}{V}{RESET}{' ' * left_pad}{text}{' ' * right_pad}{CYAN}{V}{RESET}"
    else:
        return f"{CYAN}{V}{RESET} {text}{' ' * (pad - 1)}{CYAN}{V}{RESET}"

def box_empty():
    return box_line("")

def progress_bar(current, total, width=30, label="Progress"):
    """Animated progress bar."""
    pct = current / total
    filled = int(width * pct)
    bar = f"{GREEN}{'#' * filled}{GRAY}{'.' * (width - filled)}{RESET}"
    sys.stdout.write(f"\r  {GRAY}{label}{RESET} [{bar}] {WHITE}{current}/{total}{RESET}  ")
    sys.stdout.flush()

def print_status(msg, status="info"):
    icons = {
        "info":    f"{BLUE}[i]{RESET}",
        "ok":      f"{GREEN}[+]{RESET}",
        "warn":    f"{YELLOW}[!]{RESET}",
        "error":   f"{RED}[x]{RESET}",
        "attack":  f"{RED}[>]{RESET}",
        "send":    f"{MAGENTA}[~]{RESET}",
    }
    icon = icons.get(status, icons["info"])
    print(f"  {icon} {msg}")

def print_result(endpoint, status_code, index=None, total=None):
    """Pretty-print a single request result."""
    # Color by status code
    if status_code < 300:
        sc_color = GREEN
    elif status_code < 400:
        sc_color = YELLOW
    elif status_code < 500:
        sc_color = RED
    else:
        sc_color = f"{BOLD}{RED}"

    idx_str = ""
    if index is not None and total is not None:
        idx_str = f"{GRAY}[{index:>3}/{total}]{RESET} "

    print(f"  {idx_str}{DIM}{GRAY}>>>{RESET} {WHITE}{endpoint:<30}{RESET} {sc_color}{status_code}{RESET}")

def generate_random_string(length=8):
    return ''.join(random.choices(string.ascii_letters + string.digits, k=length))

# ── Consistent Attack IP ──────────────────────────────────────
# Use the same fake IP for all attacks. If it gets blocked, generate a new one.
ATTACK_IP = "10.13.37.100"

def _generate_new_ip():
    """Generate a random fake IP (avoids localhost and private ranges)."""
    return f"{random.randint(11, 250)}.{random.randint(1, 254)}.{random.randint(1, 254)}.{random.randint(1, 254)}"

def _get_blocked_ips():
    """Fetch the list of currently blocked IPs from the API."""
    try:
        resp = requests.get(f"{BASE_URL}/api/blocked-ips", timeout=3)
        if resp.status_code == 200:
            data = resp.json()
            return [entry["ip_address"] for entry in data.get("blocked_ips", [])]
    except:
        pass
    return []

def get_attack_ip():
    """Return the current attack IP. If it's blocked, generate a new one."""
    global ATTACK_IP
    blocked = _get_blocked_ips()
    if ATTACK_IP in blocked:
        old_ip = ATTACK_IP
        # Keep generating until we find one that's not blocked
        for _ in range(50):  # safety limit
            ATTACK_IP = _generate_new_ip()
            if ATTACK_IP not in blocked:
                break
        print_status(f"IP {old_ip} is blocked! Switched to {YELLOW}{ATTACK_IP}{RESET}", "warn")
    return ATTACK_IP


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
#   ATTACK MODULES
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

def attack_brute_force_login():
    total = 6
    print()
    print(box_top())
    print(box_line(f"{RED}{BOLD}  BRUTE FORCE LOGIN ATTACK{RESET}"))
    print(box_line(f"{GRAY}  Target : {WHITE}/api/auth/login{RESET}"))
    print(box_line(f"{GRAY}  Payloads: {WHITE}{total} failed login attempts{RESET}"))
    print(box_bot())
    print()

    target = f"{BASE_URL}/api/auth/login"
    attack_ip = get_attack_ip()
    headers = {"X-Forwarded-For": attack_ip}

    for i in range(total):
        try:
            payload = {
                "email": f"hacker_{i}@example.com",
                "password": "wrongpassword123"
            }
            resp = requests.post(target, json=payload, headers=headers)
            print_result("/api/auth/login", resp.status_code, i + 1, total)
            time.sleep(0.1)
        except Exception as e:
            print_status(f"Connection error: {e}", "error")

    print()
    print_status(f"Attack complete  |  {YELLOW}Expected: BRUTE_FORCE_ATTEMPT{RESET}", "ok")


def attack_high_frequency():
    total = 20
    print()
    print(box_top())
    print(box_line(f"{YELLOW}{BOLD}  HIGH FREQUENCY API ABUSE{RESET}"))
    print(box_line(f"{GRAY}  Target : {WHITE}/ (root){RESET}"))
    print(box_line(f"{GRAY}  Method : {WHITE}{total} threaded requests{RESET}"))
    print(box_bot())
    print()

    start_time = time.time()
    count = [0]
    lock = threading.Lock()
    attack_ip = get_attack_ip()
    headers = {"X-Forwarded-For": attack_ip}

    def send_request():
        try:
            requests.get(f"{BASE_URL}/", headers=headers)
            with lock:
                count[0] += 1
        except:
            pass

    threads = []
    for i in range(total):
        t = threading.Thread(target=send_request)
        threads.append(t)
        t.start()
        # Update progress bar
        if i % 5 == 0:
            progress_bar(i, total, label="Flooding ")
    
    progress_bar(total, total, label="Flooding ")

    for t in threads:
        t.join()

    duration = time.time() - start_time
    print()
    print()
    print_status(f"Sent {GREEN}{count[0]}{RESET} requests in {CYAN}{duration:.2f}s{RESET}", "ok")
    print_status(f"Rate: {YELLOW}{count[0]/duration:.0f} req/s{RESET}  |  Expected: API_ABUSE_HIGH_FREQUENCY", "info")


def attack_scanning():
    # Use neutral paths that trigger ML behavioral detection (many unique 404s)
    # Avoid paths like /.env or /etc/passwd that trigger Layer 1 pattern rules
    targets = [
        "/admin.php", "/wp-login.php", "/backup.sql",
        "/api/v1/secret", "/shell.php", "/phpmyadmin",
    ]
    total = len(targets)

    print()
    print(box_top())
    print(box_line(f"{MAGENTA}{BOLD}  SCANNING ATTACK{RESET}"))
    print(box_line(f"{GRAY}  Method : {WHITE}Probe sensitive file paths{RESET}"))
    print(box_line(f"{GRAY}  Targets: {WHITE}{total} known paths{RESET}"))
    print(box_bot())
    print()
    
    attack_ip = get_attack_ip()
    headers = {"X-Forwarded-For": attack_ip}

    for i, target in enumerate(targets):
        try:
            resp = requests.get(f"{BASE_URL}{target}", headers=headers)
            print_result(target, resp.status_code, i + 1, total)
            time.sleep(0.1)
        except:
            print_status(f"Failed: {target}", "error")

    print()
    print_status(f"Scan complete  |  {YELLOW}Expected: SCANNING_ATTACK{RESET}", "ok")


def attack_unauthorized_access():
    protected = [
        "/api/auth/me",
        "/api/auth/verify",
        "/api/auth/me",        
        "/api/auth/verify",
        "/api/auth/me",
        "/api/auth/verify",
    ]

    print()
    print(box_top())
    print(box_line(f"{CYAN}{BOLD}  UNAUTHORIZED ACCESS ATTEMPT{RESET}"))
    print(box_line(f"{GRAY}  Method : {WHITE}Access without auth token{RESET}"))
    print(box_line(f"{GRAY}  Targets: {WHITE}{len(protected)} protected endpoints{RESET}"))
    print(box_bot())
    print()
    
    attack_ip = get_attack_ip()
    headers = {"X-Forwarded-For": attack_ip}

    for endpoint in protected:
        try:
            resp = requests.get(f"{BASE_URL}{endpoint}", headers=headers)
            # Show lock icon for 401
            if resp.status_code == 401:
                print(f"  {RED}[LOCKED]{RESET}  {WHITE}{endpoint:<30}{RESET} {RED}{resp.status_code}{RESET}")
            else:
                print_result(endpoint, resp.status_code)
        except:
            print_status(f"Failed: {endpoint}", "error")

    print()
    print_status(f"Access attempts complete  |  {YELLOW}Expected: UNAUTHORIZED_ACCESS{RESET}", "ok")


def generate_normal_traffic(count=30):
    print()
    print(box_top())
    print(box_line(f"{GREEN}{BOLD}  GENERATE NORMAL TRAFFIC{RESET}"))
    print(box_line(f"{GRAY}  Requests: {WHITE}{count} valid requests{RESET}"))
    print(box_line(f"{GRAY}  IPs     : {WHITE}15 simulated users{RESET}"))
    print(box_bot())
    print()

    endpoints = [
        "/", "/health",
        "/api/users", "/api/users/1", "/api/users/2",
        "/api/data", "/api",
    ]
    ips = [f"192.168.1.{i}" for i in range(10, 25)]

    for i in range(count):
        try:
            endpoint = random.choice(endpoints)
            ip = random.choice(ips)
            headers = {
                "X-Forwarded-For": ip,
                "X-Internal-Test": "1",   # Mark as internal — logged but skip detection
            }
            requests.get(f"{BASE_URL}{endpoint}", headers=headers)
            progress_bar(i + 1, count, label="Traffic  ")
            time.sleep(0.1)
        except:
            pass

    print()
    print()
    print_status("Normal traffic generated successfully", "ok")

    # Auto-train
    print()
    print_status("Triggering model training...", "send")
    try:
        resp = requests.post(f"{BASE_URL}/detection/train")
        if resp.status_code == 200:
            print_status(f"{GREEN}Model trained successfully!{RESET}", "ok")
        else:
            print_status(f"Training failed: {resp.text[:80]}", "error")
    except Exception as e:
        print_status(f"Could not train model: {e}", "warn")


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
#   PAYLOAD-BASED ATTACKS (Rule-based detection)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

def attack_sql_injection():
    payloads = [
        "/api/users?id=1' OR 1=1 --",
        "/api/users?id=1; DROP TABLE users --",
        "/api/search?q=admin' UNION SELECT * FROM users --",
        "/api/data?filter=1; DELETE FROM logs --",
        "/api/users?name=test' AND 1=1 --",
        "/api/search?q=' UNION ALL SELECT NULL,@@version --",
    ]

    print()
    print(box_top())
    print(box_line(f"{RED}{BOLD}  SQL INJECTION ATTACK{RESET}"))
    print(box_line(f"{GRAY}  Method : {WHITE}Malicious SQL in query params{RESET}"))
    print(box_line(f"{GRAY}  Payloads: {WHITE}{len(payloads)} injection strings{RESET}"))
    print(box_bot())
    print()
    
    attack_ip = get_attack_ip()
    headers = {"X-Forwarded-For": attack_ip}

    for i, payload in enumerate(payloads):
        try:
            resp = requests.get(f"{BASE_URL}{payload}", headers=headers)
            print_result(payload[:40], resp.status_code, i + 1, len(payloads))
            time.sleep(0.2)
        except Exception as e:
            print_status(f"Error: {e}", "error")

    print()
    print_status(f"Attack complete  |  {YELLOW}Expected: SQL_INJECTION{RESET}", "ok")


def attack_xss():
    payloads = [
        "/api/search?q=<script>alert('XSS')</script>",
        "/api/comment?text=<img src=x onerror=alert('hack')>",
        "/api/profile?name=<svg onload=alert(document.cookie)>",
        "/api/search?q=javascript:alert(1)",
        "/api/data?input=<iframe src='http://evil.com'>",
        "/api/message?body=<script>document.write('pwned')</script>",
    ]

    print()
    print(box_top())
    print(box_line(f"{YELLOW}{BOLD}  CROSS-SITE SCRIPTING (XSS) ATTACK{RESET}"))
    print(box_line(f"{GRAY}  Method : {WHITE}Script injection via params{RESET}"))
    print(box_line(f"{GRAY}  Payloads: {WHITE}{len(payloads)} XSS vectors{RESET}"))
    print(box_bot())
    print()
    
    attack_ip = get_attack_ip()
    headers = {"X-Forwarded-For": attack_ip}

    for i, payload in enumerate(payloads):
        try:
            resp = requests.get(f"{BASE_URL}{payload}", headers=headers)
            print_result(payload[:40], resp.status_code, i + 1, len(payloads))
            time.sleep(0.2)
        except Exception as e:
            print_status(f"Error: {e}", "error")

    print()
    print_status(f"Attack complete  |  {YELLOW}Expected: XSS_ATTACK{RESET}", "ok")


def attack_path_traversal():
    payloads = [
        "/api/files?path=../../../etc/passwd",
        "/api/download?file=..\\..\\windows\\system32\\config\\sam",
        "/api/read?doc=%2e%2e%2f%2e%2e%2fetc/shadow",
        "/api/view?page=....//....//etc/passwd",
        "/api/files?name=../../../proc/self/environ",
        "/static/../../../.env",
    ]

    print()
    print(box_top())
    print(box_line(f"{MAGENTA}{BOLD}  PATH TRAVERSAL ATTACK{RESET}"))
    print(box_line(f"{GRAY}  Method : {WHITE}Directory traversal via ../{RESET}"))
    print(box_line(f"{GRAY}  Payloads: {WHITE}{len(payloads)} traversal strings{RESET}"))
    print(box_bot())
    print()
    
    attack_ip = get_attack_ip()
    headers = {"X-Forwarded-For": attack_ip}

    for i, payload in enumerate(payloads):
        try:
            resp = requests.get(f"{BASE_URL}{payload}", headers=headers)
            print_result(payload[:40], resp.status_code, i + 1, len(payloads))
            time.sleep(0.2)
        except Exception as e:
            print_status(f"Error: {e}", "error")

    print()
    print_status(f"Attack complete  |  {YELLOW}Expected: PATH_TRAVERSAL{RESET}", "ok")


def attack_command_injection():
    payloads = [
        "/api/ping?host=127.0.0.1; cat /etc/passwd",
        "/api/exec?cmd=test && rm -rf /",
        "/api/system?input=test | whoami",
        "/api/run?command=$(cat /etc/shadow)",
        "/api/lookup?domain=test; ls -la /",
        "/api/check?target=127.0.0.1 & ping -n 10 evil.com",
    ]

    print()
    print(box_top())
    print(box_line(f"{BLUE}{BOLD}  COMMAND INJECTION ATTACK{RESET}"))
    print(box_line(f"{GRAY}  Method : {WHITE}OS command injection via params{RESET}"))
    print(box_line(f"{GRAY}  Payloads: {WHITE}{len(payloads)} injection strings{RESET}"))
    print(box_bot())
    print()
    
    attack_ip = get_attack_ip()
    headers = {"X-Forwarded-For": attack_ip}

    for i, payload in enumerate(payloads):
        try:
            resp = requests.get(f"{BASE_URL}{payload}", headers=headers)
            print_result(payload[:40], resp.status_code, i + 1, len(payloads))
            time.sleep(0.2)
        except Exception as e:
            print_status(f"Error: {e}", "error")

    print()
    print_status(f"Attack complete  |  {YELLOW}Expected: COMMAND_INJECTION{RESET}", "ok")


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
#   MENU SYSTEM
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

def show_banner():
    banner = f"""
{CYAN}{BOLD}
     ___   ____  ____   ______  __                    __  
    /   | / __ \\/  _/  /_  __/ / /_   _____ ___  ____/ /_ 
   / /| |/ /_/ / / /    / /   / __ \\ / ___// _ \\/ __  / __/
  / ___ / ____/_/ /    / /   / / / // /   /  __/ /_/ / /_  
 /_/  |_\\/_/  /___/   /_/   /_/ /_//_/    \\___/\\__,_/\\__/  
{RESET}
{GRAY}  Real-Time API Threat Detection System  -  Simulation Tool{RESET}
{GRAY}  Target: {WHITE}{BASE_URL}{RESET}
"""
    print(banner)


def show_menu():
    # Check server status
    server_ok = False
    try:
        r = requests.get(f"{BASE_URL}/health", timeout=2)
        server_ok = r.status_code == 200
    except:
        pass

    # Check model status
    model_ok = False
    try:
        r = requests.get(f"{BASE_URL}/detection/status", timeout=2)
        if r.status_code == 200:
            model_ok = r.json().get("model_loaded", False)
    except:
        pass

    status_server = f"{GREEN}Online{RESET}" if server_ok else f"{RED}Offline{RESET}"
    status_model  = f"{GREEN}Loaded{RESET}" if model_ok else f"{YELLOW}Not Loaded{RESET}"

    print(box_top())
    print(box_line(f"{WHITE}{BOLD}  BEHAVIORAL ATTACKS{RESET}"))
    print(box_mid())
    print(box_line(f""))
    print(box_line(f"  {RED}1{RESET}  {H}{H} {WHITE}Brute Force Login         {GRAY}6 failed login{RESET}"))
    print(box_line(f"  {YELLOW}2{RESET}  {H}{H} {WHITE}High Frequency Abuse      {GRAY}20 rapid requests{RESET}"))
    print(box_line(f"  {MAGENTA}3{RESET}  {H}{H} {WHITE}Scanning Attack           {GRAY}6 sensitive paths{RESET}"))
    print(box_line(f"  {CYAN}4{RESET}  {H}{H} {WHITE}Unauthorized Access        {GRAY}6 protected endpoints{RESET}"))
    print(box_line(f""))
    print(box_mid())
    print(box_line(f"{WHITE}{BOLD}  PAYLOAD ATTACKS{RESET}"))
    print(box_mid())
    print(box_line(f""))
    print(box_line(f"  {RED}5{RESET}  {H}{H} {WHITE}SQL Injection             {GRAY}6 injection payloads{RESET}"))
    print(box_line(f"  {YELLOW}6{RESET}  {H}{H} {WHITE}XSS (Cross-Site Script)   {GRAY}6 XSS vectors{RESET}"))
    print(box_line(f"  {MAGENTA}7{RESET}  {H}{H} {WHITE}Path Traversal            {GRAY}6 traversal strings{RESET}"))
    print(box_line(f"  {BLUE}8{RESET}  {H}{H} {WHITE}Command Injection         {GRAY}6 OS commands{RESET}"))
    print(box_line(f""))
    print(box_mid())
    print(box_line(f"{WHITE}{BOLD}  UTILITIES{RESET}"))
    print(box_mid())
    print(box_line(f""))
    print(box_line(f"  {GREEN}9{RESET}  {H}{H} {WHITE}Generate Normal Traffic    {GRAY}Train model{RESET}"))
    ##print(box_line(f"  {BLUE}A{RESET}  {H}{H} {WHITE}Run ALL Simulations       {GRAY}Full test suite{RESET}"))
    print(box_line(f""))
    print(box_mid())
    print(box_line(f"  {GRAY}Server: {status_server}   {GRAY}Model: {status_model}   {GRAY}IP: {WHITE}{ATTACK_IP}{RESET}"))
    print(box_mid())
    print(box_line(f"  {DIM}0  {H}{H} Exit{RESET}"))
    print(box_bot())


def run_all():
    steps = [
        ("Normal Traffic + Training", lambda: generate_normal_traffic(count=30)),
        ("Brute Force Login",         attack_brute_force_login),
        ("High Frequency Abuse",      attack_high_frequency),
        ("Scanning Attack",           attack_scanning),
        ("SQL Injection",             attack_sql_injection),
        ("XSS Attack",                attack_xss),
        ("Path Traversal",            attack_path_traversal),
        ("Command Injection",         attack_command_injection),
    ]

    print()
    print(box_top())
    print(box_line(f"{BLUE}{BOLD}  FULL SIMULATION SUITE{RESET}"))
    print(box_line(f"{GRAY}  Running {WHITE}{len(steps)}{GRAY} attack modules sequentially{RESET}"))
    print(box_bot())

    for i, (name, func) in enumerate(steps):
        print()
        print(f"  {CYAN}[{i+1}/{len(steps)}]{RESET} {WHITE}{name}{RESET}")
        print(f"  {GRAY}{H * 40}{RESET}")
        func()
        if i < len(steps) - 1:
            time.sleep(1)

    print()
    print(box_top())
    print(box_line(f"{GREEN}{BOLD}  ALL SIMULATIONS COMPLETE{RESET}"))
    print(box_line(f"{GRAY}  Check Dashboard or Threat Logs for results{RESET}"))
    print(box_bot())


def main():
    try:
        import requests
    except ImportError:
        print("Please install requests: pip install requests")
        return

    clear_screen()
    show_banner()

    while True:
        show_menu()
        choice = input(f"\n  {CYAN}{BOLD}>{RESET} Select option {GRAY}(0-9, A):{RESET} ").strip().upper()

        if choice == '1':
            attack_brute_force_login()
        elif choice == '2':
            attack_high_frequency()
        elif choice == '3':
            attack_scanning()
        elif choice == '4':
            attack_unauthorized_access()
        elif choice == '5':
            attack_sql_injection()
        elif choice == '6':
            attack_xss()
        elif choice == '7':
            attack_path_traversal()
        elif choice == '8':
            attack_command_injection()
        elif choice == '9':
            generate_normal_traffic(count=50)
        elif choice == 'A':
            run_all()
        elif choice == '0':
            print(f"\n  {GRAY}Goodbye!{RESET}\n")
            break
        else:
            print(f"\n  {RED}Invalid choice. Try again.{RESET}")
            continue

        input(f"\n  {DIM}Press Enter to continue...{RESET}")
        clear_screen()
        show_banner()


if __name__ == "__main__":
    main()

