import os, shutil
R = '/home/user/piccolo-memory-maker/herbertandellis/agreements/'
PK = 'pk_test_51Uk07JGUuuLSdPyLKiylEoIInBAyQnwakuBYEQbB5qmrOuvRgV79R0VUdPWvRvYyEYgaba3tpPNFdEMr41WSK5pX00XNBLaiBh'
SLUG = 'gigtown-test'
FALLBACK = 'https://buy.stripe.com/test_6oUaEXcty3LF6aEgAKdMI02'   # Stripe-hosted payment page, used if the on-page form cannot load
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
.ag-fallback p { font-weight: 700; font-size: 1.1rem; max-width: 46ch; }
.ag-wrap .btn--big { white-space: normal; text-align: left; max-width: 100%; }
@media (max-width: 480px) { .ag-wrap .btn--big { font-size: 1.02rem; padding: 1rem 1rem 1rem 1.4rem; } }
.ag-note { margin-top: 14px; background: var(--white); border-left: 5px solid var(--orange); border-radius: 14px; padding: .9rem 1.2rem; font-weight: 600; line-height: 1.5; }
'''
def edit(s, pairs):
    for a, b in pairs:
        assert s.count(a) == 1, (a[:70], s.count(a)); s = s.replace(a, b)
    return s
def steps(n):
    cls = lambda k: ' class="on"' if k == n else (' class="done"' if k < n else '')
    mark = lambda k: '&#10003;' if k < n else str(k)
    return f'<ol class="ag-steps" aria-label="Progress"><li{cls(1)}><i aria-hidden="true">{mark(1)}</i>Sign the agreement</li><li{cls(2)}><i aria-hidden="true">{mark(2)}</i>Set up your monthly payment</li></ol>\n'
CSSMARK = '/* ---------- Client agreement ---------- */\n'
shutil.rmtree(R + SLUG, ignore_errors=True); os.makedirs(R + SLUG + '/signed'); os.makedirs(R + SLUG + '/done')

# 1. The agreement (step 1 of 2)
s = open(R + 'gigtown/index.html').read()
s = s.replace('Gigtown Agreement | Herbert &amp; Ellis', 'TEST Gigtown Agreement | Herbert &amp; Ellis')
s = edit(s, [
  (CSSMARK, CSSMARK + CSS), ('<main>\n', '<main>\n' + BANNER),
  ('    <span class="tag">Agreement</span>\n', '    ' + steps(1) + '    <span class="tag">Agreement</span>\n'),
  ('Read it through, then sign at the bottom. It takes about two minutes.', 'There are two steps: sign the agreement below, then set up your monthly payment on the next screen. It takes a few minutes.'),
  ('After you sign, we will send you a secure Stripe payment link. You agree to use it to set up the monthly payment. The first payment is taken when you set it up, and then monthly.', 'After you sign, you set up the monthly payment on the next screen. The first payment is taken when you set it up, and then monthly.'),
  ('We&rsquo;ll then send you a secure Stripe link to set up the monthly payment.</p>', 'The next screen then sets up your monthly payment.</p>'),
  ('<span>Sign agreement</span>', '<span>Sign and continue</span>'),
  ('pressing &ldquo;Sign agreement&rdquo; signs', 'pressing &ldquo;Sign and continue&rdquo; signs'),
  ('data-api="/api/sign/gigtown"', 'data-api="/api/sign/' + SLUG + '"'),
])
s = s.replace('https://www.herbertandellis.com/agreements/gigtown/', f'https://www.herbertandellis.com/agreements/{SLUG}/')
open(R + SLUG + '/index.html', 'w').write(s)

# 2. Signed: the payment form, on the page (step 2 of 2)
t = open(R + 'gigtown/signed/index.html').read()
a = t.index('<main>'); b = t.index('</main>') + 7
head, tail = t[:a], t[b:]
def variant(title):
    h = head.replace('Agreement signed | Herbert &amp; Ellis', title).replace('https://www.herbertandellis.com/agreements/gigtown/', f'https://www.herbertandellis.com/agreements/{SLUG}/')
    return edit(h, [(CSSMARK, CSSMARK + CSS)])
pay = f'''<main>
{BANNER}<section class="sec" style="padding-block:clamp(36px,6vw,80px)">
  <div class="ag-wrap">
    {steps(2)}    <span class="tag">Agreement signed</span>
    <h1 class="h2">Signed. Now set up <em>your payment.</em></h1>
    <p class="lead" style="margin-top:1.2rem">Your signed agreement is with Herbert &amp; Ellis. One step left: set up the monthly payment of &pound;500 + VAT (&pound;600 in total) below. It is taken securely by Stripe.</p>
    <div class="ag-pay"><div id="checkout" data-pk="{PK}" data-api="/api/checkout/{SLUG}"></div><p class="ag-paymsg" id="payMsg" role="status">Loading the payment form&hellip;</p><div class="ag-fallback" id="payAlt" hidden><p>Set up your monthly payment of &pound;500 + VAT (&pound;600 in total) on Stripe&rsquo;s secure payment page.</p><a class="btn btn--orange btn--big" href="{FALLBACK}"><span>Set up your monthly payment</span> <i aria-hidden="true">&rarr;</i></a></div></div>
    <p class="ag-note">Test payment: use card number <b>4242 4242 4242 4242</b>, any future expiry date, any 3-digit security code and any name. No real money is taken.</p>
  </div>
