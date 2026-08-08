import json
import csv
from datetime import datetime
import math

events_path = '/Users/shristiupadhyay/Downloads/q-duckdb-json-ledger-reconciliation-server-events.jsonl'
fx_path = '/Users/shristiupadhyay/Downloads/q-duckdb-json-ledger-reconciliation-server-fx.csv'

# Step 1: Read FX rates and index by currency, sorted by valid_from
fx_rates = []
with open(fx_path, 'r') as f:
    reader = csv.DictReader(f)
    for row in reader:
        fx_rates.append({
            'currency': row['currency'].strip(),
            'valid_from': row['valid_from'].strip(),
            'valid_from_dt': datetime.fromisoformat(row['valid_from'].strip()),
            'usd_per_unit': float(row['usd_per_unit'])
        })

fx_rates.sort(key=lambda x: x['valid_from_dt'])

def get_fx_rate(currency, issued_at_str):
    # issued_at format e.g. 2026-06-07T21:07:00.000Z or 2026-06-07
    issued_dt = datetime.fromisoformat(issued_at_str.replace('Z', '+00:00'))
    # remove tz info for comparison if valid_from is naive date
    issued_naive = issued_dt.replace(tzinfo=None)
    
    rate = None
    for fx in fx_rates:
        if fx['currency'] == currency and fx['valid_from_dt'] <= issued_naive:
            rate = fx['usd_per_unit']
    return rate

# Step 2: Read events and deduplicate exact event_id
raw_events = []
with open(events_path, 'r') as f:
    for line in f:
        if line.strip():
            raw_events.append(json.loads(line))

print(f"Total raw events: {len(raw_events)}")

# Deduplicate by event_id
event_map = {}
for ev in raw_events:
    eid = ev['event_id']
    if eid not in event_map:
        event_map[eid] = ev

dedup_events = list(event_map.values())
print(f"After event_id deduplication: {len(dedup_events)}")

# Step 3: For every invoice_id, select event with greatest integer sequence; tie-break greatest emitted_at
invoice_map = {}
for ev in dedup_events:
    inv_id = ev['invoice_id']
    seq = int(ev['sequence'])
    emitted_at = ev['emitted_at']
    
    if inv_id not in invoice_map:
        invoice_map[inv_id] = ev
    else:
        existing = invoice_map[inv_id]
        ex_seq = int(existing['sequence'])
        ex_emitted = existing['emitted_at']
        
        if seq > ex_seq:
            invoice_map[inv_id] = ev
        elif seq == ex_seq:
            if emitted_at > ex_emitted:
                invoice_map[inv_id] = ev

latest_events = list(invoice_map.values())
print(f"Selected latest event per invoice_id: {len(latest_events)}")

# Step 4: Discard DELETE operations and non-PAID invoices
valid_invoices = []
for ev in latest_events:
    if ev.get('operation') == 'DELETE':
        continue
    
    payload_str = ev['payload']
    payload = json.loads(payload_str) if isinstance(payload_str, str) else payload_str
    
    version = payload.get('schema_version')
    status = payload.get('status') if version == 1 else payload.get('invoice_status', payload.get('status'))
    
    if status != 'PAID':
        continue
        
    valid_invoices.append(payload)

print(f"After filtering operation != DELETE and status == PAID: {len(valid_invoices)}")

# Step 5: Keep region APAC and issued_at in [2026-04-01T00:00:00Z, 2026-07-01T00:00:00Z)
start_utc = datetime.fromisoformat('2026-04-01T00:00:00+00:00')
end_utc = datetime.fromisoformat('2026-07-01T00:00:00+00:00')

qualifying_invoices = []
for p in valid_invoices:
    version = p.get('schema_version')
    
    # Region
    if version == 1:
        region = p.get('customer', {}).get('region')
    else:
        region = p.get('geography', {}).get('region_code')
        
    if region != 'APAC':
        continue
        
    # Issued at
    issued_at_str = p['issued_at']
    issued_dt = datetime.fromisoformat(issued_at_str.replace('Z', '+00:00'))
    
    if not (start_utc <= issued_dt < end_utc):
        continue
        
    qualifying_invoices.append(p)

print(f"Qualifying APAC invoices in Q2 [2026-04-01, 2026-07-01): {len(qualifying_invoices)}")

# Step 6: Process lines and compute USD revenue
total_invoice_cents = 0
sku_cents_map = {}

def half_up_round(val):
    # positive half-cents rounded up: floor(val + 0.5)
    return math.floor(val + 0.5)

for p in qualifying_invoices:
    version = p.get('schema_version')
    currency = p['currency'] if version == 1 else p['settlement']['currency']
    issued_at_str = p['issued_at']
    fx_rate = get_fx_rate(currency, issued_at_str)
    
    lines = p['lines'] if version == 1 else p['items']
    
    for line in lines:
        if version == 1:
            sku = line['sku']
            qty = float(line['qty'])
            price_str = line['unit_price'].replace(',', '')
            price_major = float(price_str)
            price_minor = price_major * 100.0
            
            disc_str = line['discount'].replace('%', '')
            disc = float(disc_str) / 100.0
        else:
            sku = line['product']['sku']
            qty = float(line['quantity'])
            price_minor = float(line['unit_price_cents'])
            disc_bps = float(line['discount_bps'])
            disc = disc_bps / 10000.0
            
        # calculate local minor unit price * quantity * (1 - discount)
        local_minor = price_minor * qty * (1.0 - disc)
        
        # Converted to USD cents using fx_rate (usd_per_unit is USD per major currency unit => rate * local_minor)
        usd_line_cents_exact = local_minor * fx_rate
        
        # Round each line to nearest cent (half-up)
        usd_line_cents = half_up_round(usd_line_cents_exact)
        
        total_invoice_cents += usd_line_cents
        sku_cents_map[sku] = sku_cents_map.get(sku, 0) + usd_line_cents

# Top SKU
sorted_skus = sorted(sku_cents_map.items(), key=lambda x: (-x[1], x[0]))
top_sku, top_sku_cents = sorted_skus[0]

net_usd_str = f"{total_invoice_cents / 100.0:.2f}"
top_sku_usd_str = f"{top_sku_cents / 100.0:.2f}"

result = {
    "invoice_count": len(qualifying_invoices),
    "net_usd": net_usd_str,
    "top_sku": top_sku,
    "top_sku_usd": top_sku_usd_str
}

print("\n--- Python Calculation Result ---")
print(json.dumps(result))
