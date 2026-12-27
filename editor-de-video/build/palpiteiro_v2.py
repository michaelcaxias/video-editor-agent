#!/usr/bin/env python3
"""Palpiteiro v2: Short 9:16 "Bolão do The Game Awards" no estilo da referência DgDaMhoB09k (fundo de papel com grade, cartões
animados em mola, selos, contador, faixa diagonal entre cenas, mascote, legenda em pílula com palavra-chave em caixa azul).

Rode da pasta editor-de-video:  python3 build/palpiteiro_v2.py   ->  video_palpiteiro_v2/  (projeto HyperFrames)
  (cd video_palpiteiro_v2 && node ../../.claude/skills/hyperframes/scripts/plugin-cli.mjs check --json) > work/palp_check.out
Fonte das telas: work/palpiteiro_shorts/ui/*.png (pedaços reais da UI mobile do site, capturados 390 px @3x).
Voz: work/palpiteiro_shorts/audio/narration.wav + narration.words.json (ElevenLabs, voz clonada do usuário).
"""
import json, math, os, shutil, wave
import numpy as np
from PIL import Image, ImageFilter

PROJ = 'video_palpiteiro_v2'
UI = 'work/palpiteiro_shorts/ui'
AUD = 'work/palpiteiro_shorts/audio'
W = json.load(open(f'{AUD}/narration.words.json'))
for i, w in enumerate(W): w['i'] = i
OLDW = json.load(open(f'{AUD}/narration_v1.words.json'))      # tempos em que a animação foi desenhada (narração v1)
_OLD = [0.0] + [w['s'] for w in OLDW]
_NEW = [0.0] + [w['s'] for w in W]
def TM(t):
    """Tempo da narração v1 -> tempo da narração atual (interpolação linear entre as palavras)."""
    if t >= _OLD[-1]: return t - _OLD[-1] + _NEW[-1]
    return float(np.interp(t, _OLD, _NEW))
DUR = round(W[-1]['e'] + 0.25, 2)
PURPLE, BLUE, PINK, GREEN, RED, INK, PAPER = '#7C5CE0', '#3454F4', '#F2559B', '#1FA971', '#E5383B', '#161412', '#F4EFE6'

# cenas: (id, início, duração) amarradas às palavras da narração
_SC = [('s1', 0.0), ('s2', 6.45), ('s3', 10.0), ('s4', 15.0), ('s5', 21.75), ('s6', 27.0), ('s7', 29.5)]
SCENES = [(sid, TM(a), (TM(_SC[k + 1][1]) if k + 1 < len(_SC) else DUR) - TM(a)) for k, (sid, a) in enumerate(_SC)]
SLASH_AT = [TM(t) for t in (6.45, 10.0, 15.0, 21.75, 27.0, 29.5)]
HOPS = [TM(t) for t in (0.05, 5.96, 6.94, 9.0, 11.2, 14.3, 16.7, 17.6, 21.9, 24.7, 29.2, 30.4)]   # a mascote pula nos momentos-chave
KEY = {4, 17, 21, 27, 28, 29, 30, 46, 48, 58, 84, 88, 89, 99, 101}               # palavras-chave (caixa azul na legenda)
FIXW = {}                                                                        # grafias da legenda (índice -> texto)


# ------------------------------------------------------------------ assets
def prep_assets():
    for d in ('compositions', 'assets/ui', 'assets/fonts'):
        os.makedirs(f'{PROJ}/{d}', exist_ok=True)
    for f in ('hyperframes.json', 'package.json'):
        shutil.copy(f'build/hf-template/{f}', f'{PROJ}/{f}')
    json.dump(dict(id='palpiteiro_v2', name='palpiteiro_v2', createdAt='2026-11-22T23:55:00.000Z'), open(f'{PROJ}/meta.json', 'w'))
    shutil.copy(f'{AUD}/narration.wav', f'{PROJ}/assets/narration.wav')
    for n in ('ev_tga_card', 'nom_gta', 'nom_first_light', 'nom_control'):
        im = Image.open(f'{UI}/{n}.png').convert('RGB')
        im.save(f'{PROJ}/assets/ui/{n}.png')
    # painel "Quem já está" em fatias (para entrar linha a linha); nomes de outras pessoas em mosaico
    p = Image.open(f'{UI}/live_who_rpg.png').convert('RGB')
    cuts = [('hdr', 0, 205), ('r1', 205, 350), ('r2', 350, 490), ('r3', 490, 640), ('r4', 640, 775), ('ftr', 775, 1023)]
    for name, a, b in cuts:
        s = p.crop((0, a, p.width, b))
        if name in ('r1', 'r2', 'r4'):
            box = (95, 25, 600, 100)
            reg = s.crop(box).resize((24, 8), Image.BILINEAR).resize((box[2] - box[0], box[3] - box[1]), Image.NEAREST)
            s.paste(reg, box[:2])
        s.save(f'{PROJ}/assets/ui/panel_{name}.png')
    return {n: (b - a) for n, a, b in cuts}


# ------------------------------------------------------------------ sons discretos
SR = 48000
rng = np.random.default_rng(7)
def _env(n, a, d):
    t = np.arange(n) / SR; return np.minimum(t / a, 1) * np.exp(-t / d)
def _whoosh():
    n = int(.45 * SR); x = rng.standard_normal(n); y = np.zeros(n)
    for k in range(1, n): y[k] = y[k - 1] + (.02 + .16 * math.sin(math.pi * k / n)) * (x[k] - y[k - 1])
    y *= np.sin(math.pi * np.arange(n) / n) ** 2; return y / np.abs(y).max() * 0.05
