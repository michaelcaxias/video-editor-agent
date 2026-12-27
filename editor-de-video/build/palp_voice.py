#!/usr/bin/env python3
"""Gera a narração do Palpiteiro com mais entonação (ElevenLabs v3, voz clonada), de duas formas:
  F: uma chamada só, com tags de emoção, ênfase em palavras-chave e pausas
  G: uma chamada por frase (cada frase recomeça com a emoção dela), concatenadas com respiros curtos
Saída em work/palpiteiro_shorts/audio/take/{F,G}.{wav,mp3,words.json}; tokens de tag ("[excited]", "[short pause]") saem da lista de palavras.
uso: python3 build/palp_voice.py"""
import json, os, subprocess, sys, base64, urllib.request
sys.path.insert(0, '../.claude/skills/editor-de-video/scripts')
import tts_elevenlabs as T

OUT = 'work/palpiteiro_shorts/audio/take'
SENT = [
    "[excited] Esse site monta um bolão do The Game Awards com os seus amigos... [mischievously] sem você encostar em planilha!",
    "[cheerfully] Ele é de GRAÇA, e já tá com as vinte e três categorias no ar!",
    "[curious] Você escolhe o seu palpite, mas com um detalhe... [short pause] dá pra separar a razão... [excited] do CORAÇÃO!",
    "[enthusiastic] Você crava quem acha que ganha, [short pause] e clica no coração pra quem você realmente torce. [excited] Todo mundo vê quem votou em quem!",
    "[excited] Na hora da live, a sala oficial toca a transmissão e calcula o ranking da galera em tempo real!",
    "[mischievously] Acabou a briga no grupo... pra ver quem tá ganhando!",
    "[friendly] Comenta TGA, que eu te mando o link.",
]
KEY = T.find_api_key(); VOICE = T.find_voice_id()


def tts(text, model='eleven_v3', stability=0.0, similarity=0.75, style=0.6):
    url = f'https://api.elevenlabs.io/v1/text-to-speech/{VOICE}/with-timestamps?output_format=mp3_44100_128'
    body = dict(text=text, model_id=model, voice_settings=dict(stability=stability, similarity_boost=similarity, style=style, use_speaker_boost=True))
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers={'xi-api-key': KEY, 'Content-Type': 'application/json'})
    d = json.load(urllib.request.urlopen(req, timeout=180))
    return base64.b64decode(d['audio_base64']), T.parse_alignment_to_words(d.get('alignment') or d.get('normalized_alignment'))


def clean(words):
    ws = [w for w in words if not (w['w'].startswith('[') or w['w'].endswith(']'))]
    for i, w in enumerate(ws): w['i'] = i
    return ws


def save(name, mp3, words):
    os.makedirs(OUT, exist_ok=True)
    open(f'{OUT}/{name}.mp3', 'wb').write(mp3)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', f'{OUT}/{name}.mp3', '-ar', '44100', '-ac', '1', f'{OUT}/{name}.wav'], check=True)
    json.dump(clean(words), open(f'{OUT}/{name}.words.json', 'w'), ensure_ascii=False, indent=1)


# F: chamada única
mp3, w = tts(' '.join(SENT)); save('F', mp3, w); print('F', len(clean(w)), 'palavras')

# G: frase a frase
import numpy as np
clips, allw, t0 = [], [], 0.0
GAP = [0.14, 0.12, 0.14, 0.16, 0.12, 0.16, 0.0]
for k, sent in enumerate(SENT):
    mp3, w = tts(sent); p = f'{OUT}/_g{k}'
    open(p + '.mp3', 'wb').write(mp3)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', p + '.mp3', '-ar', '44100', '-ac', '1', '-f', 'f32le', p + '.raw'], check=True)
    a = np.fromfile(p + '.raw', np.float32)
    ws = clean(w); end = ws[-1]['e']
    a = a[: int((end + 0.06) * 44100)]                      # corta o silêncio depois da última palavra
    lead = ws[0]['s']; cut = max(0, lead - 0.05); a = a[int(cut * 44100):]   # e o antes da primeira
    for x in ws: allw.append(dict(w=x['w'], s=round(x['s'] - cut + t0, 3), e=round(x['e'] - cut + t0, 3)))
    t0 += len(a) / 44100 + GAP[k]
    clips.append(np.concatenate([a, np.zeros(int(GAP[k] * 44100), np.float32)]))
full = np.concatenate(clips)
import wave
with wave.open(f'{OUT}/G.wav', 'wb') as f:
    f.setnchannels(1); f.setsampwidth(2); f.setframerate(44100); f.writeframes((np.clip(full, -1, 1) * 32767).astype('<i2').tobytes())
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', f'{OUT}/G.wav', '-b:a', '128k', f'{OUT}/G.mp3'], check=True)
for i, w in enumerate(allw): w['i'] = i
json.dump(allw, open(f'{OUT}/G.words.json', 'w'), ensure_ascii=False, indent=1)
print('G', len(allw), 'palavras', round(t0, 2), 's')
