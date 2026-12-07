#!/usr/bin/env python3
"""Build the agreement pages: sign (step 1), set up the monthly payment (step 2), and the confirmation.

Usage: build_journey.py

build_agreement.py holds the agreement's wording and the signing form. This script runs it into a scratch
folder, then writes the three pages of the journey for each agreement in JOURNEYS:
  herbertandellis/agreements/<slug>/          the agreement and signing form
  herbertandellis/agreements/<slug>/signed/   the payment step
  herbertandellis/agreements/<slug>/done/     shown when Stripe sends the client back
"""
import os, shutil, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
R = os.path.join(HERE, '..', 'herbertandellis', 'agreements') + '/'
JOURNEYS = [
    {'slug': 'gigtown', 'test': False},
    {'slug': 'gigtown-test', 'test': True},
]
BANNER = '<div class="ag-test" role="note"><b>Test copy.</b> Nothing signed here is binding and no real money is taken.</div>\n'
CSS = '''.ag-test { background: var(--ink); color: var(--cream); text-align: center; font-weight: 600; font-size: .92rem; padding: .7rem var(--g); }
.ag-test b { color: var(--orange); }
.ag-steps { list-style: none; display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: clamp(18px, 3vw, 28px); }
.ag-steps li { display: inline-flex; align-items: center; gap: .55rem; padding: .5rem 1rem .5rem .55rem; border-radius: 999px; font-weight: 700; font-size: .9rem; background: var(--white); color: var(--ink-2); }
.ag-steps li i { width: 1.6rem; height: 1.6rem; border-radius: 50%; display: grid; place-items: center; font-style: normal; font-weight: 800; font-size: .82rem; background: var(--cream-2); color: var(--ink); }
.ag-steps li.on { background: var(--ink); color: var(--cream); }
.ag-steps li.on i { background: var(--orange); color: var(--white); }
.ag-steps li.done i { background: var(--ink); color: var(--cream); }
.ag-pay { background: var(--white); border-radius: var(--r); padding: clamp(14px, 2.4vw, 28px); margin-top: clamp(20px, 3vw, 32px); min-height: 420px; }
.ag-paymsg { font-weight: 700; line-height: 1.5; padding: 1rem; }
.ag-pay.is-alt { min-height: 0; }
.ag-fallback { display: grid; gap: 1.2rem; justify-items: start; padding: clamp(10px, 2vw, 20px); }
.ag-fallback[hidden] { display: none; }
.ag-fallback p { font-weight: 700; font-size: 1.1rem; max-width: 46ch; line-height: 1.45; }
.ag-wrap .btn--big { white-space: normal; text-align: left; max-width: 100%; }
@media (max-width: 480px) { .ag-wrap .btn--big { font-size: 1.02rem; padding: 1rem 1rem 1rem 1.4rem; } }
.ag-note { margin-top: 14px; background: var(--white); border-left: 5px solid var(--orange); border-radius: 14px; padding: .9rem 1.2rem; font-weight: 600; line-height: 1.5; }
'''
CSSMARK = '/* ---------- Client agreement ---------- */\n'

def edit(s, pairs):
    for a, b in pairs:
        assert s.count(a) == 1, (a[:70], s.count(a)); s = s.replace(a, b)
    return s

def steps(n):
    cls = lambda k: ' class="on"' if k == n else (' class="done"' if k < n else '')
    mark = lambda k: '&#10003;' if k < n else str(k)
    return f'<ol class="ag-steps" aria-label="Progress"><li{cls(1)}><i aria-hidden="true">{mark(1)}</i>Sign the agreement</li><li{cls(2)}><i aria-hidden="true">{mark(2)}</i>Set up your monthly payment</li></ol>\n'

