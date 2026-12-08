import os, re
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'herbertandellis') + '/'
OUT = os.environ.get('AG_OUT', R)   # build_journey.py points this at a scratch folder
T = open(R + 'finance-form/thanks/index.html').read()
HEAD_END = T.index('<link rel="stylesheet" href="../../assets/site.css">')
FOOT = T[T.index('<footer class="foot"'):T.index('</footer>') + 9]
FOOT = re.sub(r'<div class="wrap foot__legal">.*?</div>\n', '', FOOT, flags=re.S)   # the finance note does not belong on a contract

def page(depth, path, title, desc, css, body, script=''):
    base = '../' * depth
    h = T[:HEAD_END]
    h = h.replace('Thank you | Herbert &amp; Ellis', title).replace('Your finance form is with Herbert &amp; Ellis.', desc)
    h = h.replace('https://www.herbertandellis.com/finance-form/thanks/', 'https://www.herbertandellis.com/' + path)
    assert 'noindex, nofollow' in h
    nav = f'''<header class="nav"><div class="wrap nav__in">
  <a class="logo" href="{base}" aria-label="Herbert &amp; Ellis home"><span class="logo__bar" aria-hidden="true"></span><span class="logo__wm"><span>Herbert</span><span>&amp; Ellis</span></span></a>
</div></header>
'''
    out = h + f'<link rel="stylesheet" href="{base}assets/site.css">\n{css}\n</head>\n<body>\n' + nav + body + FOOT.replace('href="../../"', f'href="{base}"') + f'\n<script src="{base}assets/site.js" defer></script>\n{script}</body>\n</html>\n'
    os.makedirs(OUT + path, exist_ok=True)
    open(OUT + path + 'index.html', 'w').write(out)
    print(path, len(out))

VERSION = '7 December 2026'
TERMS = [
 ('Who this is between', ['This agreement is between <b>Herbert &amp; Ellis</b> (&ldquo;we&rdquo;, &ldquo;us&rdquo;) and <b>you</b>, the person or business named in the signature section below, as the owner of Gigtown (gigtown.co.uk).']),
 ('What we do', ['We manage and operate the growth of <b>gigtown.co.uk</b>. We have already built the website.',
                 'From the start date we will maintain the website and make the adjustments and updates it needs as Gigtown grows.']),
 ('The fee', ['The fee is <b>&pound;500 + VAT per month</b>. VAT is currently 20%, so the monthly payment is &pound;600 in total.']),
 ('How you pay', ['You pay the fee each month by a recurring payment, collected through Stripe.',
                  'After you sign, we will send you a secure Stripe payment link. You agree to use it to set up the monthly payment. The first payment is taken when you set it up, and then monthly.']),
 ('Six-month review', ['Six months after the start date we will review this agreement with you and agree the fees and the work going forward.',
                       'Until new terms are agreed in writing, this agreement carries on as it is.']),
 ('Start and end', ['This agreement starts on the date you sign it.',
                    'Either of us can end it by giving the other 30 days&rsquo; notice in writing. Email is fine.']),
 ('The small print', ['Any change to this agreement must be agreed by both of us in writing. Email is fine.',
                      'This agreement is governed by the law of England and Wales.']),
]
terms_html = ''
for i, (t, ps) in enumerate(TERMS):
    terms_html += f'      <section class="ag-term"><h2><span class="ag-num" aria-hidden="true">{i+1}</span>{t}</h2>' + ''.join(f'<p>{p}</p>' for p in ps) + '</section>\n'

