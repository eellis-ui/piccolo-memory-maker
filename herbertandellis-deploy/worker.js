// Herbert & Ellis site worker. build_worker.py fills in the __PLACEHOLDERS__ and writes _worker.js.
// It serves the site's files, saves signed agreements, starts Stripe payments and runs the private ops section.
import { connect } from "cloudflare:sockets";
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
const EMAIL = /^[^@\s]{1,64}@[^@\s]{1,255}$/;
const SETTINGS = {
  STRIPE_LIVE_SECRET_KEY: { secret: true, stripe: "live", pattern: /^(sk|rk)_live_[A-Za-z0-9]{20,}$/ },
  STRIPE_LIVE_PUBLISHABLE_KEY: { secret: false, pattern: /^pk_live_[A-Za-z0-9]{20,}$/ },
  STRIPE_TEST_SECRET_KEY: { secret: true, stripe: "test", pattern: /^(sk|rk)_test_[A-Za-z0-9]{20,}$/ },
  STRIPE_TEST_PUBLISHABLE_KEY: { secret: false, pattern: /^pk_test_[A-Za-z0-9]{20,}$/ },
  MAIL_USER: { secret: false, plain: true, pattern: EMAIL },                               // the Google mailbox alerts are sent from
  MAIL_APP_PASSWORD: { secret: true, tidy: (v) => v.replace(/\s+/g, "").toLowerCase(), pattern: /^[a-z]{16}$/ },   // a Google app password
  ALERT_TO: { secret: false, plain: true, pattern: EMAIL },                                // where alerts go
};
const ALERT_TO_DEFAULT = "ewan@herbertandellis.com";
async function setting(env, name) {
  if (env && env[name]) return env[name];
  if (!env || !env.OPS) return "";
  return (await env.OPS.get("cfg:" + name)) || "";
}

