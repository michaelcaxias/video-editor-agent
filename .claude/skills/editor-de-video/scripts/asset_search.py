#!/usr/bin/env python3
"""Busca imagens na web para uma menção do vídeo, baixa os melhores candidatos, valida e gera uma folha de contato.

Uso (da raiz do projeto de vídeo, com o Python do venv):
  .venv/bin/python -I $SKILL/scripts/asset_search.py "ChatGPT" --kind logo --official openai.com,chatgpt.com
  .venv/bin/python -I $SKILL/scripts/asset_search.py "Raspberry Pi 5" --kind photo
  .venv/bin/python -I $SKILL/scripts/asset_search.py "painel do GitHub Copilot" --kind screenshot

Saída em refs/cand/<slug>/: arquivos baixados, candidates.json (origem, página, licença, validação) e sheet.png
(cada candidato sobre fundo escuro e claro, com número e veredito). Olhe o sheet.png e escolha com `assets_manifest.py pick`.

Busca: Google Imagens via Serper (a mesma do projeto Telão) e, sem chave ou sem resultado, Wikimedia Commons.
Chave, em ordem: $SERPER_API_KEY, .env do projeto, ~/.config/video-editor-agent/search.toml, ~/.config/telao/config.toml, ~/dev/telao/config.toml
([keys] serper_key). A chave nunca é gravada neste repositório.
"""
import argparse, concurrent.futures as cf, io, json, os, re, sys, tomllib, unicodedata
import urllib.parse, urllib.request
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from validate_asset import validate, domain_trust  # noqa: E402

UA = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0 Safari/537.36'
MAX_BYTES = 15 * 1024 * 1024
KEY_FILES = ['~/.config/video-editor-agent/search.toml', '~/.config/telao/config.toml', '~/dev/telao/config.toml']


def slug(s):
    s = unicodedata.normalize('NFKD', s.lower()).encode('ascii', 'ignore').decode()
    return re.sub(r'[^a-z0-9]+', '-', s).strip('-')[:40] or 'item'


def serper_key():
    if os.environ.get('SERPER_API_KEY'):
        return os.environ['SERPER_API_KEY'], 'env SERPER_API_KEY'
    env = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', '..', '.env')
    if os.path.isfile(env):
        for line in open(env, encoding='utf-8'):
            k, _, v = line.strip().partition('=')
            v = v.strip().strip('"\'')
            if k == 'SERPER_API_KEY' and v:
                return v, '.env'
    for f in KEY_FILES:
        p = os.path.expanduser(f)
        if os.path.exists(p):
            try:
                k = tomllib.load(open(p, 'rb')).get('keys', {}).get('serper_key')
            except Exception:
                k = None
            if k:
                return k, f
    return None, None


def http(url, data=None, headers=None, timeout=15):
    req = urllib.request.Request(url, data=data, headers={'User-Agent': UA, **(headers or {})})
    return urllib.request.urlopen(req, timeout=timeout)


# ------------------------------------------------------------------ provedores
def search_serper(key, q, tbs=None, num=10):
    body = {'q': q, 'gl': 'br', 'hl': 'pt-br', 'num': num}
    if tbs:
        body['tbs'] = tbs
    r = http('https://google.serper.dev/images', json.dumps(body).encode(),
             {'X-API-KEY': key, 'Content-Type': 'application/json'})
    out = []
    for i in json.load(r).get('images', []):
        if i.get('imageUrl'):
            out.append({'imageUrl': i['imageUrl'], 'thumb': i.get('thumbnailUrl'), 'page': i.get('link'),
                        'domain': i.get('domain') or urllib.parse.urlparse(i.get('link') or i['imageUrl']).netloc,
                        'title': i.get('title', ''), 'w': i.get('imageWidth'), 'h': i.get('imageHeight'),
                        'provider': 'serper'})
    return out


def search_wikimedia(q, num=8):
    p = {'action': 'query', 'format': 'json', 'generator': 'search', 'gsrsearch': f'{q} filetype:bitmap|drawing',
         'gsrnamespace': 6, 'gsrlimit': num, 'prop': 'imageinfo', 'iiprop': 'url|mime|size', 'iiurlwidth': 1600}
    d = json.load(http('https://commons.wikimedia.org/w/api.php?' + urllib.parse.urlencode(p)))
    pages = sorted(d.get('query', {}).get('pages', {}).values(), key=lambda x: x.get('index', 99))
    out = []
    for pg in pages:
        info = (pg.get('imageinfo') or [{}])[0]
        if info.get('mime') not in ('image/jpeg', 'image/png', 'image/webp', 'image/svg+xml'):
            continue
        out.append({'imageUrl': info.get('thumburl') or info.get('url'), 'thumb': None,
                    'page': 'https://commons.wikimedia.org/wiki/' + urllib.parse.quote(pg['title'].replace(' ', '_')),
                    'domain': 'commons.wikimedia.org', 'title': pg['title'], 'w': info.get('width'), 'h': info.get('height'),
                    'provider': 'wikimedia'})
    return out


