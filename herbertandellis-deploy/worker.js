// Herbert & Ellis site worker. build_worker.py fills in the __PLACEHOLDERS__ and writes _worker.js.
// It serves the site's files, saves signed agreements, starts Stripe payments and runs the private ops section.
const FILES = __FILES__;
const CHECKOUTS = __CHECKOUTS__;
const AGREEMENTS = __AGREEMENTS__;
const OPS_SETUP_HASH = __OPS_SETUP_HASH__;
const LIVE_HOST = "www.herbertandellis.com";
const STRIPE_VERSION = "2026-11-18.endive";

/* ---------- small helpers ---------- */
function json(data, status, headers) {
  return new Response(JSON.stringify(data), { status: status || 200, headers: Object.assign({ "content-type": "application/json", "cache-control": "no-store" }, headers || {}) });
}
const clean = (v, max) => (typeof v === "string" ? v.trim().slice(0, max) : "");
const hex = (buf) => [...new Uint8Array(buf)].map((b) => b.toString(16).padStart(2, "0")).join("");
const unhex = (s) => new Uint8Array((s.match(/../g) || []).map((h) => parseInt(h, 16)));
const randomHex = (n) => hex(crypto.getRandomValues(new Uint8Array(n)));
async function sha256(text) { return hex(await crypto.subtle.digest("SHA-256", new TextEncoder().encode(text))); }
function sameOrigin(req, url) { const o = req.headers.get("origin"); return !o || o === url.origin; }
async function readJson(req, max) { try { return JSON.parse((await req.text()).slice(0, max || 80000)); } catch (e) { return null; } }
function safeEqual(a, b) { if (a.length !== b.length) return false; let d = 0; for (let i = 0; i < a.length; i++) d |= a.charCodeAt(i) ^ b.charCodeAt(i); return d === 0; }

/* ---------- settings kept in our own storage (entered on the ops page) ---------- */
const SETTINGS = {
  STRIPE_LIVE_SECRET_KEY: { secret: true, pattern: /^(sk|rk)_live_[A-Za-z0-9]{20,}$/ },
  STRIPE_LIVE_PUBLISHABLE_KEY: { secret: false, pattern: /^pk_live_[A-Za-z0-9]{20,}$/ },
  STRIPE_TEST_SECRET_KEY: { secret: true, pattern: /^(sk|rk)_test_[A-Za-z0-9]{20,}$/ },
  STRIPE_TEST_PUBLISHABLE_KEY: { secret: false, pattern: /^pk_test_[A-Za-z0-9]{20,}$/ },
};
async function setting(env, name) {
  if (env && env[name]) return env[name];
  if (!env || !env.OPS) return "";
  return (await env.OPS.get("cfg:" + name)) || "";
}

