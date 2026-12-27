# Storyboard v1 — "Bolão The Game Awards 2026 no Palpiteiro"

* **Fonte de áudio:** Narração gerada no ElevenLabs com voz clonada, 31,76 s, 108 palavras (~3,4 palavras/s).
* **Formato:** Vertical 9:16 (1080×1920), 30 fps (Reels / Shorts / TikTok).
* **Estilo:** *Motion Tech Sem Rosto* (baseado na referência decomposta `DgDaMhoB09k`: capturas reais + zooms de interface + legendas dinâmicas em pop + 15+ efeitos sonoros).
* **Arquivo de áudio:** `work/palpiteiro_shorts/audio/narration.wav`
* **Mapa de palavras:** `work/palpiteiro_shorts/audio/narration.words.json`

---

## Linha do Tempo e Cenas

| # | Tempo | Fala narrada | O que aparece na tela (Visual 1080×1920) | Transição / Efeito Sonoro |
|---|---|---|---|---|
| **1** | **00:00 – 04:60** | *"Esse site monta um bolão do The Game Awards com os seus amigos sem você encostar em planilha."* | **Abertura de Impacto:** Fundo escuro com sutil glow ciano/roxo. Card superior flutuante com badge *"THE GAME AWARDS 2026"*. No centro, mockup da Home do Palpiteiro (`01_home.png`) com push-in rápido, destacando o evento aberto e carimbo animado: *"SEM PLANILHA"*. | Entrada com `whoosh.wav` (0,0s) + `pop.wav` no carimbo (3,2s). |
| **2** | **04:60 – 08:30** | *"Ele é de graça e já tá com as vinte e três categorias no ar."* | **Visão Geral das Categorias:** Transição com zoom para a página do evento (`02_tga_overview.png` e `03_tga_categories.png`). Barra de progresso *"0 de 23"* no topo e rolagem rápida pelos cards oficiais. Pílula flutuante verde: *"100% GRATUITO"*. | `cut` rápido com `ding.wav` em "vinte e três" (6,8s). |
| **3** | **08:30 – 13:80** | *"Você escolhe o seu palpite, mas com um detalhe: dá pra separar a razão do coração."* | **O Grande Mecanismo:** Close-up focado no card da categoria principal (*Jogo do Ano*, `04_goty_card.png`). Surgem duas pílulas animadas com setas: à esquerda *"RAZÃO"* (azul), à direita *"CORAÇÃO"* (rosa/vermelho com ♥). | `click.wav` na entrada de "detalhe" + `pop.wav` no coração (12,4s). |
| **4** | **13:80 – 20:60** | *"Você crava quem acha que ganha, e clica no coração pra quem você realmente torce. Todo mundo vê quem votou em quem."* | **Interação na Prática:** Cursor animado clica no botão de voto no *GTA VI* (borda iluminada / check de palpite). Em seguida, cursor clica no coraçãozinho do *Resident Evil Requiem*. O mouse para em cima e abre o tooltip real: *"Palpitaram: Michael, Caio · ♥ Torciam: Bia"*. | `click.wav` no voto (14,5s) + `pop.wav` no coração (16,8s) + `ding.wav` no tooltip (19,2s). |
| **5** | **20:60 – 26:80** | *"Na hora da live, a sala oficial toca a transmissão e calcula o ranking da galera em tempo real."* | **Sala Ao Vivo:** Transição suave para a sala ao vivo (`05_live_room.png`). Topo mostra o player do YouTube oficial com a transmissão. Abaixo, card da última categoria com selo *"HIT"* (acerto) e tabela de ranking recalculando posições na hora com setas (+1). | `whoosh.wav` na transição (20,6s) + `pop.wav` no ranking (24,1s). |
| **6** | **26:80 – 29:60** | *"Acabou a briga no grupo pra ver quem tá ganhando."* | **Payoff de Humor/Alívio:** Destaque no pódio do ranking com avatares e medalhas (*1º Lugar: 18 acertos*), cortando discussões em grupos de WhatsApp. Selo *"RESOLVIDO"*. | `ding.wav` triunfante (27,4s). |
| **7** | **29:60 – 31:76** | *"Comenta TGA que eu te mando o link."* | **CTA Final Direto:** Mockup central do Palpiteiro com a URL `palpiteiro-v2.onrender.com` e botão pulsando: *"COMENTA 'TGA'"*. | `pop.wav` no sticker de CTA (30,1s). |

---

## Camadas e Padrões Gráficos

* **Legenda Dinâmica Centralizada:**
  * Fonte: *Sora / Inter* Bold (90 px), branca com traço fino preto e sombra difusa.
  * 1 a 3 palavras por vez, sincronizadas pelo `narration.words.json`.
  * Palavra falada no instante fica em **Amarelo Neon (#FFE600)** ou **Ciano (#00F0FF)**.
* **Efeitos Sonoros:**
  * Sons curtos e limpos (whoosh em transições, pops em botões/tooltips, dings em dados e números), mixados a −18 dBFS para não abafar a voz.
* **Trilha de Fundo:**
  * Synthwave suave ou beat instrumental low-profile, mixado a −26 LUFS com ducking automático na voz.
* **Mixagem Final:** −14 LUFS, pico máximo ≤ −1,0 dBTP.
