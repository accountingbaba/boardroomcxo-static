"""Inside the Boardroom: the list of stories, and the page that shows them.

An Inside the Boardroom story is any article listed on resources.html under "Founder Leadership".
Run from the repo root after publishing a new story (and listing it on resources.html):

    python tools/stories.py

It writes data/stories.json, inside-the-boardroom.html
(the full list, newest first), on index.html the Inside the Boardroom band, and on each
hiring page the newest stories whose byline links to it, at the top of its Field Notes list.
"""
import html
import json
import re

from chrome import header

SITE = 'https://boardroomcxo.com'


def meta(s, attr, name):
    m = re.search(rf'<meta {attr}="{re.escape(name)}" content="([^"]*)"', s)
    return html.unescape(m.group(1)) if m else ''


def stories():
    res = open('resources.html', encoding='utf-8').read()
    rows = re.findall(r'<a href="/(article-[a-z0-9-]+)"[^>]*>\s*(?:<span class="num">[^<]*</span>\s*)?<span class="cat">Founder Leadership[^<]*</span>', res)
    out, seen = [], set()
    for slug in rows:
        if slug in seen:
            continue
        seen.add(slug)
        s = open(slug + '.html', encoding='utf-8').read()
        title = meta(s, 'property', 'og:title') or re.search(r'<h1[^>]*>([^<]+)', s).group(1)
        img = meta(s, 'property', 'og:image').replace(SITE, '')
        out.append({
            'url': '/' + slug,
            'title': title.strip(),
            'date': meta(s, 'property', 'article:published_time')[:10],
            'image': img,
            'summary': meta(s, 'name', 'description'),
        })
    out.sort(key=lambda x: x['date'], reverse=True)
    return out


def month(d):
    import datetime
    try:
        return datetime.date.fromisoformat(d).strftime('%B %Y')
    except ValueError:
        return ''


def card(st):
    e = html.escape
    return f'''      <a href="{e(st['url'])}" class="itb-card">
        <img width="1200" height="900" loading="lazy" src="{e(st['image'])}" alt="{e(st['title'])}">
        <span class="itb-date">{month(st['date'])}</span>
        <h3>{e(st['title'])}</h3>
        <p>{e(st['summary'])}</p>
      </a>'''


def page(items):
    tpl = open('resources.html', encoding='utf-8').read().replace('\r\n', '\n')
    head_end = tpl.index('</head>')
    head = tpl[:head_end]
    head = re.sub(r'<title>.*?</title>', '<title>Inside the Boardroom: Indian Business Leaders | Boardroom CXO</title>', head, flags=re.S)
    desc = 'Stories of the Indian leaders behind Taj, Mahindra, Malabar Gold, Airtel and more: how they made the hard calls, and the lesson for your business.'
    head = re.sub(r'<meta name="description" content="[^"]*"', f'<meta name="description" content="{desc}"', head)
    head = re.sub(r'<meta property="og:description" content="[^"]*"', f'<meta property="og:description" content="{desc}"', head)
    head = re.sub(r'<meta name="twitter:description" content="[^"]*"', f'<meta name="twitter:description" content="{desc}"', head)
    head = re.sub(r'(<meta (?:property="og:title"|name="twitter:title") content=")[^"]*"', r'\1Inside the Boardroom | Boardroom CXO"', head)
    head = head.replace(f'{SITE}/resources', f'{SITE}/inside-the-boardroom')
    if items:
        head = re.sub(r'(<meta (?:property="og:image"|name="twitter:image") content=")[^"]*"', rf'\g<1>{SITE}{items[0]["image"]}"', head)
    ld = {
        '@context': 'https://schema.org', '@type': 'CollectionPage', 'name': 'Inside the Boardroom',
        'url': f'{SITE}/inside-the-boardroom', 'isPartOf': {'@type': 'WebSite', '@id': SITE + '/#website', 'name': 'Boardroom CXO', 'url': SITE + '/'},
        'breadcrumb': {'@type': 'BreadcrumbList', 'itemListElement': [
            {'@type': 'ListItem', 'position': 1, 'name': 'Home', 'item': SITE + '/'},
            {'@type': 'ListItem', 'position': 2, 'name': 'Inside the Boardroom', 'item': SITE + '/inside-the-boardroom'}]},
        'mainEntity': {'@type': 'ItemList', 'itemListElement': [
            {'@type': 'ListItem', 'position': i + 1, 'url': SITE + st['url'], 'name': st['title']} for i, st in enumerate(items)]},
    }
    head = re.sub(r'\s*<script type="application/ld\+json">.*?</script>', '', head, flags=re.S)
    head += '  <script type="application/ld+json">\n' + json.dumps(ld, ensure_ascii=False, indent=2) + '\n  </script>\n'
    body_start = tpl.index('<body')
    hdr = header('ib')
    foot_start = tpl.index('<section class="cta-block"')
    tail = tpl[foot_start:]
    cards = '\n'.join(card(st) for st in items)
    main = f'''
<section class="inner-hero">
  <div class="container">
    <div class="inner-hero-grid">
      <div>
        <div class="inner-hero-crumb"><a href="/">Home</a> / Inside the Boardroom</div>
        <h1>Inside the<br><em>Boardroom.</em></h1>
      </div>
      <div class="inner-hero-side">
        <p class="lead">Stories of Indian business leaders: the hard call they made, what it cost, and the lesson for anyone running a business. New stories are added regularly.</p>
        <div class="inner-hero-facts">
          <div class="inner-hero-fact"><span class="inner-hero-fact-num">{len(items)}</span><span class="inner-hero-fact-label">Stories published</span></div>
          <div class="inner-hero-fact"><span class="inner-hero-fact-num">New</span><span class="inner-hero-fact-label">Stories added regularly</span></div>
        </div>
      </div>
    </div>
  </div>
</section>

<section class="section">
  <div class="container">
    <div class="itb-grid">
{cards}
    </div>
  </div>
</section>

'''
    return head + tpl[head_end:body_start] + tpl[body_start:tpl.index('<header')] + hdr + '\n' + main + tail


