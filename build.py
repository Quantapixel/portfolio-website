"""Builds the site: python3 build.py        (add --og to redraw the link preview images)
Edit the homepage in HOME below and the write-ups in content/. Standard library only."""
import html, json, re, shutil, subprocess, sys, tempfile, textwrap
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from email.utils import format_datetime
from pathlib import Path

from md import md

ROOT, SITE = Path(__file__).parent, 'https://jaskaran.xyz'
CSS = 42            # raise this when css/site.css changes
UPDATED = '2027-01-01'
esc = html.escape
isodt = lambda d: d + 'T00:00:00+05:30'   # schema.org dateModified/datePublished want a full ISO 8601 datetime, not a bare date

# name, main link, summary, extra links. This order is the order on the page.
# Summaries are Jaskaran's own: GitHub descriptions, the resume (RAG Lens) and the old site (Cicada Detroit).
PROJECTS = [
    ('Hivemind', 'https://github.com/Quantapixel/hivemind', 'A shared graph brain for every coding agent on a team (Claude Code, Kiro, Codex). Built on FalkorDB for Graph Hacks.', [('Demo', 'https://hivemind-live-demo.vercel.app'), ('Code', 'https://github.com/Quantapixel/hivemind')]),
    ('Paladin', 'https://github.com/Quantapixel/paladin', 'AI agent security runtime that detects and blocks risky tool calls, unsafe commands, prompt injection, and secret exfiltration.', [('Code', 'https://github.com/Quantapixel/paladin')]),
    ('RAG-Lens', 'https://github.com/Quantapixel/rag-lens', 'Browser-based RAG observability tool using Google Gemini, enabling real-time visualization of document relationships and retrieval decisions.', [('Code', 'https://github.com/Quantapixel/rag-lens')]),
    ('Groundtruth', 'https://github.com/Quantapixel/groundtruth', 'Is it down, blocked, or switched off? A censorship and outage map on Arkiv.', [('Map', 'https://quantapixel.github.io/groundtruth/'), ('Code', 'https://github.com/Quantapixel/groundtruth')]),
    ('sdrcrypt', 'https://github.com/Quantapixel/sdrcrypt', 'A true random number generator that extracts entropy from real-world RF noise and converts it to high-quality random data.', [('Code', 'https://github.com/Quantapixel/sdrcrypt')]),
    ('Cicada Detroit', '/writing/cicada-detroit', 'Bug bounty for a game website.', [('Write-up', '/writing/cicada-detroit')]),
]
# The moon in the scene follows the real one: this paints the current shadow over it, lit side as seen from Delhi.
SCENE = """  <div class="scene" aria-hidden="true"></div>
  <script>(function () {
    var r = Math.PI / 180, T = (Date.now() / 864e5 - 10957.5) / 36525, s = function (a) { return Math.sin(a * r) };
    var D = 297.8502 + 445267.1114 * T, M = 357.5291 + 35999.0503 * T, N = 134.9634 + 477198.8675 * T;
    var e = D + 6.289 * s(N) - 2.1 * s(M) + 1.274 * s(2 * D - N) + .658 * s(2 * D) + .214 * s(2 * N) + .11 * s(D);   // angle between moon and sun
    e = (e % 360 + 360) % 360;
    var lit = (1 - Math.cos(e * r)) / 2, up = e < 180, c = document.createElement('canvas'), g = c.getContext('2d'), x, y, w;
    c.width = 640; c.height = 80; g.fillStyle = '#1d3127';
    for (y = -8; y < 9; y++) for (w = Math.sqrt(73.96 - y * y), x = -8; x < 9; x++)
      if (Math.abs(x) < w && (up ? x : -x) < w * (1 - 2 * lit)) g.fillRect(352 + x, 24 + y, 1, 1);
    var b = document.querySelector('.scene');
    b.style.backgroundImage = 'url(' + c.toDataURL() + '),' + getComputedStyle(b).backgroundImage;
  })()</script>"""