</section>
</main>'''
payjs = '''<script src="https://js.stripe.com/endive/stripe.js"></script>
<script>
(function () {
  'use strict';
  var box = document.getElementById('checkout'), msg = document.getElementById('payMsg');
  function fail() { msg.hidden = true; box.hidden = true; document.getElementById('payAlt').hidden = false; document.querySelector('.ag-pay').classList.add('is-alt'); }
  if (!window.Stripe) return fail();
  var email = '', signId = ''; try { email = sessionStorage.getItem('he-signer-email') || ''; signId = sessionStorage.getItem('he-sign-id') || ''; } catch (e) {}
  /* Start the payment first, so that if it cannot start we can offer Stripe's own payment page instead */
  fetch(box.getAttribute('data-api'), { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ email: email, signId: signId }) })
    .then(function (r) { return r.json(); })
    .then(function (d) {
      if (!d.clientSecret) throw new Error(d.error || 'No payment');
      return Stripe(box.getAttribute('data-pk')).createEmbeddedCheckoutPage({ fetchClientSecret: function () { return Promise.resolve(d.clientSecret); } });
    })
    .then(function (checkout) { checkout.mount('#checkout'); msg.hidden = true; })
    .catch(fail);
})();
</script>
'''
out = variant('TEST Set up your payment | Herbert &amp; Ellis') + pay + tail
out = edit(out, [('</body>', payjs + '</body>')])
open(R + SLUG + '/signed/index.html', 'w').write(out)

# 3. Done: shown when Stripe sends them back
done = f'''<main>
{BANNER}<section class="sec" style="padding-block:clamp(48px,8vw,110px)">
  <div class="ag-wrap" data-api="/api/checkout/{SLUG}/status" id="doneBox">
    <div id="dWait"><span class="tag">One moment</span><h1 class="h2">Checking your <em>payment.</em></h1></div>
    <div id="dOk" hidden>
      <ol class="ag-steps" aria-label="Progress"><li class="done"><i aria-hidden="true">&#10003;</i>Sign the agreement</li><li class="done"><i aria-hidden="true">&#10003;</i>Set up your monthly payment</li></ol>
      <span class="tag">All done</span>
      <h1 class="h2">Thank you. You&rsquo;re <em>all set.</em></h1>
      <p class="lead" style="margin-top:1.2rem">Your agreement is signed and your monthly payment of &pound;500 + VAT is set up. Stripe has emailed your receipt<span id="dEmail"></span>, and we&rsquo;ll send you a copy of the agreement. We&rsquo;ll be in touch to get started.</p>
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
donejs = '''<script>
(function () {
  'use strict';
  var box = document.getElementById('doneBox'), id = new URLSearchParams(location.search).get('session_id');
  function show(k) { ['dWait', 'dOk', 'dOpen'].forEach(function (x) { document.getElementById(x).hidden = x !== k; }); }
  if (!id) return show('dOpen');
  fetch(box.getAttribute('data-api') + '?session_id=' + encodeURIComponent(id)).then(function (r) { return r.json(); }).then(function (d) {
    if (d.status === 'complete') { if (d.email) document.getElementById('dEmail').textContent = ' to ' + d.email; try { sessionStorage.removeItem('he-signer-email'); } catch (e) {} show('dOk'); }
    else show('dOpen');
  }).catch(function () { show('dOpen'); });
})();
</script>
'''
out = variant('TEST All set | Herbert &amp; Ellis').replace('../../../', '../../../') + done + tail
out = edit(out, [('</body>', donejs + '</body>')])
open(R + SLUG + '/done/index.html', 'w').write(out)
print('built', SLUG)