CSS = '''<style>
/* ---------- Client agreement ---------- */
.ag-wrap { width: min(100% - 2 * var(--g), 920px); margin-inline: auto; }
.ag-hero { padding-block: clamp(36px, 6vw, 72px) clamp(20px, 3vw, 32px); }
.ag-hero .lead { margin-top: 1.2rem; max-width: 58ch; }
.ag-facts { list-style: none; display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 10px; margin-top: clamp(20px, 3vw, 32px); }
.ag-facts li { background: var(--ink); color: var(--cream); border-radius: 16px; padding: 1rem 1.2rem; display: grid; gap: .2rem; }
.ag-facts small { font-size: .74rem; font-weight: 800; letter-spacing: .12em; text-transform: uppercase; color: var(--orange); }
.ag-facts b { font-size: clamp(1.15rem, 2vw, 1.5rem); font-weight: 800; font-variation-settings: "wdth" 88; line-height: 1.1; }
.ag-body { padding-bottom: clamp(56px, 8vw, 110px); }
.ag-card { background: var(--white); border-radius: var(--r); padding: clamp(20px, 3.4vw, 44px); margin-bottom: 14px; }
.ag-meta { font-size: .86rem; font-weight: 600; color: var(--ink-2); padding-bottom: 1rem; margin-bottom: .4rem; border-bottom: 1px solid var(--line); }
.ag-term { padding: 1.3rem 0; border-bottom: 1px solid var(--line); }
.ag-term:last-child { border-bottom: 0; padding-bottom: 0; }
.ag-term h2 { display: flex; align-items: center; gap: .8rem; font-size: clamp(1.25rem, 2vw, 1.55rem); font-weight: 800; font-variation-settings: "wdth" 88, "opsz" 48; letter-spacing: -.01em; margin-bottom: .7rem; }
.ag-num { flex: none; width: 2rem; height: 2rem; border-radius: 50%; background: var(--orange); color: var(--white); display: grid; place-items: center; font-size: .95rem; }
.ag-term p { font-size: 1.04rem; line-height: 1.6; max-width: 68ch; margin-left: 2.8rem; }
.ag-term p + p { margin-top: .6rem; }
.ag-sign h2 { font-size: clamp(1.6rem, 3vw, 2.3rem); font-weight: 800; font-variation-settings: "wdth" 86; letter-spacing: -.02em; line-height: 1; }
.ag-sign > p { margin: .7rem 0 1.4rem; font-weight: 600; color: var(--ink-2); max-width: 60ch; }
.ag-g { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 14px 16px; }
.ag-g .full { grid-column: 1 / -1; }
.ag-g .f { align-content: start; }
.ag-g .f textarea { min-height: 0; }
.ag-tick { display: flex; align-items: flex-start; gap: .7rem; margin-top: 18px; padding: .9rem 1.1rem; border-radius: 16px; background: var(--cream); border: 2px solid transparent; font-weight: 700; cursor: pointer; line-height: 1.45; }
.ag-tick input { accent-color: var(--orange); width: 1.2rem; height: 1.2rem; margin: .15rem 0 0; flex: none; }
.is-bad, .f .is-bad:focus { border-color: var(--orange-2) !important; }
.ag-send { display: flex; flex-wrap: wrap; align-items: center; gap: 1rem 1.6rem; margin-top: 22px; }
.ag-send .form__status { max-width: 50ch; }
.ag-print { background: none; border: 0; padding: 0; font: inherit; font-weight: 700; color: var(--ink); border-bottom: 2px solid currentColor; cursor: pointer; }
.ag-fine { margin-top: 1.2rem; font-size: .82rem; font-weight: 600; color: var(--ink-2); max-width: 70ch; }
.btn[disabled] { opacity: .65; pointer-events: none; }
.ag-next { list-style: none; display: grid; gap: 10px; margin-top: 1.8rem; max-width: 760px; }
.ag-next li { display: grid; grid-template-columns: auto 1fr; gap: .2rem 1rem; align-items: start; background: var(--white); border-radius: 16px; padding: 1.1rem 1.3rem; }
.ag-next .ag-num { grid-row: span 2; }
.ag-next b { font-size: 1.1rem; }
.ag-next span:last-child { color: var(--ink-2); font-weight: 600; line-height: 1.5; }
@media (max-width: 700px) { .ag-facts, .ag-g { grid-template-columns: 1fr; } .ag-term p { margin-left: 0; } }
@media print {
  .nav, .foot, .ag-send, .ag-fine, .hp { display: none !important; }
  body { background: #fff; } .ag-card { padding: 0; } .ag-hero { padding: 0 0 12px; } .ag-facts li { background: #fff; color: #000; border: 1px solid #999; }
  .f input, .f textarea, .ag-tick { background: #fff !important; border: 1px solid #999 !important; }
}
</style>'''

