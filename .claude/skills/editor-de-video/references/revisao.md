Estúdio de revisão (interface local, nada sai da máquina): player com tela cheia, controles de edição e comentários por timestamp. Serve para **ver a edição antes de renderizar** (prévia ao vivo) e para revisar versões já renderizadas.

## Prévia ao vivo, antes do render (economiza minutos)
O render quadro a quadro leva ~8 min (2 min de vídeo, CPU). A prévia leva ~15 s e mostra o mesmo corte, a mesma legenda, os mesmos zooms, adesivos, contador e fades:
```bash
# gerador do projeto, com --preview (ex.: gameplay: build/mc_build.py, modelo em templates/gerador-gameplay.py)
nice -n 5 ../.venv/bin/python -I build/mc_build.py --preview     # -> work/<proj>/preview/{proxy.mp4,timeline.json}
python3 ../.claude/skills/editor-de-video/scripts/review_server.py --port 8765 --dir .   # segundo plano
# http://127.0.0.1:8765/?v=work/<proj>/preview/timeline.json   (já abre a prévia mais nova se não passar ?v=)
```
O `proxy.mp4` só tem os cortes (720p nativo) + o áudio final; `timeline.json` descreve as camadas e o navegador as desenha por cima em tempo real (mesma matemática do render). Mudou legenda, zoom ou corte: rode `--preview` de novo (segundos) e recarregue. **Só renderize (`--out`) depois do ok na prévia.** Diferenças da prévia para o render: sem correção de cor/nitidez e fonte renderizada pelo navegador (posições iguais, serrilhado diferente).

`timeline.json` (qualquer gerador pode emitir): `{version, fps, duration, size:[W,H], src_size:[w,h], video, segments:[{kind,src,out,dur}], captions:[{a,b,text,top}], zooms:[{a,b,box:[x0,y0,x1,y1],ramp}], stickers:[{a,b,file,w,rounded}], counter:{a,hold,target,label}, texts:[{a,b,text}], fades:[{t0,t1,mode:in|out}], band:{h,alpha}}`; tempos em segundos do vídeo final, coordenadas em pixels do quadro final (`size`), `src` = tempo no bruto. Projetos HyperFrames têm o próprio Studio (`hyperframes preview`), sem comentários por tempo.

## Subir
Da raiz do projeto de vídeo (a pasta com `exportacao/`):
```bash
python3 ../.claude/skills/editor-de-video/scripts/review_server.py --port 8765 --dir .   # segundo plano
# abra http://127.0.0.1:8765   (?v=exportacao/<arquivo>.mp4 abre uma versão específica)
```
Só escuta em 127.0.0.1 e só serve arquivos dentro da pasta. Lista as prévias (`work/*/preview/timeline.json`) e os `.mp4` de `exportacao/` e `work/` (sem prévia, abre o `_upload.mp4` mais novo). Parar: encerre o PID (`pgrep -af review_server`, `kill <pid>`). **Não use `pkill -f review_server`**: o padrão casa com a própria linha de comando e mata o shell.

## Uso (usuário)
- **Tela cheia:** botão ⛶, tecla `F` ou duplo clique. Em tela cheia a barra de controles some sozinha após 2,5 s parado (mexa o mouse para voltar) e `C` abre o comentário **dentro** da tela cheia (Enter salva, Esc fecha).
- **Reprodução:** `Espaço`/`K` play · `←` `→` ou `,` `.` 1 quadro (`Shift` = 1 s) · `[` `]` velocidade (0,25× a 2×) · `Home`/`End` · `0`–`9` pula para 0–90 % · `M` mudo + volume.
- **Barra de tempo:** arraste para navegar; as marcas brancas são os **cortes** (passe o mouse para ver o tempo do bruto) e as amarelas, seus comentários. Ao lado do tempo aparece o tempo no **bruto** (útil para pedir "corta do bruto 45,7 a 49").
- **Camadas (prévia):** legenda, zoom, adesivos, fades; `O` liga/desliga todas (compare com o vídeo só cortado).
- **Comentários:** `C` pausa e comenta neste ponto; `L` repete o trecho (início–fim); `Ctrl+Enter` salva. Cada comentário tem início, fim opcional, tipo (corte, legenda, cartão/motion, rosto/recorte, som, roteiro, cor/estilo, zoom) e texto; na prévia o tempo do bruto é gravado junto (`src`). "Copiar lista" gera markdown.

## Uso (Claude)
Os comentários ficam em `revisao/comentarios_<arquivo>.json` (prévia: `comentarios_work_<proj>_preview_timeline.json.json`): lista de `{id, t0, t1, kind, text, done, src?}`. Leia o arquivo, **agrupe por cena/tipo**, aplique no gerador (`build_*.py`), rode `--preview` e peça nova olhada; só depois renderize uma versão nova (nunca sobrescreva) e marque os resolvidos. Antes de editar, repita ao usuário os comentários que entendeu e o que vai mudar em cada um. Ambiguidade (ex.: "está feio") → pergunte.

## Outras opções
- **Artefato hospedado** (página com comentários compartilhados): o vídeo sairia da máquina para o claude.ai; só com autorização explícita do usuário e com um rascunho leve.
