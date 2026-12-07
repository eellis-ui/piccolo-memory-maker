# Herbert & Ellis — website

Static site for [herbertandellis.com](https://www.herbertandellis.com). No build step: plain HTML, one shared
stylesheet and one shared script.

## Files

| Path | What it is |
| --- | --- |
| `index.html` | Homepage |
| `lead-generation/index.html` | Lead generation page, served at `/lead-generation/` |
| `property-finance/index.html` | Property finance page (bridging, refurbishment, development, part-complete), served at `/property-finance/` |
| `finance-form/index.html` | Property finance client form, served at `/finance-form/` |
| `finance-form/thanks/index.html` | Where the finance form lands after sending |
| `assets/site.css` | Shared design system: colours, type, buttons, stickers, phone carousel, cards, panels |
| `assets/site.js` | Shared behaviour: nav, giant-word letters, phone carousel, reveals, sticky "Get leads" button |

## Look and feel

Bold and warm, but grown-up. Inspired by Bandi's phones, Writ Large's cards, twoplusone's "Hello!" panel and the
Wade & Leta palette.

- **Colours:** cream `#F5EFE6` ground, ink `#16151F`, orange `#FF5B1F` as the lead colour, cobalt `#2D3BD6` as the
  one strong second colour, with sand `#E6DCCB`, dusty sky `#C3DAE6` and clay `#E4B8A3` in support. All are CSS
  variables at the top of `assets/site.css`. (The variable names `--lilac`, `--lime` and `--pink` now hold cobalt,
  sand and clay.)
- **Type:** Bricolage Grotesque throughout. The giant words use it at its heaviest and most condensed.
- **Shapes:** rounded corners, pill buttons, straight outline tags, colour cards with a notched arrow corner.
  Motion is limited to letters rising in, cards lifting on hover, and the phone carousel.

## Company logos

The "H&E family" cards on both pages swap the company name for its logo when one exists at `assets/logos/<name>.png`:
`the-lounge.png`, `knock-and-snitch.png`, `piccoload.png`, `tt-massive-marketing.png`, `musefile.png`.
Until a file is there, the card simply shows the name.

## The phone carousel

Both heroes have a giant word with three phones in front, each showing a different service. The giant word changes
with the phone, sliding in from the side the visitor moved towards and pushing the old word out the other side.
Both pages use the same six, in order: LEADS, AUTOMATIONS, INVEST, CONSULT, BUILD, GROWTH. Each phone sets its word with `data-word`; long words shrink to fit on one line.
Under the phones, a row of slim progress lines shows which phone is up and fills while it waits to turn. They rotate on their
own every few seconds and pause on hover. Visitors can click the side phones, use the arrows, tap a progress line,
swipe or drag, scroll sideways on a trackpad, or use the arrow keys.

The phones are built in HTML and CSS, so there are no images to manage. To change what a phone shows, edit the
screens in the page: each phone is a `.phone` element with `data-title` (its accessible name) and `data-word` (the giant word).

## Lead generation page

Hero carousel, the quote band, the meetings calculator, the Google and Meta funnel, the "MORE LEADS?" contact push,
the portfolio and the "Hello!" form. Goal picks and the calculator pre-fill the form.

## Going live (Cloudflare Pages)

The site is the Cloudflare Pages project `herbert-ellis` (www.herbertandellis.com). There are two ways to publish:

- **Dashboard upload:** in Cloudflare, open the project, choose Create deployment and upload the whole
  `herbertandellis/` folder (or a zip of it). Everything is static: no build step.
- **From the command line with an API token** (Account, Cloudflare Pages, Edit):
  `python3 herbertandellis-deploy/build_worker.py herbertandellis <out>` packs every file into one `_worker.js`
  that serves them the way Pages serves static files, then
  `wrangler pages deploy <out> --project-name=herbert-ellis --branch=main --skip-caching` publishes it. Use
  `--branch=preview` first to check it at preview.herbert-ellis.pages.dev. Served this way, each request counts
  against the account's Workers allowance; a later dashboard upload switches the site back to plain static files.

Alongside the pages it ships `404.html`, `robots.txt`, `sitemap.xml`, `og-image.png` (the 1200x630 link-share
image) and `logo.png` (used in the structured data).

After the first deploy, submit the sitemap in Google Search Console: `https://www.herbertandellis.com/sitemap.xml`.

## Enquiries

The lead-generation form posts to FormSubmit (`https://formsubmit.co/ajax/hello@herbertandellis.com`), which
emails each enquiry to hello@herbertandellis.com with the visitor's email as the reply-to address. The first
submission after going live sends an activation email to that inbox; click the link in it once and every
enquiry after that is delivered. If the service is ever unreachable, the form opens the visitor's own email
app with the enquiry filled in, addressed to hello@herbertandellis.com, so nothing is lost. To use a different
service, change `data-endpoint` on the form in `lead-generation/index.html`.

## Property finance form

`/finance-form/` is the web version of the client information form, covering bridging (residential and
commercial), refurbishment (light, medium or heavy; residential, HMO or commercial-to-residential conversion),
development and part-complete development (pre or post wind and watertight). Only the follow-up answers for the
chosen type are sent. It is
kept out of search results (`noindex`) and out of the sitemap, since it is sent to clients by link. It posts
straight to FormSubmit (`https://formsubmit.co/hello@herbertandellis.com`) as a normal form post, which lets
clients attach their documents, up to 10 MB in total; the email's reply-to is the client's address. Before
sending, the page turns the construction team, unit breakdown and document checklist into a few tidy lines
and leaves empty boxes out. FormSubmit then returns the client to `/finance-form/thanks/`. What a client types
is kept in their own browser until they send, so they can come back to it; attached files are not kept.

## Property finance page

`/property-finance/` sets out the four kinds of finance, how it works, what to have ready, and the capital side
(investors and backers). Each product card opens the client form with that type already chosen, for example
`/finance-form/?type=bridging` (also `refurbishment`, `development`, `pcd`). The homepage links to it from the
"Property finance" band under the services grid. The page carries the standard warning that finance is subject
to status and lender criteria and that a property may be repossessed if repayments on a secured debt are not kept up.

## Finance wording and disclosure

Herbert & Ellis is not a lender or a broker and is not regulated by the FCA; it passes enquiries on to companies
that may be able to help. Every page footer says so (class `foot__legal`): not a lender, not regulated by the
Financial Conduct Authority, and details may be passed to lenders, investors and finance providers where
appropriate. Finance wording on the site avoids "arrange" and "broker", and says "investment" property rather than
plain "residential", so it does not suggest loans on a home the borrower lives in.

## Client agreements

`/agreements/gigtown/` is the website management agreement for Gigtown (gigtown.co.uk), and
`/agreements/gigtown-test/` is a test copy of it that uses the Stripe sandbox. Each is a three-page journey:

1. the agreement and signing form (details, a tick to agree, the signer's typed full name as the signature);
2. `signed/`: the monthly payment, shown on the page by Stripe (or on Stripe's own page if the form cannot load);
3. `done/`: the confirmation Stripe returns the client to.

Everything runs on the site itself, with no outside form service. The page posts to `/api/sign/<agreement>` and
the worker saves the record (details, time, IP address, the exact wording and its hash) in the Cloudflare KV
namespace `herbert-ellis-ops`, bound to the Pages project as `OPS` (previews use `herbert-ellis-ops-preview`).
When the payment completes, the record is marked as paid.

The pages are generated: `herbertandellis-deploy/build_agreement.py` holds the wording and the form, and
`build_journey.py` writes the three pages for each agreement. `agreements.json` lists the agreements that can be
signed and `checkouts.json` describes each payment (amount, VAT, live or test).

## Ops (back office)

`/ops/` is the private back office (generated by `herbertandellis-deploy/build_ops.py`). It lists signed
agreements with their payment status, shows how often each agreement link has been opened, and holds the Stripe
keys and the email alert settings. First use needs the one-time setup code (its
hash is in `ops.json`), after which the owner sets their own password; a new code in `ops.json` lets the
password be set again. Stripe keys are entered on this page and stored in the `OPS` namespace, never in this
repo. With a live secret key saved, the Gigtown agreement takes real payments; adding the live publishable key
puts the card form on the page.

The fee is £500 + VAT per month. In Stripe the VAT is a 20% tax rate added on top of the £500 price (`tax_rate` in
`checkouts.json`), so receipts and invoices show it separately.

### Email alerts

The worker emails the owner (ewan@herbertandellis.com unless changed in ops) at three points:

1. **Opened**: the agreement page posts to `/api/open/<agreement>` once per visit. Opens are counted (shown in ops
   under "Agreement links"); an email goes out on the first open and then at most once every six hours. Visits made
   while signed in to ops are not counted.
2. **Signed**: sent when `/api/sign/<agreement>` saves the record.
3. **Paid**: sent when the first monthly payment completes. Stripe then collects the same amount every month.
   The worker hears about the payment from Stripe's webhook (`/api/stripe/webhook`, registered automatically when
   a Stripe secret key is saved in ops, signature checked) and from the confirmation page, whichever comes first;
   a payment is only ever reported once.

The emails are sent by the worker itself over SMTP (`smtp.gmail.com:465`) from the company's own Google mailbox,
with no outside email service. Ops holds the mailbox address and a Google app password for it (created at
myaccount.google.com/apppasswords with 2-Step Verification on). "Send a test email" in ops checks it, and the
result of the latest alert is shown there.

The finance form posts to FormSubmit and first asks `/api/formcheck` whether FormSubmit is
answering. If it is down, the page says so and keeps everything the visitor entered, rather than sending them to
FormSubmit's error page.
