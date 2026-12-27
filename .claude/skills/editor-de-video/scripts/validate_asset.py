#!/usr/bin/env python3
"""Valida uma imagem candidata (logo, foto, print) antes de ela entrar no vídeo.

Uso (da raiz do projeto, com o Python do venv):
  .venv/bin/python -I $SKILL/scripts/validate_asset.py arquivo.png --kind logo [--domain site.com] [--official openai.com,chatgpt.com]

Checa o que dá pra medir por código; a checagem visual ("é a coisa citada? versão atual?") continua sendo sua,
olhando a folha de contato que o `asset_search.py` gera. Saída: JSON com veredito (ok | warn | reject), flags e métricas.

Importável: `from validate_asset import validate`.
"""
import argparse, hashlib, json, os, shutil, subprocess, sys, tempfile
import numpy as np
from PIL import Image, ImageDraw

KINDS = ('logo', 'photo', 'screenshot')
# lado mínimo (px) para aceitar / para não avisar (a saída é 1080x1920)
MIN_REJECT = {'logo': 300, 'photo': 600, 'screenshot': 700}
MIN_WARN = {'logo': 600, 'photo': 1080, 'screenshot': 1080}

WATERMARK_DOMAINS = ('shutterstock.', 'gettyimages.', 'alamy.', 'istockphoto.', 'depositphotos.', 'dreamstime.',
                     '123rf.', 'adobestock.', 'stock.adobe.', 'bigstockphoto.', 'pond5.', 'colourbox.')
AGGREGATOR_DOMAINS = ('vecteezy.', 'freebiesupply.', 'pngegg.', 'pngwing.', 'seekpng.', 'kindpng.', 'pngitem.',
                      'clipartmax.', 'pngtree.', 'freepik.', 'flaticon.', 'icons8.', 'iconscout.', 'stickpng.',
                      'pngimg.', 'cleanpng.', 'logowik.', 'brandslogos.', 'logos-world.', 'worldvectorlogo.',
                      'pinterest.', 'pinimg.')
TRUSTED_DOMAINS = ('wikipedia.org', 'wikimedia.org', 'commons.wikimedia.org', 'upload.wikimedia.org', 'thumb.wikimedia.org',
                   'unsplash.com', 'pexels.com', 'nasa.gov', 'github.com', 'githubusercontent.com', 'simpleicons.org',
                   'thesvg.org')


def _rasterize_svg(path, size=1024):
    """SVG não abre no Pillow: rasteriza com inkscape (se houver). Devolve o caminho do PNG ou None."""
    ink = shutil.which('inkscape')
    if not ink:
        return None
    out = tempfile.mktemp(suffix='.png')
    try:
        subprocess.run([ink, path, '-o', out, '-w', str(size)], check=True, capture_output=True, timeout=60)
        return out
    except Exception:
        return None


def open_image(path):
    """(Image RGBA, vetor?)  Primeiro quadro de GIF/WebP animado; SVG rasterizado."""
    vector = path.lower().endswith('.svg')
    p = path
    if vector:
        p = _rasterize_svg(path)
        if not p:
            raise ValueError('svg sem inkscape para rasterizar')
    im = Image.open(p)
    im.seek(0)
    return im.convert('RGBA'), vector


def _gray(a):
    return (0.299 * a[..., 0] + 0.587 * a[..., 1] + 0.114 * a[..., 2])


