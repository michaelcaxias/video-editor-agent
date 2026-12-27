#!/usr/bin/env python3
"""Gera o vídeo "Plugins para HG/PVP: /admin e /arena" (mc_plugins_hg) a partir do bruto do YouTube.

Rode da pasta editor-de-video, com o Python do venv (Pillow + numpy):
  nice -n 15 ../.venv/bin/python -I build/mc_build.py --out exportacao/mc-plugins-hg-v1_youtube_1920x1080.mp4
  ../.venv/bin/python -I build/mc_build.py --range 28 42 --out work/mc01/prev.mp4     # prévia de um trecho (tempo final)

Etapas: EDL por palavras (corte no ponto de menor energia entre palavras) -> áudio (voz tratada + vinhetas niveladas
+ loudnorm -14 LUFS) -> quadros (upscale 720p->1080p, zoom no chat, legenda, adesivos, contador, fades) -> mux.
Entradas: videos-brutos/mc_plugins_hg.mp4, work/mc01/voz_tratada.wav (voz tratada, tempo = bruto - 11,8 s),
work/mc01/voz2/voice.words.json (transcrição com vocabulário), refs/logos/*.
"""
import argparse, io, json, math, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

SRC = 'videos-brutos/mc_plugins_hg.mp4'
VOZ = 'work/mc01/voz_tratada.wav'
WORDS = 'work/mc01/voz2/voice.words.json'
OFF = 11.8                      # tempo do bruto = tempo da voz tratada + OFF
FPS = 30000 / 1001
SR = 48000
OW, OH = 1920, 1080
def _font(path, query):
    if os.path.exists(path):
        return path
    try:
        return subprocess.run(['fc-match', '-f', '%{file}', query], capture_output=True, text=True).stdout or path
    except OSError:
        return path


FONT_B = _font('/usr/share/fonts/julietaula-montserrat-fonts/Montserrat-ExtraBold.otf', 'Montserrat:weight=extrabold')
FONT_K = _font('/usr/share/fonts/julietaula-montserrat-fonts/Montserrat-Black.otf', 'Montserrat:weight=black')

# --- decupagem: faixas de palavras mantidas (índices de WORDS) ----------------------------------------------------------
KEEP = [(0, 32), (68, 109), (142, 154), (157, 266), (273, 302), (335, 421), (438, 457), (460, 476), (480, 504), (509, 511)]
INTRO = (0.0, 6.5)              # tempo do bruto
OUTRO = (166.65, 175.4)
GAP_MAX = 0.6                   # pausa interna maior que isso é encurtada (corte no meio dela)

# --- correções de grafia da legenda ('' = palavra suprimida) ------------------------------------------------------------
FIX = {7: 'falando', 11: 'bem-vindos', 12: '', 14: 'mais um', 74: '/pl', 75: 'pra',
       92: '/admin.', 93: '', 94: '', 97: 'digita', 98: 'o', 99: '/admin,', 100: '', 101: '', 109: 'admin.',
       162: 'Anti-Knockback,', 163: '', 168: 'Anti-Knockback.', 169: '',
       194: '/arena', 195: '', 205: '/arena', 206: '', 223: '/arena', 224: '', 234: 'zCiryus', 246: 'Titancraft',
       240: 'teleportado', 261: 'terem', 262: '', 283: '/arena', 284: '', 287: '/admin', 288: '', 291: 'essa', 292: 'terceira', 296: 'tô',
       300: 'IPack', 302: 'IPack', 339: 'donos', 342: 'estão', 343: 'na', 344: 'descrição', 352: '', 399: '', 400: 'estão', 405: 'pra usar',
       412: 'KitPvP', 413: '', 417: 'HG', 508: ''}

# --- destaques: zoom no chat (tempo do bruto) ---------------------------------------------------------------------------
ZOOM_BOX = (0, 315, 720, 720)   # região do chat/campo de comando, 16:9
ZOOMS = [(29.7, 38.6), (56.6, 66.6), (70.4, 77.0)]
ZOOM_RAMP = 0.45

# --- imagens e cartões (tempo = início da palavra, índice de WORDS) ----------------------------------------------------
STICKERS = [dict(word=3, file='refs/logos/youtube.png', w=300, hold=2.4),
            dict(word=246, file='refs/logos/titancraft.jpg', w=300, hold=2.4, rounded=True)]
COUNTER = dict(word=456, hold=2.8, target=600, label='inscritos')
CREDITS = dict(word=335, until_word=346, text='Links na descrição')