PAY_JS = '''<script>
(function () {
  'use strict';
  var box = document.getElementById('checkout'), msg = document.getElementById('payMsg'), alt = document.getElementById('payAlt'), later = document.getElementById('payLater'), api = box.getAttribute('data-api');
  var email = '', signId = ''; try { email = sessionStorage.getItem('he-signer-email') || ''; signId = sessionStorage.getItem('he-sign-id') || ''; } catch (e) {}
  function post(extra) {
    var body = { email: email, signId: signId }; if (extra) body.hosted = true;
    return fetch(api, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) }).then(function (r) { return r.json(); });
  }
  function panel(el) { msg.hidden = true; box.hidden = true; el.hidden = false; document.querySelector('.ag-pay').classList.add('is-alt'); }
  /* Stripe's own payment page: used if the form cannot be shown on this page */
  function button(url) {
    var a = alt.querySelector('a');
    if (url) a.href = url;
    else a.addEventListener('click', function (e) {
      e.preventDefault(); a.setAttribute('aria-busy', 'true');
      post(true).then(function (d) { if (!d.url) throw new Error('none'); location.href = d.url; }).catch(function () { a.removeAttribute('aria-busy'); panel(later); });
    });
    panel(alt);
  }
  fetch(api + '/config').then(function (r) { return r.json(); }).then(function (cfg) {
    if (!cfg.ready) return cfg.fallback ? button(cfg.fallback) : panel(later);
    if (!cfg.publishable) return button('');
    /* Show Stripe's payment form on this page. If it cannot be shown within a few seconds, offer Stripe's own page. */
    var shown = false, gaveUp = false, timer = setTimeout(function () { if (!shown) { gaveUp = true; button(''); } }, 15000);
    function giveUp() { clearTimeout(timer); if (!shown && !gaveUp) { gaveUp = true; button(''); } }
    var sc = document.createElement('script'); sc.src = 'https://js.stripe.com/endive/stripe.js'; sc.onerror = giveUp;
    sc.onload = function () {
      post(false).then(function (d) {
        if (!d.clientSecret) throw new Error(d.error || 'No payment');
        return Stripe(cfg.publishable).createEmbeddedCheckoutPage({ fetchClientSecret: function () { return Promise.resolve(d.clientSecret); } });
      }).then(function (checkout) { if (gaveUp) return; checkout.mount('#checkout'); shown = true; clearTimeout(timer); msg.hidden = true; }).catch(giveUp);
    };
    document.head.appendChild(sc);
  }).catch(function () { panel(later); });
})();
</script>
'''
DONE_JS = '''<script>
(function () {
  'use strict';
  var box = document.getElementById('doneBox'), id = new URLSearchParams(location.search).get('session_id');
  function show(k) { ['dWait', 'dOk', 'dOpen'].forEach(function (x) { document.getElementById(x).hidden = x !== k; }); }
  if (!id) return show('dOpen');
  fetch(box.getAttribute('data-api') + '?session_id=' + encodeURIComponent(id)).then(function (r) { return r.json(); }).then(function (d) {
    if (d.status === 'complete') { if (d.email) document.getElementById('dEmail').textContent = ' to ' + d.email; try { sessionStorage.removeItem('he-signer-email'); sessionStorage.removeItem('he-sign-id'); } catch (e) {} show('dOk'); }
    else show('dOpen');
  }).catch(function () { show('dOpen'); });
})();
</script>
'''

