import duckdb

con = duckdb.connect()

events_path = '/Users/shristiupadhyay/Downloads/q-duckdb-json-ledger-reconciliation-server-events.jsonl'
fx_path = '/Users/shristiupadhyay/Downloads/q-duckdb-json-ledger-reconciliation-server-fx.csv'

sql = f"""
WITH raw_events AS (
    SELECT * FROM read_ndjson('{events_path}', auto_detect=true)
),
dedup_events AS (
    SELECT DISTINCT ON (event_id) *
    FROM raw_events
),
latest_events AS (
    SELECT *
    FROM dedup_events
    QUALIFY ROW_NUMBER() OVER (
        PARTITION BY invoice_id
        ORDER BY sequence::INT DESC, emitted_at DESC
    ) = 1
),
authoritative AS (
    SELECT 
        event_id,
        invoice_id,
        sequence,
        emitted_at,
        operation,
        json(payload) AS p
    FROM latest_events
    WHERE operation != 'DELETE'
),
normalized AS (
    SELECT
        invoice_id,
        p->>'schema_version' AS version,
        p->>'issued_at' AS issued_at,
        COALESCE(p->>'status', p->>'invoice_status') AS status,
        COALESCE(p->'customer'->>'region', p->'geography'->>'region_code') AS region,
        COALESCE(p->>'currency', p->'settlement'->>'currency') AS currency,
        p
    FROM authoritative
),
filtered_invoices AS (
    SELECT *
    FROM normalized
    WHERE status = 'PAID'
      AND region = 'APAC'
      AND issued_at::TIMESTAMP >= TIMESTAMP '2026-04-01 00:00:00'
      AND issued_at::TIMESTAMP < TIMESTAMP '2026-07-01 00:00:00'
),
lines_unnested AS (
    SELECT
        fi.invoice_id,
        fi.currency,
        fi.issued_at::TIMESTAMP AS issued_at_ts,
        CASE 
            WHEN fi.version = '1' THEN line->>'sku'
            ELSE line->'product'->>'sku'
        END AS sku,
        CASE 
            WHEN fi.version = '1' THEN (line->>'qty')::DOUBLE
            ELSE (line->>'quantity')::DOUBLE
        END AS qty,
        CASE 
            WHEN fi.version = '1' THEN REPLACE(line->>'unit_price', ',', '')::DOUBLE * 100.0
            ELSE (line->>'unit_price_cents')::DOUBLE
        END AS unit_price_minor,
        CASE 
            WHEN fi.version = '1' THEN REPLACE(line->>'discount', '%', '')::DOUBLE / 100.0
            ELSE (line->>'discount_bps')::DOUBLE / 10000.0
        END AS discount
    FROM filtered_invoices fi,
    LATERAL (
        SELECT UNNEST(
            CASE 
                WHEN fi.version = '1' THEN FROM_JSON(fi.p->>'lines', '["JSON"]')
                ELSE FROM_JSON(fi.p->>'items', '["JSON"]')
            END
        ) AS line
    )
),
fx AS (
    SELECT 
        currency,
        valid_from::TIMESTAMP AS valid_from_ts,
        usd_per_unit::DOUBLE AS usd_per_unit
    FROM read_csv_auto('{fx_path}')
),
asof_joined AS (
    SELECT 
        l.*,
        fx.usd_per_unit
    FROM lines_unnested l
    ASOF JOIN fx
      ON l.currency = fx.currency
     AND l.issued_at_ts >= fx.valid_from_ts
),
line_cents AS (
    SELECT 
        invoice_id,
        sku,
        -- local_minor_unit_price * quantity * (1 - discount) * usd_per_unit
        -- half-up rounding: FLOOR(val + 0.5)
        FLOOR( (unit_price_minor * qty * (1.0 - discount) * usd_per_unit) + 0.5 )::BIGINT AS line_usd_cents
    FROM asof_joined
),
portfolio_summary AS (
    SELECT 
        COUNT(DISTINCT invoice_id) AS invoice_count,
        SUM(line_usd_cents) AS total_cents
    FROM line_cents
),
sku_summary AS (
    SELECT 
        sku,
        SUM(line_usd_cents) AS sku_cents
    FROM line_cents
    GROUP BY sku
    ORDER BY sku_cents DESC, sku ASC
    LIMIT 1
)
SELECT 
    ps.invoice_count,
    PRINTF('%.2f', ps.total_cents / 100.0) AS net_usd,
    ss.sku AS top_sku,
    PRINTF('%.2f', ss.sku_cents / 100.0) AS top_sku_usd
FROM portfolio_summary ps, sku_summary ss;
"""

res = con.execute(sql).fetchall()
print("DuckDB Query Result:", res)