HOME = SCENE + '''
  <header id="about">
    <div class="top"><div><h1>Jaskaran Singh</h1><p>AI researcher · builder · CTF player</p></div><nav aria-label="Sections"><a href="#work">Projects</a><a href="#writing">Write-ups</a><a href="#experience">Experience</a></nav></div>
    <p class="lead"><b>CS student trying to build and break systems</b></p>
    <p class="ny" id="ny" hidden>happy new year — here\'s to more systems built and broken in <span id="nyy"></span>.</p>
    <script>(function () {
      var d = new Date(), m = d.getMonth(), day = d.getDate();          // show only ~28 Dec – 7 Jan
      if ((m === 11 && day >= 28) || (m === 0 && day <= 7)) {
        document.getElementById('nyy').textContent = m === 0 ? d.getFullYear() : d.getFullYear() + 1;
        document.getElementById('ny').hidden = false;
      }
    })()</script>
    <p>I’m Jaskaran, a computer science student at <b>VIT Vellore</b>. I like understanding systems by taking them apart, testing ideas, and building what comes next.</p>
    <p>I work on <b>spatial AI</b>, mostly multi-camera tracking and indoor 3D reconstruction. At <b>Fourth Echelon</b>, which I co-founded, we take video from fixed cameras and drones, recover depth and camera poses, and fuse it all into one 3D model of the place. Detections from every camera get projected into that shared space, so an identity holds when someone walks out of one view and into another.</p>
    <p>We’re also building our own depth model. A single image has no real sense of scale, so a lot of models get the shape right and the distance wrong. Ours leans on what the camera already knows about itself to pin the scale down, and it reports how confident it is in what it sees.</p>
    <p>I’m also a <b>security researcher</b>. I’ve freelanced for a few places, including ARGhouse and Cicada Productions. I map the attack surface, trace untrusted input across trust boundaries, and chain small bugs into critical ones. Then I write the proof of concept and patch it.</p>
    <p>I also explore RF experimentation, exploit development, firmware research, and embedded hardware. My CTF interests include OSINT, pwn, and cryptography.</p>
    <p class="links"><a href="mailto:original.jaskaran@gmail.com">Email</a><a href="https://github.com/Quantapixel" rel="me">GitHub</a><a href="https://www.linkedin.com/in/jaskaran0/" rel="me">LinkedIn</a><a href="https://huggingface.co/quantapixel" rel="me">Hugging Face</a><a href="/resume">Resume</a></p>
  </header>
  <main id="main">
    <h2 id="work">Projects</h2>
    <ul class="rows names">
@@PROJECTS@@
    </ul>

    <h2 id="writing">Write-ups</h2>
    <ul class="rows names">
@@POSTS@@
    </ul>

    <h2 id="experience">Experience</h2>
    <ul class="rows">
      <li><a href="https://fourthechelon.in">Fourth Echelon</a><span class="when">May 2026 – Present</span><p class="role">Co-founder &amp; CTO</p><p>Building sovereign risk intelligence and defense infrastructure.</p></li>
      <li><b>ARGhouse</b><span class="when">Jul 2025 – Dec 2025</span><p class="role">Security Researcher · Freelance · Remote</p><p>Security testing for web assets and campaign infrastructure supporting <em>The Undertone</em>, including reconnaissance and web application security assessments.</p></li>
      <li><b>Cicada Productions LLC</b><span class="when">Feb 2025 – Apr 2025</span><p class="role">Security Researcher · Freelance · Remote</p><p>Addressed page enumeration, SSRF, advanced XSS, clickjacking risks, and vulnerabilities in DDoS/DoS mitigation.</p></li>
    </ul>

    <h2 id="skills">Skills</h2>
    <ul class="rows skills">
      <li><b>Languages</b><p class="role">Python, C++, JavaScript, Rust, Nim</p></li>
      <li><b>AI &amp; vision</b><p class="role">PyTorch, CNNs, Embeddings, RAG, CUDA, MDPs, Hugging Face, llama.cpp, OpenCV</p></li>
      <li><b>Security research</b><p class="role">Reconnaissance, OWASP testing, Burp Suite, Nmap, tcpdump, Netcat, Maltego, Kali Linux, Parrot OS</p></li>
      <li><b>Reverse engineering</b><p class="role">Ghidra, Binary Ninja, QEMU emulation, RSA, AES</p></li>
      <li><b>Hardware &amp; RF</b><p class="role">Arduino, UART, RTL-SDR, nRF24L01, Logic analyzer</p></li>
    </ul>
  </main>'''