def _pop():
    n = int(.1 * SR); t = np.arange(n) / SR
    return np.sin(2 * math.pi * np.cumsum(480 - 1200 * t) / SR) * _env(n, .003, .028) * 0.04
def _tick():
    n = int(.03 * SR); t = np.arange(n) / SR; return np.sin(2 * math.pi * 1900 * t) * _env(n, .001, .007) * 0.03
def _ding():
    n = int(.6 * SR); t = np.arange(n) / SR
    return (np.sin(2 * math.pi * 1318 * t) + .3 * np.sin(2 * math.pi * 2636 * t)) * _env(n, .004, .16) * 0.035
def _thud():
    n = int(.22 * SR); t = np.arange(n) / SR
    return np.sin(2 * math.pi * np.cumsum(150 - 330 * t) / SR) * _env(n, .002, .06) * 0.06

def write_sfx(events):
    snd = dict(whoosh=_whoosh(), pop=_pop(), tick=_tick(), ding=_ding(), thud=_thud())
    out = np.zeros(int((DUR + 1) * SR))
    for t, kind in events:
        if t < 0: continue
        s = snd[kind]; i = int(t * SR); out[i:i + len(s)] += s[:len(out) - i]
    with wave.open(f'{PROJ}/assets/sfx.wav', 'wb') as f:
        f.setnchannels(1); f.setsampwidth(2); f.setframerate(SR); f.writeframes((np.clip(out, -.9, .9) * 32767).astype(np.int16).tobytes())


# ------------------------------------------------------------------ peças reutilizáveis
HEART = ('<svg viewBox="0 0 24 24" width="{w}" height="{w}"><path fill="{c}" d="M12 21s-7.5-4.6-9.6-9.2C.9 8.4 2.6 4.8 6.1 4.5c2-.2 3.9.8 5.9 3 2-2.2 3.9-3.2 5.9-3 3.5.3 5.2 3.9 3.7 7.3C19.5 16.4 12 21 12 21z"/></svg>')
FINGER = ('<div class="finger" id="{id}" style="left:{x}px;top:{y}px"><div class="ring" id="{id}r"></div><div class="dot"></div></div>')

BASE_CSS = f"""
#root {{ position:absolute; inset:0; font-family:'Inter',sans-serif; color:{INK}; }}
.abs {{ position:absolute; }}
.card {{ position:absolute; border-radius:26px; box-shadow:0 22px 50px rgba(30,20,60,.30), 0 2px 0 rgba(255,255,255,.4) inset; overflow:hidden; background:#19133a; }}
.card img {{ display:block; width:100%; height:100%; }}
.stamp {{ position:absolute; border:10px solid; border-radius:18px; padding:6px 34px 10px; font-family:'Archivo Black','Inter',sans-serif; text-transform:uppercase;
  letter-spacing:3px; white-space:nowrap; background:rgba(255,255,255,.55); }}
.pill {{ position:absolute; border-radius:999px; color:#fff; font-weight:900; text-align:center; white-space:nowrap; box-shadow:0 14px 30px rgba(0,0,0,.22); }}
.av {{ position:absolute; border-radius:50%; color:#fff; font-weight:900; text-align:center; box-shadow:0 12px 26px rgba(0,0,0,.25); border:6px solid #fff; }}
.finger {{ position:absolute; width:0; height:0; z-index:20; }}
.finger .dot {{ position:absolute; left:-30px; top:-30px; width:60px; height:60px; border-radius:50%; background:rgba(22,20,18,.55); border:4px solid #fff; box-shadow:0 8px 20px rgba(0,0,0,.35); }}
.finger .ring {{ position:absolute; left:-46px; top:-46px; width:92px; height:92px; border-radius:50%; border:6px solid {BLUE}; opacity:0; }}
.chip {{ position:absolute; width:190px; height:64px; border-radius:18px; font-weight:900; font-size:34px; line-height:64px; text-align:center; color:{INK};
  box-shadow:0 8px 18px rgba(30,20,60,.18); }}
"""

JS_HEAD = """
const tl = gsap.timeline({ paused: true });
const S = %(S).3f;
const OLD = %(OLD)s, NEW = %(NEW)s;
const TM = (t) => { if (t >= OLD[OLD.length - 1]) return t - OLD[OLD.length - 1] + NEW[NEW.length - 1];
  let i = 0; while (OLD[i + 1] < t) i++; return NEW[i] + (t - OLD[i]) * (NEW[i + 1] - NEW[i]) / (OLD[i + 1] - OLD[i]); };
const at = (t) => Math.max(0, TM(t) - S);
const pop = (sel, t, o = {}) => tl.fromTo(sel, { opacity: 0, y: o.y === undefined ? 56 : o.y, scale: o.s || .86, rotation: o.r0 || 0 },
  { opacity: 1, y: 0, scale: 1, rotation: o.r || 0, duration: o.d || .5, ease: o.e || "back.out(1.7)" }, at(t));
const slam = (sel, t, r) => tl.fromTo(sel, { opacity: 0, scale: 2.4, rotation: r - 14 }, { opacity: 1, scale: 1, rotation: r, duration: .26, ease: "power4.in" }, at(t));
const tap = (id, t, x, y) => { tl.set('#' + id + 'r', { scale: .5, opacity: 1 }, at(t)); tl.to('#' + id + 'r', { scale: 1.5, opacity: 0, duration: .5, ease: "power2.out" }, at(t));
  tl.to('#' + id + ' .dot', { scale: .8, duration: .09, yoyo: true, repeat: 1, ease: "power2.out" }, at(t) - .02); };
"""