/* ---------- email alerts, sent from our own Google mailbox over SMTP ---------- */
const b64 = (text) => { const u = new TextEncoder().encode(text); let s = ""; for (let i = 0; i < u.length; i++) s += String.fromCharCode(u[i]); return btoa(s); };
async function smtpSend(user, pass, to, subject, text) {
  const socket = connect({ hostname: "smtp.gmail.com", port: 465 }, { secureTransport: "on", allowHalfOpen: false });
  const writer = socket.writable.getWriter(), reader = socket.readable.getReader(), dec = new TextDecoder(), enc = new TextEncoder();
  let buf = "";
  async function reply(expect) {   // read one whole reply ("250-..." lines continue, "250 ..." ends it)
    for (;;) {
      const lines = buf.split("\r\n");
      for (let i = 0; i < lines.length - 1; i++) {
        if (/^\d{3} /.test(lines[i])) {
          const whole = lines.slice(0, i + 1).join(" | "); buf = lines.slice(i + 1).join("\r\n");
          if (!whole.startsWith(String(expect))) throw new Error(whole.slice(0, 200));
          return whole;
        }
      }
      const { value, done } = await reader.read();
      if (done) throw new Error("The mail server closed the connection.");
      buf += dec.decode(value, { stream: true });
    }
  }
  const say = async (line, expect) => { await writer.write(enc.encode(line + "\r\n")); return reply(expect); };
  try {
    await reply(220);
    await say("EHLO herbertandellis.com", 250);
    await say("AUTH LOGIN", 334); await say(b64(user), 334); await say(b64(pass), 235);
    await say("MAIL FROM:<" + user + ">", 250); await say("RCPT TO:<" + to + ">", 250); await say("DATA", 354);
    const body = (b64(text).match(/.{1,76}/g) || []).join("\r\n");
    const msg = [
      'From: "Herbert & Ellis website" <' + user + ">", "To: <" + to + ">", "Subject: =?UTF-8?B?" + b64(subject) + "?=",
      "Date: " + new Date().toUTCString().replace("GMT", "+0000"), "Message-ID: <" + randomHex(16) + "@herbertandellis.com>",
      "MIME-Version: 1.0", "Content-Type: text/plain; charset=utf-8", "Content-Transfer-Encoding: base64", "", body,
    ].join("\r\n");
    await say(msg + "\r\n.", 250);
    try { await writer.write(enc.encode("QUIT\r\n")); } catch (e) {}
  } finally { try { await socket.close(); } catch (e) {} }
}
// Send one alert. Never throws: the result is kept so the ops page can show whether alerts are working.
async function sendAlert(env, subject, lines) {
  const out = { at: new Date().toISOString(), subject, ok: false, error: "" };
  try {
    const user = await setting(env, "MAIL_USER"), pass = await setting(env, "MAIL_APP_PASSWORD"), to = (await setting(env, "ALERT_TO")) || ALERT_TO_DEFAULT;
    if (!user || !pass) out.error = "Email alerts are not set up yet.";
    else {
      const text = lines.filter((l) => l != null).join("\n") + "\n\nSee everything in ops: https://" + LIVE_HOST + "/ops/\n";
      await Promise.race([smtpSend(user, pass, to, subject, text), new Promise((_, no) => setTimeout(() => no(new Error("The mail server took too long.")), 20000))]);
      out.ok = true; out.to = to;
    }
  } catch (e) {
    out.error = String((e && e.message) || e).slice(0, 300);
    if (/^535/.test(out.error)) out.error = "Google did not accept the mailbox and app password. Check both, and that the app password was created while signed in to that mailbox.";
  }
  try { if (env && env.OPS) await env.OPS.put("mail:last", JSON.stringify(out)); } catch (e) {}
  return out;
}
const later = (ctx, promise) => { if (ctx && ctx.waitUntil) ctx.waitUntil(promise.catch(() => {})); else promise.catch(() => {}); };
const ukTime = (iso) => new Date(iso).toLocaleString("en-GB", { timeZone: "Europe/London", day: "numeric", month: "long", year: "numeric", hour: "2-digit", minute: "2-digit" });
const short = (title) => String(title || "").replace(/^TEST COPY, not binding: /, "TEST: ");
const pounds = (amount, currency) => ((currency || "gbp") === "gbp" ? "£" : currency.toUpperCase() + " ") + ((amount || 0) / 100).toFixed(2);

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
// A payment is handled once, whichever way we hear about it first (Stripe's webhook or the confirmation page).
async function markPaid(env, ctx, session) {
  if (!env || !env.OPS || !session || !session.id) return;
  if (await env.OPS.get("paid:" + session.id)) return;
  await env.OPS.put("paid:" + session.id, new Date().toISOString());
  const id = session.metadata && session.metadata.sign_id;
  const key = id ? await env.OPS.get("signid:" + id) : null;
  const rec = key ? JSON.parse((await env.OPS.get(key)) || "null") : null;
  if (rec && !rec.paid) {
    rec.paid = true; rec.paidAt = new Date().toISOString(); rec.stripeSession = session.id; rec.stripeSubscription = session.subscription || null; rec.stripeCustomer = session.customer || null;
    rec.amountTotal = session.amount_total; rec.currency = session.currency; rec.livemode = !!session.livemode;
    await env.OPS.put(key, JSON.stringify(rec));
  }
  const a = AGREEMENTS[(session.metadata && session.metadata.agreement) || ""] || {};
  const who = rec ? rec.name : ((session.customer_details || {}).name || (session.customer_details || {}).email || "a client");
  const title = short(rec ? rec.title : a.title || "Agreement");
  later(ctx, sendAlert(env, "Paid: " + title + ", " + who + ", " + pounds(session.amount_total, session.currency), [
    who + " has made the first monthly payment" + (session.livemode ? "." : " (TEST payment, no real money)."), "",
    "Agreement: " + title, "Amount: " + pounds(session.amount_total, session.currency) + " (including VAT), then the same every month",
    "Paid at: " + ukTime(new Date().toISOString()), "Email: " + ((session.customer_details || {}).email || (rec && rec.email) || ""),
    rec ? "Signed at: " + ukTime(rec.signedAt) : "No signed agreement was linked to this payment.",
    session.subscription ? "Stripe subscription: " + session.subscription : null,
  ]));
}
// Stripe tells us about payments at /api/stripe/webhook. Saving a Stripe key in ops registers it.
const hookSecretName = (live) => "cfg:STRIPE_" + (live ? "LIVE" : "TEST") + "_WEBHOOK_SECRET";
async function ensureWebhook(env, key, live) {
  const target = "https://" + LIVE_HOST + "/api/stripe/webhook";
  const l = await stripe(key, "GET", "webhook_endpoints?limit=100");
  if (!l.ok) return false;
  const mine = (l.data.data || []).filter((w) => w.url === target);
  if (mine.length && (await env.OPS.get(hookSecretName(live)))) return true;
  for (const w of mine) await stripe(key, "DELETE", "webhook_endpoints/" + w.id);
  const c = await stripe(key, "POST", "webhook_endpoints", { url: target, "enabled_events[0]": "checkout.session.completed", "enabled_events[1]": "checkout.session.async_payment_succeeded", description: "Herbert & Ellis website: payment alerts" });
  if (!c.ok || !c.data.secret) return false;
  await env.OPS.put(hookSecretName(live), c.data.secret);
  return true;
}
async function webhook(req, env, ctx) {
  if (req.method !== "POST") return json({ error: "Method not allowed" }, 405);
  if (!env || !env.OPS) return json({ error: "Not set up" }, 503);
  const raw = await req.text(), sig = req.headers.get("stripe-signature") || "";
  const t = (sig.match(/(?:^|,)t=(\d+)/) || [])[1], v1 = [...sig.matchAll(/(?:^|,)v1=([0-9a-f]+)/g)].map((m) => m[1]);
  let event = null; try { event = JSON.parse(raw); } catch (e) {}
  if (!t || !v1.length || !event) return json({ error: "Bad request" }, 400);
  const secret = await env.OPS.get(hookSecretName(!!event.livemode));
  if (!secret) return json({ error: "Not set up" }, 400);
  const k = await crypto.subtle.importKey("raw", new TextEncoder().encode(secret), { name: "HMAC", hash: "SHA-256" }, false, ["sign"]);
  const want = hex(await crypto.subtle.sign("HMAC", k, new TextEncoder().encode(t + "." + raw)));
  if (!v1.some((v) => safeEqual(v, want)) || Math.abs(Date.now() / 1000 - Number(t)) > 600) return json({ error: "Bad signature" }, 400);
  const s = event.data && event.data.object;
  if ((event.type === "checkout.session.completed" || event.type === "checkout.session.async_payment_succeeded") && s && s.payment_status === "paid") await markPaid(env, ctx, s);
  return json({ received: true });
}
// /api/checkout/<name>            POST  start the monthly payment (on-page form, or Stripe's own page with {hosted:true})
// /api/checkout/<name>/config     GET   what the page needs to show the payment step
// /api/checkout/<name>/status     GET   how a payment ended
async function checkout(req, env, ctx, url, name, action) {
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
    if (s.data.status === "complete" && s.data.payment_status === "paid") { try { await markPaid(env, ctx, s.data); } catch (e) {} }
    return json({ status: s.data.status, payment_status: s.data.payment_status, email: (s.data.customer_details || {}).email || null });
  }
  if (req.method !== "POST") return json({ error: "Method not allowed" }, 405);
  if (!sameOrigin(req, url)) return json({ error: "Not allowed" }, 403);
  const body = (await readJson(req, 4000)) || {};
  // The agreement is in pounds, so the price always shows in pounds (no automatic currency conversion for visitors abroad)
  const params = { mode: "subscription", "line_items[0][quantity]": "1", "metadata[agreement]": name, "adaptive_pricing[enabled]": "false" };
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
// POST /api/open/<agreement>: the agreement page says it has been opened. Counted, and alerted at most every few hours.
async function opened(req, env, ctx, url, slug) {
  const a = AGREEMENTS[slug];
  if (!a) return json({ error: "Not found" }, 404);
  if (req.method !== "POST" || !sameOrigin(req, url) || !env || !env.OPS) return json({ ok: true });
  if (await signedIn(req, env)) return json({ ok: true, own: true });   // your own visits, while signed in to ops, are not counted
  const now = new Date().toISOString(), k = "open:" + slug;
  const o = JSON.parse((await env.OPS.get(k)) || "null") || { count: 0, first: now, notified: "" };
  o.count += 1; o.last = now; o.country = req.headers.get("cf-ipcountry") || "";
  const tell = !o.notified || Date.now() - Date.parse(o.notified) > 6 * 3600 * 1000;
  await env.OPS.put(k, JSON.stringify(o));
  if (tell) later(ctx, sendAlert(env, "Opened: " + short(a.title), [
    "Someone has opened the agreement link.", "", "Agreement: " + short(a.title), "Opened at: " + ukTime(now),
    o.country ? "Country: " + o.country : null, "Times opened so far: " + o.count, "", "You will get another email when it is signed.",
  ]).then(async (sent) => {   // only an alert that really went out starts the quiet period
    if (!sent.ok) return;
    const cur = JSON.parse((await env.OPS.get(k)) || "null") || o;
    cur.notified = now; await env.OPS.put(k, JSON.stringify(cur));
  }));
  return json({ ok: true });
}
async function sign(req, env, ctx, url, slug) {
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
  later(ctx, sendAlert(env, "Signed: " + short(rec.title) + ", " + rec.name, [
    rec.name + " has signed the agreement" + (rec.test ? " (TEST copy)." : "."), "",
    "Agreement: " + short(rec.title), "Signed at: " + ukTime(now), "Name: " + rec.name, rec.business ? "Business: " + rec.business : null,
    "Email: " + rec.email, "Phone: " + rec.phone, "Address: " + rec.address.replace(/\s*\n\s*/g, ", "), "Fee agreed: " + rec.fee, "",
    "Next is the first monthly payment. You will get another email when it is paid.",
  ]));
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
async function ops(req, env, ctx, url, action) {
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
  if (action === "overview") {
    const links = [];
    for (const slug of Object.keys(AGREEMENTS)) {
      const o = JSON.parse((await env.OPS.get("open:" + slug)) || "null") || { count: 0 };
      links.push({ slug, title: AGREEMENTS[slug].title, test: !!AGREEMENTS[slug].test, url: "https://" + LIVE_HOST + "/agreements/" + slug + "/", opens: o.count, firstOpened: o.first || null, lastOpened: o.last || null });
    }
    return json({ links });
  }
  if (action === "testmail") {
    if (req.method !== "POST") return json({ error: "Method not allowed" }, 405);
    const r = await sendAlert(env, "Test alert from the Herbert & Ellis website", ["This is a test. If you are reading it, email alerts are working.", "", "Sent at: " + ukTime(new Date().toISOString())]);
    return json(r.ok ? { ok: true, to: r.to } : { error: r.error || "The test email could not be sent." }, r.ok ? 200 : 400);
  }
  if (action === "settings") {
    if (req.method === "GET") {
      const out = {};
      for (const name of Object.keys(SETTINGS)) { const v = await setting(env, name), d = SETTINGS[name]; out[name] = { set: !!v, hint: v ? (d.plain ? v : d.secret ? "ends " + v.slice(-4) : v.slice(0, 12) + "…" + v.slice(-4)) : "" }; }
      out.ALERT_TO.default = ALERT_TO_DEFAULT;
      return json({ settings: out, mailLast: JSON.parse((await env.OPS.get("mail:last")) || "null") });
    }
    const b = (await readJson(req, 4000)) || {};
    const def = SETTINGS[b.name];
    if (!def) return json({ error: "Unknown setting" }, 400);
    let value = clean(b.value, 300);
    if (!value) { await env.OPS.delete("cfg:" + b.name); return json({ ok: true, cleared: true }); }
    if (def.tidy) value = def.tidy(value);
    if (!def.pattern.test(value)) return json({ error: "That does not look right for this box." }, 400);
    let note = "";
    if (def.stripe) {   // make sure Stripe accepts it before saving
      const t = await stripe(value, "GET", "tax_rates?limit=1");
      if (!t.ok) return json({ error: "Stripe did not accept that key: " + ((t.data.error && t.data.error.message) || "unknown error").slice(0, 200) }, 400);
      note = "Stripe accepted the key.";
    }
    await env.OPS.put("cfg:" + b.name, value);
    if (def.stripe && url.hostname === LIVE_HOST) {   // let Stripe tell us about payments
      let hooked = false; try { hooked = await ensureWebhook(env, value, def.stripe === "live"); } catch (e) {}
      note += hooked ? " Payment alerts are connected." : " Payment alerts will rely on the confirmation page, because this key cannot register a webhook.";
    }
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

async function api(req, env, ctx, url) {
  const p = url.pathname;
  if (p === "/api/formcheck") return json({ up: await formServiceUp() });
  if (p === "/api/stripe/webhook") return webhook(req, env, ctx);
  let m = p.match(/^\/api\/open\/([a-z0-9-]+)$/);
  if (m) return opened(req, env, ctx, url, m[1]);
  m = p.match(/^\/api\/sign\/([a-z0-9-]+)$/);
  if (m) return sign(req, env, ctx, url, m[1]);
  m = p.match(/^\/api\/checkout\/([a-z0-9-]+)(?:\/(status|config))?$/);
  if (m) return checkout(req, env, ctx, url, m[1], m[2] || "start");
  m = p.match(/^\/api\/ops\/([a-z]+)$/);
  if (m) return ops(req, env, ctx, url, m[1]);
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
  async fetch(req, env, ctx) {
    const url = new URL(req.url);
    if (url.pathname.startsWith("/api/")) {
      try { return await api(req, env, ctx, url); } catch (e) { return json({ error: "Something went wrong. Please try again." }, 500); }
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