# VIT webring, id "jaskaran" in github.com/backdoors-org/webring. Members who drop these links are removed from the ring.
RING = '''  <footer class="ring">
    <a href="https://webring-vit.vercel.app"><img src="/assets/vit-webring.gif" width="88" height="31" alt="Backdoors, the VIT webring" loading="lazy"></a>
    <a href="https://webring-vit.vercel.app/redirect?from=jaskaran&amp;dir=prev">← prev</a>
    <a href="https://webring-vit.vercel.app/random">random</a>
    <a href="https://webring-vit.vercel.app/redirect?from=jaskaran&amp;dir=next">next →</a>
    <div class="buttons">
      <a href="https://en.wikipedia.org/wiki/Kevin_Mitnick"><img src="/assets/badges/free-kevin.gif" width="88" height="31" alt="Free Kevin now" loading="lazy"></a>
      <a href="https://en.wikipedia.org/wiki/DESCHALL_Project"><img src="/assets/badges/crack-des.gif" width="88" height="31" alt="Crack DES now" loading="lazy"></a>
      <img src="/assets/badges/linux.gif" width="88" height="31" alt="Linux now" loading="lazy">
      <a href="https://www.eff.org/pages/blue-ribbon-campaign"><img src="/assets/badges/free-speech.gif" width="88" height="31" alt="Free speech now, 1996" loading="lazy"></a>
      <a href="https://en.wikipedia.org/wiki/SETI@home"><img src="/assets/badges/seti.gif" width="90" height="32" alt="SETI@home" loading="lazy"></a>
      <a href="https://en.wikipedia.org/wiki/Mozilla_(mascot)"><img src="/assets/badges/mozilla.gif" width="88" height="31" alt="Mozilla now" loading="lazy"></a>
    </div>
  </footer>'''

ART = '''            *
            |
           /|\\
          / | \\          .  *
         /==+==\\                  .
        /   |   \\     .
       /  ==+==  \\            /\\
      /     |     \\          /  \\
     /      |      \\         |[]|
  ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~'''
# Only seen in "view source" on the homepage.
NOTE = f'<!--\n\n{ART}\n\n  hey, you read source too.\n\n-->\n'

PERSON = {'@type': 'Person', '@id': SITE + '/#me', 'name': 'Jaskaran Singh', 'givenName': 'Jaskaran', 'familyName': 'Singh', 'alternateName': 'Quantapixel', 'url': SITE + '/',
          'description': 'Spatial AI and security researcher, co-founder and CTO of Fourth Echelon, and computer science student at VIT Vellore.',
          'jobTitle': 'Co-founder and CTO', 'worksFor': {'@type': 'Organization', 'name': 'Fourth Echelon', 'url': 'https://fourthechelon.in'},
          'affiliation': {'@type': 'CollegeOrUniversity', 'name': 'Vellore Institute of Technology', 'alternateName': 'VIT Vellore'},
          'knowsAbout': ['Spatial AI', '3D Reconstruction', 'Computer Vision', 'Artificial Intelligence', 'Cybersecurity', 'Penetration Testing', 'Reverse Engineering', 'Computer Science'],
          'sameAs': ['https://github.com/Quantapixel', 'https://www.linkedin.com/in/jaskaran0/', 'https://huggingface.co/quantapixel', 'https://dev.to/quantapixel']}


def page(title, desc, path, body, ld=None, kind='website', og='home', robots='index,follow,max-image-preview:large', extra=''):
    url, t, d = SITE + path, esc(title), esc(desc)
    data = f'\n  <script type="application/ld+json">{json.dumps({"@context": "https://schema.org", "@graph": ld}, ensure_ascii=False)}</script>' if ld else ''
    canon = '' if 'noindex' in robots else f'\n  <link rel="canonical" href="{url}">'
    return f'''<!DOCTYPE html>
{NOTE if path == '/' else ''}<html lang="en">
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
  <link rel="stylesheet" href="https://fonts.googleapis.com/css2?{'family=Geist+Mono:wght@400&amp;' if '<code' in body else ''}family=Inter:ital,opsz,wght@0,14..32,400..600;1,14..32,400&amp;display=swap">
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
  </nav>'''


def load(path):
    head, body = path.read_text().split('\n---\n', 1)
    post = dict(line.split(': ', 1) for line in head.splitlines())
    post.update(slug=path.stem, body=md(body) if path.suffix == '.md' else body.strip(), when=datetime.fromisoformat(post['date']), path=post.get('url') or '/writing/' + path.stem)
    return post


def day(d):
    return f'{d:%b %Y}'


