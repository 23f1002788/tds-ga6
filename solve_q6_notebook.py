import os, json, hashlib, re
from urllib.robotparser import RobotFileParser

site_dir = '/Users/shristiupadhyay/Documents/tds-6/q6_site/site'
robots_path = os.path.join(site_dir, 'robots.txt')

# Parse robots.txt
rp = RobotFileParser()
with open(robots_path, 'r', encoding='utf-8') as f:
    rp.parse(f.readlines())

def allowed(path):
    return rp.can_fetch('*', f'http://localhost:8000{path}')

LINK_RE = re.compile(r'href=["\']([^"\']+)["\']', re.IGNORECASE)

records = []
visited = set()

# Process index and all reachable .html pages
for root, dirs, files in os.walk(site_dir):
    for file in files:
        if file.endswith('.html'):
            filepath = os.path.join(root, file)
            rel_path = '/' + os.path.relpath(filepath, site_dir).replace(os.sep, '/')
            
            if not allowed(rel_path):
                continue
                
            with open(filepath, 'r', encoding='utf-8') as f:
                html_text = f.read()
                
            m = re.search(r'<script[^>]*id=["\']record["\'][^>]*>(.*?)</script>', html_text, re.DOTALL | re.IGNORECASE)
            if m:
                try:
                    rec = json.loads(m.group(1).strip())
                    records.append(rec)
                except Exception as e:
                    pass

print(f"Total collected records: {len(records)}")

# Sort numerically by id
records.sort(key=lambda r: int(r["id"]))

# Fixed key order serialization from notebook: {"id": r["id"], "category": r["category"], "price": r["price"]}
lines_notebook = [
    json.dumps({"id": r["id"], "category": r["category"], "price": r["price"]}, separators=(',', ':'))
    for r in records
]

data_hash = hashlib.sha256("\n".join(lines_notebook).encode('utf-8')).hexdigest()

print("\n--- NOTEBOOK EXACT Q6 ANSWER ---")
print(json.dumps({"data_hash": data_hash}))
