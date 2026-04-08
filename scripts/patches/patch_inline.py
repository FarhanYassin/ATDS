import re
import os

directory = 'c:/Users/Paan/APIThreat/frontend/'

files_to_update = [
    'alerts.html',
    'threat_logs.html'
]

inline_button_pattern1 = re.compile(
    r'<button onclick="blockIPFromAlerts\(\'([^\']+)\'\)" style="[^"]+">\s*íº« Block IP\s*</button>',
    re.MULTILINE
)

inline_button_pattern2 = re.compile(
    r'<button onclick="blockIPFromLogs\(\'([^\']+)\'\)" style="[^"]+">Block IP</button>',
    re.MULTILINE
)


for fname in files_to_update:
    filepath = os.path.join(directory, fname)
    if not os.path.exists(filepath):
        continue
        
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()
        
    original = content
        
    content = inline_button_pattern1.sub(
        r'<button onclick="blockIPFromAlerts(\'\1\')" class="btn-danger" style="background: transparent; color: var(--danger); border-color: var(--danger); padding: 6px 12px; font-size: 13px;" onmouseover="this.style.background=\'rgba(239, 68, 68, 0.1)\';" onmouseout="this.style.background=\'transparent\';">íº« Block IP</button>',
        content
    )
    
    content = inline_button_pattern2.sub(
        r'<button onclick="blockIPFromLogs(\'\1\')" class="btn-danger" style="background: transparent; border-color: var(--danger); color: var(--danger); padding: 4px 8px; font-size: 12px;" onmouseover="this.style.background=\'rgba(239, 68, 68, 0.1)\';" onmouseout="this.style.background=\'transparent\';">Block IP</button>',
        content
    )
        
    if original != content:
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(content)
        print(f"Updated {fname} inline buttons")
