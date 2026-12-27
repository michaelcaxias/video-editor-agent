#!/bin/sh
# Prepara o projeto depois do clone: ambiente Python, pastas de trabalho e .env. Não usa sudo.
# Pode ser rodado de novo sem perder nada.
set -eu
cd "$(dirname "$0")"

command -v python3 >/dev/null 2>&1 || { echo "Instale o Python 3.11 ou mais novo e rode de novo."; exit 1; }
python3 -c 'import sys; sys.exit(sys.version_info < (3, 11))' || { echo "Python 3.11 ou mais novo é necessário."; exit 1; }

[ -x .venv/bin/python ] || python3 -m venv .venv
.venv/bin/python -m pip install --quiet -r requirements.txt

sh .claude/skills/editor-de-video/scripts/setup.sh .
[ -f .env ] || cp .env.example .env

echo
echo "Conferindo ferramentas:"
bash .claude/skills/editor-de-video/scripts/check_env.sh
echo
echo "Se algo aparecer como FALTA, instale e rode ./install.sh de novo."
echo "Depois: coloque seu vídeo em editor-de-video/videos-brutos/ e rode 'claude' nesta pasta."