def home(items):
    """The Inside the Boardroom band on the homepage, as plain HTML so it shows without JavaScript."""
    e = html.escape
    band = '\n'.join(f'''      <article class="blog-item">
        <div class="blog-img-wrap"><img width="1200" height="900" src="{e(st['image'])}" alt="{e(st['title'])}" loading="lazy" style="filter:none;" /></div>
        <div class="blog-meta">
          <span class="cat">Inside the Boardroom</span>
          <span class="date">{month(st['date'])}</span>
        </div>
        <h3>{e(st['title'])}</h3>
        <p>{e(st['summary'])}</p>
        <a href="{e(st['url'])}" class="link-under">Read the story →</a>
      </article>''' for st in items[:3])
    raw = open('index.html', encoding='utf-8', newline='').read()
    nl = '\r\n' if '\r\n' in raw else '\n'
    s = raw.replace('\r\n', '\n')
    s, n = re.subn(r'<!-- stories:start -->.*?<!-- stories:end -->',
                   lambda m: f'<!-- stories:start -->\n{band}\n<!-- stories:end -->', s, flags=re.S)
    assert n == 1, 'stories'
    open('index.html', 'w', encoding='utf-8', newline='').write(s.replace('\n', nl))


HIRING_PAGES = ['marketing-leadership-hiring', 'sales-leadership-hiring', 'finance-leadership-hiring', 'hr-leadership-hiring']


def field_notes(items, per_page=4):
    """On each hiring page, list the newest stories whose byline links to that page above the
    hand-picked articles already in its Field Notes list, then renumber the rows."""
    e = html.escape
    for pg in HIRING_PAGES:
        tagged = [st for st in items
                  if f'href="/{pg}"' in re.search(r'<div class="meta">(.*?)</div>', open(st['url'].lstrip('/') + '.html', encoding='utf-8').read(), re.S).group(1)]
        shown = [st['url'] for st in tagged[:per_page]]
        rows = ''.join(f'''
      <a href="{e(st['url'])}" class="article-row reveal">
        <span class="num">R · 00</span>
        <span class="cat">Inside the Boardroom · {month(st['date'])}</span>
        <h3>{e(st['title'])}</h3>
        <span class="link-under">Read →</span>
      </a>''' for st in tagged[:per_page])
        raw = open(pg + '.html', encoding='utf-8', newline='').read()
        nl = '\r\n' if '\r\n' in raw else '\n'
        s = raw.replace('\r\n', '\n')
        s, n = re.subn(r'(<!-- field-notes:start -->).*?(\n<!-- field-notes:end -->)', lambda m: m.group(1) + rows + m.group(2), s, flags=re.S)
        assert n == 1, pg
        # drop hand-picked rows that repeat a story now listed above
        a = s.index('<!-- field-notes:end -->')
        b = s.index('</section>', a)
        tail = re.sub(r'\n\s*<a href="(/[^"]+)" class="article-row[^"]*">.*?</a>',
                      lambda m: '' if m.group(1) in shown else m.group(0), s[a:b], flags=re.S)
        s = s[:a] + tail + s[b:]
        i = s.index('<div class="articles-list">')
        j = s.index('</section>', i)
        num = iter(range(1, 100))
        s = s[:i] + re.sub(r'<span class="num">R · \d+</span>', lambda m: f'<span class="num">R · {next(num):02d}</span>', s[i:j]) + s[j:]
        open(pg + '.html', 'w', encoding='utf-8', newline='').write(s.replace('\n', nl))


def main():
    items = stories()
    open('data/stories.json', 'w', encoding='utf-8', newline='\n').write(json.dumps(items, ensure_ascii=False, indent=1) + '\n')
    open('inside-the-boardroom.html', 'w', encoding='utf-8', newline='\n').write(page(items))
    home(items)
    field_notes(items)
    print(len(items), 'stories; newest', items[0]['date'] if items else '-')


if __name__ == '__main__':
    main()
