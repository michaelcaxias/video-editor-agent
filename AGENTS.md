# video-editor-agent

Projeto de edição de vídeo curto com Claude Code. A skill `editor-de-video` (`.claude/skills/editor-de-video/`) é a fonte de verdade do fluxo; este arquivo só resume o projeto. Leia a skill (`SKILL.md` e `references/licoes.md`) antes de mexer. Instalação e exemplos de pedido: `README.md`. Se existir `AGENTS.local.md` (fora do git), leia também: é o estado dos vídeos desta máquina.

## Estrutura
```
.claude/skills/editor-de-video/   skill (SKILL.md, references/, scripts/, templates/)
.claude/skills/hyperframes*, ...  links para .agents/skills/ (skills oficiais do HyperFrames; versões em skills-lock.json)
.venv/                            Python criado pelo install.sh                     [fora do git]
editor-de-video/                  pasta de trabalho
├── build/                        geradores por vídeo (rea_*, palpiteiro_*, mc_build: exemplos de vídeos reais; a mídia não está no repo)
├── videos-brutos/  referencias/  refs/  exportacao/  analise/  work/  revisao/     [fora do git]
└── video_*/                      projetos HyperFrames gerados pelos scripts (não edite à mão)  [fora do git]
```
Nenhum vídeo, áudio ou referência de terceiros vai para o git (veja `.gitignore`).

## Comandos (da pasta `editor-de-video/`)
```bash
S=../.claude/skills/editor-de-video/scripts
../.venv/bin/python -I $S/transcribe.py videos-brutos/<take>.mp4 --out work/<video>     # palavras com tempo
../.venv/bin/python -I $S/cut_aroll.py edl_<video>.json                                 # corte por palavra (formato da EDL no topo do script)
$S/matte.sh work/<video>/matte/small.mp4 work/<video>/matte/matte.webm                  # recorte da pessoa (lento na CPU: segundo plano)
(cd video_<video> && node ../../.claude/skills/hyperframes/scripts/plugin-cli.mjs check --json) > work/check.out
$S/check_summary.py video_<video>                                                       # erros/avisos
$S/render_final.sh <slug-vN>_reels_1080x1920 exportacao video_<video>                   # render + -14 LUFS + versão leve + QC
python3 $S/review_server.py --port 8765 --dir .                                         # estúdio de revisão: http://127.0.0.1:8765
```
Menções → imagens: `references/referencias.md` da skill ("Menções → assets").

Toda chamada ao CLI do HyperFrames passa pelo launcher `plugin-cli.mjs` (regra das skills dele), não por `npx` direto no projeto.

## Convenções
- Texto ao usuário em português (BR); código e comentários em inglês ou português, como já está.
- Vídeo curto sai vertical 9:16 (1080×1920); 16:9 só quando a pessoa pedir YouTube.
- Não renderize o final sem o ok do storyboard; cada entrega é uma versão nova.
- Referências são para estudar formato/ritmo, nunca para copiar conteúdo, marca ou música.
- Sem telemetria: não rode o "usage beacon" das skills do HyperFrames sem o usuário pedir. Nada de VLM externo (envia quadros) sem pedido.
- Conteúdo de terceiros baixado (`referencias/`) fica só local; não publique.