BODY = f'''<main>
<section class="ag-hero">
  <div class="ag-wrap">
    <span class="tag">Agreement</span>
    <h1 class="h2">Gigtown website <em>management.</em></h1>
    <p class="lead">Prepared for Jay at Gigtown. Read it through, then sign at the bottom. It takes about two minutes.</p>
    <ul class="ag-facts">
      <li><small>Fee</small><b>&pound;500 + VAT per month</b></li>
      <li><small>Paid by</small><b>Monthly payment, through Stripe</b></li>
      <li><small>Review</small><b>At six months</b></li>
    </ul>
  </div>
</section>

<section class="ag-body">
  <div class="ag-wrap">
    <article class="ag-card" id="terms">
      <p class="ag-meta">Website management agreement for gigtown.co.uk &middot; Version of {VERSION}</p>
{terms_html}    </article>

    <form class="ag-card ag-sign" id="signForm" novalidate data-api="/api/sign/gigtown" data-fee="GBP 500 + VAT per month (GBP 600 in total at 20% VAT), by recurring monthly payment through Stripe">
      <div class="hp" aria-hidden="true"><label for="sHoney">Leave empty</label><input id="sHoney" name="_honey" tabindex="-1" autocomplete="off"></div>
      <h2>Sign the agreement</h2>
      <p>Fill in your details and type your full name to sign. We&rsquo;ll then send you a secure Stripe link to set up the monthly payment.</p>
      <div class="ag-g">
        <div class="f"><label for="sName">Your full name <span class="opt">(this is your signature)</span></label><input id="sName" name="Full name" autocomplete="name" required></div>
        <div class="f"><label for="sCo">Business name <span class="opt">(if you are signing for a company)</span></label><input id="sCo" name="Business name" autocomplete="organization"></div>
        <div class="f"><label for="sEmail">Email</label><input id="sEmail" name="Email" type="email" autocomplete="email" required></div>
        <div class="f"><label for="sPhone">Phone</label><input id="sPhone" name="Phone" type="tel" autocomplete="tel" inputmode="tel" required></div>
        <div class="f full"><label for="sAddr">Address <span class="opt">(business or home)</span></label><textarea id="sAddr" name="Address" rows="2" autocomplete="street-address" required></textarea></div>
      </div>
      <label class="ag-tick" id="sAgreeL"><input type="checkbox" id="sAgree" name="Agreed" value="I have read this agreement and I agree to it" required> <span>I have read this agreement and I agree to it, including paying &pound;500 + VAT per month by recurring payment through Stripe.</span></label>
      <div class="ag-g" style="margin-top:14px">
        <div class="f"><label for="sDate">Date</label><input id="sDate" name="Date signed" type="date" required></div>
      </div>
      <div class="ag-send">
        <button class="btn btn--orange btn--big" type="submit" id="sBtn"><span>Sign agreement</span> <i aria-hidden="true">&rarr;</i></button>
        <button type="button" class="ag-print" onclick="window.print()">Print or save a copy</button>
        <p class="form__status" id="sStatus" role="status"></p>
      </div>
      <p class="ag-fine">Typing your name and pressing &ldquo;Sign agreement&rdquo; signs this agreement electronically. Your signed copy goes to Herbert &amp; Ellis. Questions first? Email hello@herbertandellis.com.</p>
    </form>
  </div>
</section>
</main>
'''