/* ---------- Stripe ---------- */
async function stripe(key, method, path, params) {
  const r = await fetch("https://api.stripe.com/v1/" + path, {
    method, headers: { authorization: "Bearer " + key, "stripe-version": STRIPE_VERSION, "content-type": "application/x-www-form-urlencoded" },
    body: params ? new URLSearchParams(params).toString() : undefined,
  });
  let data = {}; try { data = await r.json(); } catch (e) {}
  return { ok: r.ok, data };
}
// VAT is a Stripe tax rate added on top of the price. Find it, or create it once, and remember its id.
async function vatRate(env, key, c) {
  if (c.tax_rate) return c.tax_rate;
  if (!c.vat_percent) return "";
  const ck = "stripe:taxrate:" + c.mode + ":" + c.vat_percent;
  let id = env.OPS ? await env.OPS.get(ck) : "";
  if (id) return id;
  const l = await stripe(key, "GET", "tax_rates?active=true&limit=100");
  const hit = l.ok && (l.data.data || []).find((t) => t.percentage === c.vat_percent && !t.inclusive && t.display_name === "VAT");
  if (hit) id = hit.id;
  else {
    const r = await stripe(key, "POST", "tax_rates", { display_name: "VAT", percentage: String(c.vat_percent), inclusive: "false", country: "GB", description: "UK VAT, standard rate" });
    if (!r.ok) return null;
    id = r.data.id;
  }
  if (env.OPS) await env.OPS.put(ck, id);
  return id;
}
// When a payment completes, mark the signed agreement it belongs to as paid
async function markPaid(env, session) {
  const id = session.metadata && session.metadata.sign_id;
  if (!id || !env || !env.OPS) return;
  const key = await env.OPS.get("signid:" + id); if (!key) return;
  const rec = JSON.parse((await env.OPS.get(key)) || "null"); if (!rec || rec.paid) return;
  rec.paid = true; rec.paidAt = new Date().toISOString(); rec.stripeSession = session.id; rec.stripeSubscription = session.subscription || null; rec.stripeCustomer = session.customer || null;
  rec.amountTotal = session.amount_total; rec.currency = session.currency; rec.livemode = !!session.livemode;
  await env.OPS.put(key, JSON.stringify(rec));
}
// /api/checkout/<name>            POST  start the monthly payment (on-page form, or Stripe's own page with {hosted:true})
// /api/checkout/<name>/config     GET   what the page needs to show the payment step
// /api/checkout/<name>/status     GET   how a payment ended
async function checkout(req, env, url, name, action) {
  const c = CHECKOUTS[name];
  if (!c) return json({ error: "Not found" }, 404);
  const key = await setting(env, c.secret);
  if (action === "config") {
    const pk = (await setting(env, c.publishable)) || c.publishable_default || "";
    return json({ ready: !!key, publishable: key ? pk : "", fallback: key ? "" : c.fallback_url || "" });
  }
  if (!key) return json({ error: "Payments are not set up yet." }, 503);
  if (action === "status") {
    if (req.method !== "GET") return json({ error: "Method not allowed" }, 405);
    const id = url.searchParams.get("session_id") || "";
    if (!/^cs_(test|live)_[A-Za-z0-9]+$/.test(id)) return json({ error: "Unknown payment" }, 400);
    const s = await stripe(key, "GET", "checkout/sessions/" + id);
    if (!s.ok) return json({ error: "Unknown payment" }, 404);
    if (s.data.status === "complete") { try { await markPaid(env, s.data); } catch (e) {} }
    return json({ status: s.data.status, payment_status: s.data.payment_status, email: (s.data.customer_details || {}).email || null });
  }
  if (req.method !== "POST") return json({ error: "Method not allowed" }, 405);
  if (!sameOrigin(req, url)) return json({ error: "Not allowed" }, 403);
  const body = (await readJson(req, 4000)) || {};
  const params = { mode: "subscription", "line_items[0][quantity]": "1", "metadata[agreement]": name };
  if (c.price) params["line_items[0][price]"] = c.price;
  else {
    params["line_items[0][price_data][currency]"] = c.currency;
    params["line_items[0][price_data][unit_amount]"] = String(c.unit_amount);
    params["line_items[0][price_data][recurring][interval]"] = c.interval;
    params["line_items[0][price_data][product_data][name]"] = c.product_name;
  }
  const tax = await vatRate(env, key, c);
  if (tax === null) return json({ error: "We could not start the payment. Please try again." }, 502);
  if (tax) params["line_items[0][tax_rates][0]"] = tax;   // VAT, added on top of the price
  if (typeof body.signId === "string" && /^[0-9a-f-]{36}$/.test(body.signId)) params["metadata[sign_id]"] = body.signId;
  const email = clean(body.email, 320);
  if (/^[^@\s]{1,64}@[^@\s]{1,255}$/.test(email)) params.customer_email = email;
  const back = url.origin + c.return_path + "?session_id={CHECKOUT_SESSION_ID}";
  if (body.hosted) { params.success_url = back; params.cancel_url = url.origin + c.back_path; }
  else { params.ui_mode = "embedded_page"; params.return_url = back; }
  const s = await stripe(key, "POST", "checkout/sessions", params);
  if (!s.ok) return json({ error: "We could not start the payment. Please try again." }, 502);
  return json(body.hosted ? { url: s.data.url } : { clientSecret: s.data.client_secret });
}

/* ---------- signing: POST /api/sign/<agreement> saves the signed agreement in our own storage ---------- */
async function sign(req, env, url, slug) {
  const a = AGREEMENTS[slug];
  if (!a) return json({ error: "Not found" }, 404);
  if (req.method !== "POST") return json({ error: "Method not allowed" }, 405);
  if (!sameOrigin(req, url)) return json({ error: "Not allowed" }, 403);
  if (!env || !env.OPS) return json({ error: "Signing is not set up yet." }, 503);
  const b = await readJson(req);
  if (!b) return json({ error: "Bad request" }, 400);
  if (b.honey) return json({ ok: true, id: "none" });
  const rec = {
    slug, title: a.title, test: !!a.test, name: clean(b.name, 200), business: clean(b.business, 200), email: clean(b.email, 320), phone: clean(b.phone, 60),
    address: clean(b.address, 600), date: clean(b.date, 20), fee: clean(b.fee, 300), text: clean(b.text, 30000),
  };
  if (!rec.name || !/^[^@\s]{1,64}@[^@\s]{1,255}$/.test(rec.email) || rec.phone.replace(/\D/g, "").length < 7 || !rec.address || b.agreed !== true || rec.text.length < 200)
    return json({ error: "Please fill in every box and tick to agree." }, 400);
  const now = new Date().toISOString();
  rec.id = crypto.randomUUID(); rec.signedAt = now; rec.textHash = await sha256(rec.text);
  rec.ip = req.headers.get("cf-connecting-ip") || ""; rec.country = req.headers.get("cf-ipcountry") || ""; rec.userAgent = clean(req.headers.get("user-agent"), 300);
  rec.paid = false;
  const key = "signed:" + now + ":" + rec.id;
  await env.OPS.put(key, JSON.stringify(rec));
  await env.OPS.put("signid:" + rec.id, key);
  if (!(await env.OPS.get(key))) return json({ error: "We could not save your signature. Please try again." }, 500);
  return json({ ok: true, id: rec.id });
}