def scene_file(sid, S, dur, body, js):
    open(f'{PROJ}/compositions/{sid}.html', 'w').write(f'''<template>
<style>
{BASE_CSS}
</style>
<div id="root" data-composition-id="{sid}" data-width="1080" data-height="1920">
{body}
</div>
<script>
{JS_HEAD % dict(S=S, OLD=json.dumps([round(x, 3) for x in _OLD]), NEW=json.dumps([round(x, 3) for x in _NEW]))}
{js}
window.__timelines["{sid}"] = tl;
</script>
</template>
''')


# ------------------------------------------------------------------ cenas
def s1(S, dur):
    sheet_rows = ''.join(
        f'<div class="abs" style="left:{18 + c * 66}px;top:{74 + r * 38}px;width:60px;height:32px;background:{"#E4F5EC" if (r + c) % 2 else "#fff"};border:2px solid #CFE3D8;'
        f'"></div>'
        for r in range(7) for c in range(6))
    body = f'''
<div class="card" id="s1c" style="left:350px;top:290px;width:380px;height:808px"><img src="assets/ui/ev_tga_card.png"></div>
<svg class="abs" id="s1l" style="left:0;top:0" width="1080" height="1200">
 <g stroke="{PURPLE}" stroke-width="5" stroke-linecap="round" opacity=".55">
  <line x1="490" y1="640" x2="700" y2="440"/><line x1="490" y1="690" x2="700" y2="690"/><line x1="490" y1="740" x2="700" y2="940"/></g></svg>
<div class="av" id="s1a1" style="left:690px;top:380px;width:120px;height:120px;line-height:108px;font-size:56px;background:{PURPLE}">M</div>
<div class="av" id="s1a2" style="left:690px;top:630px;width:120px;height:120px;line-height:108px;font-size:56px;background:{PINK}">C</div>
<div class="av" id="s1a3" style="left:690px;top:880px;width:120px;height:120px;line-height:108px;font-size:56px;background:{GREEN}">B</div>
<div class="card" id="s1sh" style="left:520px;top:470px;width:440px;height:370px;background:#fff;border:3px solid #CFE3D8">
  <div class="abs" style="left:0;top:0;width:440px;height:56px;background:{GREEN};color:#fff;font:900 32px/56px Inter;padding-left:20px">planilha.xlsx</div>{sheet_rows}</div>
<div class="stamp" id="s1st" style="left:520px;top:560px;color:{RED};border-color:{RED};font-size:62px">sem planilha</div>
'''
    js = f'''
pop("#s1c", .05, {{ y: 120, s: .8, r0: -6, r: -2 }});
tl.to("#s1c", {{ x: -240, duration: .55, ease: "power3.inOut" }}, at(3.35));
tl.from("#s1l", {{ opacity: 0, duration: .4 }}, at(3.6));
pop("#s1a1", 3.7, {{ y: 30, s: .3 }}); pop("#s1a2", 3.95, {{ y: 30, s: .3 }}); pop("#s1a3", 4.2, {{ y: 30, s: .3 }});
tl.to(["#s1a1", "#s1a2", "#s1a3", "#s1l"], {{ opacity: 0, scale: .6, duration: .25, ease: "power2.in" }}, at(4.85));
tl.fromTo("#s1sh", {{ opacity: 0, x: 600, rotation: 8 }}, {{ opacity: 1, x: 0, rotation: 2, duration: .5, ease: "back.out(1.4)" }}, at(5.0));
tl.to("#s1sh", {{ x: 10, duration: .06, yoyo: true, repeat: 5, ease: "none" }}, at(5.46));
slam("#s1st", 5.9, -9);
tl.to("#s1sh", {{ y: 900, rotation: 22, opacity: 0, duration: .4, ease: "power2.in" }}, at(6.1));
'''
    scene_file('s1', S, dur, body, js)


def s2(S, dur):
    chips = ''
    cols = ['#EAD8FF', '#D5F2E3', '#FFF1B8', '#FFD9E6', '#D4E5FF', '#FFE2C7']
    for k in range(23):
        r, c = divmod(k, 4)
        chips += f'<div class="chip" id="s2c{k}" style="left:{110 + c * 220}px;top:{665 + r * 70}px;background:{cols[(r + c) % 6]}">{k + 1}</div>'
    body = f'''
<div class="abs" id="s2tag" data-layout-allow-overlap style="left:290px;top:430px;width:500px;height:250px;background:#fff;border-radius:34px;box-shadow:0 22px 50px rgba(30,20,60,.25);
  font:900 150px/250px Inter;text-align:center;color:{INK}">R$ 0</div>
<div class="stamp" id="s2st" data-layout-allow-overlap style="left:215px;top:600px;color:{GREEN};border-color:{GREEN};font-size:104px;background:rgba(255,255,255,.95)">de graça</div>
<div class="abs" id="s2n" style="left:0;top:300px;width:1080px;text-align:center;font:900 250px/1 Inter">0</div>
<div class="abs" id="s2l" style="left:0;top:560px;width:1080px;text-align:center;font:900 60px/1 Inter"><span style="background:{PURPLE};color:#fff;padding:6px 26px 10px;border-radius:16px">categorias</span></div>
<div class="pill" id="s2ok" style="left:690px;top:300px;width:250px;height:64px;line-height:64px;font-size:30px;background:{GREEN}">● NO AR</div>
{chips}
'''
    js = f'''
pop("#s2tag", 6.6, {{ y: 40, r0: -4, r: -3 }});
slam("#s2st", 6.94, 6);
tl.to(["#s2tag", "#s2st"], {{ opacity: 0, y: -80, scale: .85, duration: .3, ease: "power2.in" }}, at(8.02));
tl.set(["#s2n", "#s2l"], {{ opacity: 0 }}, 0);
tl.fromTo("#s2n", {{ opacity: 0, y: 60, scale: .8 }}, {{ opacity: 1, y: 0, scale: 1, duration: .4, ease: "back.out(1.6)" }}, at(8.1));
tl.fromTo("#s2l", {{ opacity: 0, y: 30 }}, {{ opacity: 1, y: 0, duration: .4, ease: "power2.out" }}, at(8.5));
const cnt = {{ v: 0 }};
tl.to(cnt, {{ v: 23, duration: .85, ease: "power2.out", onUpdate: () => {{ document.getElementById("s2n").textContent = Math.round(cnt.v); }} }}, at(8.14));
for (let k = 0; k < 23; k++) tl.fromTo("#s2c" + k, {{ opacity: 0, y: 40, scale: .6 }}, {{ opacity: 1, y: 0, scale: 1, duration: .32, ease: "back.out(1.8)" }}, at(8.3 + k * .045));
tl.to([...Array(23).keys()].map((k) => "#s2c" + k), {{ background: "{GREEN}", color: "#fff", duration: .3, stagger: .015 }}, at(9.5));
pop("#s2ok", 9.55, {{ y: 20, s: .4 }});
'''
    scene_file('s2', S, dur, body, js)