def wikimedia_license(image_url):
    """Licença e autor de um arquivo do Wikimedia, a partir da URL da imagem. None se não for de lá."""
    m = re.search(r'/commons/(?:thumb/)?[0-9a-f]/[0-9a-f]{2}/([^/?]+)', image_url)
    if not m:
        return None
    name = urllib.parse.unquote(m.group(1))
    p = {'action': 'query', 'format': 'json', 'titles': 'File:' + name, 'prop': 'imageinfo', 'iiprop': 'extmetadata'}
    try:
        d = json.load(http('https://commons.wikimedia.org/w/api.php?' + urllib.parse.urlencode(p)))
        md = next(iter(d['query']['pages'].values()))['imageinfo'][0]['extmetadata']
    except Exception:
        return None
    strip = lambda s: re.sub(r'<[^>]+>', '', s or '').strip()
    return {'license': strip(md.get('LicenseShortName', {}).get('value')) or 'desconhecida',
            'author': strip(md.get('Artist', {}).get('value')),
            'page': 'https://commons.wikimedia.org/wiki/File:' + urllib.parse.quote(name.replace(' ', '_'))}


def gather(q, kind, key, n, official=()):
    """Lista de resultados brutos, sem repetir URL. Logo: uma busca com filtro de transparência e outra comum."""
    seen, out = set(), []
    plans = []
    if kind == 'logo':
        plans = [(f'{q} logo png', 'ic:trans'), (f'{q} logo oficial', None)]
    elif kind == 'screenshot':
        plans = [(f'{q} screenshot', 'isz:l')]
    else:
        plans = [(q, 'isz:l')]
    for dom in list(official)[:2]:  # busca restrita ao site oficial: a fonte que mais interessa, vai primeiro
        plans.insert(0, (f'site:{dom} {q} logo' if kind == 'logo' else f'site:{dom} {q}', None))
    provider = None
    if key:
        for qq, tbs in plans:
            try:
                for r in search_serper(key, qq, tbs, num=10):
                    if r['imageUrl'] not in seen:
                        seen.add(r['imageUrl']); out.append(r)
                provider = 'serper'
            except Exception as e:
                print(f'serper falhou ({e})', file=sys.stderr)
    if len(out) < 3:
        try:
            for r in search_wikimedia(q):
                if r['imageUrl'] not in seen:
                    seen.add(r['imageUrl']); out.append(r)
            provider = (provider + '+wikimedia') if provider else 'wikimedia'
        except Exception as e:
            print(f'wikimedia falhou ({e})', file=sys.stderr)
    per, capped = {}, []  # no máximo 3 por domínio, para um site só não ocupar a lista
    for r in out:
        per[r['domain']] = per.get(r['domain'], 0) + 1
        if per[r['domain']] <= 3:
            capped.append(r)
    return capped[: n * 2], provider  # baixa o dobro; muitos falham (hotlink, 403)


# ------------------------------------------------------------------ download
def download(r, dest_no_ext):
    try:
        resp = http(r['imageUrl'], headers={'Referer': r.get('page') or '', 'Accept': 'image/*,*/*;q=0.8'}, timeout=12)
        ctype = resp.headers.get('content-type', '')
        data = resp.read(MAX_BYTES + 1)
    except Exception as e:
        return None, f'download: {e}'
    if len(data) > MAX_BYTES or len(data) < 800:
        return None, 'download: tamanho inválido'
    if 'svg' in ctype or data.lstrip()[:5] in (b'<?xml', b'<svg ') or b'<svg' in data[:400]:
        ext = 'svg'
    else:
        try:
            ext = (Image.open(io.BytesIO(data)).format or '').lower().replace('jpeg', 'jpg')
        except Exception:
            return None, 'download: não é imagem'
        if ext not in ('jpg', 'png', 'webp', 'gif'):
            return None, f'download: formato {ext}'
    path = f'{dest_no_ext}.{ext}'
    with open(path, 'wb') as f:
        f.write(data)
    return path, None


# ------------------------------------------------------------------ folha de contato
def _font(size):
    for f in ('DejaVuSans-Bold.ttf', 'DejaVuSans.ttf'):
        try:
            return ImageFont.truetype(f, size)
        except Exception:
            pass
    return ImageFont.load_default()


