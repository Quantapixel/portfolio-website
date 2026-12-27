"""Builds the site: python3 build.py        (add --og to redraw the link preview images)
Edit the homepage in HOME below and the write-ups in content/. Standard library only."""
import html, json, re, shutil, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from email.utils import format_datetime
from pathlib import Path

ROOT, SITE = Path(__file__).parent, 'https://jaskaran.xyz'
CSS = 29            # raise this when css/site.css changes
UPDATED = '2026-12-27'
esc = html.escape

# name, main link, year, summary, extra links. This order is the order on the page.
# Summaries are Jaskaran's own: GitHub descriptions, the resume (RAG Lens) and the old site (Cicada Detroit).
PROJECTS = [
    ('Hivemind', 'https://github.com/Quantapixel/hivemind', '2026', 'A shared graph brain for every coding agent on a team (Claude Code, Kiro, Codex). Built on FalkorDB for Graph Hacks.', [('Demo', 'https://hivemind-live-demo.vercel.app'), ('Code', 'https://github.com/Quantapixel/hivemind')]),
    ('Paladin', 'https://github.com/Quantapixel/paladin', '2026', 'AI agent security runtime that detects and blocks risky tool calls, unsafe commands, prompt injection, and secret exfiltration.', [('Code', 'https://github.com/Quantapixel/paladin')]),
    ('RAG Lens', 'https://github.com/Quantapixel/rag-lens', '2026', 'Browser-based RAG observability tool using Google Gemini, enabling real-time visualization of document relationships and retrieval decisions.', [('Code', 'https://github.com/Quantapixel/rag-lens')]),
    ('Groundtruth', 'https://github.com/Quantapixel/groundtruth', '2026', 'Is it down, blocked, or switched off? A censorship and outage map on Arkiv.', [('Map', 'https://quantapixel.github.io/groundtruth/'), ('Code', 'https://github.com/Quantapixel/groundtruth')]),
    ('sdrcrypt', 'https://github.com/Quantapixel/sdrcrypt', '2026', 'A true random number generator that extract entropy from real world RF noise and converts it to high quality random data', [('Code', 'https://github.com/Quantapixel/sdrcrypt')]),
    ('Cicada Detroit', '/writing/cicada-detroit', '2025', 'Bug bounty for a game website', [('Write-up', '/writing/cicada-detroit')]),
]
HOME = '''  <div class="scene" aria-hidden="true"></div>
  <header id="about">
    <div class="top"><div><h1>Jaskaran Singh</h1><p>AI researcher · builder · ctf player</p></div><nav aria-label="Sections"><a href="#work">Projects</a><a href="#writing">Write-ups</a><a href="#experience">Experience</a></nav></div>
    <p><b>CS student trying to build and break systems</b></p>
    <p>I’m Jaskaran, a computer science student at <b>VIT Vellore</b> and an <b>AI researcher</b>, <b>builder</b>, and <b>CTF player</b>. I like understanding systems by taking them apart, testing ideas, and building what comes next.</p>
    <p>My focus spans <b>deep learning</b>, <b>AI-assisted security analysis</b>, <b>penetration testing</b>, and <b>cybersecurity</b>. I also explore RF experimentation, exploit development, firmware research, and embedded hardware. My CTF interests include OSINT, reverse engineering, pwn, and cryptography.</p>
    <p class="links"><a href="mailto:js.pentesting@proton.me">Email</a><a href="https://github.com/Quantapixel" rel="me">GitHub</a><a href="https://www.linkedin.com/in/jaskaran0/" rel="me">LinkedIn</a><a href="https://huggingface.co/quantapixel" rel="me">Hugging Face</a><a href="/resume">Resume</a><a href="/feed.xml">RSS</a></p>
  </header>
  <main id="main">
    <h2 id="work">Projects</h2>
    <ul class="lines">
@@PROJECTS@@
    </ul>
    <p>More code and experiments on <a href="https://github.com/Quantapixel">GitHub</a></p>

    <h2 id="writing">Write-ups</h2>
    <ul class="lines">
@@POSTS@@
    </ul>

    <h2 id="experience">Experience</h2>
    <ul class="list jobs">
      <li><div class="row"><div><b>Fourth Echelon</b>, Founder · <a href="https://fourthechelon.in">fourthechelon.in</a></div><span>May 2026 – Present</span></div><p>Building sovereign risk intelligence and defense infrastructure</p></li>
      <li><div class="row"><div><b>ARGhouse</b>, Security Researcher · Freelance · Remote</div><span>Jul 2025 – Dec 2025</span></div><p>Security testing for web assets and campaign infrastructure supporting <em>The Undertone</em>, including reconnaissance and web application security assessments.</p></li>
      <li><div class="row"><div><b>Cicada Productions LLC</b>, Security Researcher · Freelance · Remote</div><span>Feb 2025 – Apr 2025</span></div><p>Addressed page enumeration, SSRF, advanced XSS, clickjacking risks, and vulnerabilities in DDoS/DoS mitigation.</p></li>
    </ul>

    <h2 id="skills">Skills</h2>
    <ul class="tight">
      <li><b>Languages:</b> <span>Python, C++, JavaScript, Rust, Nim</span></li>
      <li><b>AI &amp; vision:</b> <span>PyTorch, Tensors, CNNs, Embeddings, RAG, CUDA, MDPs, Hugging Face, llama.cpp, OpenCV</span></li>
      <li><b>Security research:</b> <span>Reconnaissance, OWASP testing, Burp Suite, Nmap, tcpdump, Netcat, Maltego, Kali Linux, Parrot OS</span></li>
      <li><b>Reverse engineering:</b> <span>Ghidra, Binary Ninja, QEMU emulation, RSA, AES, Hashing, Modular arithmetic</span></li>
      <li><b>Hardware &amp; RF:</b> <span>Arduino, UART, RTL-SDR, Experimentation</span></li>
    </ul>
  </main>'''

