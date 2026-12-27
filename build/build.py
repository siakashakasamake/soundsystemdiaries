"""Build soundsystemdiaries.it from data/*.json + build/template.html -> dist/.

Runs on Netlify at every push (no dependencies, Python standard library only).
Everything the admin panel (/admin) edits lives in data/:
  data/sounds.json  - every sound system (photo, city, story IT/EN, socials)
  data/events.json  - upcoming events (flyer, date, place, lineup)
  data/home.json    - which sounds appear in "Aggiunti di recente" and in the home grid
"""
import hashlib, json, os, re, shutil, sys, html as H, unicodedata
from datetime import date, timedelta

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True
from scheda import scheda, chiave

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'dist')
BASE = 'https://soundsystemdiaries.it'
P = lambda *a: os.path.join(ROOT, *a)
esc = lambda x: H.escape(str(x or ''), quote=True)

def load(name):
    with open(P('data', name), encoding='utf-8') as f:
        return json.load(f)

def slug(x):
    x = unicodedata.normalize('NFKD', str(x)).encode('ascii', 'ignore').decode().lower()
    return re.sub(r'[^a-z0-9]+', '-', x).strip('-') or 'item'

def paras(text):
    return [p.strip() for p in re.split(r'\n\s*\n', text or '') if p.strip()]

# approximate centre of each region: used when a new sound or event has no coordinates
REGION_CENTER = {
    'Abruzzo': (42.23, 13.85), 'Basilicata': (40.50, 16.08), 'Calabria': (39.07, 16.35), 'Campania': (40.86, 14.84),
    'Emilia-Romagna': (44.53, 11.03), 'Friuli-Venezia Giulia': (46.07, 13.13), 'Lazio': (41.98, 12.77), 'Liguria': (44.32, 8.70),
    'Lombardia': (45.58, 9.77), 'Marche': (43.35, 13.13), 'Molise': (41.68, 14.60), 'Piemonte': (45.05, 7.92),
    'Puglia': (41.00, 16.60), 'Sardegna': (40.05, 9.05), 'Sicilia': (37.55, 14.15), 'Toscana': (43.45, 11.10),
    'Trentino-Alto Adige': (46.43, 11.17), 'Umbria': (42.95, 12.48), "Valle d'Aosta": (45.73, 7.37), 'Veneto': (45.65, 11.85),
    'San Marino': (43.94, 12.45),
}
MIT = ['gennaio', 'febbraio', 'marzo', 'aprile', 'maggio', 'giugno', 'luglio', 'agosto', 'settembre', 'ottobre', 'novembre', 'dicembre']
MEN = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December']
MON3 = ['JAN', 'FEB', 'MAR', 'APR', 'MAY', 'JUN', 'JUL', 'AUG', 'SEP', 'OCT', 'NOV', 'DEC']
IC = {
    'cal': '<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="4.5" width="18" height="16.5" rx="2"/><path d="M16 2.5v4M8 2.5v4M3 10h18"/></svg>',
    'pin': '<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 22s7-6.2 7-12a7 7 0 1 0-14 0c0 5.8 7 12 7 12z"/><circle cx="12" cy="10" r="2.6"/></svg>',
    'spk': '<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="5" y="2.5" width="14" height="19" rx="2"/><circle cx="12" cy="14.5" r="4"/><circle cx="12" cy="6.8" r="1.4"/></svg>',
}

def img_url(path, width=1100):
    """Photos uploaded from the panel can be huge phone pictures: serve them resized through Netlify's image CDN."""
    path = (path or '').strip()
    if not path:
        return ''
    if path.startswith('http'):
        return path
    if not path.startswith('/'):
        path = '/' + path
    if path.startswith('/images/uploads/'):
        return f'/.netlify/images?url={path}&w={width}&fm=webp&q=78'
    return path

_impronte = {}
def foto(path, width):
    """versione leggera della foto (static/t/<240|540|900>/, fatta da build/miniature.py); 0 = foto intera.
    Se la miniatura non c'è (foto appena caricata dal pannello) si usa l'originale, come prima."""
    path = (path or '').strip()
    if width and path and not path.startswith('http'):
        rel = path.lstrip('/')
        f = P(*rel.split('/')) if rel.startswith('images/uploads/') else P('static', *rel.split('/'))
        if f not in _impronte:
            _impronte[f] = hashlib.md5(open(f, 'rb').read()).hexdigest()[:12] if os.path.isfile(f) else ''
        t = f'/t/{width}/{_impronte[f]}.webp'
        if _impronte[f] and os.path.isfile(P('static', *t.strip('/').split('/'))):
            return t
    return img_url(path, width or 1400)

