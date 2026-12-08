#!/usr/bin/env python3
"""Build the private ops page at herbertandellis/ops/index.html.

Usage: build_ops.py

The page is one screen that talks to the worker's /api/ops/... endpoints: first-time setup (a one-time code,
then your own password), sign-in, the list of signed agreements with their payment status, and the settings
where the Stripe keys are entered. It is hidden from search engines.
"""
import os, re

HERE = os.path.dirname(os.path.abspath(__file__))
R = os.path.join(HERE, '..', 'herbertandellis') + '/'
T = open(R + 'finance-form/thanks/index.html').read()
head = T[:T.index('<link rel="stylesheet" href="../../assets/site.css">')]
head = head.replace('Thank you | Herbert &amp; Ellis', 'Ops | Herbert &amp; Ellis').replace('Your finance form is with Herbert &amp; Ellis.', 'Herbert &amp; Ellis back office.')
head = head.replace('https://www.herbertandellis.com/finance-form/thanks/', 'https://www.herbertandellis.com/ops/')
assert 'noindex, nofollow' in head

CSS = '''<style>
/* ---------- Ops (back office) ---------- */
body { background: var(--cream); }
.ops-top { background: var(--ink); color: var(--cream); }
.ops-top__in { display: flex; align-items: center; justify-content: space-between; gap: 1rem; height: 72px; }
.ops-top .logo { color: var(--cream); height: 34px; }
.ops-top .logo__wm { font-size: 1.35rem; }
.ops-badge { margin-left: .8rem; font-size: .72rem; font-weight: 800; letter-spacing: .14em; text-transform: uppercase; color: var(--orange); }
.ops-out { background: none; border: 1.5px solid rgba(245,239,230,.4); color: var(--cream); border-radius: 999px; padding: .45rem 1rem; font: inherit; font-weight: 700; font-size: .88rem; cursor: pointer; }
.ops-out:hover { background: var(--cream); color: var(--ink); }
.ops-wrap { width: min(100% - 2 * var(--g), 1180px); margin-inline: auto; padding-block: clamp(24px, 4vw, 48px) 80px; }
.ops-card { background: var(--white); border-radius: var(--r); padding: clamp(20px, 3vw, 36px); }
.ops-gate { max-width: 520px; margin: clamp(24px, 8vh, 90px) auto 0; }
.ops-gate h1 { font-size: clamp(1.9rem, 4vw, 2.6rem); font-weight: 800; font-variation-settings: "wdth" 86; letter-spacing: -.02em; line-height: 1; }
.ops-gate p { margin: .8rem 0 1.4rem; color: var(--ink-2); font-weight: 600; line-height: 1.5; }
.ops-gate .f + .f { margin-top: 12px; }
.ops-gate .btn { margin-top: 18px; }
.ops-msg { margin-top: 12px; font-weight: 700; min-height: 1.3em; }
.ops-msg.err { color: var(--orange-2); }
.ops-msg.ok { color: #1c6b3a; }
.ops-h { display: flex; flex-wrap: wrap; align-items: end; justify-content: space-between; gap: 1rem; margin-bottom: 18px; }
.ops-h h1 { font-size: clamp(2rem, 4.4vw, 3.2rem); font-weight: 800; font-variation-settings: "wdth" 86; letter-spacing: -.02em; line-height: 1; }
.ops-h h1 em { font-style: normal; color: var(--orange); }
.ops-tools { display: flex; flex-wrap: wrap; align-items: center; gap: .8rem 1.2rem; font-weight: 700; font-size: .9rem; }
.ops-tools label { display: inline-flex; align-items: center; gap: .45rem; cursor: pointer; }
.ops-tools input { accent-color: var(--orange); width: 1.05rem; height: 1.05rem; }
.ops-link { background: none; border: 0; padding: 0; font: inherit; font-weight: 700; color: var(--ink); border-bottom: 2px solid currentColor; cursor: pointer; }
.ops-tiles { list-style: none; display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 12px; margin-bottom: 14px; }
.ops-tiles li { background: var(--ink); color: var(--cream); border-radius: 18px; padding: 1.1rem 1.3rem; }
.ops-tiles small { display: block; font-size: .74rem; font-weight: 800; letter-spacing: .12em; text-transform: uppercase; color: var(--orange); }
.ops-tiles b { font-family: var(--chunk); font-weight: 800; font-variation-settings: "wdth" 80; font-size: clamp(2.2rem, 5vw, 3.4rem); line-height: 1; }
.ops-table { width: 100%; border-collapse: collapse; }
.ops-table th { text-align: left; font-size: .76rem; font-weight: 800; letter-spacing: .1em; text-transform: uppercase; color: var(--ink-2); padding: 0 .8rem .7rem 0; }
.ops-table td { padding: .85rem .8rem .85rem 0; border-top: 1px solid var(--line); vertical-align: top; font-weight: 600; font-size: .95rem; }
.ops-table tr.orow { cursor: pointer; }
.ops-table tr.orow:hover td { background: #FDFAF6; }
.ops-table td small { display: block; color: var(--ink-2); font-weight: 600; font-size: .84rem; }
.pill-s { display: inline-block; border-radius: 999px; padding: .22rem .7rem; font-size: .78rem; font-weight: 800; white-space: nowrap; }
.pill-s.paid { background: #DDF1E3; color: #14532b; }
.pill-s.wait { background: #FBE6DA; color: var(--orange-2); }
.pill-s.test { background: var(--cream-2); color: var(--ink-2); margin-left: .4rem; }
.ops-empty { padding: 1.4rem 0 .4rem; color: var(--ink-2); font-weight: 600; }
.ops-detail td { background: #FDFAF6; padding: 1.1rem 1.2rem; }
.ops-dl { display: grid; grid-template-columns: 11rem 1fr; gap: .45rem 1rem; font-size: .93rem; }
.ops-dl dt { color: var(--ink-2); font-weight: 700; }
.ops-dl dd { font-weight: 600; overflow-wrap: anywhere; }
.ops-text { margin-top: 1rem; white-space: pre-wrap; background: var(--white); border: 1px solid var(--cream-2); border-radius: 12px; padding: 1rem; font-size: .88rem; line-height: 1.5; max-height: 320px; overflow: auto; }
.ops-sec { margin-top: 14px; }
.ops-sec h2 { font-size: clamp(1.4rem, 2.4vw, 1.8rem); font-weight: 800; font-variation-settings: "wdth" 88; letter-spacing: -.01em; }
.ops-sec > p { margin: .5rem 0 1.2rem; color: var(--ink-2); font-weight: 600; max-width: 75ch; line-height: 1.5; }
.ops-key { display: grid; grid-template-columns: minmax(0, 15rem) minmax(0, 1fr) auto; gap: .6rem 1rem; align-items: center; padding: .9rem 0; border-top: 1px solid var(--line); }
.ops-key b { display: block; }
.ops-key small { color: var(--ink-2); font-weight: 600; }
.ops-key input { width: 100%; border: 2px solid transparent; background: var(--cream); border-radius: 12px; padding: .7rem .9rem; font: inherit; font-size: .95rem; outline: none; }
.ops-key input:focus { border-color: var(--orange); background: var(--white); }
.ops-key .btn { padding: .6rem 1.1rem; font-size: .9rem; }
.ops-key .ops-msg { grid-column: 2 / -1; margin: 0; min-height: 0; font-size: .88rem; }
.ops-set { color: #14532b; } .ops-unset { color: var(--orange-2); }
details.ops-more { margin-top: .6rem; } details.ops-more summary { cursor: pointer; font-weight: 700; padding: .6rem 0; }
.ops-note { background: var(--cream, #f5ede2); border-radius: 12px; padding: .8rem 1rem; font-size: .92rem; margin: .2rem 0 1rem; }
.ops-link-row { display: grid; grid-template-columns: minmax(0, 1fr) auto; gap: .3rem 1.5rem; align-items: center; padding: .9rem 0; border-top: 1px solid var(--line); }
.ops-link-row a { font-weight: 700; overflow-wrap: anywhere; border-bottom: 2px solid currentColor; }
.ops-link-row small { display: block; color: var(--ink-2); font-weight: 600; margin-top: .2rem; }
.ops-link-row b { font-size: 1.05rem; white-space: nowrap; }
.ops-testmail { display: flex; flex-wrap: wrap; align-items: center; gap: .8rem 1.2rem; padding-top: 1rem; border-top: 1px solid var(--line); }
.ops-testmail .ops-msg { margin: 0; min-height: 0; }
.ops-last { margin-top: .9rem; font-size: .88rem; font-weight: 600; color: var(--ink-2); }
[hidden] { display: none !important; }
@media (max-width: 820px) {
  .ops-tiles { grid-template-columns: 1fr; }
  .ops-table thead { display: none; }
  .ops-table tr.orow { display: grid; grid-template-columns: 1fr auto; gap: .2rem 1rem; padding: .9rem 0; border-top: 1px solid var(--line); }
  .ops-table tr.orow td { border: 0; padding: 0; }
  .ops-table tr.orow td:nth-child(n+3) { grid-column: 1 / -1; }
  .ops-dl { grid-template-columns: 1fr; gap: .1rem; } .ops-dl dd { margin-bottom: .5rem; }
  .ops-key { grid-template-columns: 1fr; } .ops-key .ops-msg { grid-column: 1; }
}
</style>'''