def log(*a):
    print(*a, file=sys.stderr, flush=True)


def run(cmd, **kw):
    return subprocess.run(cmd, check=True, **kw)


# ------------------------------------------------------------------ EDL
def load_voz():
    raw = run(['ffmpeg', '-v', 'error', '-i', VOZ, '-f', 'f32le', '-ac', '1', '-ar', str(SR), '-'], capture_output=True).stdout
    return np.frombuffer(raw, np.float32)


def build_edl(W, voz):
    hop = SR // 200                                        # 5 ms
    n = len(voz) // hop
    env = np.sqrt((voz[:n * hop].reshape(n, hop) ** 2).mean(1))
    env = np.convolve(env, np.ones(3) / 3, 'same')

    def lowest(lo, hi):                                    # tempo (voz) de menor energia em [lo, hi]
        i0, i1 = max(0, int(lo / .005)), min(n - 1, max(int(lo / .005), int(hi / .005)))
        return (i0 + int(np.argmin(env[i0:i1 + 1]))) * .005

    def start_of(k):                                       # início de corte antes da palavra k
        lo = W[k]['s'] - 0.25
        if k > 0: lo = max(lo, W[k - 1]['e'] + 0.02)
        return lowest(lo, W[k]['s'] - 0.03)

    def end_of(k):
        hi = W[k]['e'] + 0.30
        if k + 1 < len(W): hi = min(hi, W[k + 1]['s'] - 0.03)
        return lowest(W[k]['e'] + 0.02, hi)

    pieces = []                                            # (voz_ini, voz_fim, primeira_palavra, ultima_palavra)
    for a, b in KEEP:
        s, first = start_of(a), a
        for k in range(a, b):
            if W[k + 1]['s'] - W[k]['e'] > GAP_MAX:
                pieces.append((s, end_of(k), first, k)); s, first = start_of(k + 1), k + 1
        pieces.append((s, end_of(b), first, b))
    segs, of = [], 0
    nf = round((INTRO[1] - INTRO[0]) * FPS)
    segs.append(dict(kind='intro', src=INTRO[0], n=nf, out=of, first=None, last=None)); of += nf
    for vs, ve, a, b in pieces:
        sf = round((vs + OFF) * FPS)
        nf = max(1, round((ve - vs) * FPS))
        segs.append(dict(kind='voice', src=sf / FPS, n=nf, out=of, first=a, last=b)); of += nf
    nf = round((OUTRO[1] - OUTRO[0]) * FPS)
    segs.append(dict(kind='outro', src=OUTRO[0], n=nf, out=of, first=None, last=None)); of += nf
    return segs, of


def src2edit(segs, t, snap='next'):
    """Tempo do bruto -> tempo final (s). Se t cai num corte, vai para o início do trecho seguinte ('next') ou fim do anterior."""
    best = None
    for s in segs:
        if s['kind'] != 'voice': continue
        a, b = s['src'], s['src'] + s['n'] / FPS
        if a <= t <= b: return (s['out'] + (t - a) * FPS) / FPS
        if snap == 'next' and t < a and best is None: best = s['out'] / FPS
        if snap == 'prev' and t > b: best = (s['out'] + s['n']) / FPS
    return best if best is not None else 0.0