# ------------------------------------------------------------------ sounds
sounds, seen = [], set()
known_city = {}
for x in load('sounds.json')['items']:
    x = dict(x)
    x['name'] = (x.get('name') or '').strip()
    if not x['name']:
        continue
    sid = slug(x.get('id') or x['name'])
    while sid in seen:
        sid += '-2'
    seen.add(sid)
    x['id'] = sid
    x['city'] = (x.get('city') or '').strip()
    x['region'] = (x.get('region') or '').strip()
    if x.get('lat') not in (None, '') and x.get('lon') not in (None, '') and x['city']:
        known_city[x['city'].lower()] = (float(x['lat']), float(x['lon']))
    sounds.append(x)
for x in sounds:
    if x.get('lat') in (None, '') or x.get('lon') in (None, ''):
        # no city, no pin: a dot in the middle of a region would tell people the wrong place
        c = known_city.get(x['city'].lower()) if x['city'] else None
        x['lat'], x['lon'] = (c if c else (None, None))
        x['_approx'] = not known_city.get(x['city'].lower())
    x['place'] = ', '.join(v for v in (x['city'], x['region']) if v)
    x['story_it'] = paras(x.get('story'))
    x['story_en_l'] = paras(x.get('story_en'))
# photo-first: sounds with a photo come before the ones still waiting for one (stable, keeps data order)
sounds.sort(key=lambda x: 0 if x.get('photo') else 1)
# per ora i sound senza foto sono nascosti dal sito (restano in data/sounds.json e nel pannello):
# per mostrarli di nuovo basta mettere HIDE_NO_PHOTO = False
HIDE_NO_PHOTO = True
# unica eccezione: sound visibili anche senza foto (scelta di Shaka)
SHOW_WITHOUT_PHOTO = {'freedom'}
visible = lambda x: x.get('photo') or x['id'] in SHOW_WITHOUT_PHOTO
hidden = [x for x in sounds if not visible(x)] if HIDE_NO_PHOTO else []
if hidden:
    sounds = [x for x in sounds if visible(x)]
BYID = {x['id']: x for x in sounds}
BYNAME = {x['name'].lower(): x for x in sounds}
# i nomi sono senza "Sound System": eventi e liste che lo scrivono ancora trovano lo stesso la scheda
for x in sounds:
    for suf in (' sound system', ' soundsystem'):
        BYNAME.setdefault(x['name'].lower() + suf, x)
find = lambda v: BYNAME.get(str(v).strip().lower()) or BYID.get(slug(v))

map_data = []
for x in sounds:
    m = {'id': x['id'], 'name': x['name'], 'city': x['city'], 'region': x['region'],
         'founded': int(x['founded']) if str(x.get('founded') or '').isdigit() else None, 'lat': x['lat'], 'lon': x['lon'],
         **{k: x.get(k) for k in ('tipo', 'instagram', 'facebook', 'bandcamp', 'mixcloud')}, 'hasPhoto': bool(x.get('photo'))}
    map_data.append({k: v for k, v in m.items() if v not in (None, '', False)})

D = ['', ' d1', ' d2', ' d3', ' d4', ' d5']
sound_cards = ''
for i, x in enumerate(sounds):
    ph = foto(x.get('photo'), 540)
    pic = (f'<img loading="lazy" decoding="async" class="ph real-photo" src="{esc(ph)}" alt="{esc(x["name"])}">' if ph
           else '<div class="ph pal-red"></div>')
    sound_cards += f'''        <a href="/sound/{x['id']}/" data-sound-id="{x['id']}" class="sound-card tilt reveal{D[i % 6]}">
          {pic}
          <div class="grad"></div><div class="tint"></div>
          <div class="sound-info">
            <p class="place">{esc((x['tipo'] + ' · ' if x.get('tipo') else '') + (x['place'] or 'Italia'))}</p>
            <h3>{esc(x['name'].upper())}</h3>
          </div>
        </a>
'''