def build(base, j):
    slug, test = j['slug'], j['test']
    banner = BANNER if test else ''
    pre = 'TEST ' if test else ''
    out = R + slug
    shutil.rmtree(out, ignore_errors=True); os.makedirs(out + '/signed'); os.makedirs(out + '/done')
    canon = lambda s: s.replace('https://www.herbertandellis.com/agreements/gigtown/', f'https://www.herbertandellis.com/agreements/{slug}/')

    # 1. The agreement (step 1 of 2)
    s = open(base + 'agreements/gigtown/index.html').read()
    s = s.replace('Gigtown Agreement | Herbert &amp; Ellis', pre + 'Gigtown Agreement | Herbert &amp; Ellis')
    s = edit(s, [
        (CSSMARK, CSSMARK + CSS), ('<main>\n', '<main>\n' + banner),
        ('    <span class="tag">Agreement</span>\n', '    ' + steps(1) + '    <span class="tag">Agreement</span>\n'),
        ('Read it through, then sign at the bottom. It takes about two minutes.', 'There are two steps: sign the agreement below, then set up your monthly payment on the next screen. It takes a few minutes.'),
        ('After you sign, we will send you a secure Stripe payment link. You agree to use it to set up the monthly payment. The first payment is taken when you set it up, and then monthly.', 'After you sign, you set up the monthly payment on the next screen. The first payment is taken when you set it up, and then monthly.'),
        ('We&rsquo;ll then send you a secure Stripe link to set up the monthly payment.</p>', 'The next screen then sets up your monthly payment.</p>'),
        ('<span>Sign agreement</span>', '<span>Sign and continue</span>'),
        ('pressing &ldquo;Sign agreement&rdquo; signs', 'pressing &ldquo;Sign and continue&rdquo; signs'),
        ('data-api="/api/sign/gigtown"', f'data-api="/api/sign/{slug}"'),
    ])
    open(out + '/index.html', 'w').write(canon(s))

    # 2. Signed: the payment step (step 2 of 2)
    t = open(base + 'agreements/gigtown/signed/index.html').read()
    a = t.index('<main>'); b = t.index('</main>') + 7
    head, tail = t[:a], t[b:]
    variant = lambda title: edit(canon(head.replace('Agreement signed | Herbert &amp; Ellis', pre + title)), [(CSSMARK, CSSMARK + CSS)])
    note = '    <p class="ag-note">Test payment: use card number <b>4242 4242 4242 4242</b>, any future expiry date, any 3-digit security code and any name. No real money is taken.</p>\n' if test else ''
    pay = f'''<main>
{banner}<section class="sec" style="padding-block:clamp(36px,6vw,80px)">
  <div class="ag-wrap">
    {steps(2)}    <span class="tag">Agreement signed</span>
    <h1 class="h2">Signed. Now set up <em>your payment.</em></h1>
    <p class="lead" style="margin-top:1.2rem">Your signed agreement is with Herbert &amp; Ellis. One step left: set up the monthly payment of &pound;500 + VAT (&pound;600 in total) below. It is taken securely by Stripe.</p>
    <div class="ag-pay">
      <div id="checkout" data-api="/api/checkout/{slug}"></div>
      <p class="ag-paymsg" id="payMsg" role="status">Loading the payment form&hellip;</p>
      <div class="ag-fallback" id="payAlt" hidden><p>Set up your monthly payment of &pound;500 + VAT (&pound;600 in total) on Stripe&rsquo;s secure payment page.</p><a class="btn btn--orange btn--big" href="#"><span>Set up your monthly payment</span> <i aria-hidden="true">&rarr;</i></a></div>
      <div class="ag-fallback" id="payLater" hidden><p>We&rsquo;ll email you a secure Stripe link to set up your monthly payment of &pound;500 + VAT. You don&rsquo;t need to do anything else now.</p><p style="font-weight:600">Any questions, email <a class="link" href="mailto:hello@herbertandellis.com">hello@herbertandellis.com</a>.</p></div>
    </div>
{note}  </div>
</section>
</main>'''
    open(out + '/signed/index.html', 'w').write(edit(variant('Set up your payment | Herbert &amp; Ellis') + pay + tail, [('</body>', PAY_JS + '</body>')]))

    # 3. Done: shown when Stripe sends them back
    done = f'''<main>
{banner}<section class="sec" style="padding-block:clamp(48px,8vw,110px)">
  <div class="ag-wrap" data-api="/api/checkout/{slug}/status" id="doneBox">
    <div id="dWait"><span class="tag">One moment</span><h1 class="h2">Checking your <em>payment.</em></h1></div>
    <div id="dOk" hidden>
      <ol class="ag-steps" aria-label="Progress"><li class="done"><i aria-hidden="true">&#10003;</i>Sign the agreement</li><li class="done"><i aria-hidden="true">&#10003;</i>Set up your monthly payment</li></ol>
      <span class="tag">All done</span>
      <h1 class="h2">Thank you. You&rsquo;re <em>all set.</em></h1>
      <p class="lead" style="margin-top:1.2rem">Your agreement is signed and your monthly payment of &pound;500 + VAT is set up. Stripe has emailed your receipt<span id="dEmail"></span>. We&rsquo;ll be in touch to get started.</p>
    </div>
    <div id="dOpen" hidden>
      <span class="tag">Not finished yet</span>
      <h1 class="h2">Your payment is <em>not set up yet.</em></h1>
      <p class="lead" style="margin-top:1.2rem">Your agreement is signed, but the monthly payment was not completed.</p>
      <div class="hero__ctas" style="justify-content:flex-start;margin-top:1.6rem"><a class="btn btn--orange btn--big" href="../signed/"><span>Set up your monthly payment</span> <i aria-hidden="true">&rarr;</i></a></div>
    </div>
    <p class="ag-note" style="margin-top:1.8rem">Any questions, email <a class="link" href="mailto:hello@herbertandellis.com">hello@herbertandellis.com</a>.</p>
  </div>
</section>
</main>'''
    open(out + '/done/index.html', 'w').write(edit(variant('All set | Herbert &amp; Ellis') + done + tail, [('</body>', DONE_JS + '</body>')]))
    print('built', slug)

if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run([sys.executable, os.path.join(HERE, 'build_agreement.py')], check=True, env=dict(os.environ, AG_OUT=tmp + '/'), stdout=subprocess.DEVNULL)
        for j in JOURNEYS:
            build(tmp + '/', j)
