#!/usr/bin/env python3
"""Vários takes do mesmo texto expressivo (v3), para escolher o de maior variação de tom. Saída: take/H1..H6."""
import json, subprocess, sys
sys.path.insert(0, 'build'); sys.path.insert(0, '../.claude/skills/editor-de-video/scripts')
import importlib.util, re
src = open('build/palp_voice.py').read().split('# F: chamada única')[0]
exec(src)
text = ' '.join(SENT)
cfg = [(0.65, 0.9), (0.65, 0.9), (0.55, 1.0), (0.55, 1.0), (0.75, 0.8), (0.75, 0.8)]
for k, (sim, sty) in enumerate(cfg, 1):
    mp3, w = tts(text, similarity=sim, style=sty); save(f'H{k}', mp3, w); print('H', k, sim, sty, len(clean(w)))
