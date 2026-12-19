import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const PORT = Number(process.env.PORT || 8080);
const CRM_PASSWORD = process.env.CRM_PASSWORD || 'pasha2026';
const TG_BOT_TOKEN = process.env.TG_BOT_TOKEN || '';
const TG_CHAT_ID = process.env.TG_CHAT_ID || '';

// Persistent storage directory (Railway Volume /data, fallback to local ./crm_data)
function resolveDataDir() {
  const preferred = process.env.DATA_DIR || '/data';
  try {
    fs.mkdirSync(preferred, { recursive: true });
    fs.accessSync(preferred, fs.constants.W_OK);
    return preferred;
  } catch {
    const local = path.join(__dirname, 'crm_data');
    fs.mkdirSync(local, { recursive: true });
    return local;
  }
}

const DATA_DIR = resolveDataDir();
const STATE_FILE = path.join(DATA_DIR, 'crm_state.json');
const VISITS_FILE = path.join(DATA_DIR, 'visits_log.json');

// Load enriched 20 leads metadata
const enrichedRaw = JSON.parse(fs.readFileSync(path.join(__dirname, 'psychologists_enriched_20.json'), 'utf-8'));
const LEADS = enrichedRaw.leads;
const LEAD_BY_SLUG = new Map(LEADS.map(l => [l.slug, l]));

function readJson(file, fallback) {
  try {
    if (!fs.existsSync(file)) return fallback;
    return JSON.parse(fs.readFileSync(file, 'utf-8'));
  } catch {
    return fallback;
  }
}

function writeJson(file, data) {
  const tmp = `${file}.tmp`;
  fs.writeFileSync(tmp, JSON.stringify(data, null, 2), 'utf-8');
  fs.renameSync(tmp, file);
}

let crmState = readJson(STATE_FILE, {});
let visitsLog = readJson(VISITS_FILE, []);
const recentNotify = new Map(); // dedup TG notifications per slug+ip (5 min)

const MIME = {
  '.html': 'text/html; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.js': 'application/javascript; charset=utf-8',
  '.mjs': 'application/javascript; charset=utf-8',
  '.json': 'application/json; charset=utf-8',
  '.jpg': 'image/jpeg',
  '.jpeg': 'image/jpeg',
  '.png': 'image/png',
  '.webp': 'image/webp',
  '.svg': 'image/svg+xml',
  '.woff2': 'font/woff2',
  '.ico': 'image/x-icon',
};

function moscowTime(date = new Date()) {
  return new Intl.DateTimeFormat('ru-RU', {
    timeZone: 'Europe/Moscow',
    day: '2-digit',
    month: '2-digit',
    hour: '2-digit',
    minute: '2-digit',
  }).format(date);
}

function detectDevice(ua = '') {
  if (/iPhone/i.test(ua)) return 'iPhone';
  if (/iPad/i.test(ua)) return 'iPad';
  if (/Android/i.test(ua)) return 'Android';
  if (/Mobi/i.test(ua)) return 'Mobile';
  if (/Mac OS X/i.test(ua)) return 'Mac';
  if (/Windows/i.test(ua)) return 'Windows';
  return 'Desktop';
}

function isBot(ua = '') {
  return /bot|crawler|spider|preview|curl|wget|headless|lighthouse|whatsapp|telegrambot|facebookexternalhit|vkshare/i.test(ua);
}

async function sendTelegram(text) {
  if (!TG_BOT_TOKEN || !TG_CHAT_ID) {
    return { ok: false, reason: 'TG_BOT_TOKEN или TG_CHAT_ID не заданы в переменных Railway' };
  }
  try {
    const res = await fetch(`https://api.telegram.org/bot${TG_BOT_TOKEN}/sendMessage`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        chat_id: TG_CHAT_ID,
        text,
        parse_mode: 'HTML',
        disable_web_page_preview: true,
      }),
    });
    const body = await res.json();
    return { ok: Boolean(body.ok), reason: body.description || '' };
  } catch (err) {
    return { ok: false, reason: String(err) };
  }
}

function getClientIp(req) {
  const xff = req.headers['x-forwarded-for'];
  if (typeof xff === 'string' && xff.trim()) return xff.split(',')[0].trim();
  return req.socket?.remoteAddress || 'unknown';
}

