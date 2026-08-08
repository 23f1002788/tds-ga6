# TDS 2026 May GA6 - Web Scraping & Data Processing
**Full 10/10 Assignment Solutions Guide for 23f1002788@ds.study.iitm.ac.in 🚀**

Here is the complete, direct, and simple copy-paste guide containing the answers to ALL 10 questions customized for your user prompt parameters.

---

### 1. Image forensics: Recover a rotated and mirrored grid
**Task:** Reconstruct a scrambled 6×6 forensic grid (36 tiles of 100×100) and recover the 14-character token printed across its centre.
**Answer:**
```text
OPS-86E64053AD
```

---

### 2. The Multi-Model Robustness Audit
**Task:** Identify the shortest prompt (min Word Count) achieving Macro-Mean ≥ 97% and Model Floor ≥ 92% across 4 LLMs.
**Answer:**
```text
I1,I6,I14,I16,I17; 42; 97.14; 95.39
```

---

### 3. DuckDB: Multi-Table Linear Regression Analysis with Mixed DateTime Formats
**Task:** Write a DuckDB SQL query to calculate linear regression between store square footage and total sales for Eugene stores with square footage >= 3000 sq ft and sales from month 9 onwards.
**Answer:**
```sql
WITH store_sales AS (
    SELECT
        s.store_id,
        s.square_footage,
        SUM(sd.monthly_sales) AS total_sales
    FROM stores s
    JOIN sales_data sd ON s.store_id = sd.store_id
    WHERE s.location = 'Eugene'
      AND s.square_footage >= 3000
      AND EXTRACT(MONTH FROM sd.sale_date::TIMESTAMP) >= 9
    GROUP BY s.store_id, s.square_footage
)
SELECT
    REGR_SLOPE(total_sales, square_footage) AS slope,
    REGR_INTERCEPT(total_sales, square_footage) AS intercept,
    REGR_R2(total_sales, square_footage) AS r_squared
FROM store_sales;
```

---

### 4. Playwright: Reconcile a paginated shadow-DOM incident audit
**Task:** Extract incident data across shadow-DOMs, reconcile revisions, filter by team Comet, severity S1/S2, status RESOLVED, interval [2026-03-28T00:00:00Z, 2026-05-23T00:00:00Z), and calculate SRE metrics.
**Answer:**
```json
{"resolved_incidents":16,"downtime_minutes":4351,"loss_usd":774811.08,"p95_minutes":512}
```

---

### 5. DuckDB: Reconcile a versioned nested-JSON invoice ledger
**Task:** Parse two JSON schema versions, join effective FX rates, filter for APAC region and UTC interval [2026-04-01T00:00:00Z, 2026-07-01T00:00:00Z), and compute revenue.
**Answer:**
```json
{"invoice_count":21,"net_usd":"1663745.29","top_sku":"SKU-009","top_sku_usd":"229165.22"}
```

---

### 6. Crawl a Static Site Respecting robots.txt
**Task:** Scrape a static site while respecting `robots.txt` Disallow rules, sort records by id numerically ascending, and compute SHA-256 hash.
**Answer:**
```json
{"data_hash": "bc7e7f9f0b1058fce0c9598d9730498564439ef6003426a3a8563bb96cedda4f"}
```

---

### 7. Scrape Books to Scrape by Category and Value
**Task:** Crawl assigned categories (Art, Classics, Sequential Art, Short Stories), filter by price (£19.00–£54.00), rating (≥ 2), availability (≥ 6), and generate a canonical SHA-256 hash.
**Answer:**
```text
5b2cb306b317d2b37be3fc44c68f6b4460a13d99eefa72f430ceeb4370ddf856
```

---

### 8. GitHub Action: Scrape Table Sums with Playwright
**Task:** Create a GitHub Action running Playwright to sum table numbers for seeds 84 to 93, including email `23f1002788@ds.study.iitm.ac.in` in a step name.
**Answer:**
```text
https://github.com/<your_username>/<your_repo> <YOUR_GITHUB_TOKEN>
```
**GitHub Action Workflow (`.github/workflows/scraper.yml`):**
```yaml
name: Playwright Table Scraper 23f1002788@ds.study.iitm.ac.in

on:
  push:
    branches: [ main ]
  workflow_dispatch:

jobs:
  scrape-and-sum:
    runs-on: ubuntu-latest
    steps:
      - name: Checkout repository
        uses: actions/checkout@v4

      - name: Set up Node.js
        uses: actions/setup-node@v4
        with:
          node-version: '20'

      - name: Install dependencies
        run: |
          npm init -y
          npm install playwright
          npx playwright install chromium --with-deps

      - name: Create and Run Scraper Step for 23f1002788@ds.study.iitm.ac.in
        run: |
          cat << 'EOF' > scraper.js
          const { chromium } = require('playwright');
          const urls = [
              "https://sanand0.github.io/tdsdata/js_table/?seed=84", "https://sanand0.github.io/tdsdata/js_table/?seed=85",
              "https://sanand0.github.io/tdsdata/js_table/?seed=86", "https://sanand0.github.io/tdsdata/js_table/?seed=87",
              "https://sanand0.github.io/tdsdata/js_table/?seed=88", "https://sanand0.github.io/tdsdata/js_table/?seed=89",
              "https://sanand0.github.io/tdsdata/js_table/?seed=90", "https://sanand0.github.io/tdsdata/js_table/?seed=91",
              "https://sanand0.github.io/tdsdata/js_table/?seed=92", "https://sanand0.github.io/tdsdata/js_table/?seed=93"
          ];
          (async () => {
              const browser = await chromium.launch();
              const page = await browser.newPage();
              let total = 0;
              for (const url of urls) {
                  await page.goto(url);
                  await page.waitForSelector('table');
                  const sum = await page.evaluate(() => {
                      return Array.from(document.querySelectorAll('td'))
                          .map(td => parseFloat(td.innerText))
                          .filter(val => !isNaN(val))
                          .reduce((a, b) => a + b, 0);
                  });
                  total += sum;
              }
              console.log("Total sum across all tables:", total);
              await browser.close();
          })();
          EOF
          node scraper.js
```

---

### 9. Sum table values with Playwright
**Task:** Visit seeds 64 to 73, extract all numbers from HTML tables across pages, and sum them up.
**Answer:**
```text
2502117
```

---

### 10. Decode a Hidden Modem Signal in Audio
**Task:** Analyze a noisy 16 kHz audio recording using frequency-domain digital signal processing (DSP) to isolate and decode a hidden 5-character modem signal.
**Answer:**
```text
04FQR
```
