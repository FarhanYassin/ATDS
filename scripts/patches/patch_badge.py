import os
import glob

directory = 'c:/Users/Paan/APIThreat/frontend/'

files_to_update = [
    'alerts.html',
    'analytics.html',
    'blocked_ips.html',
    'settings.html',
    'telegram_config.html',
    'ml_models.html'
]

badge_html = '                    <span class="nav-badge" id="sidebarThreatCount">0</span>'

script_js = """
        // Update sidebar threat badge with real threat count
        async function updateThreatBadge() {
            try {
                const res = await fetch('/logs/dashboard/stats');
                const data = await res.json();
                const badge = document.getElementById('sidebarThreatCount');
                if (badge) badge.textContent = data.threats_detected || 0;
            } catch (e) { /* silent */ }
        }
        updateThreatBadge();
        setInterval(updateThreatBadge, 5000);
"""

for fname in files_to_update:
    filepath = os.path.join(directory, fname)
    if not os.path.exists(filepath):
        continue
        
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()
        
    # Check if this file has the threat logs nav item
    if '<span>Threat Logs</span>' not in content:
        continue
        
    modified = False
    
    # 1. Add the span if missing
    if 'id="sidebarThreatCount"' not in content:
        content = content.replace(
            '<span>Threat Logs</span>',
            '<span>Threat Logs</span>\n' + badge_html
        )
        modified = True
        
    # 2. Add the script if missing
    if 'updateThreatBadge' not in content:
        insertion = "    <script>\n" + script_js + "    </script>\n</body>"
        content = content.replace("</body>", insertion)
        modified = True
        
    if modified:
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(content)
        print(f"Updated {fname}")