def contact_sheet(items, out, cols=4, cell=300):
    """Cada candidato sobre fundo escuro (esquerda) e claro (direita): transparência real e caixa branca aparecem."""
    from validate_asset import open_image
    pad, lab = 8, 54
    rows = max(1, -(-len(items) // cols))
    W, H = cols * (cell + pad) + pad, rows * (cell + lab + pad) + pad
    sheet = Image.new('RGB', (W, H), (24, 24, 24))
    d = ImageDraw.Draw(sheet)
    fb, fs = _font(20), _font(14)
    color = {'ok': (80, 200, 120), 'warn': (240, 190, 60), 'reject': (230, 80, 80)}
    for idx, it in enumerate(items):
        x, y = pad + (idx % cols) * (cell + pad), pad + (idx // cols) * (cell + lab + pad)
        half = cell // 2
        for j, bg in enumerate(((38, 38, 42), (236, 236, 236))):
            d.rectangle([x + j * half, y, x + (j + 1) * half - 1, y + cell - 1], fill=bg)
        try:
            im, _ = open_image(it['file'])
            im.thumbnail((half - 8, cell - 8))
            for j in (0, 1):
                tile = Image.new('RGBA', (half, cell), (0, 0, 0, 0))
                tile.paste(im, ((half - im.width) // 2, (cell - im.height) // 2), im)
                sheet.paste(tile, (x + j * half, y), tile)
        except Exception:
            d.text((x + 8, y + cell // 2), 'não abre', fill=(230, 80, 80), font=fb)
        v = it['validation']
        d.rectangle([x, y + cell, x + cell - 1, y + cell + lab - 1], fill=(14, 14, 14))
        d.text((x + 6, y + cell + 4), f"#{it['n']}  {v['verdict'].upper()}  {v['score']}", fill=color[v['verdict']], font=fb)
        m = v['metrics']
        d.text((x + 6, y + cell + 28), f"{m.get('w','?')}x{m.get('h','?')}  {it['domain'][:26]}", fill=(190, 190, 190), font=fs)
        d.rectangle([x, y, x + cell - 1, y + cell - 1], outline=color[v['verdict']], width=3)
    sheet.save(out)


# ------------------------------------------------------------------ main
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('query')
    ap.add_argument('--kind', choices=('logo', 'photo', 'screenshot'), default='photo')
    ap.add_argument('--official', default='', help='domínios oficiais da coisa citada, separados por vírgula')
    ap.add_argument('--n', type=int, default=8, help='quantos candidatos manter (default 8)')
    ap.add_argument('--out', default='refs/cand', help='pasta base dos candidatos (default refs/cand)')
    a = ap.parse_args()

    key, key_src = serper_key()
    print(f'busca: {"Google Imagens via Serper (" + key_src + ")" if key else "sem chave Serper; só Wikimedia Commons"}')
    results, provider = gather(a.query, a.kind, key, a.n, [o for o in a.official.split(',') if o.strip()])
    if not results:
        sys.exit('nenhum resultado')
    folder = os.path.join(a.out, f'{slug(a.query)}-{a.kind}')
    os.makedirs(folder, exist_ok=True)
    for f in os.listdir(folder):  # reexecução limpa a rodada anterior
        os.remove(os.path.join(folder, f))

    official = [o for o in a.official.split(',') if o.strip()]
    with cf.ThreadPoolExecutor(8) as ex:
        futs = [(r, ex.submit(download, r, os.path.join(folder, f'tmp{i:02d}'))) for i, r in enumerate(results)]
    items, seen_hash, dropped = [], set(), []
    for r, fu in futs:
        path, err = fu.result()
        if not path:
            dropped.append((r['domain'], err)); continue
        wh = (r['w'], r['h']) if r.get('w') and r.get('h') else None
        v = validate(path, a.kind, r['domain'], official, wh)
        h = v['metrics'].get('hash')
        if h in seen_hash:
            os.remove(path); dropped.append((r['domain'], 'duplicada')); continue
        seen_hash.add(h)
        lic = {'license': 'desconhecida (web aberta; confirmar antes de publicar)', 'author': '', 'page': r.get('page')}
        if 'wikimedia.org' in r['domain']:
            lic = wikimedia_license(r['imageUrl']) or lic
            if re.search(r'\b(NC|ND)\b', lic['license'] or ''):
                v['flags'].append(f"REJEITA: licença {lic['license']} (NC/ND não entra)"); v['verdict'] = 'reject'; v['score'] = 0
        items.append({'file': path, 'imageUrl': r['imageUrl'], 'domain': r['domain'], 'title': r['title'],
                      'source_page': lic.get('page') or r.get('page'), 'license': lic['license'], 'author': lic['author'],
                      'validation': v})
    items.sort(key=lambda it: -it['validation']['score'])
    items = items[: a.n]
    for n, it in enumerate(items, 1):
        new = os.path.join(folder, f"{n:02d}_{slug(it['domain'])}{os.path.splitext(it['file'])[1]}")
        os.rename(it['file'], new)
        it['file'], it['n'] = new, n
    for f in os.listdir(folder):  # sobras dos que ficaram de fora do top N
        if f.startswith('tmp'):
            os.remove(os.path.join(folder, f))

    meta = {'query': a.query, 'kind': a.kind, 'provider': provider, 'official': official, 'items': items}
    json.dump(meta, open(os.path.join(folder, 'candidates.json'), 'w'), ensure_ascii=False, indent=2)
    if items:
        contact_sheet(items, os.path.join(folder, 'sheet.png'))

    print(f'\n{len(items)} candidatos em {folder}  (descartados no download: {len(dropped)})')
    for it in items:
        v, m = it['validation'], it['validation']['metrics']
        print(f"#{it['n']} {v['verdict']:6} {v['score']:3}  {m.get('w','?')}x{m.get('h','?')}  {m.get('origem','?'):11} {it['domain']}")
        for fl in v['flags']:
            print(f'      - {fl}')
    print(f"\nfolha de contato: {os.path.join(folder, 'sheet.png')}")


if __name__ == '__main__':
    main()