# VIT webring, id "jaskaran" in github.com/backdoors-org/webring. Members who drop these links are removed from the ring.
RING = '''  <footer class="ring">
    <a href="https://webring-vit.vercel.app"><img src="/assets/vit-webring.gif" width="88" height="31" alt="Backdoors, the VIT webring" loading="lazy"></a>
    <a href="https://webring-vit.vercel.app/redirect?from=jaskaran&amp;dir=prev">← prev</a>
    <a href="https://webring-vit.vercel.app/random">random</a>
    <a href="https://webring-vit.vercel.app/redirect?from=jaskaran&amp;dir=next">next →</a>
  </footer>'''

PERSON = {'@type': 'Person', '@id': SITE + '/#me', 'name': 'Jaskaran Singh', 'alternateName': 'Quantapixel', 'url': SITE + '/',
          'description': 'AI researcher, builder, and CTF player.',
          'jobTitle': 'Computer Science Student', 'worksFor': {'@type': 'Organization', 'name': 'Fourth Echelon', 'url': 'https://fourthechelon.in'},
          'affiliation': {'@type': 'CollegeOrUniversity', 'name': 'Vellore Institute of Technology', 'alternateName': 'VIT Vellore'},
          'knowsAbout': ['Artificial Intelligence', 'Cybersecurity', 'Penetration Testing', 'Reverse Engineering', 'Computer Science'],
          'sameAs': ['https://github.com/Quantapixel', 'https://www.linkedin.com/in/jaskaran0/', 'https://huggingface.co/quantapixel', 'https://dev.to/quantapixel']}


