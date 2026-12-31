"""Write articles in the browser: python3 write.py
Runs only on this computer. Drafts stay in drafts/ (never uploaded) until you press Publish.
Publish puts the article in content/, rebuilds the site, commits those files and pushes to main."""
import base64, json, re, secrets, subprocess, sys, threading, time, webbrowser
from datetime import date
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from mimetypes import guess_type
from pathlib import Path
from urllib.parse import unquote, urlsplit
from urllib.request import Request, urlopen

from md import md

ROOT = Path(__file__).resolve().parent
CONTENT, DRAFTS, IMAGES = ROOT / 'content', ROOT / 'drafts', ROOT / 'assets/writing'
PORT, TOKEN, busy = 4190, secrets.token_urlsafe(24), threading.Lock()
KINDS = {'image/webp': 'webp', 'image/png': 'png', 'image/jpeg': 'jpg', 'image/gif': 'gif'}


class Oops(Exception):
    """A problem to show to the writer."""


def run(*cmd, timeout=90):
    r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, timeout=timeout)
    if r.returncode:
        raise Oops((r.stderr or r.stdout).strip()[-600:] or f'{cmd[0]} failed')
    return r.stdout.strip()


def check(slug):
    if not re.fullmatch(r'[a-z0-9]+(-[a-z0-9]+)*', slug or '') or slug == 'index':
        raise Oops('The link can only use small letters, numbers and dashes.')
    return slug


def find(folder, slug):
    return next((f for f in (folder / f'{slug}.md', folder / f'{slug}.html') if f.exists()), None)


def read(path):
    head, _, body = path.read_text().partition('\n---\n')
    doc = {'title': '', 'desc': '', 'lede': '', 'date': '', 'tags': ''}
    doc.update(x.split(': ', 1) for x in head.splitlines() if ': ' in x)
    return {**doc, 'body': body.strip('\n'), 'slug': path.stem, 'html': path.suffix == '.html', 'published': bool(find(CONTENT, path.stem))}


def text(doc):
    line = lambda k: ' '.join(str(doc.get(k) or '').split())
    head = {'title': line('title'), 'desc': line('desc').rstrip('.'), 'lede': line('lede'), 'date': line('date') or str(date.today()), 'tags': line('tags') or 'notes'}
    head.update({k: line(k) for k in ('updated', 'url') if doc.get(k)})
    return '\n'.join(f'{k}: {v}' for k, v in head.items() if v) + '\n---\n' + doc.get('body', '').replace('\r', '').strip('\n') + '\n'


def listing(_):
    docs = {f.stem: {**read(f), 'draft': False} for f in CONTENT.glob('*.*')}
    docs.update({f.stem: {**read(f), 'draft': True} for f in DRAFTS.glob('*.*')})
    try:
        ahead = int(run('git', 'rev-list', '--count', 'origin/main..HEAD'))
    except Oops:
        ahead = 0
    keep = ('slug', 'title', 'date', 'draft', 'published')
    return {'docs': [{k: d[k] for k in keep} for d in sorted(docs.values(), key=lambda d: d['date'], reverse=True)], 'ahead': ahead}


def load(q):
    f = find(DRAFTS, check(q['slug'])) or find(CONTENT, q['slug'])
    if not f:
        raise Oops('That article is gone.')
    return read(f)


def save(doc):
    slug, was = check(doc.get('slug')), doc.get('was')
    if slug != was and (find(CONTENT, slug) or find(DRAFTS, slug)):
        raise Oops('Another article already uses this link. Change the link.')
    if was and was != slug and find(CONTENT, check(was)):
        raise Oops('This article is already published, so its link has to stay the same.')
    DRAFTS.mkdir(exist_ok=True)
    (DRAFTS / f'{slug}.{"html" if doc.get("html") else "md"}').write_text(text(doc))
    if was and was != slug and (old := find(DRAFTS, check(was))):
        old.unlink()
    return {'slug': slug}


def discard(q):
    if f := find(DRAFTS, check(q['slug'])):
        (DRAFTS / 'trash').mkdir(exist_ok=True)
        f.rename(DRAFTS / 'trash' / f'{f.stem}-{time.strftime("%Y%m%d-%H%M%S")}{f.suffix}')
    return {}


def image(q):
    if q.get('type') not in KINDS:
        raise Oops('Use a photo or screenshot (PNG, JPG, WebP or GIF).')
    IMAGES.mkdir(parents=True, exist_ok=True)
    name = f'{time.strftime("%Y%m%d-%H%M%S")}-{secrets.token_hex(2)}.{KINDS[q["type"]]}'
    (IMAGES / name).write_bytes(base64.b64decode(q['data']))
    return {'src': f'/assets/writing/{name}'}


def preview(doc):
    return {'html': doc.get('body', '') if doc.get('html') else md(doc.get('body', ''))}


