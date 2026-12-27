# video-editor-agent

Um editor de vídeo curto (Reels, TikTok, Shorts, YouTube) operado por conversa no [Claude Code](https://claude.com/claude-code). Você entrega a gravação e um vídeo de referência; o agente transcreve, corta pela fala, legenda, anima, busca imagens, mostra o storyboard e renderiza depois do seu ok.

Não é um app nem um editor de um clique: é um conjunto de skills e scripts que o Claude usa dentro desta pasta, com você aprovando as etapas.

## Começo rápido

```bash
git clone https://github.com/michaelcaxias/video-editor-agent.git
cd video-editor-agent
./install.sh
cp ~/meu-take.mp4 editor-de-video/videos-brutos/
claude
```

## Dependências

Testado em Linux (Nobara/Fedora). Em macOS deve precisar de ajustes e não foi testado; no Windows use WSL (o projeto usa links simbólicos e scripts de shell).

Você instala:

| Dependência | Para quê | Fedora | Ubuntu/Debian |
|---|---|---|---|
| Claude Code | é quem edita | [instruções](https://code.claude.com/docs) | [instruções](https://code.claude.com/docs) |
| Python 3.11+ | transcrição e scripts | `sudo dnf install python3` | `sudo apt install python3 python3-venv` |
| Node.js 22+ | HyperFrames (animação e render) | [nvm](https://github.com/nvm-sh/nvm): `nvm install 24` | igual |
| ffmpeg (com `drawtext` e x264) | corte, áudio, render | `sudo dnf install ffmpeg` (RPM Fusion) | `sudo apt install ffmpeg` |
| yt-dlp | baixar a referência por link | `sudo dnf install yt-dlp` | `pipx install yt-dlp` |

O `./install.sh` cria o `.venv` com `faster-whisper`, `numpy` e `pillow` (`requirements.txt`), as pastas de trabalho e o `.env`.

Baixados sozinhos no primeiro uso, então a primeira vez precisa de internet e demora mais: o CLI do HyperFrames (npm), o modelo de transcrição e o modelo de recorte de fundo.

Opcionais:

| Item | Para quê |
|---|---|
| `SERPER_API_KEY` no `.env` | logos e fotos pelo Google Imagens (sem ela, só Wikimedia) |
| `ELEVENLABS_API_KEY` e `ELEVENLABS_VOICE_ID` no `.env` | narração com voz de IA |
| [rea-video](https://github.com/JuneYaooo/rea-video) em `.venv-rea` | medir a referência: cortes, BPM, efeitos, legendas |
| Claude in Chrome ou Playwright | prints e gravação de telas reais |
| Fontes Montserrat e Inter | alguns modelos de vídeo; sem elas o sistema usa outra fonte |

Para instalar o rea-video:

```bash
git clone https://github.com/JuneYaooo/rea-video.git /tmp/rea-video
python3 -m venv .venv-rea && .venv-rea/bin/pip install "/tmp/rea-video[ocr]"
```

Para conferir o que falta, a qualquer momento:

```bash
bash .claude/skills/editor-de-video/scripts/check_env.sh
```

## Como funciona

1. **Perguntas curtas:** idioma, formato, duração, CTA, sons.
2. **Estudo da referência:** ritmo, legendas, cores e layout viram um guia de estilo.
3. **Storyboard:** fala, tela e tempo, cena a cena. O agente espera seu ok.
4. **Prévia:** quando o gerador do vídeo suporta, você assiste no navegador e comenta por tempo antes do render.
5. **Render e entrega:** arquivo `-v1`, `-v2`... em `editor-de-video/exportacao/`, com áudio normalizado e legenda do post.

## Referências prontas

Não tem um vídeo de referência? Peça um destes pelo nome. Os detalhes e links estão em [`refs-prontas.md`](.claude/skills/editor-de-video/references/refs-prontas.md); nenhum vídeo vem no repositório.

| Estilo | Para quê | Referência |
|---|---|---|
| Motion sem rosto (papel e mascote) | divulgar site ou ferramenta, ~30 s | [Reel](https://www.instagram.com/reel/DgDaMhoB09k/) |
| Split com cabeça recortada | notícia ou ferramenta, 20 a 45 s, com seu rosto | [Reel](https://www.instagram.com/reel/DfnSxfCFCWE/) |
| Lousa desenhada | tutorial passo a passo | descrição em texto |

## Exemplos de prompt

Com referência (o melhor caso):

```
Edita o vídeo editor-de-video/videos-brutos/meu-take.mp4 para Reels no estilo
desta referência: <link ou arquivo>. Quero copiar o ritmo e o formato da legenda,
não as cores. Duração de 30 a 45 s, CTA "comenta EU QUERO".
```

Só cortar e legendar:

```
Corta as pausas e os erros de editor-de-video/videos-brutos/aula.mp4 e coloca
legenda palavra por palavra. Sem motion e sem sons.
```

Estudar um estilo antes de editar:

```
Estuda estes 3 vídeos e cria um guia de estilo: <link 1> <link 2> <link 3>.
Gosto da abertura do primeiro e das legendas do segundo.
```

Antes de gravar:

```
Quero um vídeo de 40 s sobre <assunto>. Me dá 3 ganchos, escreve o roteiro e
um roteiro de gravação.
```

Gravação de tela, YouTube:

```
editor-de-video/videos-brutos/tutorial.mp4 é uma gravação de tela com narração.
Edita em 16:9, com zoom no que eu digito e legenda.
```

Narração por IA, sem aparecer:

```
Faz um Short sobre <site ou ferramenta> com voz de IA, usando prints reais do site.
```

Revisando:

```
Abre a prévia. ... Li meus comentários? Aplica os ajustes e gera a v2.
```

Ajuda a ter um bom resultado: diga a plataforma e a duração, explique o que copiar da referência, e grave com um pouco de espaço acima da cabeça e fundo limpo.

## Skills incluídas

| Skill | O que faz |
|---|---|
| `editor-de-video` | o diretor de edição; fonte de verdade do fluxo |
| `hyperframes`, `hyperframes-cli`, `hyperframes-registry` | motion graphics e render |
| `media-use` | mídia: recorte de fundo, efeitos sonoros, legendas |
| `reverse-any-video`, `style-sampling` | reconstruir e amostrar estilos |
| `remotion-to-hyperframes`, `slideshow`, `figma` | migração, apresentações e importação de design |

Tirando a `editor-de-video`, vêm de [heygen-com/hyperframes](https://github.com/heygen-com/hyperframes) (Apache-2.0; versões em `skills-lock.json`). Os efeitos sonoros da `media-use` são do Pixabay (`CREDITS.md` na pasta deles).

## Estrutura

```
.claude/skills/        skills que o Claude Code carrega (links para .agents/skills/)
editor-de-video/       sua área de trabalho
  videos-brutos/       suas gravações (nunca são sobrescritas)
  referencias/         vídeos que você quer estudar
  exportacao/          vídeos prontos
  build/               geradores de vídeos reais, como exemplo de código (sem a mídia, não rodam direto)
AGENTS.md              instruções para o agente
```

Vídeos, áudios, chaves e material de terceiros ficam fora do git.

## Cuidados

- Referência serve para copiar formato e ritmo, nunca conteúdo, marca ou música.
- Imagens da web podem ter direitos autorais: confira a fonte antes de publicar.
- O agente não publica nem posta nada sozinho.