def page(title, desc, path, body, ld=None, kind='website', og='home', robots='index,follow,max-image-preview:large', extra=''):
    url, t, d = SITE + path, esc(title), esc(desc)
    data = f'\n  <script type="application/ld+json">{json.dumps({"@context": "https://schema.org", "@graph": ld}, ensure_ascii=False)}</script>' if ld else ''
    canon = '' if 'noindex' in robots else f'\n  <link rel="canonical" href="{url}">'
    return f'''<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="theme-color" content="#0a0c0b">
  <meta name="color-scheme" content="dark">
  <title>{t}</title>
  <meta name="description" content="{d}">
  <meta name="author" content="Jaskaran Singh">
  <meta name="robots" content="{robots}">{canon}
  <link rel="alternate" type="application/rss+xml" title="Jaskaran Singh" href="/feed.xml">
  <meta property="og:type" content="{kind}">
  <meta property="og:site_name" content="Jaskaran Singh">
  <meta property="og:title" content="{t}">
  <meta property="og:description" content="{d}">
  <meta property="og:url" content="{url}">
  <meta property="og:image" content="{SITE}/assets/og/{og}.png">
  <meta property="og:image:width" content="1200">
  <meta property="og:image:height" content="630">
  <meta name="twitter:card" content="summary_large_image">{extra}
  <link rel="icon" href="/assets/favicon.svg?2" type="image/svg+xml">
  <link rel="alternate icon" href="/favicon.ico">
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Geist+Mono:wght@400&amp;family=Inter:ital,opsz,wght@0,14..32,400..600;1,14..32,400&amp;display=swap">
  <link rel="stylesheet" href="/css/site.css?v={CSS}">{data}
  <script>window.va = window.va || function () {{ (window.vaq = window.vaq || []).push(arguments); }};</script>
  <script defer src="/_vercel/insights/script.js"></script>
</head>
<body>
  <a class="skip" href="#main">Skip to content</a>
{side(path)}
  <div class="page">
{body}
{RING}
  </div>
</body>
</html>
'''


def side(path):
    """The folder list on the left of wide screens."""
    item = lambda n, u: f'<li><a href="{u}"{' aria-current="page"' if u == path else ''}>{esc(n, quote=False)}</a></li>'
    folder = lambda n, items: f'<details open><summary>{n}</summary><ul>{"".join(items)}</ul></details>'
    return f'''  <nav class="side" aria-label="Site">
    <a href="/">Jaskaran Singh</a>
    {folder('Projects', [item(p[0], p[1]) for p in PROJECTS])}
    {folder('Write-ups', [item(p['title'], p['path']) for p in posts])}
    <a href="/#experience">Experience</a>
    <a href="/#skills">Skills</a>
    <div>{re.search(r'<p class="links">(.*?)</p>', HOME)[1]}</div>
  </nav>'''


def load(path):
    head, body = path.read_text().split('\n---\n', 1)
    post = dict(line.split(': ', 1) for line in head.splitlines())
    post.update(slug=path.stem, body=body.strip(), when=datetime.fromisoformat(post['date']), path=post.get('url') or '/writing/' + path.stem)
    return post


def day(d):
    return f'{d:%b %Y}'


full = lambda u: u if u.startswith('http') else SITE + u
posts = sorted(map(load, (ROOT / 'content').glob('*.html')), key=lambda p: p['when'], reverse=True)
own = [p for p in posts if 'url' not in p]          # posts with a url: line live on another site
listing = '\n'.join(f'''      <li><p><a href="{p['path']}">{esc(p['title'], quote=False)}</a> - {esc(p['desc'], quote=False)}</p><time datetime="{p['date'][:7]}">{day(p['when'])}</time></li>''' for p in posts)
rows = '\n'.join(f'''      <li><p><a href="{u}">{n}</a> - {d}{''.join(f' <a class="out" href="{v}" aria-label="{t}: {n}">{t}</a>' for t, v in L if v != u)}</p><span>{y}</span></li>''' for n, u, y, d, L in PROJECTS)
CODE = [{'@type': 'ListItem', 'position': i, 'item': {'@type': 'SoftwareSourceCode' if 'github.com' in u else 'BlogPosting', 'name': n, 'description': d, 'url': full(u), 'author': {'@id': SITE + '/#me'},
         **({'codeRepository': u} if 'github.com' in u else {'headline': n})}} for i, (n, u, y, d, L) in enumerate(PROJECTS, 1)]