full = lambda u: u if u.startswith('http') else SITE + u
posts = sorted(map(load, [*(ROOT / 'content').glob('*.html'), *(ROOT / 'content').glob('*.md')]), key=lambda p: p['when'], reverse=True)
own = [p for p in posts if 'url' not in p]          # posts with a url: line live on another site
listing = '\n'.join(f'''      <li><a href="{p['path']}">{esc(p['title'], quote=False)}</a><time class="when" datetime="{p['date'][:7]}">{day(p['when'])}</time><p>{esc(p['desc'], quote=False)}.</p></li>''' for p in posts)
rows = '\n'.join(f'''      <li><a href="{u}">{n}</a>{''.join(f'<a class="when" href="{v}" aria-label="{t}: {n}">{t}</a>' for t, v in L if v != u)}<p>{d}</p></li>''' for n, u, d, L in PROJECTS)
CODE = [{'@type': 'ListItem', 'position': i, 'item': {'@type': 'SoftwareSourceCode' if 'github.com' in u else 'BlogPosting', 'name': n, 'description': d, 'url': full(u), 'author': {'@id': SITE + '/#me'},
         **({'codeRepository': u} if 'github.com' in u else {'headline': n})}} for i, (n, u, d, L) in enumerate(PROJECTS, 1)]
# Named home.html because Vercel would serve an index.html before it looks at the terminal rule in vercel.json.
(ROOT / 'home.html').write_text(page(
    'Jaskaran Singh (Quantapixel) — Spatial AI and Security, VIT Vellore',
    'Jaskaran Singh is a spatial AI and security researcher, co-founder and CTO of Fourth Echelon, and a computer science student at VIT Vellore.',
    '/', HOME.replace('@@PROJECTS@@', rows).replace('@@POSTS@@', listing),
    [{'@type': 'ProfilePage', 'url': SITE + '/', 'dateModified': isodt(UPDATED), 'mainEntity': {'@id': SITE + '/#me'}}, PERSON,
     {'@type': 'WebSite', 'name': 'Jaskaran Singh', 'url': SITE + '/', 'publisher': {'@id': SITE + '/#me'}}, {'@type': 'ItemList', 'name': 'Projects', 'itemListElement': CODE}], kind='profile'))


# What `curl jaskaran.xyz` prints. vercel.json sends curl and HTTPie here; browsers get the normal homepage.
def card():
    ink = lambda code: lambda t: f'\033[{code}m{t}\033[0m'
    green, dim, bold, link = ink('38;5;114'), ink('38;5;245'), ink('1'), ink('38;5;152')
    art = re.sub(r'\*', lambda m: ink('38;5;203')('*') if m.start() < 20 else dim('*'), ART)
    art = art.replace('[]', ink('38;5;215')('[]')).replace('~' * 37, green('~' * 66))
    wrap = lambda t: textwrap.fill(t, 70, break_on_hyphens=False, initial_indent='    ', subsequent_indent='    ')
    about, tag = (html.unescape(re.sub('<[^>]+>', '', re.search(p, HOME)[1])) for p in (r'<p class="lead">(.*?)</p>', r'</h1><p>(.*?)</p>'))
    entry = lambda name, text, url: f'  {bold(name.lower())}\n{wrap(text)}\n    {link(full(url))}\n'
    links = [(html.unescape(n), u.replace('mailto:', '')) for u, n in re.findall(r'<a href="([^"]+)"[^>]*>([^<]+)</a>', re.search(r'<p class="links">(.*?)</p>', HOME)[1])]
    return '\n'.join(['', art, '', f'  {bold("Jaskaran Singh")}', f'  {dim(tag)}', '', f'  {about}', '',
                      f'  {green("Projects")}', '', *[entry(n, d, u) for n, u, d, _ in PROJECTS if u.startswith('http')],
                      f'  {green("Write-ups")}', '', *[entry(p['title'], p['desc'] + '.', p['path']) for p in posts],
                      f'  {green("Links")}', '', *[f'  {n:<14}{link(full(u) if "@" not in u else u)}' for n, u in links], '', ''])


(ROOT / 'card.txt').write_text(card())

# security.txt (RFC 9116). The file must carry an expiry date under a year away, so every build renews it.
(ROOT / '.well-known').mkdir(exist_ok=True)
(ROOT / '.well-known/security.txt').write_text(''.join(f'{k}: {v}\n' for k, v in [
    ('Contact', re.search(r'mailto:[^"]+', HOME)[0]), ('Expires', f'{datetime.now(timezone.utc) + timedelta(days=360):%Y-%m-%dT00:00:00Z}'),
    *([('Encryption', f'{SITE}/pgp.asc')] if (ROOT / 'pgp.asc').exists() else []), ('Preferred-Languages', 'en'), ('Canonical', f'{SITE}/.well-known/security.txt')]))