def s3(S, dur):
    CR = 1335 / 810; hx, hy, hr = 350 + 0.885 * 380, 300 + 0.895 * 380 * CR, 23
    body = f'''
<div class="card" id="s3c" style="left:350px;top:300px;width:380px;height:626px"><img src="assets/ui/nom_gta.png"></div>
<div class="abs" id="s3sel" style="left:342px;top:292px;width:396px;height:642px;border:8px solid {BLUE};border-radius:34px"></div>
<div class="pill" id="s3chk" style="left:362px;top:318px;width:300px;height:58px;line-height:58px;font-size:27px;background:{BLUE}">✓ SEU PALPITE</div>
<div class="abs" id="s3h" style="left:{hx - hr - 4}px;top:{hy - hr - 4}px;width:{2 * hr + 8}px;height:{2 * hr + 8}px;border-radius:50%;background:{PINK};display:flex;align-items:center;justify-content:center">{HEART.format(w=34, c='#fff')}</div>
<div class="pill" id="s3p1" style="left:560px;top:380px;width:400px;height:110px;background:{BLUE}"><div style="font-size:56px;line-height:110px">RAZÃO</div></div>
<div class="pill" id="s3p2" style="left:560px;top:560px;width:400px;height:110px;background:{PINK}"><div style="font-size:56px;line-height:110px">♥ CORAÇÃO</div></div>
{FINGER.format(id='s3f', x=540, y=613)}
'''
    js = f'''
tl.set(["#s3sel", "#s3chk", "#s3h", "#s3f"], {{ opacity: 0 }}, 0);
pop("#s3c", 10.14, {{ y: 90, s: .85 }});
tl.fromTo("#s3f", {{ opacity: 0, y: 160, x: 40 }}, {{ opacity: 1, y: 0, x: 0, duration: .45, ease: "power2.out" }}, at(10.6));
tap("s3f", 11.0, 540, 780);
tl.fromTo("#s3sel", {{ opacity: 0, scale: 1.08 }}, {{ opacity: 1, scale: 1, duration: .25, ease: "back.out(2)" }}, at(11.03));
pop("#s3chk", 11.15, {{ y: 14, s: .5 }});
tl.to("#s3f", {{ opacity: 0, y: 80, duration: .3 }}, at(11.7));
tl.to(["#s3c", "#s3sel", "#s3chk", "#s3h"], {{ x: -240, duration: .55, ease: "power3.inOut" }}, at(12.3));
pop("#s3p1", 13.84, {{ y: 30, s: .6, r0: 3, r: 0 }});
tl.fromTo("#s3h", {{ opacity: 0, scale: .2 }}, {{ opacity: 1, scale: 1, duration: .5, ease: "elastic.out(1, .5)" }}, at(14.26));
pop("#s3p2", 14.26, {{ y: 30, s: .6, r0: -3, r: 0 }});
'''
    scene_file('s3', S, dur, body, js)