function checkAuth(req) {
  const auth = req.headers['x-crm-password'] || '';
  if (auth === CRM_PASSWORD) return true;
  const cookie = req.headers.cookie || '';
  const m = cookie.match(/crm_pw=([^;]+)/);
  if (m && decodeURIComponent(m[1]) === CRM_PASSWORD) return true;
  return false;
}

function readBody(req) {
  return new Promise((resolve) => {
    let raw = '';
    req.on('data', chunk => {
      raw += chunk;
      if (raw.length > 100_000) req.destroy();
    });
    req.on('end', () => {
      try {
        resolve(raw ? JSON.parse(raw) : {});
      } catch {
        resolve({});
      }
    });
    req.on('error', () => resolve({}));
  });
}

function sendJson(res, status, obj) {
  res.writeHead(status, {
    'Content-Type': 'application/json; charset=utf-8',
    'Cache-Control': 'no-store',
  });
  res.end(JSON.stringify(obj));
}

function serveFile(res, filePath) {
  const ext = path.extname(filePath).toLowerCase();
  const mime = MIME[ext] || 'application/octet-stream';
  const isStaticAsset = ['.jpg', '.jpeg', '.png', '.webp', '.svg', '.css', '.js', '.woff2'].includes(ext);
  res.writeHead(200, {
    'Content-Type': mime,
    'X-Content-Type-Options': 'nosniff',
    'Referrer-Policy': 'strict-origin-when-cross-origin',
    'Cache-Control': isStaticAsset ? 'public, max-age=86400' : 'no-cache',
  });
  fs.createReadStream(filePath).pipe(res);
}

function computeVisitStats() {
  const stats = {};
  for (const v of visitsLog) {
    if (!stats[v.slug]) {
      stats[v.slug] = { count: 0, last_at: '', last_msk: '', last_device: '' };
    }
    stats[v.slug].count += 1;
    stats[v.slug].last_at = v.ts;
    stats[v.slug].last_msk = v.msk;
    stats[v.slug].last_device = v.device;
  }
  return stats;
}

const ONLY_RU_VISITS = String(process.env.ONLY_RU_VISITS || 'true').toLowerCase() !== 'false';
const ipGeoCache = new Map(); // ip -> { countryCode, city, exp }

function isPrivateIp(ip) {
  if (!ip) return true;
  const clean = ip.replace(/^::ffff:/, '');
  return (
    clean === '127.0.0.1' ||
    clean === '::1' ||
    clean === 'localhost' ||
    clean.startsWith('10.') ||
    clean.startsWith('192.168.') ||
    /^172\.(1[6-9]|2\d|3[0-1])\./.test(clean)
  );
}

async function lookupGeo(ip, req) {
  const hdrCountry = String(req.headers['cf-ipcountry'] || req.headers['x-country-code'] || '').trim().toUpperCase();
  if (hdrCountry && hdrCountry.length === 2) {
    return { countryCode: hdrCountry, city: '' };
  }
  const cleanIp = String(ip || '').replace(/^::ffff:/, '').trim();
  if (isPrivateIp(cleanIp)) {
    return { countryCode: 'LOCAL', city: '' };
  }
  const cached = ipGeoCache.get(cleanIp);
  if (cached && cached.exp > Date.now()) {
    return cached;
  }
  let result = { countryCode: 'UNKNOWN', city: '' };
  try {
    const ctrl = new AbortController();
    const t = setTimeout(() => ctrl.abort(), 2500);
    const r = await fetch(`http://ip-api.com/json/${encodeURIComponent(cleanIp)}?fields=status,countryCode,city&lang=ru`, { signal: ctrl.signal });
    clearTimeout(t);
    if (r.ok) {
      const j = await r.json();
      if (j && j.status === 'success' && j.countryCode) {
        result = { countryCode: String(j.countryCode).toUpperCase(), city: String(j.city || '') };
      }
    }
  } catch {}

  if (result.countryCode === 'UNKNOWN') {
    try {
      const ctrl = new AbortController();
      const t = setTimeout(() => ctrl.abort(), 2500);
      const r = await fetch(`https://ipwho.is/${encodeURIComponent(cleanIp)}`, { signal: ctrl.signal });
      clearTimeout(t);
      if (r.ok) {
        const j = await r.json();
        if (j && j.success && j.country_code) {
          result = { countryCode: String(j.country_code).toUpperCase(), city: String(j.city || '') };
        }
      }
    } catch {}
  }

  const entry = { ...result, exp: Date.now() + 24 * 60 * 60 * 1000 };
  ipGeoCache.set(cleanIp, entry);
  if (ipGeoCache.size > 2000) {
    const firstKey = ipGeoCache.keys().next().value;
    ipGeoCache.delete(firstKey);
  }
  return entry;
}

