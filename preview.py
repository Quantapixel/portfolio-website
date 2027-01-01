"""Local preview with the same page routes as vercel.json."""
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).parent
CICADA = '/writing/cicada-detroit'
REDIRECTS = {'/home': '/', '/index': '/', '/security.txt': '/.well-known/security.txt', '/about': '/#about', '/projects': '/#work', '/projects/cicadadetroit': CICADA, '/blog': '/writing', '/writeups': '/writing',
             '/rss': '/feed.xml', '/feed': '/feed.xml', '/rss.xml': '/feed.xml', '/atom.xml': '/feed.xml'}

class Handler(SimpleHTTPRequestHandler):
    # never serve dotfiles (.env.local, .vercel, .git) or files Vercel does not deploy
    IGNORE = set(Path('.vercelignore').read_text().split()) if Path('.vercelignore').is_file() else set()

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def do_GET(self):
        url = urlsplit(self.path)
        parts = urlsplit(self.path).path.strip('/').split('/')
        if any(p.startswith('.') and p != '.well-known' for p in parts) or (parts and parts[0] in self.IGNORE):
            return self.send_error(404)
        target = CICADA if url.path == '/projects' and 'project=cicadadetroit' in url.query else REDIRECTS.get(url.path)
        if target:
            self.send_response(307)
            self.send_header('Location', target)
            self.end_headers()
            return
        if url.path == '/':
            self.path = '/card.txt' if self.headers.get('User-Agent', '').startswith(('curl/', 'HTTPie/')) else '/home.html'
        elif url.path == '/resume':
            self.path = '/files/jaskaran-singh-resume.pdf'
        elif url.path == '/writing':
            self.path = '/writing/index.html'
        elif (ROOT / (url.path.lstrip('/') + '.html')).is_file():
            self.path = url.path + '.html'
        super().do_GET()

    def send_error(self, code, message=None, explain=None):
        if code != 404:
            return super().send_error(code, message, explain)
        body = (ROOT / '404.html').read_bytes()
        self.send_response(404)
        self.send_header('Content-Type', 'text/html; charset=utf-8')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

if __name__ == '__main__':
    print('Preview: http://127.0.0.1:4181', flush=True)
    ThreadingHTTPServer(('127.0.0.1', 4181), Handler).serve_forever()
