#!/usr/bin/env python3
"""Takes com a 1ª frase direta (sem reticências que esticam 'amigos'). Saída: take/J1..J6."""
import sys
sys.path.insert(0, '../.claude/skills/editor-de-video/scripts')
exec(open('build/palp_voice.py').read().split('# F: chamada única')[0])
SENT[0] = "[excited] Esse site monta um bolão do The Game Awards com os seus amigos, sem você encostar em planilha!"
text = ' '.join(SENT)
for k in range(1, 7):
    mp3, w = tts(text, similarity=0.75, style=0.8); save(f'J{k}', mp3, w); print('J', k, len(clean(w)))
