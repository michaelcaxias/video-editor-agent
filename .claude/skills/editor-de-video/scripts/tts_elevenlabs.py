#!/usr/bin/env python3
"""Gera narração via ElevenLabs com marcação temporal exata por palavra (with-timestamps).

Exporta:
  - <saida>.mp3
  - <saida>.wav (44.1 kHz, mono)
  - <saida>.words.json (formato compatível com transcribe.py: [{"w": "palavra", "s": 0.0, "e": 0.5, "i": 0}])

Chave (ELEVENLABS_API_KEY), em ordem: variável de ambiente, ~/.config/elevenlabs/api_key,
arquivo apontado por $ELEVENLABS_ENV_FILE, .env da pasta atual ou da raiz do projeto.
Voz: --voice, ou ELEVENLABS_VOICE_ID (ambiente ou .env). Não há voz padrão.

Uso:
  python3 scripts/tts_elevenlabs.py --text "Seu roteiro aqui..." --out work/audio/fala
  python3 scripts/tts_elevenlabs.py --file roteiro.txt --voice SEU_VOICE_ID --out work/audio/fala
"""
import argparse, base64, json, os, subprocess, sys, urllib.request

DEFAULT_MODEL_ID = 'eleven_multilingual_v2'
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..', '..'))

def env_value(*names):
    for n in names:
        if os.environ.get(n):
            return os.environ[n]
    for path in (os.environ.get('ELEVENLABS_ENV_FILE'), '.env', os.path.join(ROOT, '.env')):
        if path and os.path.isfile(os.path.expanduser(path)):
            with open(os.path.expanduser(path), encoding='utf-8') as f:
                for line in f:
                    k, sep, v = line.strip().partition('=')
                    v = v.strip().strip('\"\'')
                    if sep and k in names and v:
                        return v
    return None

def find_api_key():
    key = env_value('ELEVENLABS_API_KEY')
    if key:
        return key
    cfg = os.path.expanduser('~/.config/elevenlabs/api_key')
    if os.path.isfile(cfg):
        with open(cfg, encoding='utf-8') as f:
            return f.read().strip() or None
    return None

def find_voice_id():
    return env_value('ELEVENLABS_VOICE_ID', 'ELEVENLABS_VOZ_ID')

def check_subscription(api_key):
    req = urllib.request.Request('https://api.elevenlabs.io/v1/user/subscription', headers={'xi-api-key': api_key})
    try:
        with urllib.request.urlopen(req) as resp:
            data = json.loads(resp.read().decode('utf-8'))
            char_count = data.get('character_count', 0)
            char_limit = data.get('character_limit', 0)
            tier = data.get('tier', 'unknown')
            return True, f'Plano {tier} ({char_count}/{char_limit} caracteres usados)'
    except Exception as e:
        return False, str(e)

def parse_alignment_to_words(alignment):
    chars = alignment.get('characters', [])
    starts = alignment.get('character_start_times_seconds', [])
    ends = alignment.get('character_end_times_seconds', [])

    words = []
    cur_chars = []
    w_start = None
    w_end = None

    for c, s, e in zip(chars, starts, ends):
        if c in ' \t\n\r':
            if cur_chars:
                words.append({
                    'w': ''.join(cur_chars),
                    's': round(w_start, 3),
                    'e': round(w_end, 3),
                    'i': len(words)
                })
                cur_chars = []
                w_start = None
        else:
            if w_start is None:
                w_start = s
            w_end = e
            cur_chars.append(c)

    if cur_chars:
        words.append({
            'w': ''.join(cur_chars),
            's': round(w_start, 3),
            'e': round(w_end, 3),
            'i': len(words)
        })

    return words

def main():
    parser = argparse.ArgumentParser(description='Gera voz ElevenLabs com timestamps exatos.')
    parser.add_argument('--text', type=str, help='Texto a narrar')
    parser.add_argument('--file', type=str, help='Arquivo de texto com o roteiro')
    parser.add_argument('--out', type=str, required=True, help='Caminho base de saída (sem extensão)')
    parser.add_argument('--voice', type=str, default=None, help='Voice ID da ElevenLabs')
    parser.add_argument('--model', type=str, default=DEFAULT_MODEL_ID, help='Modelo da ElevenLabs')
    parser.add_argument('--stability', type=float, default=0.45, help='Stability (0.0 a 1.0)')
    parser.add_argument('--similarity', type=float, default=0.80, help='Similarity boost (0.0 a 1.0)')
    parser.add_argument('--style', type=float, default=0.20, help='Style (0.0 a 1.0)')
    args = parser.parse_args()

    api_key = find_api_key()
    if not api_key:
        print('Erro: ELEVENLABS_API_KEY não encontrada. Defina no .env ou ~/.config/elevenlabs/api_key.', file=sys.stderr)
        sys.exit(1)

    voice_id = args.voice or find_voice_id()
    if not voice_id:
        print('Erro: informe --voice ou defina ELEVENLABS_VOICE_ID (ambiente ou .env).', file=sys.stderr)
        sys.exit(1)

    if args.text:
        text = args.text
    elif args.file:
        with open(args.file, 'r', encoding='utf-8') as f:
            text = f.read().strip()
    else:
        print('Erro: informe --text ou --file.', file=sys.stderr)
        sys.exit(1)

    ok, sub_info = check_subscription(api_key)
    if not ok:
        print(f'Aviso na verificação de conta: {sub_info}', file=sys.stderr)
    else:
        print(f'ElevenLabs: {sub_info}')

    print(f'Gerando narração ({len(text)} caracteres, voz {voice_id}, modelo {args.model})...')

    url = f'https://api.elevenlabs.io/v1/text-to-speech/{urllib.parse.quote(voice_id)}/with-timestamps?output_format=mp3_44100_128'
    payload = {
        'text': text,
        'model_id': args.model,
        'voice_settings': {
            'stability': args.stability,
            'similarity_boost': args.similarity,
            'style': args.style,
            'use_speaker_boost': True
        }
    }

    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode('utf-8'),
        headers={'xi-api-key': api_key, 'Content-Type': 'application/json'}
    )

    try:
        with urllib.request.urlopen(req) as resp:
            data = json.loads(resp.read().decode('utf-8'))
    except urllib.error.HTTPError as e:
        err_msg = e.read().decode('utf-8', errors='ignore')
        print(f'Erro na API ElevenLabs ({e.code}): {err_msg}', file=sys.stderr)
        sys.exit(1)

    audio_bytes = base64.b64decode(data['audio_base64'])
    alignment = data.get('alignment', data.get('normalized_alignment', {}))

    out_base = args.out
    os.makedirs(os.path.dirname(out_base) or '.', exist_ok=True)

    mp3_path = f'{out_base}.mp3'
    wav_path = f'{out_base}.wav'
    words_path = f'{out_base}.words.json'

    with open(mp3_path, 'wb') as f:
        f.write(audio_bytes)

    # Converter para WAV 44.1kHz mono com ffmpeg
    subprocess.run(['ffmpeg', '-y', '-i', mp3_path, '-ar', '44100', '-ac', '1', wav_path], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    words = parse_alignment_to_words(alignment)
    with open(words_path, 'w', encoding='utf-8') as f:
        json.dump(words, f, indent=2, ensure_ascii=False)

    dur = words[-1]['e'] if words else 0.0
    print(f'Pronto! Narração com {len(words)} palavras ({dur:.2f} s):')
    print(f'  - MP3:   {mp3_path}')
    print(f'  - WAV:   {wav_path}')
    print(f'  - Words: {words_path}')

if __name__ == '__main__':
    main()
