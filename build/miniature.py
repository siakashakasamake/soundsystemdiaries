"""Crea le versioni leggere delle foto (static/t/<larghezza>/<impronta>.webp).

Da lanciare quando si aggiungono foto in static/img o images/uploads:  python3 build/miniature.py
Serve Pillow. Il sito (build.py) usa la versione leggera se c'è, altrimenti la foto originale:
se ci si dimentica di lanciarlo non si rompe niente. L'impronta viene dal contenuto della foto,
quindi se una foto cambia non resta mai in giro la miniatura vecchia.
"""
import hashlib, json, os, re
from concurrent.futures import ProcessPoolExecutor
from PIL import Image, ImageOps
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MISURE = {240: 60, 540: 68, 900: 74}

def foto():
    for x in json.load(open(os.path.join(ROOT, 'data/sounds.json'), encoding='utf-8'))['items']:
        yield x.get('photo')
        for g in x.get('photos') or []:
            yield g.get('src')
    for e in json.load(open(os.path.join(ROOT, 'data/events.json'), encoding='utf-8'))['items']:
        yield e.get('flyer')
    # foto scritte nel modello delle pagine (hero, diari, persone, chi sono)
    yield from re.findall(r'src="(/img/[\w.-]+)"', open(os.path.join(ROOT, 'build/template.html'), encoding='utf-8').read())

def file_di(path):
    path = (path or '').strip().lstrip('/')
    if not path or path.startswith('http'):
        return None
    f = os.path.join(ROOT, path if path.startswith('images/uploads/') else os.path.join('static', path))
    return f if os.path.isfile(f) else None

def fai(f):
    h = hashlib.md5(open(f, 'rb').read()).hexdigest()[:12]
    for w, q in MISURE.items():
        out = os.path.join(ROOT, 'static', 't', str(w), h + '.webp')
        if os.path.exists(out):
            continue
        im = ImageOps.exif_transpose(Image.open(f))
        im = im.convert('RGBA' if 'A' in im.getbands() or 'transparency' in im.info else 'RGB')
        if im.width > w:
            im = im.resize((w, round(im.height * w / im.width)), Image.LANCZOS)
        os.makedirs(os.path.dirname(out), exist_ok=True)
        im.save(out, 'WEBP', quality=q, method=6)
        if os.path.getsize(out) >= os.path.getsize(f) and f.endswith('.webp'):
            open(out, 'wb').write(open(f, 'rb').read())  # l'originale è già più leggero
    return h

if __name__ == '__main__':
    files = sorted({f for f in map(file_di, foto()) if f})
    with ProcessPoolExecutor() as ex:
        buone = set(ex.map(fai, files))
    for w in MISURE:  # via le miniature di foto che non si usano più
        d = os.path.join(ROOT, 'static', 't', str(w))
        for n in os.listdir(d):
            if n[:-5] not in buone:
                os.remove(os.path.join(d, n))
        print(w, len(os.listdir(d)), 'foto,', sum(os.path.getsize(os.path.join(d, n)) for n in os.listdir(d)) // 1024, 'KB')
