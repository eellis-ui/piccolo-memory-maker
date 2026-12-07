#!/usr/bin/env python3
"""Pack the herbertandellis/ site into a single Cloudflare Pages worker.

Usage: build_worker.py <site dir> <output dir>

Writes <output dir>/_worker.js from worker.js (next to this script), with every
file of the site packed inside. Deploy the output dir with:
  wrangler pages deploy <output dir> --project-name=herbert-ellis --branch=main --skip-caching
It needs only a Cloudflare API token, which is why it exists: uploading the
files as ordinary static assets is not possible from every environment.

Besides serving the files, the worker:
- saves signed agreements (agreements.json lists them): POST /api/sign/<name>;
- starts and checks Stripe payments (checkouts.json): /api/checkout/<name>...;
- runs the private ops section behind /ops/ (ops.json holds the hash of the
  one-time setup code): /api/ops/...

Everything it stores lives in the KV namespace bound to the Pages project as
OPS. No key or password is in this repo: Stripe keys are entered on the ops
page and kept in that namespace.
"""
import base64, hashlib, json, os, sys

TYPES = {'.html': 'text/html; charset=utf-8', '.css': 'text/css; charset=utf-8', '.js': 'application/javascript',
         '.png': 'image/png', '.xml': 'application/xml', '.txt': 'text/plain; charset=utf-8',
         '.svg': 'image/svg+xml', '.jpg': 'image/jpeg', '.ico': 'image/x-icon', '.json': 'application/json'}
SKIP = {'README.md', 'README.txt'}
HERE = os.path.dirname(os.path.abspath(__file__))

def load(name):
    return json.load(open(os.path.join(HERE, name)))

def main(site, out):
    files = {}
    for root, _, names in os.walk(site):
        for n in sorted(names):
            if n in SKIP or n.startswith('.') or n.startswith('_'):
                continue
            p = os.path.join(root, n)
            rel = '/' + os.path.relpath(p, site).replace(os.sep, '/')
            data = open(p, 'rb').read()
            files[rel] = {'t': TYPES[os.path.splitext(n)[1].lower()], 'e': '"' + hashlib.sha1(data).hexdigest()[:32] + '"',
                          'b': base64.b64encode(data).decode()}
    assert '/index.html' in files and '/404.html' in files
    js = open(os.path.join(HERE, 'worker.js')).read()
    for mark, value in [('__FILES__', files), ('__CHECKOUTS__', load('checkouts.json')), ('__AGREEMENTS__', load('agreements.json')),
                        ('__OPS_SETUP_HASH__', load('ops.json')['setup_hash'])]:
        assert js.count(mark) == 1, mark
        js = js.replace(mark, json.dumps(value, sort_keys=True))
    os.makedirs(out, exist_ok=True)
    open(os.path.join(out, '_worker.js'), 'w').write(js)
    print(len(files), 'files packed')

if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
