#!/usr/bin/env python3
"""Modelo de gerador: Motion Tech Sem Rosto (1080x1920 @ 30fps).

Para vídeos curtos (Reels / Shorts / TikTok) de ferramentas, sites e produtos sem apresentador na câmera.
Combina capturas de tela reais, zoom dinâmico (push-in / pan), legendas ativas com destaque de cor
na palavra falada (amarelo neon), sonoplastia sincronizada (whoosh, pop, ding, click) e áudio a -14 LUFS.

Uso:
  python3 gerador-motion-tech.py --preview           # gera proxy em work/<slug>/preview/proxy.mp4
  python3 gerador-motion-tech.py --out exportacao/<nome-v1>_shorts_1080x1920.mp4
"""
import argparse, json, math, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H = 1080, 1920
FPS = 30

def _font(path, query):
    if os.path.exists(path):
        return path
    try:
        return subprocess.run(['fc-match', '-f', '%{file}', query], capture_output=True, text=True).stdout or path
    except OSError:
        return path


FONT_PATH = _font('/usr/share/fonts/rsms-inter-fonts/Inter-ExtraBold.ttf', 'Inter:weight=extrabold')
FONT_TITLE = _font('/usr/share/fonts/rsms-inter-fonts/InterDisplay-Black.ttf', 'Inter:weight=black')

def get_font(size, bold=True):
    path = FONT_TITLE if bold else FONT_PATH
    try:
        return ImageFont.truetype(path, size)
    except Exception:
        return ImageFont.load_default()

class MotionTechRenderer:
    def __init__(self, words_json, captures_dict):
        with open(words_json, 'r', encoding='utf-8') as f:
            self.words = json.load(f)
        self.captures = {k: Image.open(p).convert('RGB') for k, p in captures_dict.items() if os.path.isfile(p)}
        self.duration = self.words[-1]['e'] if self.words else 30.0

    def render_subtitles(self, img, t, y_pos=1580, font_size=68):
        """Desenha legenda em grupo de 2-4 palavras com destaque em amarelo neon na palavra ativa."""
        cur_idx = None
        for i, w in enumerate(self.words):
            if w['s'] <= t <= w['e'] + 0.15:
                cur_idx = i
                break
            elif t < w['s']:
                if cur_idx is None and i > 0 and t <= self.words[i-1]['e'] + 0.35:
                    cur_idx = i - 1
                break
        
        if cur_idx is None:
            return

        start_idx = max(0, cur_idx - 1)
        end_idx = min(len(self.words), start_idx + 3)
        group = self.words[start_idx:end_idx]
        
        font = get_font(font_size, bold=True)
        draw = ImageDraw.Draw(img)
        
        items = []
        total_w = 0
        space_w = font.getbbox(' ')[2]
        
        for w in group:
            bbox = font.getbbox(w['w'])
            bw = bbox[2] - bbox[0]
            items.append((w, bw))
            total_w += bw + space_w
        total_w -= space_w
        
        cx = W // 2
        cy = y_pos
        pad_x, pad_y = 36, 18
        pill_box = (cx - total_w // 2 - pad_x, cy - pad_y, cx + total_w // 2 + pad_x, cy + font_size + 8 + pad_y)
        draw.rounded_rectangle(pill_box, radius=24, fill=(15, 15, 20, 235), outline=(55, 60, 75, 200), width=2)
        
        cur_x = cx - total_w // 2
        for w, bw in items:
            is_active = (w['i'] == cur_idx)
            color = '#FFE600' if is_active else '#FFFFFF'
            
            if is_active:
                w_box = (cur_x - 8, cy - 6, cur_x + bw + 8, cy + font_size + 6)
                draw.rounded_rectangle(w_box, radius=12, fill=(255, 230, 0, 35))
            
            draw.text((cur_x, cy), w['w'], font=font, fill=color)
            cur_x += bw + space_w

    def render_frame(self, t):
        """Renderiza um quadro no instante t (implemente a composição específica das cenas aqui)."""
        frame = Image.new('RGB', (W, H), (14, 16, 22))
        draw = ImageDraw.Draw(frame)
        
        # Exemplo de fundo com glow ambiente
        for r in range(400, 0, -20):
            alpha = int(12 * (1 - r / 400))
            draw.ellipse((W//2 - r, 400 - r, W//2 + r, 400 + r), fill=(20, 35, 60, alpha))
            draw.ellipse((W//2 - r, 1100 - r, W//2 + r, 1100 + r), fill=(40, 20, 50, alpha))

        # Legenda sobreposta
        self.render_subtitles(frame, t)
        return frame

def mix_sfx_and_audio(voice_wav, sfx_events, output_wav):
    """Mixa voz + efeitos sonoros pontuais + normalização a -14 LUFS."""
    inputs = ['-i', voice_wav]
    filter_parts = []
    mix_inputs = ['[0:a]']
    
    for idx, (t, path, vol) in enumerate(sfx_events, start=1):
        if os.path.exists(path):
            inputs.extend(['-i', path])
            delay_ms = int(t * 1000)
            filter_parts.append(f'[{idx}:a]volume={vol},adelay={delay_ms}|{delay_ms}[sfx{idx}]')
            mix_inputs.append(f'[sfx{idx}]')
    
    filter_str = ';'.join(filter_parts) + f';{"".join(mix_inputs)}amix=inputs={len(mix_inputs)}:duration=first:dropout_transition=2,loudnorm=I=-14:LRA=7:TP=-1.5[out]'
    subprocess.run(['ffmpeg', '-y', *inputs, '-filter_complex', filter_str, '-map', '[out]', '-ar', '44100', output_wav], check=True)

if __name__ == '__main__':
    print('Modelo de gerador Motion Tech. Importe ou use como base para seu script de build específico.')