def s4(S, dur):
    xs = [80, 395, 710]; cy = 320; cw, ch = 290, 478
    imgs = ['nom_first_light', 'nom_control', 'nom_gta']
    cards = ''.join(f'<div class="card" id="s4c{k}" style="left:{xs[k]}px;top:{cy}px;width:{cw}px;height:{ch}px"><img src="assets/ui/{imgs[k]}.png"></div>' for k in range(3))
    hx, hy = xs[1] + 0.885 * cw, cy + 0.895 * ch
    body = f'''{cards}
<div class="abs" id="s4sel" style="left:{xs[2] - 8}px;top:{cy - 8}px;width:{cw + 16}px;height:{ch + 16}px;border:8px solid {BLUE};border-radius:34px"></div>
<div class="pill" id="s4chk" style="left:{xs[2] + 6}px;top:{cy + 10}px;width:90px;height:90px;line-height:84px;font-size:56px;background:{BLUE}">✓</div>
<div class="abs" id="s4h" style="left:{hx - 22}px;top:{hy - 22}px;width:44px;height:44px;border-radius:50%;background:{PINK};display:flex;align-items:center;justify-content:center">{HEART.format(w=26, c='#fff')}</div>
{''.join(f'<div class="abs hh" id="s4b{k}" style="left:{hx - 14}px;top:{hy - 14}px;width:28px;height:28px">{HEART.format(w=28, c=PINK)}</div>' for k in range(6))}
<div class="card" id="s4tip" style="left:110px;top:890px;width:720px;height:210px;background:#171236;border:3px solid {PURPLE};border-radius:28px">
  <div class="abs" style="left:34px;top:26px;font:700 40px/1 Inter;color:#fff;display:flex;align-items:center;gap:16px">
    <span class="av" style="position:static;width:58px;height:58px;line-height:50px;font-size:30px;background:{PURPLE};border-width:3px">M</span>
    <span class="av" style="position:static;width:58px;height:58px;line-height:50px;font-size:30px;background:{PINK};border-width:3px;margin-left:-26px">C</span>Palpitaram: Michael, Caio</div>
  <div class="abs" style="left:34px;top:118px;font:700 40px/1 Inter;color:{PINK};display:flex;align-items:center;gap:16px">
    <span class="av" style="position:static;width:58px;height:58px;line-height:50px;font-size:30px;background:{GREEN};border-width:3px">B</span>♥ Torciam: Bia</div></div>
{FINGER.format(id='s4f', x=855, y=559)}
'''
    js = f'''
tl.set(["#s4sel", "#s4chk", "#s4h", "#s4f", "#s4tip", ".hh"], {{ opacity: 0 }}, 0);
[0, 1, 2].forEach((k) => pop("#s4c" + k, 15.19 + k * .14, {{ y: 110, s: .85 }}));
tl.fromTo("#s4f", {{ opacity: 0, x: 120, y: 260 }}, {{ opacity: 1, x: 0, y: 0, duration: .5, ease: "power2.out" }}, at(16.1));
tap("s4f", 16.64, 826, 560);
tl.fromTo("#s4sel", {{ opacity: 0, scale: 1.1 }}, {{ opacity: 1, scale: 1, duration: .25, ease: "back.out(2)" }}, at(16.66));
tl.fromTo("#s4chk", {{ opacity: 0, scale: .2 }}, {{ opacity: 1, scale: 1, duration: .4, ease: "back.out(2.4)" }}, at(16.75));
tl.to(["#s4c0", "#s4c1"], {{ opacity: .55, duration: .3 }}, at(16.8));
tl.to("#s4f", {{ x: -203, y: 189, duration: .5, ease: "power2.inOut" }}, at(17.05));
tl.to("#s4c1", {{ opacity: 1, duration: .25 }}, at(17.5));
tap("s4f", 17.57, 653, 755);
tl.fromTo("#s4h", {{ opacity: 0, scale: .2 }}, {{ opacity: 1, scale: 1, duration: .5, ease: "elastic.out(1, .45)" }}, at(17.6));
for (let k = 0; k < 6; k++) {{
  const a = -90 + (k - 2.5) * 28;
  tl.fromTo("#s4b" + k, {{ opacity: 1, x: 0, y: 0, scale: .6 }}, {{ opacity: 0, x: Math.cos(a * Math.PI / 180) * 110, y: Math.sin(a * Math.PI / 180) * 150, scale: 1.2, duration: .75, ease: "power2.out" }}, at(17.62 + k * .02));
}}
tl.to("#s4f", {{ opacity: 0, duration: .25 }}, at(18.3));
tl.to(["#s4c0", "#s4c1"], {{ opacity: 1, duration: .3 }}, at(19.4));
tl.fromTo("#s4tip", {{ opacity: 0, y: 70, scale: .94 }}, {{ opacity: 1, y: 0, scale: 1, duration: .5, ease: "back.out(1.5)" }}, at(19.8));
'''
    scene_file('s4', S, dur, body, js)


def s5(S, dur, hh):
    k = 600 / 798.0
    names = ['hdr', 'r1', 'r2', 'r3', 'r4', 'ftr']
    y = 0; rows = ''
    for n in names:
        h = hh[n] * k
        rows += f'<img id="s5{n}" class="abs" src="assets/ui/panel_{n}.png" style="left:0;top:{y:.1f}px;width:600px;height:{h:.1f}px">'
        y += h
    body = f'''
<div class="pill" id="s5live" style="left:340px;top:290px;width:400px;height:70px;line-height:70px;font-size:36px;background:{RED}">
  <span id="s5dot" style="display:inline-block;width:20px;height:20px;border-radius:50%;background:#fff;margin-right:14px"></span>SALA AO VIVO</div>
<div class="card" id="s5p" style="left:200px;top:392px;width:600px;height:{y:.1f}px;background:#191337">{rows}</div>
<svg class="abs" id="s5sp" style="left:700px;top:452px" width="56" height="56" viewBox="0 0 24 24"><path fill="none" stroke="#9d8cf0" stroke-width="2.4" stroke-linecap="round" d="M20 12a8 8 0 1 1-2.6-5.9M20 4v5h-5"/></svg>
'''
    js = f'''
tl.set(["#s5r1", "#s5r2", "#s5r3", "#s5r4", "#s5ftr", "#s5sp"], {{ opacity: 0 }}, 0);
pop("#s5live", 21.9, {{ y: -30, s: .6 }});
tl.to("#s5dot", {{ opacity: .25, duration: .5, yoyo: true, repeat: 8, ease: "sine.inOut" }}, at(22.2));
pop("#s5p", 22.3, {{ y: 90, s: .9 }});
tl.to("#s5sp", {{ opacity: 1, duration: .2 }}, at(24.5));
tl.to("#s5sp", {{ rotation: 720, duration: 2.2, ease: "power1.inOut", transformOrigin: "50% 50%" }}, at(24.5));
["r1", "r2", "r3", "r4"].forEach((r, i) => tl.fromTo("#s5" + r, {{ opacity: 0, x: -70 }}, {{ opacity: 1, x: 0, duration: .4, ease: "back.out(1.5)" }}, at(24.64 + i * .22)));
tl.fromTo("#s5ftr", {{ opacity: 0 }}, {{ opacity: 1, duration: .4 }}, at(25.6));
tl.to("#s5r3", {{ scale: 1.05, duration: .22, yoyo: true, repeat: 1, ease: "power2.out", transformOrigin: "50% 50%" }}, at(26.19));
'''
    scene_file('s5', S, dur, body, js)