# ------------------------------------------------------------------ áudio
def build_audio(segs, total, voz, path):
    N = round(total / FPS * SR)
    out = np.zeros((N, 2), np.float32)
    tmp = 'work/mc01/_vin_%s.wav'
    for kind, (a, b) in (('intro', INTRO), ('outro', OUTRO)):
        run(['ffmpeg', '-v', 'error', '-y', '-ss', str(a), '-t', str(b - a), '-i', SRC, '-vn', '-ac', '2', '-ar', str(SR),
             '-af', 'loudnorm=I=-18:TP=-2:LRA=7', tmp % kind])
    for s in segs:
        o0 = round(s['out'] / FPS * SR)
        n = round(s['n'] / FPS * SR)
        if s['kind'] == 'voice':
            v0 = round((s['src'] - OFF) * SR)
            piece = voz[v0:v0 + n]
            piece = np.pad(piece, (0, n - len(piece)))
            f = int(.008 * SR); r = np.linspace(0, 1, f, dtype=np.float32)
            piece = piece.copy(); piece[:f] *= r; piece[-f:] *= r[::-1]
            out[o0:o0 + n, 0] = piece; out[o0:o0 + n, 1] = piece
        else:
            raw = run(['ffmpeg', '-v', 'error', '-i', tmp % s['kind'], '-f', 'f32le', '-ac', '2', '-ar', str(SR), '-'], capture_output=True).stdout
            v = np.frombuffer(raw, np.float32).reshape(-1, 2)[:n]
            v = np.pad(v, ((0, n - len(v)), (0, 0))).copy()
            fo = int((0.5 if s['kind'] == 'intro' else 0.8) * SR)
            v[-fo:] *= np.linspace(1, 0, fo, dtype=np.float32)[:, None]
            if s['kind'] == 'outro':
                fi = int(.15 * SR); v[:fi] *= np.linspace(0, 1, fi, dtype=np.float32)[:, None]
            out[o0:o0 + n] = v
    raw_path = path.replace('.wav', '_raw.wav')
    wav_write(raw_path, out)
    # loudnorm de 2 passadas: -14 LUFS, pico <= -1,5 dBTP
    p = run(['ffmpeg', '-hide_banner', '-nostats', '-i', raw_path, '-af', 'loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json', '-f', 'null', '-'],
            capture_output=True, text=True).stderr
    m = json.loads(p[p.rindex('{'):p.rindex('}') + 1])
    af = ('loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={input_i}:measured_TP={input_tp}:measured_LRA={input_lra}:'
          'measured_thresh={input_thresh}:offset={target_offset}:linear=true').format(**m)
    run(['ffmpeg', '-v', 'error', '-y', '-i', raw_path, '-af', af, '-ar', str(SR), '-c:a', 'pcm_s16le', path])
    log(f'áudio: bruto {m["input_i"]} LUFS / pico {m["input_tp"]} dBTP -> -14 LUFS  ({path})')


def wav_write(path, a):
    import wave
    pcm = (np.clip(a, -1, 1) * 32767).astype('<i2')
    with wave.open(path, 'wb') as w:
        w.setnchannels(a.shape[1]); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())


# ------------------------------------------------------------------ legenda e camadas
def font(path, size):
    return ImageFont.truetype(path, size)


def text_img(text, f, fill=(255, 255, 255, 255), stroke=8, shadow=True):
    bb = f.getbbox(text, stroke_width=stroke)
    w, h = bb[2] - bb[0] + 40, bb[3] - bb[1] + 40
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    if shadow:
        sh = Image.new('RGBA', (w, h), (0, 0, 0, 0))
        ImageDraw.Draw(sh).text((20 - bb[0], 24 - bb[1]), text, font=f, fill=(0, 0, 0, 140), stroke_width=stroke, stroke_fill=(0, 0, 0, 140))
        im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(6)))
    d.text((20 - bb[0], 20 - bb[1]), text, font=f, fill=fill, stroke_width=stroke, stroke_fill=(0, 0, 0, 255))
    return im


def build_captions(W, segs):
    toks = []
    for si, s in enumerate(segs):
        if s['kind'] != 'voice': continue
        for k in range(s['first'], s['last'] + 1):
            t = FIX.get(k, W[k]['w'])
            if not t: continue
            a = s['out'] / FPS + (W[k]['s'] + OFF - s['src'])
            b = s['out'] / FPS + (W[k]['e'] + OFF - s['src'])
            end = (s['out'] + s['n']) / FPS
            toks.append(dict(t=t, a=max(a, s['out'] / FPS), b=min(max(b, a + .12), end), seg=si))
    groups, cur = [], []
    for tk in toks:
        if cur:
            gap = tk['a'] - cur[-1]['b']
            txt = ' '.join(x['t'] for x in cur + [tk])
            if (tk['seg'] != cur[-1]['seg'] or len(cur) >= 6 or len(txt) > 30 or gap >= .4
                    or cur[-1]['t'][-1] in '.?!'):
                groups.append(cur); cur = []
        cur.append(tk)
    if cur: groups.append(cur)
    out = []
    for gi, g in enumerate(groups):
        end_seg = (segs[g[0]['seg']]['out'] + segs[g[0]['seg']]['n']) / FPS
        nxt = groups[gi + 1][0]['a'] if gi + 1 < len(groups) and groups[gi + 1][0]['seg'] == g[0]['seg'] else end_seg
        a = max(g[0]['a'] - .03, segs[g[0]['seg']]['out'] / FPS)
        b = min(max(g[-1]['b'] + .12, a + .5), nxt - .01 if nxt > a + .3 else end_seg, end_seg)
        txt = ' '.join(x['t'] for x in g).rstrip('.,')
        out.append(dict(a=a, b=b, text=txt))
    return out


