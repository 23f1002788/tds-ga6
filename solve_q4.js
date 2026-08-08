const { chromium } = require('playwright');
const path = require('path');

function parseDuration(str) {
  if (!str) return 0;
  str = str.trim();

  // ISO-8601 PT... e.g. PT4H30M, PT45M, PT2H, PT1D...
  if (str.startsWith('PT') || str.startsWith('P')) {
    let hours = 0;
    let mins = 0;
    let days = 0;
    const dMatch = str.match(/(\d+)D/i);
    const hMatch = str.match(/(\d+)H/i);
    const mMatch = str.match(/(\d+)M/i);
    if (dMatch) days = parseInt(dMatch[1], 10);
    if (hMatch) hours = parseInt(hMatch[1], 10);
    if (mMatch) mins = parseInt(mMatch[1], 10);
    return days * 1440 + hours * 60 + mins;
  }

  // Hh Mm e.g., 6h 30m, 2h, 45m
  if (str.includes('h') || str.includes('m')) {
    let hours = 0;
    let mins = 0;
    const hMatch = str.match(/(\d+)\s*h/i);
    const mMatch = str.match(/(\d+)\s*m/i);
    if (hMatch) hours = parseInt(hMatch[1], 10);
    if (mMatch) mins = parseInt(mMatch[1], 10);
    return hours * 60 + mins;
  }

  // plain numeric or minutes e.g. 420 mins
  const numMatch = str.match(/(\d+(?:\.\d+)?)/);
  if (numMatch) {
    return Math.round(parseFloat(numMatch[1]));
  }

  return 0;
}

function parseImpact(str) {
  if (!str) return 0.0;
  // Remove $, USD, commas, spaces
  const clean = str.replace(/[^0-9.]/g, '');
  return parseFloat(clean) || 0.0;
}

(async () => {
  const browser = await chromium.launch({ headless: true });
  const page = await browser.newPage();
  
  const fileUrl = 'file://' + path.resolve('/Users/shristiupadhyay/Downloads/q-playwright-shadow-incident-audit-server.html');
  await page.goto(fileUrl);

  let rawRecords = [];

  while (true) {
    await page.waitForSelector('body[data-ready="true"]', { timeout: 10000 });

    const recordsOnPage = await page.evaluate(() => {
      const results = [];

      function traverse(root) {
        if (!root) return;

        const active = root.querySelectorAll('.record[data-active="true"]');
        active.forEach(el => {
          const event_id = el.getAttribute('data-event-id') || el.querySelector('.event-id')?.textContent.trim() || '';
          const incident_id = el.getAttribute('data-incident-id') || el.querySelector('.incident-id')?.textContent.trim() || '';
          const revision = parseInt(el.getAttribute('data-revision') || el.querySelector('.revision')?.textContent.trim() || '0', 10);
          const updated_at = el.getAttribute('data-updated-at') || el.querySelector('.updated-at')?.textContent.trim() || '';
          const team = el.getAttribute('data-team') || el.querySelector('.team')?.textContent.trim() || '';
          const severity = el.getAttribute('data-severity') || el.querySelector('.severity')?.textContent.trim() || '';
          const status = el.getAttribute('data-status') || el.querySelector('.status')?.textContent.trim() || '';
          const duration = el.getAttribute('data-duration') || el.querySelector('.duration')?.textContent.trim() || '';
          const impact = el.getAttribute('data-impact') || el.querySelector('.impact')?.textContent.trim() || '';

          results.push({
            event_id,
            incident_id,
            revision,
            updated_at,
            team,
            severity,
            status,
            duration,
            impact
          });
        });

        const children = root.querySelectorAll('*');
        children.forEach(child => {
          if (child.shadowRoot) {
            traverse(child.shadowRoot);
          }
        });
      }

      traverse(document);
      return results;
    });

    rawRecords.push(...recordsOnPage);

    const isNextDisabled = await page.evaluate(() => {
      let btn = document.querySelector('#next-page');
      if (!btn) {
        const all = document.querySelectorAll('*');
        for (let el of all) {
          if (el.shadowRoot) {
            const b = el.shadowRoot.querySelector('#next-page');
            if (b) { btn = b; break; }
          }
        }
      }
      if (!btn) return true;
      return btn.disabled || btn.hasAttribute('disabled') || btn.classList.contains('disabled');
    });

    if (isNextDisabled) break;

    await page.evaluate(() => {
      let btn = document.querySelector('#next-page');
      if (!btn) {
        const all = document.querySelectorAll('*');
        for (let el of all) {
          if (el.shadowRoot) {
            const b = el.shadowRoot.querySelector('#next-page');
            if (b) { btn = b; break; }
          }
        }
      }
      if (btn) btn.click();
    });

    await page.waitForTimeout(200);
  }

  await browser.close();

  // Deduplication by event_id
  const uniqueByEventId = new Map();
  for (const r of rawRecords) {
    if (!uniqueByEventId.has(r.event_id)) {
      uniqueByEventId.set(r.event_id, r);
    }
  }
  const deduplicatedEvents = Array.from(uniqueByEventId.values());

  // Incident ID highest revision (tie-break latest updated_at)
  const incidentMap = new Map();
  for (const r of deduplicatedEvents) {
    if (!incidentMap.has(r.incident_id)) {
      incidentMap.set(r.incident_id, r);
    } else {
      const existing = incidentMap.get(r.incident_id);
      if (r.revision > existing.revision) {
        incidentMap.set(r.incident_id, r);
      } else if (r.revision === existing.revision) {
        if (new Date(r.updated_at) > new Date(existing.updated_at)) {
          incidentMap.set(r.incident_id, r);
        }
      }
    }
  }
  const reconciledIncidents = Array.from(incidentMap.values());

  // Filters
  const startTime = new Date('2026-03-28T00:00:00Z').getTime();
  const endTime = new Date('2026-05-23T00:00:00Z').getTime();

  const filtered = reconciledIncidents.filter(r => {
    if (r.team !== 'Comet') return false;
    if (r.severity !== 'S1' && r.severity !== 'S2') return false;
    if (r.status !== 'RESOLVED') return false;
    const t = new Date(r.updated_at).getTime();
    if (isNaN(t) || t < startTime || t >= endTime) return false;
    return true;
  });

  console.log('Filtered 16 records details:');
  filtered.forEach((r, idx) => {
    console.log(`${idx+1}. ID:${r.incident_id} rev:${r.revision} dur_raw:"${r.duration}" -> ${parseDuration(r.duration)}m, imp_raw:"${r.impact}" -> ${parseImpact(r.impact)} USD`);
  });

  let totalDowntime = 0;
  let totalLoss = 0;
  const durations = [];

  for (const r of filtered) {
    const dur = parseDuration(r.duration);
    const imp = parseImpact(r.impact);
    totalDowntime += dur;
    totalLoss += imp;
    durations.push(dur);
  }

  durations.sort((a, b) => a - b);
  let p95 = 0;
  if (durations.length > 0) {
    const pos = Math.ceil(0.95 * durations.length);
    p95 = durations[pos - 1];
  }

  const result = {
    resolved_incidents: filtered.length,
    downtime_minutes: totalDowntime,
    loss_usd: Math.round(totalLoss * 100) / 100,
    p95_minutes: p95
  };

  console.log('\nResult:');
  console.log(JSON.stringify(result));
})();