(ROOT / 'index.html').write_text(page(
    'Jaskaran Singh (Quantapixel) — Computer Science Student at VIT Vellore',
    'Jaskaran Singh is a computer science student at Vellore Institute of Technology (VIT), Vellore, focused on AI, security, and systems.',
    '/', HOME.replace('@@PROJECTS@@', rows).replace('@@POSTS@@', listing),
    [{'@type': 'ProfilePage', 'url': SITE + '/', 'dateModified': UPDATED, 'mainEntity': {'@id': SITE + '/#me'}}, PERSON,
     {'@type': 'WebSite', 'name': 'Jaskaran Singh', 'url': SITE + '/', 'publisher': {'@id': SITE + '/#me'}}, {'@type': 'ItemList', 'name': 'Projects', 'itemListElement': CODE}], kind='profile'))

out = ROOT / 'writing'
out.mkdir(exist_ok=True)
for old in out.glob('*.html'):
    old.unlink()
for p in own:
    about = f"{p['desc']}: {p['lede']}" if p.get('lede') else p['desc']
    url, tags = SITE + p['path'], [t.strip() for t in p['tags'].split(',')]
    ld = [{'@type': 'BlogPosting', 'headline': p['title'], 'description': about, 'url': url, 'mainEntityOfPage': url, 'datePublished': p['date'],
           'image': f'{SITE}/assets/og/{p["slug"]}.png', 'keywords': tags, 'inLanguage': 'en', 'author': PERSON},
          {'@type': 'BreadcrumbList', 'itemListElement': [{'@type': 'ListItem', 'position': i, 'name': n, 'item': SITE + u} for i, (n, u) in enumerate([('Jaskaran Singh', '/'), ('Write-ups', '/writing'), (p['title'], p['path'])], 1)]}]
    (out / f'{p["slug"]}.html').write_text(page(f'{p["title"]}: {p["desc"]} — Jaskaran Singh', about, p['path'], f'''  <nav aria-label="Breadcrumb"><a href="/">Jaskaran Singh</a> / <a href="/writing">Write-ups</a></nav>
  <main id="main">
    <article>
      <h1>{esc(p['title'], quote=False)}</h1>
      <p class="quiet"><time datetime="{p['date']}">{day(p['when'])}</time></p>
      <p class="quiet" style="margin:6px 0 24px">{esc(p.get('lede', ''), quote=False)}</p>
{p['body']}
    </article>
  </main>''', ld, 'article', p['slug'], extra=f'\n  <meta property="article:published_time" content="{p["date"]}">'))

(out / 'index.html').write_text(page('Write-ups — Jaskaran Singh', 'Projects, write-ups and research by Jaskaran Singh.', '/writing', f'''  <nav aria-label="Breadcrumb"><a href="/">Jaskaran Singh</a></nav>
  <main id="main">
    <h1 style="margin:28px 0 14px">Write-ups</h1>
    <ul class="lines">
{listing}
    </ul>
    <p><a href="/feed.xml">RSS</a></p>
  </main>''',
    [{'@type': 'Blog', 'name': 'Write-ups by Jaskaran Singh', 'url': SITE + '/writing', 'author': PERSON, 'blogPost': [{'@type': 'BlogPosting', 'headline': p['title'], 'url': full(p['path']), 'datePublished': p['date']} for p in posts]}]))

(ROOT / '404.html').write_text(page('Page not found | Jaskaran Singh', 'This page does not exist.', '/404', '''  <div class="scene" aria-hidden="true"></div>
  <main id="main">
    <h1>Page not found</h1>
    <p><a href="/">Home</a></p>
  </main>''', robots='noindex'))