/* ---------- ops: the private back office at /ops/ ---------- */
async function pbkdf2(password, saltHex) {
  const k = await crypto.subtle.importKey("raw", new TextEncoder().encode(password), "PBKDF2", false, ["deriveBits"]);
  return hex(await crypto.subtle.deriveBits({ name: "PBKDF2", hash: "SHA-256", salt: unhex(saltHex), iterations: 100000 }, k, 256));
}
function cookie(req, name) { const m = (req.headers.get("cookie") || "").match(new RegExp("(?:^|;\\s*)" + name + "=([^;]+)")); return m ? m[1] : ""; }
async function signedIn(req, env) {
  const t = cookie(req, "ops_s");
  return /^[0-9a-f]{64}$/.test(t) && !!(await env.OPS.get("ops:sess:" + (await sha256(t))));
}
async function startSession(env) {
  const t = randomHex(32);
  await env.OPS.put("ops:sess:" + (await sha256(t)), "1", { expirationTtl: 7 * 86400 });
  return { "set-cookie": "ops_s=" + t + "; Path=/; Max-Age=" + 7 * 86400 + "; HttpOnly; Secure; SameSite=Strict" };
}
async function tooManyTries(req, env, add) {
  const k = "ops:fail:" + (req.headers.get("cf-connecting-ip") || "unknown");
  const n = parseInt((await env.OPS.get(k)) || "0", 10);
  if (add) await env.OPS.put(k, String(n + 1), { expirationTtl: 900 });
  return n >= 8;
}
async function ops(req, env, url, action) {
  if (!env || !env.OPS) return json({ error: "Ops is not set up yet." }, 503);
  if (req.method === "POST" && !sameOrigin(req, url)) return json({ error: "Not allowed" }, 403);
  const auth = JSON.parse((await env.OPS.get("ops:auth")) || "null");
  const needsSetup = !auth || auth.setupHash !== OPS_SETUP_HASH;   // a new setup code lets the password be set again
  if (action === "state") return json({ setup: needsSetup, signedIn: !needsSetup && (await signedIn(req, env)) });
  if (action === "setup" || action === "login") {
    if (req.method !== "POST") return json({ error: "Method not allowed" }, 405);
    if (await tooManyTries(req, env, false)) return json({ error: "Too many tries. Wait 15 minutes and try again." }, 429);
    const b = (await readJson(req, 2000)) || {};
    const password = typeof b.password === "string" ? b.password : "";
    if (action === "setup") {
      if (!needsSetup) return json({ error: "A password is already set." }, 400);
      if (!safeEqual(await sha256(clean(b.code, 100)), OPS_SETUP_HASH)) { await tooManyTries(req, env, true); return json({ error: "That setup code is not right." }, 403); }
      if (password.length < 10) return json({ error: "Choose a password of at least 10 characters." }, 400);
      const salt = randomHex(16);
      await env.OPS.put("ops:auth", JSON.stringify({ salt, hash: await pbkdf2(password, salt), setupHash: OPS_SETUP_HASH, setAt: new Date().toISOString() }));
      return json({ ok: true }, 200, await startSession(env));
    }
    if (needsSetup) return json({ error: "Set a password first." }, 400);
    if (!safeEqual(await pbkdf2(password, auth.salt), auth.hash)) { await tooManyTries(req, env, true); return json({ error: "That password is not right." }, 403); }
    return json({ ok: true }, 200, await startSession(env));
  }
  if (needsSetup || !(await signedIn(req, env))) return json({ error: "Sign in first." }, 401);
  if (action === "logout") {
    const t = cookie(req, "ops_s"); if (t) await env.OPS.delete("ops:sess:" + (await sha256(t)));
    return json({ ok: true }, 200, { "set-cookie": "ops_s=; Path=/; Max-Age=0; HttpOnly; Secure; SameSite=Strict" });
  }
  if (action === "agreements") {
    const l = await env.OPS.list({ prefix: "signed:", limit: 500 });
    const recs = (await Promise.all(l.keys.map((k) => env.OPS.get(k.name)))).filter(Boolean).map((v) => JSON.parse(v));
    recs.sort((x, y) => (x.signedAt < y.signedAt ? 1 : -1));
    return json({ agreements: recs });
  }
  if (action === "settings") {
    if (req.method === "GET") {
      const out = {};
      for (const name of Object.keys(SETTINGS)) { const v = await setting(env, name); out[name] = { set: !!v, hint: v ? (SETTINGS[name].secret ? "ends " + v.slice(-4) : v.slice(0, 12) + "…" + v.slice(-4)) : "" }; }
      return json({ settings: out });
    }
    const b = (await readJson(req, 4000)) || {};
    const def = SETTINGS[b.name];
    if (!def) return json({ error: "Unknown setting" }, 400);
    const value = clean(b.value, 300);
    if (!value) { await env.OPS.delete("cfg:" + b.name); return json({ ok: true, cleared: true }); }
    if (!def.pattern.test(value)) return json({ error: "That does not look like the right kind of key for this box." }, 400);
    let note = "";
    if (def.secret) {   // make sure Stripe accepts it before saving
      const t = await stripe(value, "GET", "tax_rates?limit=1");
      if (!t.ok) return json({ error: "Stripe did not accept that key: " + ((t.data.error && t.data.error.message) || "unknown error").slice(0, 200) }, 400);
      note = "Stripe accepted the key.";
    }
    await env.OPS.put("cfg:" + b.name, value);
    return json({ ok: true, note });
  }
  return json({ error: "Not found" }, 404);
}