def s6(S, dur):
    def bub(i, side, txt, top):
        left = 40 if side == 'l' else 340
        bg = '#ECE8F6' if side == 'l' else BLUE
        col = INK if side == 'l' else '#fff'
        return (f'<div class="abs" id="s6b{i}" style="left:{left}px;top:{top}px;max-width:440px;background:{bg};color:{col};font:800 42px/1.2 Inter;'
                f'padding:22px 32px;border-radius:30px">{txt}</div>')
    body = f'''
<div class="card" id="s6c" style="left:130px;top:330px;width:820px;height:640px;background:#fff">
  <div class="abs" style="left:0;top:0;width:820px;height:96px;background:{PURPLE};color:#fff;font:900 38px/96px Inter;padding-left:34px">Grupo dos amigos</div>
  {bub(1, 'l', 'quem tá na frente?', 130)}{bub(2, 'r', 'eu!!', 270)}{bub(3, 'l', 'mentira, eu!', 400)}{bub(4, 'r', 'não, EU!', 530)}</div>
<div class="stamp" id="s6st" data-layout-allow-overlap style="left:230px;top:560px;color:{GREEN};border-color:{GREEN};font-size:66px;background:rgba(255,255,255,.85)">briga resolvida</div>
'''
    js = f'''
pop("#s6c", 27.05, {{ y: 90, s: .9 }});
pop("#s6b1", 27.3, {{ y: 30, s: .7 }}); pop("#s6b2", 27.7, {{ y: 30, s: .7 }}); pop("#s6b3", 28.05, {{ y: 30, s: .7 }}); pop("#s6b4", 28.4, {{ y: 30, s: .7 }});
tl.to("#s6b3", {{ x: 8, duration: .05, yoyo: true, repeat: 5 }}, at(28.1)); tl.to("#s6b4", {{ x: -8, duration: .05, yoyo: true, repeat: 5 }}, at(28.45));
tl.to("#s6c", {{ opacity: .35, scale: .95, duration: .3 }}, at(28.9));
slam("#s6st", 29.16, -8);
'''
    scene_file('s6', S, dur, body, js)


def s7(S, dur):
    body = f'''
<div class="card" id="s7c" style="left:110px;top:380px;width:860px;height:380px;background:#fff">
  <div class="abs" style="left:40px;top:30px;font:900 44px/1 Inter;color:{INK}">Comentários</div>
  <div class="av" style="position:absolute;left:40px;top:150px;width:110px;height:110px;line-height:98px;font-size:52px;background:{PURPLE}">M</div>
  <div class="abs" style="left:176px;top:150px;width:520px;height:110px;border-radius:55px;background:#F0EDF7;font:900 72px/110px Inter;padding-left:44px;color:{BLUE}">
    <span id="s7t">T</span><span id="s7g">G</span><span id="s7a">A</span><span id="s7ca" style="color:{PURPLE}">|</span></div>
  <div class="abs" id="s7send" style="left:724px;top:150px;width:110px;height:110px;border-radius:50%;background:{BLUE};color:#fff;font:900 56px/108px Inter;text-align:center">➤</div></div>
<div class="abs" id="s7dm" style="left:150px;top:830px;width:780px;background:#171236;color:#fff;border-radius:34px;padding:30px 40px;box-shadow:0 22px 50px rgba(30,20,60,.3)">
  <div style="font:700 30px/1 Inter;color:#9d8cf0;margin-bottom:12px">link do bolão</div>
  <div style="font:700 38px/1.2 'JetBrains Mono',monospace">palpiteiro-v2.onrender.com</div></div>
'''
    js = f'''
tl.set(["#s7t", "#s7g", "#s7a"], {{ opacity: 0 }}, 0);
pop("#s7c", 29.55, {{ y: 90, s: .9 }});
tl.set("#s7t", {{ opacity: 1 }}, at(30.01)); tl.set("#s7g", {{ opacity: 1 }}, at(30.2)); tl.set("#s7a", {{ opacity: 1 }}, at(30.38));
tl.to("#s7ca", {{ opacity: 0, duration: .3, yoyo: true, repeat: 5 }}, at(29.8));
tl.to("#s7send", {{ scale: 1.2, duration: .18, yoyo: true, repeat: 3, ease: "power2.out", transformOrigin: "50% 50%" }}, at(30.75));
pop("#s7dm", 30.9, {{ y: 60, s: .8 }});
'''
    scene_file('s7', S, dur, body, js)