BODY = '''<header class="ops-top"><div class="wrap ops-top__in">
  <div style="display:flex;align-items:center"><a class="logo" href="../" aria-label="Herbert &amp; Ellis home"><span class="logo__bar" aria-hidden="true"></span><span class="logo__wm"><span>Herbert</span><span>&amp; Ellis</span></span></a><span class="ops-badge">Ops</span></div>
  <button type="button" class="ops-out" id="outBtn" hidden>Sign out</button>
</div></header>
<main class="ops-wrap">
  <p id="vLoad" class="ops-empty">Loading&hellip;</p>

  <form class="ops-card ops-gate" id="vSetup" hidden novalidate>
    <h1>Set up your ops page</h1>
    <p>Enter the one-time setup code you were given, then choose your own password. You only do this once.</p>
    <div class="f"><label for="suCode">Setup code</label><input id="suCode" autocomplete="off" autocapitalize="characters" spellcheck="false"></div>
    <div class="f"><label for="suPw">Choose a password <span class="opt">(at least 10 characters)</span></label><input id="suPw" type="password" autocomplete="new-password"></div>
    <div class="f"><label for="suPw2">Type it again</label><input id="suPw2" type="password" autocomplete="new-password"></div>
    <button class="btn btn--orange" type="submit">Save and sign in <i aria-hidden="true">&rarr;</i></button>
    <p class="ops-msg" id="suMsg" role="status"></p>
  </form>

  <form class="ops-card ops-gate" id="vLogin" hidden novalidate>
    <h1>Sign in</h1>
    <p>The Herbert &amp; Ellis back office.</p>
    <div class="f"><label for="liPw">Password</label><input id="liPw" type="password" autocomplete="current-password"></div>
    <button class="btn btn--orange" type="submit">Sign in <i aria-hidden="true">&rarr;</i></button>
    <p class="ops-msg" id="liMsg" role="status"></p>
  </form>

  <div id="vApp" hidden>
    <div class="ops-h">
      <h1>Signed <em>agreements.</em></h1>
      <div class="ops-tools"><label><input type="checkbox" id="showTest"> Show test records</label><button type="button" class="ops-link" id="refresh">Refresh</button></div>
    </div>
    <ul class="ops-tiles"><li><small>Signed</small><b id="tSigned">0</b></li><li><small>Paid</small><b id="tPaid">0</b></li><li><small>Awaiting payment</small><b id="tWait">0</b></li></ul>
    <div class="ops-card">
      <table class="ops-table" id="tbl"><thead><tr><th>Signed</th><th>Status</th><th>Who</th><th>Contact</th><th>Agreement</th></tr></thead><tbody id="rows"></tbody></table>
      <p class="ops-empty" id="empty" hidden>Nothing signed yet. Signed agreements appear here, newest first.</p>
    </div>

    <section class="ops-card ops-sec">
      <h2>Agreement links</h2>
      <p>The links you send to clients, and how often each has been opened. The counts update by themselves every 30 seconds.</p>
      <p class="ops-note"><b>Opening a link from this browser will not add to the count</b>, because you are signed in here, so the numbers only show your clients. To test it, open the test copy in a private (incognito) window or on your phone.</p>
      <div id="links"></div>
    </section>

    <section class="ops-card ops-sec">
      <h2>Email alerts</h2>
      <p>You get an email when an agreement link is opened, when it is signed, and when the first payment is made. They are sent from your own Google mailbox. Create an <b>app password</b> for that mailbox at myaccount.google.com/apppasswords (2-Step Verification must be on) and paste it here.</p>
      <div id="mail"></div>
      <div class="ops-testmail"><button type="button" class="btn" id="testMail">Send a test email</button><p class="ops-msg" id="testMsg" role="status"></p></div>
      <p class="ops-last" id="mailLast"></p>
    </section>

    <section class="ops-card ops-sec">
      <h2>Stripe</h2>
      <p>Paste your Stripe keys here so the website can take payments. Find them in Stripe under <b>Developers &rarr; API keys</b>. They are saved privately in your own Cloudflare account and are never shown again after saving.</p>
      <div id="keys"></div>
      <details class="ops-more"><summary>Test mode keys (optional, for the test agreement)</summary><div id="keysTest"></div></details>
    </section>
  </div>
</main>
'''