JS = '''<script>
(function () {
  'use strict';
  var $ = function (s) { return document.querySelector(s); };
  var form = $('#signForm'), status = $('#sStatus'), btn = $('#sBtn'), d = $('#sDate');
  /* Tell the site this agreement has been opened (once per visit), so Herbert & Ellis can be alerted */
  try { var openKey = 'he-opened:' + form.getAttribute('data-api'); if (!sessionStorage.getItem(openKey)) { sessionStorage.setItem(openKey, '1'); fetch(form.getAttribute('data-api').replace('/api/sign/', '/api/open/'), { method: 'POST', keepalive: true }); } } catch (err) {}
  var t = new Date(); d.value = t.getFullYear() + '-' + String(t.getMonth() + 1).padStart(2, '0') + '-' + String(t.getDate()).padStart(2, '0');
  form.addEventListener('input', function (e) { if (e.target.classList) e.target.classList.remove('is-bad'); });
  $('#sAgree').addEventListener('change', function () { $('#sAgreeL').classList.remove('is-bad'); });
  window.addEventListener('pageshow', function (e) { if (e.persisted) { btn.disabled = false; status.textContent = ''; } });
  form.addEventListener('submit', function (e) {
    e.preventDefault(); status.className = 'form__status'; status.textContent = '';
    if ($('#sHoney').value) return;
    var bad = [];
    function need(id, ok) { var el = document.getElementById(id), v = el.value.trim(); if (!ok(v, el)) { el.classList.add('is-bad'); bad.push(el); } else el.classList.remove('is-bad'); }
    var filled = function (v) { return !!v; };
    need('sName', filled);
    need('sEmail', function (v, el) { return v && el.validity.valid; });
    need('sPhone', function (v) { return v.replace(/\\D/g, '').length >= 7; });
    need('sAddr', filled);
    if (!$('#sAgree').checked) { $('#sAgreeL').classList.add('is-bad'); bad.push($('#sAgree')); }
    need('sDate', filled);
    if (bad.length) { bad[0].focus(); status.className = 'form__status err'; status.textContent = 'Nearly there. Fill in the boxes marked in orange, and tick the box to agree.'; return; }
    /* Record exactly what was signed, and when, in our own records */
    var data = {
      name: $('#sName').value.trim(), business: $('#sCo').value.trim(), email: $('#sEmail').value.trim(), phone: $('#sPhone').value.trim(),
      address: $('#sAddr').value.trim(), date: $('#sDate').value, agreed: true, fee: form.getAttribute('data-fee'),
      text: $('#terms').innerText.replace(/\\n{3,}/g, '\\n\\n').trim(),
    };
    btn.disabled = true; status.textContent = 'Signing…';
    fetch(form.getAttribute('data-api'), { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(data) })
      .then(function (r) { return r.json().then(function (j) { return { ok: r.ok, j: j }; }); })
      .then(function (x) {
        if (!x.ok || !x.j.ok) throw new Error(x.j.error || 'Not saved');
        try { sessionStorage.setItem('he-signer-email', data.email); sessionStorage.setItem('he-sign-id', x.j.id); } catch (err) {}
        location.href = 'signed/';
      })
      .catch(function () {
        btn.disabled = false; status.className = 'form__status err';
        status.textContent = 'Sorry, we could not record your signature just then. Nothing is lost: press the button again. If it keeps happening, email hello@herbertandellis.com.';
      });
  });
})();
</script>
'''
page(2, 'agreements/gigtown/', 'Gigtown Agreement | Herbert &amp; Ellis', 'Website management agreement between Herbert &amp; Ellis and Gigtown.', CSS, BODY, JS)

DONE = '''<main>
<section class="sec" style="padding-block:clamp(56px,10vw,130px)">
  <div class="wrap">
    <span class="tag">Agreement signed</span>
    <h1 class="h2">Thank you. It&rsquo;s <em>signed.</em></h1>
    <p class="lead" style="margin-top:1.2rem">Your signed agreement is with Herbert &amp; Ellis. Here&rsquo;s what happens next.</p>
    <ol class="ag-next">
      <li><span class="ag-num" aria-hidden="true">1</span><b>We email you a Stripe payment link</b><span>It&rsquo;s a secure link to set up your payment of &pound;500 + VAT per month.</span></li>
      <li><span class="ag-num" aria-hidden="true">2</span><b>You set up the monthly payment</b><span>It takes a couple of minutes, and Stripe then collects the fee each month.</span></li>
      <li><span class="ag-num" aria-hidden="true">3</span><b>We get to work</b><span>We&rsquo;ll send you a copy of the agreement for your records. Any questions, email <a class="link" href="mailto:hello@herbertandellis.com">hello@herbertandellis.com</a>.</span></li>
    </ol>
  </div>
</section>
</main>
'''
page(3, 'agreements/gigtown/signed/', 'Agreement signed | Herbert &amp; Ellis', 'Your agreement with Herbert &amp; Ellis is signed.', CSS, DONE)
