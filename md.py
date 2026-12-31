"""Turns the simple markdown used in content/*.md into HTML. Standard library only."""
import html, re


def link(url):
    """Only ordinary links: no javascript: or data: addresses."""
    return url if re.match(r'(https?://|mailto:|#|/(?!/))', url) else '#'


def inline(t):
    kept = []

    def keep(h):
        kept.append(h)
        return f'\0{len(kept) - 1}\0'
    t = t.replace('\0', '')
    t = re.sub(r'`([^`]+)`', lambda m: keep(f'<code>{html.escape(m[1])}</code>'), t)
    t = html.escape(t)
    t = re.sub(r'!\[([^\]]*)\]\(([^)\s]+)\)', lambda m: keep(f'<img src="{link(m[2])}" alt="{m[1]}" loading="lazy">'), t)
    t = re.sub(r'\[([^\]]+)\]\(([^)\s]+)\)', lambda m: keep(f'<a href="{link(m[2])}">') + m[1] + keep('</a>'), t)
    t = re.sub(r'https?://[^\s<\0]+[^\s<\0.,;:!?)]', lambda m: keep(f'<a href="{m[0]}">{m[0]}</a>'), t)
    t = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', t, flags=re.S)
    t = re.sub(r'(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])', r'<em>\1</em>', t, flags=re.S)
    t = re.sub(r'(?<!\w)_(?!\s)(.+?)(?<!\s)_(?!\w)', r'<em>\1</em>', t, flags=re.S)
    t = t.replace('  \n', '<br>\n')
    while '\0' in t:
        t = re.sub(r'\0(\d+)\0', lambda m: kept[int(m[1])], t)
    return t


START = re.compile(r'(#{1,4} |```|> ?|[-*+] |\d+[.)] |(-{3,}|\*{3,})\s*$)')


def md(text):
    lines, out, i = text.replace('\r', '').split('\n'), [], 0
    cells = lambda row: [c.strip() for c in row.strip().strip('|').split('|')]
    while i < len(lines):
        line = lines[i]
        if not line.strip():
            i += 1
        elif line.startswith('```'):
            j = i + 1
            while j < len(lines) and not lines[j].startswith('```'):
                j += 1
            out.append('<pre><code>' + html.escape('\n'.join(lines[i + 1:j])) + '</code></pre>')
            i = j + 1
        elif m := re.match(r'(#{1,4}) +(.*)', line):
            n = max(2, min(3, len(m[1])))            # the page title is the only h1
            out.append(f'<h{n}>{inline(m[2].rstrip("# "))}</h{n}>')
            i += 1
        elif re.match(r'(-{3,}|\*{3,})\s*$', line):
            out.append('<hr>')
            i += 1
        elif line.startswith('>'):
            j = i
            while j < len(lines) and lines[j].startswith('>'):
                j += 1
            out.append('<blockquote>' + md('\n'.join(re.sub(r'^> ?', '', x) for x in lines[i:j])) + '</blockquote>')
            i = j
        elif m := re.match(r'([-*+]|\d+[.)]) ', line):
            kind, mark = ('ol', r'\d+[.)] +') if m[1][0].isdigit() else ('ul', r'[-*+] +')
            items = []
            while i < len(lines) and lines[i].strip():
                if re.match(mark, lines[i]):
                    items.append(re.sub('^' + mark, '', lines[i]))
                elif lines[i][0] in ' \t':
                    items[-1] += '\n' + lines[i].strip()
                else:
                    break
                i += 1
            out.append(f'<{kind}>' + ''.join(f'<li>{inline(x)}</li>' for x in items) + f'</{kind}>')
        elif '|' in line and i + 1 < len(lines) and re.match(r'\s*\|?\s*:?-{3,}[-:|\s]*$', lines[i + 1]):
            head, i, body = cells(line), i + 2, []
            while i < len(lines) and '|' in lines[i]:
                body.append(cells(lines[i]))
                i += 1
            row = lambda tag, r: '<tr>' + ''.join(f'<{tag}>{inline(c)}</{tag}>' for c in r) + '</tr>'
            out.append('<table>' + row('th', head) + ''.join(row('td', r) for r in body) + '</table>')
        else:
            j = i + 1
            while j < len(lines) and lines[j].strip() and not START.match(lines[j]):
                j += 1
            out.append(f'<p>{inline(chr(10).join(lines[i:j]).rstrip())}</p>')
            i = j
    return '\n'.join(out)