JS = r'''<script>
(function () {
  'use strict';
  var $ = function (s) { return document.querySelector(s); };
  var views = ['vLoad', 'vSetup', 'vLogin', 'vApp'], all = [];
  function show(v) { views.forEach(function (x) { $('#' + x).hidden = x !== v; }); $('#outBtn').hidden = v !== 'vApp'; }
  function api(path, body) {
    return fetch('/api/ops/' + path, body ? { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) } : {})
      .then(function (r) { return r.json().then(function (j) { j._status = r.status; return j; }); });
  }
  function el(tag, cls, text) { var e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; }
  function when(iso) { var d = new Date(iso); return isNaN(d) ? '' : d.toLocaleString('en-GB', { day: 'numeric', month: 'short', year: 'numeric', hour: '2-digit', minute: '2-digit' }); }
  function money(a) { return a.amountTotal != null ? new Intl.NumberFormat('en-GB', { style: 'currency', currency: (a.currency || 'gbp').toUpperCase() }).format(a.amountTotal / 100) : ''; }

  function start() {
    api('state').then(function (s) {
      if (s.error) { $('#vLoad').textContent = s.error; return; }
      if (s.setup) show('vSetup'); else if (!s.signedIn) show('vLogin'); else { show('vApp'); load(); loadKeys(); loadLinks(); }
    }).catch(function () { $('#vLoad').textContent = 'Could not reach the site. Refresh to try again.'; });
  }

  $('#vSetup').addEventListener('submit', function (e) {
    e.preventDefault(); var m = $('#suMsg'); m.className = 'ops-msg err';
    if ($('#suPw').value !== $('#suPw2').value) { m.textContent = 'The two passwords do not match.'; return; }
    m.className = 'ops-msg'; m.textContent = 'Saving…';
    api('setup', { code: $('#suCode').value.trim(), password: $('#suPw').value }).then(function (r) { if (r.ok) start(); else { m.className = 'ops-msg err'; m.textContent = r.error || 'That did not work.'; } });
  });
  $('#vLogin').addEventListener('submit', function (e) {
    e.preventDefault(); var m = $('#liMsg'); m.className = 'ops-msg'; m.textContent = 'Signing in…';
    api('login', { password: $('#liPw').value }).then(function (r) { if (r.ok) { $('#liPw').value = ''; m.textContent = ''; start(); } else { m.className = 'ops-msg err'; m.textContent = r.error || 'That did not work.'; } });
  });
  $('#outBtn').addEventListener('click', function () { api('logout', {}).then(start); });
  $('#refresh').addEventListener('click', function () { load(); loadLinks(); });
  function loadLinks() {
    api('overview').then(function (r) {
      var box = $('#links'); box.textContent = '';
      (r.links || []).forEach(function (l) {
        var row = el('div', 'ops-link-row'), left = el('div'), a = el('a', '', l.url); a.href = l.url; a.target = '_blank'; a.rel = 'noopener';
        left.appendChild(a); left.appendChild(el('small', '', l.title.replace(/^TEST COPY, not binding: /, 'Test copy: ') + (l.lastOpened ? ' · last opened ' + when(l.lastOpened) : ' · not opened yet')));
        row.appendChild(left); row.appendChild(el('b', '', l.opens + (l.opens === 1 ? ' open' : ' opens'))); box.appendChild(row);
      });
    });
  }
  setInterval(function () { if (!$('#vApp').hidden && !document.hidden) loadLinks(); }, 30000);
  document.addEventListener('visibilitychange', function () { if (!document.hidden && !$('#vApp').hidden) { loadLinks(); load(); } });
  $('#testMail').addEventListener('click', function () {
    var m = $('#testMsg'), b = $('#testMail'); m.className = 'ops-msg'; m.textContent = 'Sending…'; b.disabled = true;
    api('testmail', {}).then(function (r) {
      b.disabled = false; m.className = 'ops-msg ' + (r.ok ? 'ok' : 'err');
      m.textContent = r.ok ? 'Sent to ' + r.to + '. Check that inbox.' : (r.error || 'It could not be sent.');
      loadKeys();
    });
  });
  $('#showTest').addEventListener('change', render);

  function load() {
    api('agreements').then(function (r) { if (r._status === 401) return start(); all = (r.agreements || []).map(function (a) { a.test = a.test || /-test$/.test(a.slug || ''); return a; }); render(); });
  }
  function render() {
    var list = all.filter(function (a) { return $('#showTest').checked || !a.test; }), rows = $('#rows');
    rows.textContent = '';
    $('#tSigned').textContent = list.length; $('#tPaid').textContent = list.filter(function (a) { return a.paid; }).length; $('#tWait').textContent = list.filter(function (a) { return !a.paid; }).length;
    $('#empty').hidden = list.length > 0; $('#tbl').hidden = list.length === 0;
    list.forEach(function (a) {
      var tr = el('tr', 'orow'), td;
      td = el('td', '', when(a.signedAt)); tr.appendChild(td);
      td = el('td'); td.appendChild(el('span', 'pill-s ' + (a.paid ? 'paid' : 'wait'), a.paid ? 'Paid ' + money(a) : 'Awaiting payment')); if (a.test) td.appendChild(el('span', 'pill-s test', 'Test')); tr.appendChild(td);
      td = el('td', '', a.name); if (a.business) td.appendChild(el('small', '', a.business)); tr.appendChild(td);
      td = el('td', '', a.email); td.appendChild(el('small', '', a.phone)); tr.appendChild(td);
      td = el('td', '', a.title.replace(/^TEST COPY, not binding: /, '')); tr.appendChild(td);
      var open = null;
      tr.addEventListener('click', function () {
        if (open) { open.remove(); open = null; return; }
        open = el('tr', 'ops-detail'); var c = el('td'); c.colSpan = 5; var dl = el('dl', 'ops-dl');
        [['Signed by', a.name], ['Business', a.business || '(none given)'], ['Email', a.email], ['Phone', a.phone], ['Address', a.address], ['Date on form', a.date], ['Signed at', when(a.signedAt)],
         ['Fee agreed', a.fee], ['Payment', a.paid ? 'Paid ' + money(a) + ' on ' + when(a.paidAt) + (a.livemode ? '' : ' (test payment)') : 'Not yet paid'], ['Stripe subscription', a.stripeSubscription || '(none yet)'],
         ['Signed from', (a.ip || '') + (a.country ? ' (' + a.country + ')' : '')], ['Record', a.id], ['Wording check', a.textHash]].forEach(function (p) { dl.appendChild(el('dt', '', p[0])); dl.appendChild(el('dd', '', p[1])); });
        c.appendChild(dl); c.appendChild(el('div', 'ops-text', a.text)); open.appendChild(c); tr.after(open);
      });
      rows.appendChild(tr);
    });
  }

  var KEYS = [['STRIPE_LIVE_SECRET_KEY', 'Live secret key', 'Starts sk_live_ or rk_live_', 'keys', 1], ['STRIPE_LIVE_PUBLISHABLE_KEY', 'Live publishable key', 'Starts pk_live_. Puts the card form on your page.', 'keys', 1],
              ['STRIPE_TEST_SECRET_KEY', 'Test secret key', 'Starts sk_test_ or rk_test_', 'keysTest', 1], ['STRIPE_TEST_PUBLISHABLE_KEY', 'Test publishable key', 'Starts pk_test_', 'keysTest', 1],
              ['MAIL_USER', 'Send from (Google mailbox)', 'e.g. hello@herbertandellis.com', 'mail', 0], ['MAIL_APP_PASSWORD', 'App password for that mailbox', '16 letters, from Google', 'mail', 1],
              ['ALERT_TO', 'Send alerts to', '', 'mail', 0]];
  function loadKeys() {
    api('settings').then(function (r) {
      var s = r.settings || {}; $('#keys').textContent = ''; $('#keysTest').textContent = ''; $('#mail').textContent = '';
      var ml = r.mailLast; $('#mailLast').textContent = ml ? 'Last alert: "' + ml.subject + '", ' + when(ml.at) + ', ' + (ml.ok ? 'sent to ' + ml.to + '.' : 'not sent: ' + ml.error) : 'No alert has been sent yet.';
      KEYS.forEach(function (k) {
        var st = s[k[0]] || {}, row = el('form', 'ops-key'), left = el('div'), inp = el('input'), btn = el('button', 'btn', 'Save'), msg = el('p', 'ops-msg');
        left.appendChild(el('b', '', k[1]));
        left.appendChild(el('small', st.set || st.default ? 'ops-set' : 'ops-unset', st.set ? 'Saved (' + st.hint + ')' : st.default ? 'Using ' + st.default : 'Not set'));
        inp.type = k[4] ? 'password' : 'email'; inp.autocomplete = 'off'; inp.placeholder = st.set ? 'Type a new one to replace it' : (k[2] || st.default || ''); inp.setAttribute('aria-label', k[1]);
        btn.type = 'submit'; row.noValidate = true;
        row.appendChild(left); row.appendChild(inp); row.appendChild(btn); row.appendChild(msg);
        row.addEventListener('submit', function (e) {
          e.preventDefault(); if (!inp.value.trim()) { msg.className = 'ops-msg err'; msg.textContent = 'Fill in the box first.'; return; }
          msg.className = 'ops-msg'; msg.textContent = 'Checking…'; btn.disabled = true;
          api('settings', { name: k[0], value: inp.value.trim() }).then(function (r) {
            btn.disabled = false;
            if (r.ok) { inp.value = ''; loadKeys(); } else { msg.className = 'ops-msg err'; msg.textContent = r.error || 'That did not save.'; }
          });
        });
        $('#' + k[3]).appendChild(row);
      });
    });
  }
  start();
})();
</script>
'''

out = head + '<link rel="stylesheet" href="../assets/site.css">\n' + CSS + '\n</head>\n<body>\n' + BODY + JS + '</body>\n</html>\n'
os.makedirs(R + 'ops', exist_ok=True)
open(R + 'ops/index.html', 'w').write(out)
print('ops page', len(out))