rfc = lambda d: format_datetime(d.replace(tzinfo=timezone.utc))
absolute = lambda h: re.sub(r'(href|src)="/', rf'\1="{SITE}/', h)
items = ''.join(f'''
    <item>
      <title>{esc(p['title'], quote=False)}</title>
      <link>{full(p['path'])}</link>
      <guid isPermaLink="true">{full(p['path'])}</guid>
      <pubDate>{rfc(p['when'])}</pubDate>
      <description>{esc(p['desc'], quote=False)}</description>
      <content:encoded><![CDATA[{absolute(p['body']) or esc(p['desc'])}]]></content:encoded>
    </item>''' for p in posts)
(ROOT / 'feed.xml').write_text(f'''<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom" xmlns:content="http://purl.org/rss/1.0/modules/content/">
  <channel>
    <title>Jaskaran Singh</title>
    <link>{SITE}/writing</link>
    <description>AI researcher · builder · ctf player</description>
    <language>en</language>
    <lastBuildDate>{rfc(posts[0]['when'])}</lastBuildDate>
    <atom:link href="{SITE}/feed.xml" rel="self" type="application/rss+xml"/>{items}
  </channel>
</rss>
''')
urls = [('/', UPDATED), ('/writing', posts[0]['date'])] + [(p['path'], p['date']) for p in own]
(ROOT / 'sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + ''.join(f'  <url><loc>{SITE}{u}</loc><lastmod>{d}</lastmod></url>\n' for u, d in urls) + '</urlset>\n')

if '--og' in sys.argv:
    chrome = shutil.which('google-chrome') or shutil.which('chromium')
    (ROOT / 'assets/og').mkdir(parents=True, exist_ok=True)

    def draw(card):
        slug, big, small = card
        with tempfile.TemporaryDirectory() as t:
            f = Path(t) / 'c.html'
            f.write_text(f'<meta charset=utf-8><link rel=stylesheet href="https://fonts.googleapis.com/css2?family=Inter:opsz,wght@14..32,400..600&display=block"><body style="margin:0;height:630px;box-sizing:border-box;padding:350px 76px 58px;display:flex;flex-direction:column;justify-content:space-between;background:#0a0c0b url({(ROOT / "assets/scene.png").as_uri()}) top center/2560px 320px no-repeat;image-rendering:pixelated;color:#fff;font:400 32px/1.4 Inter,Arial"><div style="font:600 92px/1.1 Inter,Arial;letter-spacing:-.035em;text-wrap:balance">{esc(big)}</div><div style="color:#8fd6a5">{small}</div>')
            subprocess.run([chrome, '--headless=new', '--disable-gpu', '--hide-scrollbars', f'--user-data-dir={t}/p', '--virtual-time-budget=5000', '--window-size=1200,630', f'--screenshot={ROOT}/assets/og/{slug}.png', f.as_uri()], check=True, capture_output=True, timeout=50)
    with ThreadPoolExecutor(3) as pool:
        list(pool.map(draw, [('home', 'Jaskaran Singh', 'AI researcher · builder · ctf player<br>jaskaran.xyz')] + [(p['slug'], p['title'], 'Jaskaran Singh<br>jaskaran.xyz') for p in own]))
print(f'Built the homepage, {len(posts)} write-ups, feed.xml and sitemap.xml')

if '--ping' in sys.argv:       # after a deploy: tell Bing and other IndexNow search engines what changed
    from urllib.request import Request, urlopen
    key = next(ROOT.glob('indexnow-*.txt')).read_text().strip()
    data = {'host': 'jaskaran.xyz', 'key': key, 'keyLocation': f'{SITE}/indexnow-{key}.txt', 'urlList': [SITE + u for u, _ in urls]}
    print('IndexNow:', urlopen(Request('https://api.indexnow.org/indexnow', json.dumps(data).encode(), {'Content-Type': 'application/json; charset=utf-8'}), timeout=20).status)
