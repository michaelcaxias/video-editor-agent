Referências prontas: estilos já estudados, para usar quando a pessoa não tem um vídeo de referência (ou pedir um destes pelo nome). Só texto e links; nenhuma mídia vem no repositório. Se precisar ver os quadros, baixe o link com `yt-dlp` para `referencias/` (fica fora do git). Copie formato, ritmo e tipo de prova; nunca conteúdo, mascote, marca, rosto ou música.

| nome | quando usar | precisa de rosto? |
|---|---|---|
| 1. Motion sem rosto (papel e mascote) | divulgar site, ferramenta ou app em ~30 s | não |
| 2. Split com cabeça recortada | notícia ou ferramenta, 20 a 45 s | sim |
| 3. Lousa desenhada | tutorial passo a passo | sim |

## 1. Motion sem rosto: papel e mascote
Referência: https://www.instagram.com/reel/DgDaMhoB09k/ (32 s, 9:16). Usada no vídeo do bolão do The Game Awards (v4, 34 s).

- **Fundo:** claro, de papel, com grade, pontos ou pauta, variando entre as cenas. Nada de fundo escuro; o escuro fica só nos cartões de terminal e nas telas do produto.
- **Cena:** um assunto por vez, no terço de cima e no meio: cartão com sombra, tela real do produto, busca com lupa, conta ou ranking montado linha a linha, carimbo ("custo zero", "de graça"), número gigante.
- **Mascote:** um personagem simples e próprio no canto inferior direito, que pula nos momentos-chave. Crie o seu; não copie o da referência.
- **Legenda:** em uma faixa branca, a ~70% da altura; 2 a 6 palavras que aparecem conforme são faladas (a próxima em cinza); a palavra-chave ganha caixa azul com texto branco.
- **Transição:** faixa diagonal preta atravessando a tela, ou entrada em mola dos cartões.
- **Ritmo:** algo novo a cada 1 a 2 s; cenas de 2 a 6 s; cerca de 20 efeitos discretos em 32 s; sem música por cima da voz (~3,4 palavras/s).
- **Roteiro:** gancho com promessa concreta (0 a 6 s), "de graça" ou sem barreira, o que se faz na tela, o diferencial, a demonstração, o alívio da dor, "comenta X que eu te mando o link".
- **Cores usadas no vídeo do TGA:** papel `#F4EFE6`, tinta `#161412`, azul `#3454F4`, roxo `#7C5CE0`, rosa `#F2559B`, verde `#1FA971`, vermelho `#E5383B`.
- **Código de exemplo:** `editor-de-video/build/palpiteiro_v2.py` (cenas, mascote, faixa, legenda e sons em HyperFrames), `build/palp_voice.py` (narração) e `storyboard_palpiteiro_v1.md` (formato de storyboard; o visual da v1 foi substituído). As telas e o áudio originais não estão no repositório: leia como modelo, não rode direto.

Prompt:
```
Faz um vídeo de 30 s sem rosto sobre <site ou ferramenta>, no estilo "motion sem rosto" das referências prontas. Use telas reais, um mascote novo e voz de IA. CTA: comenta <PALAVRA>.
```

## 2. Split com cabeça recortada
Referências: https://www.instagram.com/reel/DfnSxfCFCWE/ (21 s), https://www.instagram.com/reel/DfnMGyFD57s/ (41 s), https://www.instagram.com/reel/DfnnjtdnB3u/, https://www.instagram.com/reel/DfpcRGSCbei/, https://www.instagram.com/reel/DfpVm9Mjsqz/

Cartão creme no topo, rosto embaixo com a cabeça saindo do cartão, linha-frase com palavra-chave em serifa itálica e legenda na junção. Detalhes e cores: `estilos.md` (B) e `editor-de-video/guia-de-estilo-fabiano.md`. Exemplo de código: `templates/gerador-split.py` e `editor-de-video/build/rea_fab.py`.

Prompt:
```
Edita editor-de-video/videos-brutos/<take>.mp4 no estilo "split" das referências prontas. CTA: comenta <PALAVRA>.
```

## 3. Lousa desenhada
Sem link guardado. Fundo creme, uma lousa que se acumula a cada passo, anotações manuscritas em coral. Detalhes e cores: `estilos.md` (A).

Prompt:
```
Edita editor-de-video/videos-brutos/<take>.mp4 como tutorial no estilo "lousa desenhada" das referências prontas.
```