def finish():
    """Wait until the live site has this version, then tell Bing."""
    site = re.search(r"'(https://[^']+)'", (ROOT / 'build.py').read_text())[1]
    want = (ROOT / 'feed.xml').read_bytes()
    for i in range(20):
        try:
            if urlopen(Request(f'{site}/feed.xml?n={time.time()}', headers={'User-Agent': 'Mozilla/5.0'}), timeout=8).read() == want:
                break
        except OSError:
            pass
        time.sleep(3)
    else:
        return {'live': False}
    try:
        run(sys.executable, 'build.py', '--ping')
    except (Oops, subprocess.TimeoutExpired):
        pass
    return {'live': True}


def publish(doc):
    if not busy.acquire(blocking=False):
        raise Oops('Already publishing. Give it a moment.')
    try:
        for k, name in (('title', 'a title'), ('desc', 'a one-line description'), ('body', 'some text')):
            if not (doc.get(k) or '').strip():
                raise Oops(f'Add {name} first.')
        try:
            date.fromisoformat(doc.get('date') or str(date.today()))
        except ValueError:
            raise Oops('The date should look like 2027-01-05.')
        if find(CONTENT, check(doc.get('slug'))):
            doc['updated'] = str(date.today())       # tells search engines the article changed
        slug = save(doc)['slug']
        draft = find(DRAFTS, slug)
        target = CONTENT / draft.name
        before = target.read_bytes() if target.exists() else None
        target.write_bytes(draft.read_bytes())
        try:
            run(sys.executable, 'build.py', f'--og={slug}')
        except (Oops, subprocess.TimeoutExpired) as e:
            target.write_bytes(before) if before is not None else target.unlink()
            run(sys.executable, 'build.py')
            raise Oops(f'The site did not build, so nothing was published. {e}')
        used = [f'assets/writing/{n}' for n in set(re.findall(r'/assets/writing/([\w.-]+)', doc['body'])) if (IMAGES / n).is_file()]
        files = [str(target.relative_to(ROOT)), f'assets/og/{slug}.png', 'home.html', 'card.txt', '.well-known/security.txt', '404.html', 'feed.xml', 'sitemap.xml', 'writing', *used]
        run('git', 'add', '--', *files)
        if run('git', 'status', '--porcelain', '--', *files):
            run('git', 'commit', '-q', '-m', f'{"Update" if before else "Publish"} "{" ".join(doc["title"].split())}"', '--', *files)
        try:
            run('git', 'push', 'origin', 'HEAD:main')
        except (Oops, subprocess.TimeoutExpired) as e:
            raise Oops(f'Saved on this computer, but it could not be uploaded. Check the internet and press Publish again. {e}')
        draft.unlink()
        return {'slug': slug, **finish()}
    finally:
        busy.release()


ACTIONS = {f.__name__: f for f in (listing, load, save, discard, image, preview, publish)}


class Handler(BaseHTTPRequestHandler):
    def send(self, code, body, kind='application/json'):
        self.send_response(code)
        self.send_header('Content-Type', kind)
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Frame-Options', 'SAMEORIGIN')
        self.end_headers()
        self.wfile.write(body)

    def ours(self):          # refuse other websites that try to reach this program
        return self.headers.get('Host') in (f'127.0.0.1:{PORT}', f'localhost:{PORT}')

    def do_GET(self):
        path = unquote(urlsplit(self.path).path)
        if not self.ours():
            return self.send(403, b'')
        if path == '/':
            return self.send(200, (ROOT / 'editor.html').read_text().replace('@@TOKEN@@', TOKEN).encode(), 'text/html; charset=utf-8')
        f = (ROOT / path.lstrip('/')).resolve()
        if f.is_file() and any(f.is_relative_to(ROOT / d) for d in ('assets', 'css', 'files')):
            return self.send(200, f.read_bytes(), guess_type(f.name)[0] or 'application/octet-stream')
        self.send(404, b'')

    def do_POST(self):
        action = ACTIONS.get(self.path.strip('/'))
        if not self.ours() or not secrets.compare_digest(self.headers.get('X-Token', ''), TOKEN) or not action:
            return self.send(403, b'{"error": "Reload this page."}')
        size = int(self.headers.get('Content-Length', 0))
        if size > 30_000_000:
            return self.send(413, b'{"error": "That file is too big."}')
        try:
            code, out = 200, action(json.loads(self.rfile.read(size) or b'{}'))
        except Oops as e:
            code, out = 400, {'error': str(e)}
        except Exception as e:
            code, out = 500, {'error': f'{type(e).__name__}: {e}'}
        self.send(code, json.dumps(out).encode())

    def log_message(self, *a):
        pass


def main():
    url = f'http://127.0.0.1:{PORT}/'
    try:
        server = ThreadingHTTPServer(('127.0.0.1', PORT), Handler)
    except OSError:
        print(f'The editor is already open at {url}')
        return webbrowser.open(url)
    print(f'Write at {url}   (Ctrl+C here to stop)')
    if '--no-open' not in sys.argv:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print()


if __name__ == '__main__':
    main()
