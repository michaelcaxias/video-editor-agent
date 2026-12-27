Voz gerada (quando a pessoa não grava a fala toda ou para formato sem rosto).

Ordem de preferência: a voz da própria pessoa gravada na câmera; um clone da voz dela no ElevenLabs (IVC, a partir de 2–5 min de fala limpa); uma voz da biblioteca do ElevenLabs no idioma do vídeo; edge-tts (grátis, mais robótico).

## ElevenLabs automatizado com timestamps exatos (`scripts/tts_elevenlabs.py`)

Em vez de sintetizar o áudio e depois ter que transcrever de novo com o Whisper (o que pode alucinar ou errar termos técnicos e siglas), use o endpoint oficial `with-timestamps`:
```bash
python3 scripts/tts_elevenlabs.py --text "Seu roteiro aqui..." --out work/audio/fala
```
Sai:
- `<saida>.mp3` (áudio original)
- `<saida>.wav` (44.1 kHz mono, pronto para montagem no ffmpeg)
- `<saida>.words.json` com o início (`s`) e fim (`e`) exato de cada palavra em milissegundos, gerado pelo próprio sintetizador.

### Resolução de chaves e vozes
O script busca a chave nesta ordem: `$ELEVENLABS_API_KEY`, `~/.config/elevenlabs/api_key`, o arquivo de `$ELEVENLABS_ENV_FILE`, `.env` (pasta atual ou raiz do projeto). Nunca grave a chave em arquivo versionado.

A voz vem de `--voice` ou `ELEVENLABS_VOICE_ID`. Não há voz padrão: pergunte qual usar.

### Parâmetros calibrados para português do Brasil
- Modelo: `eleven_multilingual_v2`
- `stability`: `0.45`
- `similarity_boost`: `0.80`
- `style`: `0.20`
- `use_speaker_boost`: `true`

Lê em média a ~3,4 palavras por segundo. Uma tomada por fala, o roteiro inteiro de uma vez para manter a entonação coesa.

## Regras de áudio e texto para TTS
- Uma tomada, intacta. Nunca re-espace pausas, cole frase de outra tomada ou acelere com `atempo`: a entonação quebra e a fala soa artificial. Só apare cabeça e cauda.
- Mudou o texto do roteiro, gere o roteiro inteiro de novo. Por isso o texto deve ser validado antes da geração.
- Siglas e termos estrangeiros: escreva como se fala no idioma do vídeo ("i-a", "a-pê-i", "S. Q. L.", "jêison"). Na legenda visual, a grafia volta para a palavra oficial.
- Escrita pra voz: frases curtas, pausa só entre frases, nada de "..." nem vírgula no meio pra criar pausa, ênfase com CAIXA ALTA numa palavra, números por extenso.