home = load('home.json')
home_sounds = ''
for sid in home.get('home_sounds') or []:
    x = find(sid)
    if not x or not x.get('photo'):
        continue
    home_sounds += (f'\n          <a href="/sound/{x["id"]}/" class="sq tilt"><img class="ph real-photo" src="{esc(foto(x["photo"], 540))}" '
                    f'alt="{esc(x["name"])}" loading="lazy"><div class="grad"></div><span class="nm">{esc(x["name"])}</span></a>')
recent, n_recent = '', 0
for sid in home.get('recent') or []:
    x = find(sid)
    if not x:
        continue
    n_recent += 1
    recent += (f'<a class="nsc" href="/sound/{x["id"]}/"><div class="nsc-img">{(f'<img src="{esc(foto(x.get("photo"), 540))}" alt="{esc(x["name"])}" loading="lazy">' if x.get("photo") else '<div class="ph pal-red"></div>')}'
               f'<span class="nsc-tag" data-i18n="ns.tag">Aggiunto di recente</span></div><div class="nsc-body"><h3>{esc(x["name"])}</h3>'
               + (f'<div class="evc-row"><span class="ic">{IC["cal"]}</span><span><span data-i18n="ns.since">dal</span> {esc(x["founded"])}</span></div>' if x.get('founded') else '')
               + f'<div class="evc-row"><span class="ic">{IC["pin"]}</span><span>{esc(x["place"] or "Italia")}</span></div></div></a>')

# ------------------------------------------------------------------ events
events = []
for e in load('events.json')['items']:
    e = dict(e)
    try:
        y, m, d = [int(v) for v in str(e.get('date', ''))[:10].split('-')]
        date(y, m, d)
    except Exception:
        print('skip event without a valid date:', e.get('title'))
        continue
    e['iso'] = f'{y}-{m:02d}-{d:02d}'
    e['it'], e['en'], e['mon'] = f'{d} {MIT[m - 1]} {y}', f'{MEN[m - 1]} {d}, {y}', MON3[m - 1]
    e['id'] = slug(e.get('id') or (e['iso'] + '-' + (e.get('title') or 'evento')))
    if e.get('lat') in (None, '') or e.get('lon') in (None, ''):
        c = known_city.get((e.get('city') or '').lower()) or REGION_CENTER.get(e.get('region') or '')
        e['lat'], e['lon'] = c if c else ('', '')
    events.append(e)
events.sort(key=lambda e: e['iso'])

def ev_card(e, home=False):
    title = e.get('title') or ''
    pic = foto(e.get('flyer'), 540)
    if not pic:  # no flyer yet: a dark SSD panel with the title instead of a broken image
        noimg = f'<span class="evc-nf-k">Sound System Diaries</span><span class="evc-nf-t">{esc(title)}</span><span class="evc-nf-d">{e["it"]}</span>'
        img = (f'<a class="evc-img evc-nf" href="#events">{noimg}</a>' if home else f'<div class="evc-img evc-nf">{noimg}</div>')
    else:
        img = (f'<a class="evc-img" href="#events"><img data-src="{esc(pic)}" alt="{esc(title)}" loading="lazy"></a>' if home else
               f'<button type="button" class="evc-img" data-flyer data-full="{esc(foto(e.get("flyer"), 0))}"><img data-src="{esc(pic)}" alt="{esc(title)}" loading="lazy"></button>')
    place = ', '.join(v for v in (e.get('city'), e.get('region')) if v)
    loc = (e.get('city') or '') + (' — ' + e['venue'] if e.get('venue') else '')
    lineup = e.get('lineup') or ''
    attrs = '' if home else (f' data-event-card data-location="{esc(loc)}" data-month="{e["mon"]}" '
                             f'data-search="{esc((title + " " + loc + " " + (e.get("address") or "") + " " + lineup).lower())}" '
                             f'data-sounds="{esc("|".join(v.strip() for v in re.split(r"[·,]", lineup) if v.strip()))}" '
                             f'data-lat="{e["lat"]}" data-lon="{e["lon"]}"')
    return (f'<article class="event-card evc reveal" data-date="{e["iso"]}"{attrs}>{img}<div class="evc-body">'
            f'<h3>{esc(title)}</h3>'
            f'<div class="evc-row"><span class="ic">{IC["cal"]}</span><b>{e["it"]}</b></div>'
            f'<div class="evc-row"><span class="ic">{IC["pin"]}</span><span>{esc(place)}</span></div>'
            + (f'<div class="evc-snd"><span class="ic">{IC["spk"]}</span><b>{esc(lineup)}</b></div>' if lineup else '')
            + '</div></article>')