const server = http.createServer(async (req, res) => {
  const urlObj = new URL(req.url || '/', `http://${req.headers.host || 'localhost'}`);
  let pathname = decodeURIComponent(urlObj.pathname);

  // --- API: Record page visit ---
  if (req.method === 'POST' && pathname === '/api/visit') {
    const body = await readBody(req);
    const slug = String(body.slug || '').trim();
    const lead = LEAD_BY_SLUG.get(slug);
    const ua = String(req.headers['user-agent'] || body.ua || '');
    if (!lead || body.preview || isBot(ua)) {
      return sendJson(res, 200, { ok: true, ignored: true });
    }
    const ip = getClientIp(req);
    const geo = await lookupGeo(ip, req);
    if (ONLY_RU_VISITS && geo.countryCode !== 'RU') {
      return sendJson(res, 200, { ok: true, ignored: true, reason: 'non_ru', country: geo.countryCode });
    }
    const device = body.device || detectDevice(ua);
    const city = geo.city || 'Россия';
    const now = new Date();
    const msk = moscowTime(now);
    const entry = {
      slug,
      name: lead.name,
      ts: now.toISOString(),
      msk,
      device,
      city,
      country: geo.countryCode,
      ip,
    };
    visitsLog.push(entry);
    if (visitsLog.length > 5000) visitsLog = visitsLog.slice(-5000);
    writeJson(VISITS_FILE, visitsLog);

    // Count visits for this slug
    const totalForSlug = visitsLog.filter(v => v.slug === slug).length;
    const dedupKey = `${slug}|${ip}`;
    const lastNotified = recentNotify.get(dedupKey) || 0;
    if (Date.now() - lastNotified > 5 * 60 * 1000) {
      recentNotify.set(dedupKey, Date.now());
      const host = req.headers['x-forwarded-host'] || req.headers.host || 'psycologistsmsc-production.up.railway.app';
      const proto = req.headers['x-forwarded-proto'] || 'https';
      const msg = [
        `🔥 <b>Открыт сайт психолога (Москва)</b>`,
        ``,
        `👤 <b>${lead.name}</b> (#${String(lead.id).padStart(2, '0')})`,
        `📍 Гео: <b>${city} (${geo.countryCode})</b>`,
        `📱 Устройство: <b>${device}</b>`,
        `🕒 Время (МСК): <b>${msk}</b>`,
        `👁 Визитов всего: <b>${totalForSlug}</b>`,
        `🔗 ${proto}://${host}/${slug}`,
      ].join('\n');
      sendTelegram(msg).catch(() => {});
    }
    return sendJson(res, 200, { ok: true, count: totalForSlug, city, country: geo.countryCode });
  }

  // --- Healthcheck ---
  if (req.method === 'GET' && pathname === '/healthz') {
    return sendJson(res, 200, { ok: true });
  }

  // --- API: CRM Login ---
  if (req.method === 'POST' && pathname === '/api/crm/login') {
    const body = await readBody(req);
    if (body.password === CRM_PASSWORD) {
      res.writeHead(200, {
        'Content-Type': 'application/json; charset=utf-8',
        'Set-Cookie': `crm_pw=${encodeURIComponent(CRM_PASSWORD)}; Path=/; HttpOnly; SameSite=Lax; Max-Age=2592000`,
      });
      return res.end(JSON.stringify({ ok: true }));
    }
    return sendJson(res, 401, { ok: false, error: 'Неверный пароль' });
  }

  // --- API: CRM State ---
  if (req.method === 'GET' && pathname === '/api/crm/state') {
    if (!checkAuth(req)) return sendJson(res, 401, { ok: false, error: 'Unauthorized' });
    const visitStats = computeVisitStats();
    const leadsPayload = LEADS.map(l => ({
      id: l.id,
      slug: l.slug,
      name: l.name,
      source_group: l.source_group,
      price_details: l.price_details,
      title: l.title,
      phone: l.phone || '',
      telegram: l.telegram || '',
      telegram_channel: l.telegram_channel || '',
      whatsapp: l.whatsapp || '',
      sales_angle: l.sales_angle || '',
      crm: crmState[l.slug] || { status: 'not_called', note: '', callback_at: '', updated_at: '' },
      visits: visitStats[l.slug] || { count: 0, last_at: '', last_msk: '', last_device: '' },
    }));
    return sendJson(res, 200, {
      ok: true,
      tg_configured: Boolean(TG_BOT_TOKEN && TG_CHAT_ID),
      data_dir: DATA_DIR,
      leads: leadsPayload,
      recent_visits: visitsLog.slice(-25).reverse(),
    });
  }

  // --- API: CRM Update Lead ---
  if (req.method === 'POST' && pathname === '/api/crm/update') {
    if (!checkAuth(req)) return sendJson(res, 401, { ok: false, error: 'Unauthorized' });
    const body = await readBody(req);
    const slug = String(body.slug || '');
    if (!LEAD_BY_SLUG.has(slug)) return sendJson(res, 400, { ok: false, error: 'Unknown slug' });
    const prev = crmState[slug] || { status: 'not_called', note: '', callback_at: '' };
    crmState[slug] = {
      status: typeof body.status === 'string' ? body.status : prev.status,
      note: typeof body.note === 'string' ? body.note : prev.note,
      callback_at: typeof body.callback_at === 'string' ? body.callback_at : prev.callback_at,
      updated_at: moscowTime(),
    };
    writeJson(STATE_FILE, crmState);
    return sendJson(res, 200, { ok: true, crm: crmState[slug] });
  }

  // --- API: Clear Visits Log ---
  if (req.method === 'POST' && pathname === '/api/crm/clear-visits') {
    if (!checkAuth(req)) return sendJson(res, 401, { ok: false, error: 'Unauthorized' });
    visitsLog = [];
    recentNotify.clear();
    writeJson(VISITS_FILE, visitsLog);
    return sendJson(res, 200, { ok: true });
  }

  // --- API: Test Telegram ---
  if (req.method === 'POST' && pathname === '/api/crm/test-tg') {
    if (!checkAuth(req)) return sendJson(res, 401, { ok: false, error: 'Unauthorized' });
    const r = await sendTelegram(`✅ <b>Тест уведомлений CRM (Психологи Москва)</b>\nСвязка с Telegram работает! Время (МСК): ${moscowTime()}`);
    return sendJson(res, r.ok ? 200 : 400, r);
  }

  // --- Block sensitive raw files ---
  if (/\.(json|py|csv|mjs|env)$/i.test(pathname)) {
    res.writeHead(404);
    return res.end('Not found');
  }

  // --- CRM Page ---
  if (pathname === '/crm' || pathname === '/crm/') {
    return serveFile(res, path.join(__dirname, 'crm', 'index.html'));
  }

  // --- Clean short URLs: /<slug> or /<slug>/ -> sites/<slug>/index.html ---
  const cleanSlug = pathname.replace(/^\/+|\/+$/g, '');
  if (LEAD_BY_SLUG.has(cleanSlug)) {
    // Redirect /<slug> -> /<slug>/ so relative paths or asset resolution stay consistent,
    // OR serve directly since we use root-relative paths (/sites/shared/..., /generated/...)
    return serveFile(res, path.join(__dirname, 'sites', cleanSlug, 'index.html'));
  }

  // --- Root / -> index.html ---
  if (pathname === '/' || pathname === '') {
    return serveFile(res, path.join(__dirname, 'index.html'));
  }

  // --- Static files under workspace root ---
  const safePath = path.normalize(path.join(__dirname, pathname));
  if (!safePath.startsWith(__dirname)) {
    res.writeHead(403);
    return res.end('Forbidden');
  }
  if (fs.existsSync(safePath)) {
    const stat = fs.statSync(safePath);
    if (stat.isDirectory()) {
      const idx = path.join(safePath, 'index.html');
      if (fs.existsSync(idx)) return serveFile(res, idx);
    } else {
      return serveFile(res, safePath);
    }
  }

  res.writeHead(404, { 'Content-Type': 'text/plain; charset=utf-8' });
  res.end('404 Not Found');
});

server.listen(PORT, '0.0.0.0', () => {
  console.log(`Psychologists MSC server listening on :${PORT} | data=${DATA_DIR} | tg=${Boolean(TG_BOT_TOKEN && TG_CHAT_ID)}`);
});