out = ROOT / 'writing'
out.mkdir(exist_ok=True)
for old in out.glob('*.html'):
    old.unlink()
for p in own:
    about = f"{p['desc']}: {p['lede']}" if p.get('lede') else p['desc']
    url, tags = SITE + p['path'], [t.strip() for t in p['tags'].split(',')]
    ld = [{'@type': 'BlogPosting', 'headline': p['title'], 'description': about, 'url': url, 'mainEntityOfPage': url, 'datePublished': isodt(p['date']), 'dateModified': isodt(p.get('updated', p['date'])),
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
    <ul class="rows names">
{listing}
    </ul>
    <p><a href="/feed.xml">RSS</a></p>
  </main>''',
    [{'@type': 'Blog', 'name': 'Write-ups by Jaskaran Singh', 'url': SITE + '/writing', 'author': PERSON, 'blogPost': [{'@type': 'BlogPosting', 'headline': p['title'], 'url': full(p['path']), 'datePublished': isodt(p['date'])} for p in posts]}]))

(ROOT / '404.html').write_text(page('Page not found | Jaskaran Singh', 'This page does not exist.', '/404', SCENE + '''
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
    <description>AI researcher · builder · CTF player</description>
    <language>en</language>
    <lastBuildDate>{rfc(posts[0]['when'])}</lastBuildDate>
    <atom:link href="{SITE}/feed.xml" rel="self" type="application/rss+xml"/>{items}
  </channel>
</rss>
''')
urls = [('/', UPDATED), ('/writing', max(p.get('updated', p['date']) for p in posts))] + [(p['path'], p.get('updated', p['date'])) for p in own]
(ROOT / 'sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + ''.join(f'  <url><loc>{SITE}{u}</loc><lastmod>{d}</lastmod></url>\n' for u, d in urls) + '</urlset>\n')

only = [a[5:] for a in sys.argv if a.startswith('--og=')]      # --og=name redraws one image
if '--og' in sys.argv or only:
    chrome = shutil.which('google-chrome') or shutil.which('chromium')
    (ROOT / 'assets/og').mkdir(parents=True, exist_ok=True)

    def draw(card):
        slug, big, small = card
        with tempfile.TemporaryDirectory() as t:
            f = Path(t) / 'c.html'
            f.write_text(f'<meta charset=utf-8><link rel=stylesheet href="https://fonts.googleapis.com/css2?family=Inter:opsz,wght@14..32,400..600&display=block"><body style="margin:0;height:630px;box-sizing:border-box;padding:350px 76px 58px;display:flex;flex-direction:column;justify-content:space-between;background:#0a0c0b url({(ROOT / "assets/scene.png").as_uri()}) top center/2560px 320px no-repeat;image-rendering:pixelated;color:#fff;font:400 32px/1.4 Inter,Arial"><div style="font:600 92px/1.1 Inter,Arial;letter-spacing:-.035em;text-wrap:balance">{esc(big)}</div><div style="color:#8fd6a5">{small}</div>')
            subprocess.run([chrome, '--headless=new', '--disable-gpu', '--hide-scrollbars', f'--user-data-dir={t}/p', '--virtual-time-budget=5000', '--window-size=1200,630', f'--screenshot={ROOT}/assets/og/{slug}.png', f.as_uri()], check=True, capture_output=True, timeout=50)
    with ThreadPoolExecutor(3) as pool:
        list(pool.map(draw, [c for c in [('home', 'Jaskaran Singh', 'AI researcher · builder · CTF player<br>jaskaran.xyz')] + [(p['slug'], p['title'], 'Jaskaran Singh<br>jaskaran.xyz') for p in own] if not only or c[0] in only]))
print(f'Built the homepage, {len(posts)} write-ups, feed.xml and sitemap.xml')

if '--ping' in sys.argv:       # after a deploy: tell Bing and other IndexNow search engines what changed
    from urllib.request import Request, urlopen
    key = next(ROOT.glob('indexnow-*.txt')).read_text().strip()
    data = {'host': 'jaskaran.xyz', 'key': key, 'keyLocation': f'{SITE}/indexnow-{key}.txt', 'urlList': [SITE + u for u, _ in urls]}
    print('IndexNow:', urlopen(Request('https://api.indexnow.org/indexnow', json.dumps(data).encode(), {'Content-Type': 'application/json; charset=utf-8'}), timeout=20).status)
