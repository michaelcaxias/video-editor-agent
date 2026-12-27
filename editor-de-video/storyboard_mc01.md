# Storyboard v1 — "Plugins para HG/PVP: /admin e /arena" (mc_plugins_hg)

Fonte: `videos-brutos/mc_plugins_hg.mp4` (YouTube 7kjhYQRdBe8, 1280×720, 30 fps, 2:56). Saída: YouTube 16:9, 1920×1080, 30 fps.
Duração estimada: ~2:10 (original 2:56). Nada foi renderizado.

## Áudio (o problema original)
| trecho | medido | tratamento | alvo |
|---|---|---|---|
| voz (12–166 s) | −38 dBFS RMS, ruído de fundo −53 dBFS | corte < 90 Hz, redução de ruído, +2,5 dB em 3 kHz, compressor 3,5:1, normalização | −15 LUFS (voz), pico ≤ −1,5 dBTP |
| vinheta de abertura | −4 dBFS, pico +4,6 dBFS (clipping) | limitada e nivelada | ~−18 LUFS (abaixo da voz) |
| vinheta de encerramento | −5 dBFS, clipping | idem | ~−18 LUFS |
| mix final | −5,9 LUFS, pico +2,9 dBFS | normalização final em 2 passadas | −14 LUFS, pico ≤ −1 dBTP |

Teste já feito: a voz tratada sai a −15 LUFS, LRA 4,2 LU, pico −1,5 dBFS, e a transcrição melhora muito (492 palavras com sentido).

## Linha do tempo
| # | tempo final | fonte (s) | fala | tela |
|---|---|---|---|---|
| 0 | 0:00–0:06 | 0–6,5 | (vinheta Cirys) | vinheta encurtada, fade de saída de 0,5 s, áudio nivelado |
| 1 | 0:06–0:13 | 12,3–19,5 | "Fala galera do YouTube… bem-vindos a mais um vídeo de plugin… vamos pro plugin" | gameplay; **logo YouTube** como adesivo na palavra "YouTube" (13,1 s) |
| – | corte | 19,5–28,4 | pedido de desculpa por ficar sem internet, "deixa eu tirar o filme" | removido (~9 s) |
| 2 | 0:13–0:25 | 28,4–40,0 | "o primeiro plugin é o /admin… você vira no modo admin" | **zoom no chat**: lista `Plugins (2): kAdminPlus, pArena`; destaque `/admin` digitado; "Você está no modo Administrador" |
| – | corte | 40,0–45,7 | "não tenho player aqui para testar… um bagulho doido… é o…" | removido (~6 s) |
| 3 | 0:25–0:29 | 45,7–49,3 | "informação do jogador, ver se o cara está VIP" | menu do modo admin (`Testar auto-soup`) com zoom |
| 4 | 0:29–1:04 | 49,9–85,0 | Anti-Knockback · sair do modo admin · /arena · `Arena criada` · "pros admin não terem trabalho" | destaque no comando `/arena <Jogador>` e na linha `Arena criada`; **logo Titancraft** em 77,7 s (**pendente de confirmação**) |
| – | corte | 85,0–87,5 | "Pra construir aquela arena doida mano" (repetida) | removido |
| 5 | 1:04–1:13 | 87,5–96,5 | "os dois plugins… /arena e /admin… esse texto/pack que eu uso é o Ipec" | gameplay |
| – | corte | 96,5–105,8 | silêncio ~4 s + falso fim ("esse aqui foi o vídeo… foi bem rápido…") | removido (~9 s) |
| 6 | 1:13–1:39 | 105,8–131,5 | créditos dos donos do plugin, download e permissões na descrição, plugins necessários, "servidor de KitPvP e de HG" | texto de crédito na tela com "link na descrição" (gerado, sem imagem) |
| – | corte | 131,5–136,8 | "você quiser, não importa… está travando meu Minecraft aqui, que é a vida" | removido |
| 7 | 1:39–2:02 | 136,8–161,4 | agradecimento: 600 inscritos, ~mil visualizações por vídeo, mais vídeos de plugin | card "600 inscritos" (texto, sem imagem) |
| 8 | 2:02–2:03 | 162,9–163,7 | "tchau galera" | gameplay |
| 9 | 2:03–2:11 | 166,7–175,0 | (vinheta Cirys) | vinheta de encerramento, áudio nivelado, fade no fim |

Cortes são em silêncios entre palavras; pausa interna maior que 0,5 s vira 0,3 s. Vídeo e áudio cortados juntos (sem zoom de jump cut: é gameplay).

## Camadas
- **Legenda:** palavra a palavra, branca, contorno preto, na faixa de baixo dentro dos 90% superiores (barra do player do YouTube), grupo de até 6 palavras / 30 caracteres, sem atravessar frase. Os termos técnicos escritos certo: `/admin`, `/arena`, kAdminPlus, pArena, Anti-Knockback, auto-soup, KitPvP, HG. Bloco inferior esquerdo do jogo (chat) fica livre: legenda centralizada acima do hotbar.
- **Destaques:** zoom suave (1,0 → ~1,6) na região do chat/campo de comando quando o comando é digitado e dito; volta ao normal na frase seguinte. Sem caixas nem rótulo repetindo a fala.
- **Imagens:** YouTube (confiança média, ícone atual, Wikipedia) e Titancraft (confiança **baixa**).
- **Sons:** sem efeito viral (vídeo de tutorial); só os fades das vinhetas. Sem música de fundo.
- **Cor:** `eq=saturation=1.08:contrast=1.04`, upscale 720p → 1080p com lanczos (a fonte é 720p; não vira 1080p real).

## Decisões abertas
1. Titancraft: o logo achado (`refs/logos/titancraft.jpg`, titan-pixel.com) é o servidor que você cita? Se não, tiro.
2. "Esse texto aqui que eu tô usando é a Ipec" (96 s) está duvidoso na transcrição: o que é ("pack de texturas"?). Mantenho a fala, mas a legenda precisa do nome certo.
3. O nome do canal/servidor que a transcrição leu como "auxírios" (provavelmente Cirys): legenda como "Cirys"?