# ------------------------------------------------------------------ legenda
def captions():
    words = []
    for w in W:
        t = FIXW.get(w['i'], w['w'])
        words.append(dict(i=w['i'], t=t, s=w['s'], e=w['e']))
    groups, cur = [], []
    for w in words:
        if cur:
            gap = w['s'] - cur[-1]['e']
            txt = ' '.join(x['t'] for x in cur + [w])
            if len(cur) >= 5 or len(txt) > 27 or gap >= .35 or cur[-1]['t'][-1] in '.?!,:':
                groups.append(cur); cur = []
        cur.append(w)
    if cur: groups.append(cur)
    html, js = [], []
    for g, grp in enumerate(groups):
        nxt = groups[g + 1][0]['s'] if g + 1 < len(groups) else DUR
        start = max(grp[0]['s'] - .03, 0)
        end = min(max(grp[-1]['e'] + .08, grp[-1]['s'] + .35), nxt - .02, DUR - .02)
        spans = []
        for k, w in enumerate(grp):
            t = w['t'].rstrip('.,:')
            cls = 'w kw' if w['i'] in KEY else 'w'
            spans.append(f'<span id="w{g}_{k}" class="{cls}">{t}</span>')
        html.append(f'<div id="cg{g}" class="clip cg" data-start="{start:.3f}" data-duration="{end - start:.3f}"><div class="pillc" id="pc{g}">{" ".join(spans)}</div></div>')
        js.append(f'tl.fromTo("#pc{g}",{{opacity:0,y:18,scale:.94}},{{opacity:1,y:0,scale:1,duration:.14,ease:"back.out(1.6)"}},{start:.3f});')
        for k, w in enumerate(grp):
            js.append(f'tl.fromTo("#w{g}_{k}",{{opacity:0}},{{opacity:1,duration:.07}},{max(w["s"] - .02, start):.3f});')
        js.append(f'tl.set("#cg{g}",{{opacity:0}},{end - .001:.3f});')
    open(f'{PROJ}/compositions/captions.html', 'w').write(f'''<template>
<style>
#root {{ position:absolute; inset:0; }}
.cg {{ position:absolute; left:0; right:0; top:1255px; display:flex; justify-content:center; }}
.pillc {{ display:inline-block; background:#fff; border-radius:34px; padding:20px 46px 26px; font:900 58px/1.15 'Inter',sans-serif; color:{INK};
  white-space:nowrap; box-shadow:0 14px 34px rgba(30,20,60,.22), 0 0 0 3px rgba(22,20,18,.08); }}
.w {{ display:inline-block; padding:0 4px; }}
.kw {{ background:{BLUE}; color:#fff; border-radius:12px; padding:0 14px 4px; }}
</style>
<div id="root" data-composition-id="captions" data-width="1080" data-height="1920">
{chr(10).join(html)}
</div>
<script>
const tl = gsap.timeline({{ paused: true }});
{chr(10).join(js)}
window.__timelines["captions"] = tl;
</script>
</template>
''')
    return groups



# --- olhar da mascote: acompanha o que está em destaque na tela --------------------------------------------------------
LOOK = [(0.05, 540, 700), (3.45, 300, 700), (3.7, 750, 440), (3.95, 750, 690), (4.2, 750, 940), (5.0, 740, 650), (5.9, 740, 640),
        (6.6, 540, 560), (6.94, 500, 700), (8.1, 540, 430), (8.3, 540, 880), (9.55, 815, 330),
        (10.14, 540, 610), (11.0, 540, 610), (12.3, 300, 610), (13.84, 760, 435), (14.26, 760, 615), (14.45, 446, 860),
        (15.19, 540, 570), (16.64, 855, 559), (17.57, 652, 748), (19.8, 470, 995),
        (21.9, 540, 325), (22.3, 500, 780), (24.64, 500, 700), (26.19, 500, 800),
        (27.05, 540, 650), (27.3, 300, 520), (27.7, 700, 620), (28.05, 300, 700), (28.4, 700, 760), (29.16, 540, 740),
        (29.55, 540, 570), (30.01, 450, 570), (30.75, 900, 570), (30.9, 540, 880), (31.3, 1000, 1180)]
BLINKS = [2.5, 8.8, 13.0, 19.0, 25.0, 28.7]
EYE_L, EYE_R = (860 + 64 * 0.8235, 1078 + 77 * 0.8235), (860 + 114 * 0.8235, 1078 + 77 * 0.8235)


def look_js():
    out = []
    for t, tx, ty in LOOK:
        for pid, (ex, ey) in (('pl', EYE_L), ('pr', EYE_R)):
            dx, dy = tx - ex, ty - ey; d = math.hypot(dx, dy) or 1
            k = min(1.0, d / 90.0) * 10.0
            out.append(f'M.to("#{pid}",{{x:{dx / d * k:.2f},y:{dy / d * k:.2f},duration:.28,ease:"power2.out"}},{TM(t):.3f});')
    for t in BLINKS:
        out.append(f'M.to("#eyes",{{scaleY:.08,svgOrigin:"85 75",duration:.07,yoyo:true,repeat:1,ease:"power1.inOut"}},{TM(t):.3f});')
    return ''.join(out)

