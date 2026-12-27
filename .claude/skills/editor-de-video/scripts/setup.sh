#!/bin/sh
# Uso: setup.sh [diretório-base]
base="${1:-.}/editor-de-video"
mkdir -p "$base/videos-brutos" "$base/referencias" "$base/exportacao" "$base/refs/cand" "$base/refs/logos" "$base/refs/img" "$base/refs/prints"
echo "Criado: $base"
