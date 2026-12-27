"""La pagina di un sound (/sound/<id>/): HTML già completo, si legge anche senza JavaScript."""
import html, json, os, re, unicodedata
from urllib.parse import quote
esc = lambda x: html.escape(str(x if x is not None else ''), quote=True)
QUI = os.path.dirname(os.path.abspath(__file__))
ITALIA = ''.join(f'<path d="{d}"/>' for d in json.load(open(os.path.join(QUI, 'italia.json'))))
_s = lambda corpo, n=20: f'<svg viewBox="0 0 24 24" width="{n}" height="{n}" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">{corpo}</svg>'
PIN = _s('<path d="M12 22s7-6.2 7-12a7 7 0 1 0-14 0c0 5.8 7 12 7 12z"/><circle cx="12" cy="10" r="2.6"/>', 18)
CAL = _s('<rect x="3" y="4.5" width="18" height="16.5" rx="2"/><path d="M16 2.5v4M8 2.5v4M3 10h18"/>')
CITTA = _s('<path d="M3 21h18M5 21V8l6-4v17M11 21V9h8v12M14 12h2M14 15h2M14 18h2M7.5 10h1M7.5 13h1M7.5 16h1"/>')
REG = _s('<path d="M9 4 3 6.5v13.5l6-2.5 6 2.5 6-2.5V4l-6 2.5z"/><path d="M9 4v13.5M15 6.5V20"/>')
ZOOM = _s('<path d="M4 9V4h5M20 9V4h-5M4 15v5h5M20 15v5h-5"/>', 18)

def chiave(nome):
    return re.sub(r'\s*(sound\s*system|soundsystem)$', '', str(nome or '').lower().strip())

def punto(lat, lon):
    return (float(lon) - 6.626621418032804) * 0.7447141944826597 * 67.73957093768041, (47.0831730819083 - float(lat)) * 67.73957093768041