def smooth(x):
    x = min(1, max(0, x))
    return x * x * (3 - 2 * x)


def pop(t, a, b, fade_in=.12, fade_out=.18):
    """(alpha, escala) de um elemento visível em [a, b]."""
    if t < a or t > b: return 0, 1
    ai = smooth((t - a) / fade_in); ao = smooth((b - t) / fade_out)
    return min(ai, ao), 0.88 + 0.12 * ai


def paste_c(frame, im, cx, cy, alpha=1.0, scale=1.0):
    if scale != 1.0:
        im = im.resize((max(1, int(im.width * scale)), max(1, int(im.height * scale))), Image.BILINEAR)
    if alpha < 1.0:
        im = im.copy(); a = im.getchannel('A').point(lambda v: int(v * alpha)); im.putalpha(a)
    frame.paste(im, (int(cx - im.width / 2), int(cy - im.height / 2)), im)


def write_preview(segs, total, caps, zooms, zoom_e, audio, ctr_t0, cred_t0, cred_t1, stickers):
    """Prévia sem render: proxy 720p só com os cortes + áudio final, e timeline.json com as camadas (legenda, zoom,
    adesivos, contador, textos, fades) que o estúdio de revisão desenha por cima em tempo real. Segundos, não minutos."""
    import concurrent.futures as cf
    pdir = 'work/mc01/preview'
    os.makedirs(pdir, exist_ok=True)
    for f in os.listdir(pdir):
        if f.startswith('seg_'): os.remove(os.path.join(pdir, f))

    def enc(i):
        s = segs[i]; p = f'{pdir}/seg_{i:02d}.mp4'
        run(['ffmpeg', '-v', 'error', '-y', '-ss', f"{s['src']:.4f}", '-i', SRC, '-frames:v', str(s['n']), '-an', '-r', f'{FPS}',
             '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '22', '-g', '30', '-pix_fmt', 'yuv420p', p])
        return p
    with cf.ThreadPoolExecutor(4) as ex:
        parts = list(ex.map(enc, range(len(segs))))
    open(f'{pdir}/list.txt', 'w').write(''.join(f"file '{os.path.abspath(p)}'\n" for p in parts))
    run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', f'{pdir}/list.txt', '-i', audio, '-map', '0:v', '-map', '1:a',
         '-c:v', 'copy', '-c:a', 'aac', '-b:a', '160k', '-movflags', '+faststart', f'{pdir}/proxy.mp4'])
    for p in parts: os.remove(p)

    fades = []
    for s in segs:
        a0, a1 = s['out'] / FPS, (s['out'] + s['n']) / FPS
        if s['kind'] == 'intro': fades.append(dict(t0=a1 - 0.5, t1=a1, mode='out'))
        elif s['kind'] == 'voice' and s['first'] == KEEP[0][0]: fades.append(dict(t0=a0, t1=a0 + 0.25, mode='in'))
        elif s['kind'] == 'outro':
            fades += [dict(t0=a0, t1=a0 + 0.25, mode='in'), dict(t0=a1 - 0.8, t1=a1, mode='out')]
    tl = dict(version=1, fps=FPS, duration=total / FPS, size=[OW, OH], src_size=[1280, 720], video=f'{pdir}/proxy.mp4',
              segments=[dict(kind=s['kind'], src=round(s['src'], 3), out=round(s['out'] / FPS, 3), dur=round(s['n'] / FPS, 3)) for s in segs],
              captions=[dict(a=round(c['a'], 3), b=round(c['b'], 3), text=c['text'], top=zoom_e((c['a'] + c['b']) / 2) > 0.5) for c in caps],
              zooms=[dict(a=round(x, 3), b=round(y, 3), box=list(ZOOM_BOX), ramp=ZOOM_RAMP) for x, y in zooms],
              stickers=[dict(a=round(t0, 3), b=round(t1, 3), file=st['file'], w=st['w'], rounded=bool(st.get('rounded'))) for t0, t1, st in stickers],
              counter=dict(a=round(ctr_t0, 3), hold=COUNTER['hold'], target=COUNTER['target'], label=COUNTER['label']),
              texts=[dict(a=round(cred_t0, 3), b=round(cred_t1, 3), text=CREDITS['text'])],
              fades=fades, band=dict(h=360, alpha=0.8))
    json.dump(tl, open(f'{pdir}/timeline.json', 'w'), ensure_ascii=False, indent=1)
    log(f'prévia pronta ({total / FPS:.1f} s): {pdir}/timeline.json  ->  http://127.0.0.1:8765/?v={pdir}/timeline.json')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', help='arquivo final (obrigatório sem --preview)')
    ap.add_argument('--range', nargs=2, type=float, metavar=('T0', 'T1'), help='só este trecho (tempo final, s)')
    ap.add_argument('--preview', action='store_true',
                    help='NÃO renderiza: gera work/mc01/preview/{proxy.mp4,timeline.json} em segundos para ver no estúdio de revisão')
    a = ap.parse_args()
    if not a.preview and not a.out: ap.error('--out é obrigatório sem --preview')
    W = json.load(open(WORDS)); voz = load_voz()
    segs, total = build_edl(W, voz)
    dur = total / FPS
    log(f'EDL: {len(segs)} trechos, {dur:.1f} s ({int(dur // 60)}:{int(dur % 60):02d})')
    for s in segs:
        log(f"  {s['kind']:5} bruto {s['src']:7.2f}-{s['src'] + s['n'] / FPS:7.2f}  final {s['out'] / FPS:6.2f}-{(s['out'] + s['n']) / FPS:6.2f}")
    caps = build_captions(W, segs)
    json.dump(dict(segs=segs, captions=caps, duration=dur), open('work/mc01/edl_final.json', 'w'), ensure_ascii=False, indent=1)
    audio = 'work/mc01/audio_final.wav'
    if a.preview or not a.range or not os.path.exists(audio):
        build_audio(segs, total, voz, audio)

    # camadas ---------------------------------------------------------------------------------
    fcap = font(FONT_B, 66)
    cap_cache = {}
    zooms = []
    for z0, z1 in ZOOMS:                       # começo e fim do zoom colados nos limites das legendas (a legenda não troca de lugar no meio)
        a0_, a1_ = src2edit(segs, z0, 'next'), src2edit(segs, z1, 'prev')
        s0, s1 = a0_, a1_
        for cp in caps:
            if cp['a'] < s0 < cp['b']: a0_ = cp['a'] - .05
            if cp['a'] < s1 < cp['b']: a1_ = cp['b'] + .05
        zooms.append((a0_, a1_))
    band = Image.linear_gradient('L').rotate(180).resize((OW, 360))   # degradê preto 0..~60% no topo, para a legenda sobre o chat
    band = band.point(lambda v: int(v * 0.8))
    black = Image.new('RGB', (OW, 360), (0, 0, 0))
    log('zooms (tempo final):', [(round(x, 1), round(y, 1)) for x, y in zooms])
    stickers = []
    for st in STICKERS:
        t0 = src2edit(segs, W[st['word']]['s'] + OFF - 0.05)
        im = Image.open(st['file']).convert('RGBA')
        r = st['w'] / im.width; im = im.resize((st['w'], int(im.height * r)), Image.LANCZOS)
        if st.get('rounded'):
            m = Image.new('L', im.size, 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, im.width - 1, im.height - 1], 36, fill=255)
            im.putalpha(m)
        stickers.append((t0, t0 + st['hold'], im))
    ctr_t0 = src2edit(segs, W[COUNTER['word']]['s'] + OFF - 0.15)
    cred_t0 = src2edit(segs, W[CREDITS['word']]['s'] + OFF)
    cred_t1 = src2edit(segs, W[CREDITS['until_word']]['e'] + OFF, 'prev')
    cred_img = text_img(CREDITS['text'], font(FONT_B, 54), stroke=7)
    fk, fl = font(FONT_K, 170), font(FONT_B, 60)
    lab_img = text_img(COUNTER['label'], fl, stroke=7)

    def zoom_e(t):
        e = 0.0
        for z0, z1 in zooms:
            e = max(e, min(smooth((t - z0) / ZOOM_RAMP), smooth((z1 - t) / ZOOM_RAMP)))
        return e

    if a.preview:
        write_preview(segs, total, caps, zooms, zoom_e, audio, ctr_t0, cred_t0, cred_t1,
                      [(t0, t1, st) for (t0, t1, _), st in zip(stickers, STICKERS)])
        return

    f0 = round(a.range[0] * FPS) if a.range else 0
    f1 = min(total, round(a.range[1] * FPS)) if a.range else total
    os.makedirs(os.path.dirname(a.out) or '.', exist_ok=True)
    enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{OW}x{OH}', '-r', f'{FPS}', '-i', '-',
                            '-ss', f'{f0 / FPS:.4f}', '-t', f'{(f1 - f0) / FPS:.4f}', '-i', audio,
                            '-map', '0:v', '-map', '1:a', '-c:v', 'libx264', '-preset', 'medium', '-crf', '17', '-pix_fmt', 'yuv420p',
                            '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', a.out], stdin=subprocess.PIPE)
    full = (0, 0, 1280, 720)
    done, last = 0, None
    for s in segs:
        g0, g1 = max(f0, s['out']), min(f1, s['out'] + s['n'])
        if g0 >= g1: continue
        skip = g0 - s['out']
        dec = subprocess.Popen(['ffmpeg', '-v', 'error', '-ss', f"{s['src'] + skip / FPS:.4f}", '-i', SRC, '-frames:v', str(g1 - g0),
                                '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '1280x720', '-'], stdout=subprocess.PIPE)
        for fi in range(g0, g1):
            buf = dec.stdout.read(1280 * 720 * 3)
            if len(buf) < 1280 * 720 * 3:
                buf = last or bytes(1280 * 720 * 3)
            last = buf
            t = fi / FPS
            im = Image.frombuffer('RGB', (1280, 720), buf, 'raw', 'RGB', 0, 1)
            e = zoom_e(t) if s['kind'] == 'voice' else 0.0
            box = tuple(full[i] + e * (ZOOM_BOX[i] - full[i]) for i in range(4))
            fr = im.resize((OW, OH), Image.LANCZOS, box=box)
            fr = ImageEnhance.Color(ImageEnhance.Contrast(fr).enhance(1.04)).enhance(1.08)
            fr = fr.filter(ImageFilter.UnsharpMask(radius=1.6, percent=60, threshold=2))
            if s['kind'] == 'voice':
                ez = zoom_e(t)
                if ez > 0.01:
                    fr.paste(black, (0, 0), band.point(lambda v, ez=ez: int(v * ez)))
                # legenda: embaixo; no topo enquanto o zoom está no chat
                for cp in caps:
                    if cp['a'] <= t <= cp['b']:
                        al, sc = pop(t, cp['a'], cp['b'], .08, .08)
                        key = cp['text']
                        if key not in cap_cache: cap_cache[key] = text_img(key, fcap)
                        top = zoom_e((cp['a'] + cp['b']) / 2) > 0.5
                        paste_c(fr, cap_cache[key], OW / 2, 125 if top else 895, 1.0, sc)
                        break
                for t0, t1, img in stickers:
                    al, sc = pop(t, t0, t1, .22, .3)
                    if al > 0: paste_c(fr, img, OW / 2, 190, al, sc)
                if ctr_t0 <= t <= ctr_t0 + COUNTER['hold']:
                    al, sc = pop(t, ctr_t0, ctr_t0 + COUNTER['hold'], .2, .3)
                    v = int(COUNTER['target'] * (1 - (1 - min(1, (t - ctr_t0) / 1.1)) ** 3))
                    paste_c(fr, text_img(str(v), fk, stroke=10), OW / 2, 150, al, sc)
                    paste_c(fr, lab_img, OW / 2, 300, al, sc)
                if cred_t0 <= t <= cred_t1:
                    al, sc = pop(t, cred_t0, cred_t1, .25, .3)
                    paste_c(fr, cred_img, OW / 2, 105, al, sc)
                    d = ImageDraw.Draw(fr); cx, cy = OW / 2, 175 + 6 * math.sin((t - cred_t0) * 6)
                    if al > .9: d.polygon([(cx - 28, cy), (cx + 28, cy), (cx, cy + 34)], fill=(255, 255, 255), outline=(0, 0, 0))
            # fades: saída da abertura, entrada do 1º trecho de voz, entrada e saída do encerramento
            k = fi - s['out']; rem = s['out'] + s['n'] - 1 - fi
            f = 1.0
            if s['kind'] == 'intro': f = min(1, rem / (0.5 * FPS))
            elif s['kind'] == 'voice' and s['first'] == KEEP[0][0]: f = min(1, k / (0.25 * FPS))
            elif s['kind'] == 'outro': f = min(1, k / (0.25 * FPS), rem / (0.8 * FPS))
            if f < 1.0: fr = Image.eval(fr, lambda v, f=f: int(v * f))
            enc.stdin.write(fr.tobytes())
            done += 1
            if done % 300 == 0: log(f'  {done}/{f1 - f0} quadros')
        dec.stdout.close(); dec.wait()
    enc.stdin.close(); enc.wait()
    log('pronto:', a.out)


if __name__ == '__main__':
    main()
