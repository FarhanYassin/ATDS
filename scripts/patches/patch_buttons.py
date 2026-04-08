# -*- coding: utf-8 -*-
import os

directory = 'c:/Users/Paan/APIThreat/frontend/'

files_to_update = [
    'alerts.html',
    'blocked_ips.html',
    'dashboard.html',
    'threat_logs.html'
]

# Specifically target the exact hardcoded button styles seen for "Block IP"

replacements = [
    # blocked_ips.html main form button
    (
        '''                        <button type="submit"\n                            style="padding: 10px 20px; border-radius: 6px; background: var(--danger); color: white; border: none; font-weight: 500; cursor: pointer; transition: opacity 0.2s;"\n                            onmouseover="this.style.opacity=0.8" onmouseout="this.style.opacity=1">\n                            Block IP\n                        </button>''',
        '''                        <button type="submit" class="btn-danger">\n                            Block IP\n                        </button>'''
    ),
    # alert modals for "Block IP" action confirmation
    (
        '''                    <button onclick="confirmBlockIP()" id="confirmBlockBtn"\n                        style="background: var(--danger); border: 1px solid var(--danger); color: white; padding: 8px 16px; border-radius: 6px; cursor: pointer; transition: all 0.2s; font-size: 14px; font-weight: 500;"\n                        onmouseover="this.style.background='#dc2626'; this.style.borderColor='#dc2626';"\n                        onmouseout="this.style.background='var(--danger)'; this.style.borderColor='var(--danger)';">Block\n                        IP</button>''',
        '''                    <button onclick="confirmBlockIP()" id="confirmBlockBtn" class="btn-danger" style="padding: 8px 16px; font-size: 14px;">Block IP</button>'''
    ),
    # unblock modal action confirmation
    (
        '''                <button id="confirm-unblock-btn" style="padding: 8px 16px; border-radius: 6px; background: var(--danger); color: white; border: none; cursor: pointer; font-weight: 500; transition: opacity 0.2s;" onmouseover="this.style.opacity=0.8" onmouseout="this.style.opacity=1">\n                    Unblock IP\n                </button>''',
        '''                <button id="confirm-unblock-btn" class="btn-danger" style="padding: 8px 16px; font-size: 14px;">\n                    Unblock IP\n                </button>'''
    ),
    # inline block button from alerts
    (
        '''                            <button onclick="blockIPFromAlerts('${payload.ip_address}')" style="background: transparent; padding: 6px 12px; font-size: 13px; border-radius: 4px; border: 1px solid var(--danger); color: var(--danger); cursor: pointer; transition: all 0.2s;">\n                                íº« Block IP\n                            </button>''',
        '''                            <button onclick="blockIPFromAlerts('${payload.ip_address}')" class="btn-danger" style="background: transparent; color: var(--danger); padding: 6px 12px; font-size: 13px;" onmouseover="this.style.background='rgba(239, 68, 68, 0.1)';" onmouseout="this.style.background='transparent';">\n                                íº« Block IP\n                            </button>'''
    ),
    # inline block button from logs
    (
        '''                        <button onclick="blockIPFromLogs('${log.ip_address}')" style="background: transparent; border: 1px solid var(--danger); color: var(--danger); padding: 4px 8px; border-radius: 4px; font-size: 12px; cursor: pointer; transition: all 0.2s;">Block IP</button>''',
        '''                        <button onclick="blockIPFromLogs('${log.ip_address}')" class="btn-danger" style="background: transparent; color: var(--danger); padding: 4px 8px; font-size: 12px;" onmouseover="this.style.background='rgba(239, 68, 68, 0.1)';" onmouseout="this.style.background='transparent';">Block IP</button>'''
    )
]

for fname in files_to_update:
    filepath = os.path.join(directory, fname)
    if not os.path.exists(filepath):
        continue
        
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()
        
    original = content
        
    for old, new in replacements:
        content = content.replace(old, new)
        
    if original != content:
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(content)
        print(f"Updated {fname} buttons")