# gli eventi passati stanno in un file a parte (eventi-passati.html), scaricato solo da chi apre l'elenco
ieri = (date.today() - timedelta(days=1)).isoformat()
prossimi = [e for e in events if e['iso'] >= ieri]
passati = [e for e in events if e['iso'] < ieri][::-1]

# ------------------------------------------------------------------ assemble
t = open(P('build', 'template.html'), encoding='utf-8').read()
js = lambda o: json.dumps(o, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')
t = (t.replace('__SOUNDS_DATA__', js(map_data))
      .replace('<!--@SOUND_CARDS-->', sound_cards)
      .replace('<!--@HOME_SOUNDS-->', home_sounds)
      .replace('<!--@RECENT-->', recent)
      .replace('<!--@RECENT_DOTS-->', '<i></i>' * n_recent)
      .replace('<!--@HOME_EVENTS-->', ''.join(ev_card(e, True) for e in prossimi[:16]))
      .replace('<!--@EVENT_CARDS-->', ''.join(ev_card(e) for e in prossimi))
      .replace('/*@EVENT_I18N*/', ''))
assert '__SOUNDS_DATA__' not in t and '<!--@' not in t.replace('<!--@ASSETS-->', '')

# ------------------------------------------------------------------ italian text already in the page
# the template is written in English and the script switches it to Italian after loading:
# write the Italian strings straight into the HTML so the page never flashes a different text
def _js_block(src, start):
    """text of the {...} block that opens at src[start] (strings are skipped)"""
    depth, k, q = 0, start, None
    while k < len(src):
        ch = src[k]
        if q:
            if ch == '\\': k += 1
            elif ch == q: q = None
        elif ch in '\'"`': q = ch
        elif ch == '{': depth += 1
        elif ch == '}':
            depth -= 1
            if depth == 0: return src[start:k + 1]
        k += 1
    return ''

_PAIR = re.compile(r"""(['"])((?:\\.|(?!\1).)*?)\1\s*:\s*(['"])((?:\\.|(?!\3).)*?)\3""", re.S)
def _unjs(v):
    return re.sub(r'\\(u[0-9a-fA-F]{4}|.)', lambda m: chr(int(m.group(1)[1:], 16)) if m.group(1)[0] == 'u' and len(m.group(1)) == 5
                  else {'n': '\n', 't': '\t'}.get(m.group(1), m.group(1)), v)

def italian_strings(doc):
    it = {}
    i = doc.find('var I18N = {')
    if i < 0: return it
    obj = _js_block(doc, doc.find('{', i))
    j = obj.find('\n    it:{')
    blocks = [_js_block(obj, obj.find('{', j))] if j >= 0 else []
    for m in re.finditer(r'Object\.assign\(I18N\.it,\s*', doc):
        blocks.append(_js_block(doc, m.end()))
    for b in blocks:
        for m in _PAIR.finditer(b):
            it[_unjs(m.group(2))] = _unjs(m.group(4))
    return it

def prerender_italian(doc):
    it = italian_strings(doc)
    if not it: return doc
    def text(m):
        key = m.group(3)
        return m.group(1) + H.escape(it[key], quote=False) + m.group(5) if key in it else m.group(0)
    doc = re.sub(r'(<([a-zA-Z0-9]+)\b[^>]*?\sdata-i18n="([^"]+)"[^>]*>)([^<]*)(</\2>)', text, doc)
    def attr(m):
        tag = m.group(0)
        spec = re.search(r'data-i18n-attr="([^":]+):([^"]+)"', tag)
        if not spec or spec.group(2) not in it: return tag
        name, val = spec.group(1), esc(it[spec.group(2)])
        if re.search(r'\s' + re.escape(name) + r'="[^"]*"', tag):
            return re.sub(r'(\s' + re.escape(name) + r'=")[^"]*(")', lambda x: x.group(1) + val + x.group(2), tag, count=1)
        return tag[:-1].rstrip('/') + f' {name}="{val}">'
    doc = re.sub(r'<[a-zA-Z][^<>]*\sdata-i18n-attr="[^"]*"[^<>]*>', attr, doc)
    return re.sub(r'<html lang="[^"]*"', '<html lang="it"', doc, count=1)

t = prerender_italian(t)

# icone ripetute centinaia di volte: disegnate una volta sola, le altre la richiamano
sprite = ''
for k, v in IC.items():
    sprite += v.replace('<svg ', f'<symbol id="i-{k}" ').replace('</svg>', '</symbol>')
    t = t.replace(f'<span class="ic">{v}</span>', f'<span class="ic"><svg width="20" height="20"><use href="#i-{k}"/></svg></span>')
SPRITE = f'<svg width="0" height="0" style="position:absolute" aria-hidden="true">{sprite}</svg>'
t = t.replace('<body>', '<body>\n' + SPRITE, 1)

# elenco degli eventi passati -> file a parte
def dentro(doc, apertura):
    """(inizio, fine) del contenuto del div che comincia con `apertura`"""
    a = doc.index(apertura) + len(apertura)
    liv = 1
    for m in re.finditer(r'<(/?)div\b', doc[a:]):
        liv += -1 if m.group(1) else 1
        if liv == 0:
            return a, a + m.start()
    raise SystemExit('div non chiuso: ' + apertura)
a, b = dentro(t, '<div class="event-grid events-archive-grid is-hidden" id="eventsArchiveGrid">')
vecchi = t[a:b]
usa = lambda h: re.sub(r'<svg viewBox="0 0 24 24".*?</svg>', lambda m: next((f'<svg width="20" height="20"><use href="#i-{k}"/></svg>' for k, v in IC.items() if v == m.group(0)), m.group(0)), h, flags=re.S)
# niente caricamento anticipato: queste card compaiono solo a elenco aperto
PASSATI = (usa(''.join(ev_card(e) for e in passati)) + vecchi).replace(' data-event-card', ' data-past-event')
t = t[:a] + t[b:]
n_passati = PASSATI.count('data-past-event')
t = re.sub(r'(<span id="eventsArchiveCount">)[^<]*', lambda m: m.group(1) + f'({n_passati})', t)

# stile e script in file con l'impronta nel nome: si scaricano una volta, poi restano nel telefono
FILES = {}
def risorsa(nome, testo):
    base, ext = nome.rsplit('.', 1)
    url = f'/assets/{base}.{hashlib.md5(testo.encode()).hexdigest()[:10]}.{ext}'
    FILES[url] = testo
    return url
snello = lambda x: re.sub(r'\n\s*\n+', '\n', re.sub(r'(?m)^[ \t]+', '', x))  # via i rientri a inizio riga
m = re.search(r'<style>(.*?)</style>', t, re.S)
CSS = risorsa('stile.css', snello(re.sub(r'/\*.*?\*/', '', m.group(1), flags=re.S)))
t = t[:m.start()] + f'<link rel="stylesheet" href="{CSS}">' + t[m.end():]
i = t.rindex('<script>'); j = t.index('</script>', i)
JS = risorsa('sito.js', snello(re.sub(r'(?m)^\s*//.*$', '', t[i + 8:j])))
t = t[:i].rstrip() + t[j + 9:]
SJS = risorsa('scheda.js', open(P('build', 'sound.js'), encoding='utf-8').read())
CARICA = lambda u: f'<script defer src="{u}" onerror="window.ssdSenzaScript&&ssdSenzaScript()"></script>'
t = t.replace('/img/c475a3a17acb.png', '/img/logo-200.webp')
# anche le foto scritte nel modello usano la versione leggera: piccolissima nello sfondo in alto, media in home, più grande nelle altre pagine
_h0 = t.index('id="heroParallax"'); _h1 = t.index('</div>', _h0); _s0 = t.index('data-page="sounds"')
def leggere(h, w):
    return re.sub(r'(<img\b[^>]*\ssrc=")(/img/[\w.-]+)"', lambda m: m.group(1) + (m.group(2) if 'logo-200' in m.group(2) else foto(m.group(2), w)) + '"', h)
t = t[:_h0] + leggere(t[_h0:_h1], 240) + leggere(t[_h1:_s0], 540) + leggere(t[_s0:], 900)
PASSATI = leggere(PASSATI, 540)

if os.path.isdir(OUT):
    shutil.rmtree(OUT)
shutil.copytree(P('static'), OUT)
os.makedirs(os.path.join(OUT, 'images'), exist_ok=True)
if os.path.isdir(P('images', 'uploads')):
    shutil.copytree(P('images', 'uploads'), os.path.join(OUT, 'images', 'uploads'))
shutil.copytree(P('admin'), os.path.join(OUT, 'admin'))

def set_head(doc, title, desc, url, image):
    doc = re.sub(r'<title>.*?</title>', lambda m: '<title>' + H.escape(title) + '</title>', doc, count=1, flags=re.S)
    doc = re.sub(r'<meta name="description" content="[^"]*">', lambda m: '<meta name="description" content="' + esc(desc) + '">', doc, count=1)
    for prop, val in (('og:title', title), ('og:description', desc), ('og:url', url), ('og:image', image)):
        doc = re.sub(r'<meta property="' + prop + r'" content="[^"]*">', lambda m: f'<meta property="{prop}" content="{esc(val)}">', doc, count=1)
    for nm, val in (('twitter:title', title), ('twitter:description', desc), ('twitter:image', image)):
        doc = re.sub(r'<meta name="' + nm + r'" content="[^"]*">', lambda m: f'<meta name="{nm}" content="{esc(val)}">', doc, count=1)
    doc = re.sub(r'<link rel="canonical" href="[^"]*">', lambda m: '<link rel="canonical" href="' + url + '">', doc, count=1)
    return doc

# ------------------------------------------------------------------ guscio leggero per schede e 404: testata, contenuto, piede
_m1, _m2 = t.index('<main>'), t.index('</main>')
GROW = re.search(r'<div class="grow reveal">.*?</div>\s*</div>\s*</div>', t[_m1:_m2], re.S).group(0)
GROW = GROW[:dentro(GROW, '<div class="grow reveal">')[1]].replace('grow reveal', 'grow') + '</div>'
def assoluti(h):
    return h.replace('href="#', 'href="/#')
GUSCIO = assoluti(re.sub(r'<script>.*?</script>\s*', '', t[:_m1], flags=re.S).replace(SPRITE, '')), assoluti(t[_m2:])
GROW = assoluti(GROW)
GUSCIO = GUSCIO[0].replace('data-nav="sounds"', 'data-nav="sounds" class="active"').replace('<!--@ASSETS-->', CARICA(SJS)), GUSCIO[1]
def pagina(corpo):
    return (GUSCIO[0] + '<main>\n<section class="page active">\n<div class="page-banner"></div>\n<div class="container page-head"><a href="/#sounds" class="back-link"><span>←</span> <span>Tutti i sound</span></a><div id="soundDetailContent">'
            + corpo + '</div></div>\n</section>\n' + GUSCIO[1])
def avviso(testo):
    return ('<div style="padding:48px 0 72px;text-align:center"><p class="diary-desc" style="margin:0 auto 24px">' + esc(testo)
            + '</p><a class="btn btn-gold" href="/#sounds">Tutti i sound</a> <a class="btn" href="/#events">Eventi</a></div>')
diari = []
for m in re.finditer(r'<article class="diary-entry[^>]*>.*?</article>', t, re.S):
    a = lambda k: H.unescape(re.search(r'data-' + k + r'="([^"]*)"', m.group(0)).group(1))
    diari.append({'id': a('id'), 'sounds': a('sounds').split('|'), 'img': re.search(r'class="diary-img.*?<img[^>]*src="([^"]+)"', m.group(0), re.S).group(1),
                  'title': H.unescape(re.sub(r'<[^>]+>', '', re.search(r'diary-title[^>]*>(.*?)</h', m.group(0), re.S).group(1))).strip()})
# la pagina giusta si vede subito, prima ancora che arrivi lo script (es. /#events)
INIZIO = ('<script>(function(){var h=(location.hash.replace("#","").split("/")[0]);if(/^(sounds|diaries|diary|events|about|people|contact|submit)$/.test(h))'
          'document.write(\'<style id="ssdStart">.page.active{display:none}.page[data-page="\'+h+\'"]{display:block}</style>\')})()</script>\n')
t = t.replace('<!--@ASSETS-->', INIZIO + CARICA(JS))

def start_on(doc, page):
    """Deep-link pages open straight on their own section: otherwise the browser first paints
    the home and starts downloading all its photos before the script switches page."""
    doc = doc.replace('<section class="page active" data-page="home"', '<section class="page" data-page="home"', 1)
    return doc.replace(f'<section class="page" data-page="{page}"', f'<section class="page active" data-page="{page}"', 1)

def write(rel, doc):
    path = os.path.join(OUT, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, 'w', encoding='utf-8').write(doc)

write('index.html', t)
write('eventi-passati.html', PASSATI)
for u, testo in FILES.items():
    write(u.lstrip('/'), testo)
urls = [BASE + '/']
for x in sounds:
    if x['story_it']:
        desc = x['story_it'][0]
        if len(desc) > 200:
            desc = desc[:desc.rfind(' ', 0, 195)] + '…'
    else:
        desc = x['name'] + (f", sound system da {x['place']}" if x['place'] else '') + ". La scheda nel diario dei sound system italiani di Sound System Diaries."
    og = f'/og/{x["id"]}.jpg'
    image = BASE + og if os.path.exists(P('static', 'og', x['id'] + '.jpg')) else (BASE + img_url(x.get('photo'), 1200) if x.get('photo') else BASE + '/og-image.jpg')
    url = f'{BASE}/sound/{x["id"]}/'
    write(f'sound/{x["id"]}/index.html', set_head(pagina(scheda(x, prossimi, diari, foto, GROW)), f'{x["name"]} — Sound System Diaries', desc, url, image))
    urls.append(url)
# i sound nascosti (senza foto) hanno comunque la loro pagina: chi apre un link vecchio vede un messaggio, non un errore
for x in hidden:
    write(f'sound/{x["id"]}/index.html', set_head(pagina(avviso(x['name'] + ': la scheda è in preparazione e arriverà presto nel diario.')), f'{x["name"]} — Sound System Diaries', f'{x["name"]}: la scheda nel diario dei sound system italiani arriverà presto.', f'{BASE}/sound/{x["id"]}/', BASE + '/og-image.jpg'))
# pagina per gli indirizzi sbagliati: mostra il sito invece della pagina di errore di Netlify
write('404.html', set_head(pagina(avviso('Questa pagina non c’è più o l’indirizzo è sbagliato.')), 'Pagina non trovata — Sound System Diaries', 'Il diario dei sound system italiani.', BASE + '/', BASE + '/og-image.jpg'))
for path, title, desc in (
        ('aggiungi', 'Aggiungi il tuo sound — Sound System Diaries', "Fai parte di un sound system italiano? Manda foto, storia e contatti: lo aggiungiamo al diario di Sound System Diaries."),
        ('aggiungi/evento', 'Aggiungi il tuo evento — Sound System Diaries', 'Organizzi una serata sound system? Mandaci il flyer con data, luogo e sound: la pubblichiamo nel calendario di Sound System Diaries.')):
    write(f'{path}/index.html', start_on(set_head(t, title, desc, f'{BASE}/{path}/', BASE + '/og-image.jpg'), 'submit'))
    urls.append(f'{BASE}/{path}/')
urls.append(BASE + '/privacy/')
write('sitemap.xml', '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
      + ''.join(f'  <url><loc>{u}</loc></url>\n' for u in urls) + '</urlset>\n')
write('robots.txt', f'User-agent: *\nAllow: /\nDisallow: /admin/\nSitemap: {BASE}/sitemap.xml\n')
n_home = home_sounds.count('class="sq')
print(f'built: {len(sounds)} sounds ({len(hidden)} without photo hidden), {len(events)} events, {n_recent} recent, home grid {n_home}')
approx = [x['name'] for x in sounds if x.get('_approx')]
if approx:
    print('position from region centre (add lat/lon in the panel for a precise pin):', ', '.join(approx))