def scheda(x, eventi, diari, foto, grow):
    """x: il sound · eventi/diari: dove compare · foto(path, larghezza): indirizzo della versione leggera"""
    fatti = ''.join(f'<div class="sd3-fact"><span class="ic">{i}</span><div><div class="k">{k}</div><div class="v">{esc(v)}</div></div></div>'
                    for i, k, v in ((CAL, 'In onda dal' if x.get('tipo') else 'Fondato nel', x.get('founded')), (CITTA, 'Città', x['city']), (REG, 'Regione', x['region'])) if v)
    if x['story_it']:
        def par(p):
            c = ' class="q"' if p[0] in '«“' else (' class="by"' if re.match(r'(Testo di|Text by) ', p) else '')
            return f'<p{c}>{esc(p)}</p>'
        storia = '<div class="sd3-story">' + ''.join(map(par, x['story_it'])) + '</div>'
    else:
        storia = ('<div class="sd3-story"><p class="sd3-nostory">La storia di questo sound arriverà presto. Fai parte del sound? Mandaci la vostra storia, come avete costruito l’impianto e una foto: la pubblichiamo qui.</p>'
                  f'<a class="sd3-btn gold" href="mailto:soundsystemdiaries@gmail.com?subject={quote("Storia " + x["name"])}">Manda la vostra storia →</a></div>')
    dove = ''
    if x['lat'] not in (None, '') and x['lon'] not in (None, ''):
        cx, cy = ('%.1f' % v for v in punto(x['lat'], x['lon']))
        segno = (f'<circle class="pulse" cx="{cx}" cy="{cy}" r="16"/><circle cx="{cx}" cy="{cy}" r="11" fill="#ff3b2f" stroke="#0c0c0b" stroke-width="4"/>' if x['city'] else
                 f'<circle cx="{cx}" cy="{cy}" r="46" fill="rgba(255,59,47,.18)" stroke="#ff3b2f" stroke-width="2" stroke-dasharray="6 5"/>')
        coda = f' <span>· {esc(x["region"])}</span>' if x['city'] and x['region'] else ('' if x['city'] else ' <span>· Zona indicativa nella regione</span>')
        dove = (f'<div class="sd3-card sd3-loc"><h3><span class="ic">{PIN}</span>Dove</h3><div class="sd3-map"><svg viewBox="0 0 600 706.9">{ITALIA}{segno}</svg></div>'
                f'<div class="sd3-locname">{esc(x["city"] or x["region"])}{coda}</div></div>')
    luogo = ', '.join(v for v in (x['city'], x['region'], 'Italia' if x['region'] else '') if v) or 'Italia'
    social = (f'<a class="sd3-btn gold" href="{esc(x["sito"])}" target="_blank" rel="noreferrer">Ascolta la radio</a>' if x.get('sito') else '') + ''.join(f'<a class="sd3-btn" href="{esc(x[k])}" target="_blank" rel="noreferrer">{n}</a>'
                     for k, n in (('instagram', 'Instagram'), ('facebook', 'Facebook'), ('bandcamp', 'Bandcamp'), ('mixcloud', 'Mixcloud')) if x.get(k))
    pics = []
    if x.get('photo'):
        pics.append((x['photo'], x.get('photo_credit'), x.get('photo_credit_url')))
        pics += [(f['src'], (f.get('credit') or '').strip(), None) for f in x.get('photos') or [] if (f.get('src') or '').strip()]
    def credito(c, u):
        if not c: return ''
        return 'Foto: ' + (f'<a href="{esc(u)}" target="_blank" rel="noreferrer">{esc(c)}</a>' if u else esc(c))
    if pics:
        freccie = ('<button type="button" class="sd3-pnav p" aria-label="Foto precedente">‹</button><button type="button" class="sd3-pnav n" aria-label="Foto successiva">›</button>'
                   f'<span class="sd3-count">1 / {len(pics)}</span>') if len(pics) > 1 else ''
        quadro = (f'<div class="sd3-photo" style="--sdbg:url({esc(foto(pics[0][0], 540))})"><img decoding="async" fetchpriority="high" class="ph real-photo" src="{esc(foto(pics[0][0], 900))}" alt="{esc(x["name"])}">'
                  f'<button type="button" class="sd3-zoom" id="sdZoom" aria-label="Ingrandisci la foto">{ZOOM}</button>{freccie}</div>')
    else:
        quadro = '<div class="sd3-photo"><div class="ph pal-red"></div></div>'
    mini = ''
    if len(pics) > 1:
        mini = '<div class="sd3-thumbs">' + ''.join(f'<button type="button"{"" if i else " class=on"}><img loading="lazy" decoding="async" src="{esc(foto(p[0], 540))}" alt="{esc(x["name"])} {i + 1}"></button>' for i, p in enumerate(pics)) + '</div>'
    dati = json.dumps([[foto(p[0], 900), foto(p[0], 0), foto(p[0], 540), credito(p[1], p[2])] for p in pics], ensure_ascii=False).replace('</', '<\\/')
    def griglia(titolo, voci):
        return f'<div class="related-section"><h3>{titolo}</h3><div class="related-grid">' + ''.join(voci) + '</div></div>' if voci else ''
    voce = lambda href, img, tit, extra='': (f'<a class="related-card" href="{href}"{extra}>' + (f'<img loading="lazy" decoding="async" class="ph real-photo" src="{esc(img)}" alt="{esc(tit)}">' if img else '<div class="ph pal-red"></div>')
                                             + f'<div class="grad"></div><span class="nm">{esc(tit)}</span></a>')
    k = chiave(x['name'])
    vd = [voce(f'/#diary/{esc(d["id"])}', d['img'], d['title']) for d in diari if k in map(chiave, d['sounds'])]
    ve = [voce('/#events', foto(e.get('flyer'), 540), e.get('title') or '', f' data-date="{e["iso"]}"') for e in eventi
          if k in map(chiave, re.split(r'[·,]', e.get('lineup') or ''))]
    return ('<div class="sd2 sd3"><div class="sd3-grid"><div class="sd3-card sd3-main">' + quadro + mini
            + f'<p class="sd3-credit" id="sdCredit"{"" if pics and pics[0][1] else " hidden"}>{credito(pics[0][1], pics[0][2]) if pics else ""}</p>'
            + f'<div class="sd3-body"><span class="sd3-chip">{esc(x.get("tipo") or "Sound System")}</span><h1>{esc(x["name"])}</h1>'
            + (f'<div class="sd3-place"><span class="ic">{PIN}</span>{esc(luogo)}</div>' if luogo else '')
            + storia + (f'<div class="sd3-social">{social}</div>' if social else '')
            + f'<div class="sd3-share"><button type="button" class="sd3-btn" id="sdShare" data-nome="{esc(x["name"])}" data-url="https://soundsystemdiaries.it/sound/{x["id"]}/">Condividi</button></div></div></div>'
            + '<div class="sd3-side">' + (f'<div class="sd3-card sd3-facts">{fatti}</div>' if fatti else '') + dove + '</div></div>'
            + griglia('Presente in questi diari', vd) + griglia('Suona a questi eventi', ve)
            + '<a class="sd2-back" href="/#sounds">← Tutti i sound</a>' + grow + f'</div><script type="application/json" id="sdFoto">{dati}</script>')