def _checkerboard_border(rgb):
    """Fundo quadriculado "falso" assado na imagem (cinza/branco alternando) nas bordas."""
    h, w, _ = rgb.shape
    band = max(6, h // 10)
    g = _gray(rgb.astype(float))
    sat = rgb.max(axis=2).astype(float) - rgb.min(axis=2)
    hits = 0
    for rows in (g[:band], g[-band:]):
        for r in rows[:: max(1, band // 5)]:
            d = np.abs(np.diff(r))
            jumps = ((d >= 8) & (d <= 70)).sum()
            if jumps >= max(8, w // 40):
                hits += 1
    low_sat = sat[:band].mean() < 12 and sat[-band:].mean() < 12
    return hits >= 4 and low_sat


def _corner_color(rgb):
    h, w, _ = rgb.shape
    k = max(2, min(h, w) // 40)
    cs = np.concatenate([rgb[:k, :k].reshape(-1, 3), rgb[:k, -k:].reshape(-1, 3),
                         rgb[-k:, :k].reshape(-1, 3), rgb[-k:, -k:].reshape(-1, 3)])
    spread = cs.std(axis=0).max()
    return cs.mean(axis=0), spread


def knockout_background(im, tol=28):
    """Remove fundo sólido ligado às bordas (flood fill). Devolve RGBA novo. Confira as bordas depois."""
    rgb = im.convert('RGB')
    w, h = rgb.size
    mark = (255, 0, 255)
    work = rgb.copy()
    for seed in ((0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)):
        if work.getpixel(seed) != mark:
            ImageDraw.floodfill(work, seed, mark, thresh=tol)
    a = np.array(work)
    bg = (a[..., 0] == 255) & (a[..., 1] == 0) & (a[..., 2] == 255)
    out = np.array(im.convert('RGBA'))
    out[bg, 3] = 0
    return Image.fromarray(out, 'RGBA')


def domain_trust(domain, official):
    d = (domain or '').lower()
    if any(o and (d == o or d.endswith('.' + o) or o in d) for o in official):
        return 'oficial'
    if any(t in d for t in TRUSTED_DOMAINS):
        return 'confiavel'
    if any(t in d for t in WATERMARK_DOMAINS):
        return 'marca-dagua'
    if any(t in d for t in AGGREGATOR_DOMAINS):
        return 'agregador'
    return 'desconhecido'


def validate(path, kind='photo', domain='', official=(), api_wh=None):
    """Valida um arquivo. `api_wh` = (w, h) informado pelo buscador (detecta imagem que veio menor que o anunciado)."""
    flags, metrics = [], {}
    reject = False
    official = [o.strip().lower() for o in official if o.strip()]
    try:
        im, vector = open_image(path)
    except Exception as e:
        return {'verdict': 'reject', 'score': 0, 'flags': [f'não abre: {e}'], 'metrics': {}}
    w, h = im.size
    metrics.update(w=w, h=h, vector=vector, bytes=os.path.getsize(path))
    px = np.array(im)
    rgb, alpha = px[..., :3], px[..., 3]

    # 1) tamanho
    side = max(w, h)
    if not vector:
        if side < MIN_REJECT[kind]:
            flags.append(f'REJEITA: pequena demais ({w}x{h}; mínimo {MIN_REJECT[kind]} px no maior lado)'); reject = True
        elif side < MIN_WARN[kind]:
            flags.append(f'aviso: resolução baixa para 1080x1920 ({w}x{h}); vai ficar mole se ocupar a tela')
    if api_wh and not vector and side < 0.6 * max(api_wh):
        flags.append(f'aviso: baixou {w}x{h} mas o buscador anunciava {api_wh[0]}x{api_wh[1]} (miniatura?)')

    # 2) vazia / chapada
    g = _gray(rgb.astype(float))
    metrics['std'] = round(float(g.std()), 1)
    opaque = alpha > 16
    if opaque.mean() < 0.01 or (g[opaque].std() < 4 if opaque.any() else True):
        flags.append('REJEITA: imagem em branco/chapada'); reject = True

    # 3) transparência e fundo (logo)
    transp = float((alpha < 16).mean())
    metrics['transparente'] = round(transp, 3)
    has_alpha = transp > 0.002
    metrics['alpha'] = has_alpha
    if kind == 'logo':
        if has_alpha:
            if transp > 0.97:
                flags.append('REJEITA: quase tudo transparente'); reject = True
            vis_a = alpha[alpha > 16]
            semi = float(((vis_a > 16) & (vis_a < 235)).mean()) if len(vis_a) else 0
            metrics['semitransparente'] = round(semi, 3)
            if semi > 0.35:
                flags.append(f'aviso: {semi:.0%} dos pixels são semitransparentes; a cor muda conforme o fundo (desbotada?)')
            # conteúdo encostando na borda de uma imagem com transparência = provável corte
            edges = {'esq': alpha[:, 0], 'dir': alpha[:, -1], 'topo': alpha[0, :], 'base': alpha[-1, :]}
            touch = [k for k, v in edges.items() if (v > 128).mean() > 0.03]
            if touch and len(touch) < 4:
                flags.append(f"aviso: conteúdo encosta na borda ({', '.join(touch)}); possível corte")
            # logo preto/escuro puro com alpha some em fundo escuro: avisa pra decidir o fundo do adesivo
            vis = rgb[opaque]
            if len(vis) and _gray(vis.astype(float)).mean() < 50:
                flags.append('aviso: logo escuro; use sobre fundo claro ou adesivo branco')
        else:
            if _checkerboard_border(rgb):
                flags.append('REJEITA: quadriculado falso de "transparência" assado na imagem (não é PNG transparente)'); reject = True
            else:
                col, spread = _corner_color(rgb)
                metrics['fundo'] = '#%02x%02x%02x' % tuple(int(c) for c in col)
                if spread < 6:
                    flags.append(f"aviso: fundo sólido {metrics['fundo']}; recortável com --knockout (confira as bordas)")
                else:
                    flags.append('aviso: sem transparência e fundo não uniforme; precisa de moldura/cartão')

    # 4) foto: nitidez e proporção
    if kind in ('photo', 'screenshot') and not vector:
        small = im.convert('L').resize((min(w, 512), max(1, int(h * min(w, 512) / w))))
        a = np.asarray(small, dtype=float)
        sharp = float(np.abs(np.diff(a, axis=1)).mean() + np.abs(np.diff(a, axis=0)).mean())
        metrics['nitidez'] = round(sharp, 2)
        if sharp < 1.2:
            flags.append('aviso: pouca nitidez/detalhe (borrada ou lisa demais)')
        ar = w / h
        metrics['aspecto'] = round(ar, 2)
        if kind == 'photo' and ar > 2.4:
            flags.append(f'aviso: panorâmica ({ar:.1f}:1); vai exigir corte pesado em 9:16')

    # 5) origem
    trust = domain_trust(domain, official)
    metrics['origem'] = trust
    if trust == 'marca-dagua':
        flags.append(f'REJEITA: banco de imagem com marca-d\'água ({domain})'); reject = True
    elif trust == 'agregador':
        flags.append(f'aviso: site agregador ({domain}); a versão pode estar defasada, prefira fonte oficial')
    elif trust == 'desconhecido' and domain:
        flags.append(f'aviso: origem não verificada ({domain})')

    # 6) impressão digital (dedupe)
    metrics['hash'] = hashlib.sha1(im.convert('RGB').resize((16, 16)).tobytes()).hexdigest()[:12]

    # pontuação só para ordenar candidatos; a decisão final é a checagem visual
    score = 50
    score += {'oficial': 30, 'confiavel': 18, 'desconhecido': 0, 'agregador': -12, 'marca-dagua': -60}[trust]
    score += 12 if vector else min(15, int((side - MIN_REJECT[kind]) / 150))
    if kind == 'logo':
        score += 14 if has_alpha else -4
        score += 0 if w == h else (-4 if max(w, h) / min(w, h) > 3 else 0)
    score -= 8 * sum(f.startswith('aviso') for f in flags)
    verdict = 'reject' if reject else ('warn' if any(f.startswith('aviso') for f in flags) else 'ok')
    return {'verdict': verdict, 'score': max(0, score) if not reject else 0, 'flags': flags, 'metrics': metrics}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('file')
    ap.add_argument('--kind', choices=KINDS, default='photo')
    ap.add_argument('--domain', default='')
    ap.add_argument('--official', default='', help='domínios oficiais separados por vírgula')
    ap.add_argument('--knockout', metavar='SAIDA.png', help='grava uma cópia com o fundo sólido removido')
    a = ap.parse_args()
    r = validate(a.file, a.kind, a.domain, a.official.split(','))
    if a.knockout:
        im, _ = open_image(a.file)
        knockout_background(im).save(a.knockout)
        r['knockout'] = a.knockout
    print(json.dumps(r, ensure_ascii=False, indent=2))
    sys.exit(1 if r['verdict'] == 'reject' else 0)


if __name__ == '__main__':
    main()