/* ---------- is the outside form-to-email service (FormSubmit) answering? Used by the finance form ---------- */
let formCheck = { at: 0, up: true };
async function formServiceUp() {
  if (Date.now() - formCheck.at < 20000) return formCheck.up;
  let up = false;
  try {
    const ctl = new AbortController(); const timer = setTimeout(() => ctl.abort(), 7000);
    const r = await fetch("https://formsubmit.co/", { redirect: "manual", signal: ctl.signal });
    clearTimeout(timer); up = r.status < 500;
  } catch (e) { up = false; }
  formCheck = { at: Date.now(), up };
  return up;
}

async function api(req, env, url) {
  const p = url.pathname;
  if (p === "/api/formcheck") return json({ up: await formServiceUp() });
  let m = p.match(/^\/api\/sign\/([a-z0-9-]+)$/);
  if (m) return sign(req, env, url, m[1]);
  m = p.match(/^\/api\/checkout\/([a-z0-9-]+)(?:\/(status|config))?$/);
  if (m) return checkout(req, env, url, m[1], m[2] || "start");
  m = p.match(/^\/api\/ops\/([a-z]+)$/);
  if (m) return ops(req, env, url, m[1]);
  return json({ error: "Not found" }, 404);
}

/* ---------- the site's files, served the way Cloudflare Pages serves static files ---------- */
const cache = new Map();
function body(path) {
  let b = cache.get(path);
  if (!b) { const s = atob(FILES[path].b); b = new Uint8Array(s.length); for (let i = 0; i < s.length; i++) b[i] = s.charCodeAt(i); cache.set(path, b); }
  return b;
}
function serve(req, url, path, status) {
  const f = FILES[path];
  const h = new Headers({
    "content-type": f.t, "etag": f.e,
    "cache-control": f.t.startsWith("image/") ? "public, max-age=86400" : "public, max-age=0, must-revalidate",
    "access-control-allow-origin": "*", "referrer-policy": "strict-origin-when-cross-origin", "x-content-type-options": "nosniff",
  });
  if (url.hostname !== LIVE_HOST || path.startsWith("/ops/")) h.set("x-robots-tag", "noindex");
  if (status === 200 && req.headers.get("if-none-match") === f.e) return new Response(null, { status: 304, headers: h });
  return new Response(req.method === "HEAD" ? null : body(path), { status, headers: h });
}
function redirect(url, to) { return new Response(null, { status: 308, headers: { location: to + url.search } }); }
export default {
  async fetch(req, env) {
    const url = new URL(req.url);
    if (url.pathname.startsWith("/api/")) {
      try { return await api(req, env, url); } catch (e) { return json({ error: "Something went wrong. Please try again." }, 500); }
    }
    if (req.method !== "GET" && req.method !== "HEAD") return new Response("Method not allowed", { status: 405, headers: { allow: "GET, HEAD" } });
    let p; try { p = decodeURIComponent(url.pathname); } catch (e) { p = url.pathname; }
    // Clean URLs, as Cloudflare Pages serves them
    if (p.endsWith("/index.html")) return redirect(url, p.slice(0, -10));
    if (p.endsWith(".html") && FILES[p]) return redirect(url, p.slice(0, -5));
    if (p.endsWith("/")) { if (FILES[p + "index.html"]) return serve(req, url, p + "index.html", 200); }
    else {
      if (FILES[p]) return serve(req, url, p, 200);
      if (FILES[p + "/index.html"]) return redirect(url, p + "/");
      if (FILES[p + ".html"]) return serve(req, url, p + ".html", 200);
    }
    return serve(req, url, "/404.html", 404);
  },
};