# ------------------------------------------------------------------ raiz
MASCOT = f'''
<div id="mascot" style="position:absolute;left:860px;top:1078px;width:140px;height:140px;z-index:35">
 <svg viewBox="0 0 170 170" width="140" height="140" style="overflow:visible">
  <rect x="22" y="132" width="34" height="26" rx="12" fill="#4B33B8"/><rect x="114" y="132" width="34" height="26" rx="12" fill="#4B33B8"/>
  <rect x="12" y="14" width="146" height="128" rx="44" fill="{PURPLE}"/><rect x="12" y="14" width="146" height="128" rx="44" fill="none" stroke="#fff" stroke-opacity=".45" stroke-width="4"/>
  <polygon points="48,16 60,-6 78,12 96,-8 108,12 124,-4 128,16" fill="#FFC83D" stroke="#E0A400" stroke-width="3" stroke-linejoin="round"/>
  <g id="eyes"><circle cx="60" cy="74" r="19" fill="#fff"/><circle cx="110" cy="74" r="19" fill="#fff"/>
  <circle id="pl" cx="62" cy="76" r="8" fill="{INK}"/><circle id="pr" cx="112" cy="76" r="8" fill="{INK}"/></g>
  <circle cx="40" cy="104" r="9" fill="{PINK}" opacity=".7"/><circle cx="130" cy="104" r="9" fill="{PINK}" opacity=".7"/>
  <path d="M68 108 Q85 124 102 108" stroke="{INK}" stroke-width="6" fill="none" stroke-linecap="round"/>
 </svg></div>'''


def root(groups):
    hosts = ''.join(
        f'<div id="{sid}" data-composition-id="{sid}" data-composition-src="compositions/{sid}.html" data-start="{S:.3f}" data-duration="{d:.3f}" '
        f'data-track-index="2" data-track-kind="graphics" data-width="1080" data-height="1920" style="z-index:{10 + k}"></div>'
        for k, (sid, S, d) in enumerate(SCENES))
    hop = ''.join(f'M.to("#mascot",{{y:-34,rotation:-6,duration:.14,ease:"power2.out"}},{t:.3f});M.to("#mascot",{{y:0,rotation:0,duration:.4,ease:"bounce.out"}},{t + .14:.3f});' for t in HOPS)
    slash = 'M.set("#slash",{x:-3300},0);' + ''.join(f'M.fromTo("#slash",{{x:-3300}},{{x:3300,duration:.62,ease:"power2.inOut"}},{t - .31:.3f});' for t in SLASH_AT)
    open(f'{PROJ}/index.html', 'w').write(f'''<!doctype html>
<html lang="pt-BR">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=1080, height=1920" />
<script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script>
<style>
* {{ margin:0; padding:0; box-sizing:border-box; }}
html, body {{ margin:0; width:1080px; height:1920px; overflow:hidden; background:{PAPER}; }}
#root {{ position:relative; width:1080px; height:1920px; overflow:hidden;
  background:radial-gradient(circle, rgba(0,0,0,.09) 1.6px, transparent 1.9px) 0 0/30px 30px, {PAPER}; }}
#slash {{ position:absolute; left:-1380px; top:0px; width:3840px; height:1800px; background:#141414; z-index:30; }}
</style>
</head>
<body>
<div id="root" data-composition-id="main" data-start="0" data-duration="{DUR}" data-width="1080" data-height="1920">
{hosts}
<div id="slash"></div>
{MASCOT}
<div id="captions" data-composition-id="captions" data-composition-src="compositions/captions.html" data-start="0" data-duration="{DUR}" data-track-index="4" data-track-kind="captions" data-width="1080" data-height="1920" style="z-index:40"></div>
<audio id="voice" class="clip" src="assets/narration.wav" data-start="0" data-duration="{DUR}" data-track-index="5" data-volume="1"></audio>
<audio id="sfx" class="clip" src="assets/sfx.wav" data-start="0" data-duration="{DUR}" data-track-index="6" data-volume="1"></audio>
</div>
<script>
window.__timelines = window.__timelines || {{}};
const M = gsap.timeline({{ paused: true }});
window.__timelines["main"] = M;
{slash}
{hop}
{look_js()}
</script>
</body>
</html>
''')


def main():
    hh = prep_assets()
    s1(*SCENES[0][1:]); s2(*SCENES[1][1:]); s3(*SCENES[2][1:]); s4(*SCENES[3][1:]); s5(*SCENES[4][1:], hh); s6(*SCENES[5][1:]); s7(*SCENES[6][1:])
    groups = captions(); root(groups)
    ev = [(t - .3, 'whoosh') for t in SLASH_AT]   # já em tempo novo
    ev = [((t,), k) for t, k in ev]
    ev += [(0.05, 'pop'), (3.7, 'pop'), (3.95, 'pop'), (4.2, 'pop'), (5.0, 'whoosh'), (5.9, 'thud'), (6.6, 'pop'), (6.94, 'thud'), (8.1, 'pop'),
           (9.55, 'ding'), (10.14, 'pop'), (11.0, 'tick'), (11.15, 'pop'), (13.84, 'pop'), (14.26, 'ding'), (15.19, 'pop'), (15.33, 'pop'), (15.47, 'pop'),
           (16.64, 'tick'), (16.75, 'pop'), (17.57, 'tick'), (17.62, 'ding'), (19.8, 'pop'), (21.9, 'pop'), (22.3, 'pop'), (24.64, 'tick'),
           (24.86, 'tick'), (25.08, 'tick'), (25.3, 'tick'), (27.05, 'pop'), (27.3, 'tick'), (27.7, 'tick'), (28.05, 'tick'), (28.4, 'tick'),
           (29.16, 'thud'), (29.55, 'pop'), (30.01, 'tick'), (30.2, 'tick'), (30.38, 'tick'), (30.9, 'pop')]
    ev += [(8.3 + k * .045, 'tick') for k in range(0, 23, 3)]
    write_sfx([(t[0] if isinstance(t, tuple) else TM(t), k) for t, k in ev])
    print(f'ok: {PROJ}  ({len(groups)} grupos de legenda)')


if __name__ == '__main__':
    main()
