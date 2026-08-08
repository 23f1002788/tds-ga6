import os
import json
import hashlib
import re

site_dir = '/Users/shristiupadhyay/Documents/tds-6/q6_site/site'

# Read robots.txt
robots_path = os.path.join(site_dir, 'robots.txt')
disallows = []
with open(robots_path, 'r') as f:
    for line in f:
        line = line.strip()
        if line.lower().startswith('disallow:'):
            rule = line.split(':', 1)[1].strip()
            if rule:
                disallows.append(rule)

print("Disallow rules:", disallows)

records = []

for root, dirs, files in os.walk(site_dir):
    for file in files:
        if file.endswith('.html'):
            filepath = os.path.join(root, file)
            rel_path = '/' + os.path.relpath(filepath, site_dir)
            
            # Check if disallowed
            disallowed = False
            for d in disallows:
                if rel_path.startswith(d) or ('/' + file).startswith(d) or file.startswith(d.lstrip('/')):
                    disallowed = True
                    break
                    
            if disallowed:
                continue
                
            with open(filepath, 'r', encoding='utf-8') as f:
                html = f.read()
                # find <script type="application/json" id="record">...</script>
                match = re.search(r'<script[^>]*id=["\']record["\'][^>]*>(.*?)</script>', html, re.DOTALL | re.IGNORECASE)
                if not match:
                    match = re.search(r'<script[^>]*type=["\']application/json["\'][^>]*>(.*?)</script>', html, re.DOTALL | re.IGNORECASE)
                if match:
                    json_str = match.group(1).strip()
                    try:
                        rec = json.loads(json_str)
                        records.append((rec['id'], json_str, rec))
                    except Exception as e:
                        pass

print(f"Total extracted records: {len(records)}")

# Sort records by id numerically ascending
records.sort(key=lambda x: int(x[0]))

# Check format:
# Method A: newline-joined raw json strings from script tags (as written in HTML)
raw_json_list = [x[1] for x in records]
hash_raw = hashlib.sha256('\n'.join(raw_json_list).encode('utf-8')).hexdigest()

# Method B: json.dumps compact separators=(',', ':')
json_compact_list = [json.dumps(x[2], separators=(',', ':')) for r in records for x in [r]]
hash_compact = hashlib.sha256('\n'.join(json_compact_list).encode('utf-8')).hexdigest()

# Method C: json.dumps default
json_default_list = [json.dumps(x[2]) for x in records]
hash_default = hashlib.sha256('\n'.join(json_default_list).encode('utf-8')).hexdigest()

print("\n--- HASH RESULTS ---")
print("Raw script JSON strings:", hash_raw)
print("Compact json.dumps (separators=(',', ':')):", hash_compact)
print("Default json.dumps:", hash_default)
