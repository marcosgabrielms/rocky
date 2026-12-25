# Servidor do Koda

API local em FastAPI. Recebe a fala do robô, transcreve, decide a resposta e devolve o áudio.
O estado do projeto fica em `ANDAMENTO.md`; as regras de trabalho, em `CLAUDE.md`.

## Como funciona

| Etapa | O que faz | Onde |
| --- | --- | --- |
| Ouvido | faster-whisper `small`, CPU/int8 | `services/stt.py` |
| Comandos fixos | hora, volume, sono, memória e lembretes, sem depender do Gemini | `services/commands.py`, `services/conversation.py` |
| Bloco de Notas | salva e abre o que foi ditado; o Gemini só entra para criar textos, como listas e poemas | `services/notepad.py` |
| Cérebro | Gemini, com modelos de reserva | `services/llm/` |
| Voz | Kokoro `pm_santa`, uma frase por vez | `services/tts/` |
| Fila de áudio | entrega cada frase ao robô e espera a confirmação | `services/audio_queue.py`, `services/realtime_audio.py` |

- Só `Koda` acorda o robô, sozinho ou no começo da frase. Palavras parecidas não valem.
- O robô controla o tempo de espera pelo comando. A API não cria um segundo relógio.
- O robô informa se está ouvindo a chamada ou um pedido no cabeçalho `X-Rocky-Interaction-Mode: wake|command`.
- Se o cérebro falhar, o Koda avisa por voz e volta a esperar.
- Conversas, memórias e lembretes ficam em `server/local/`, fora do Git.

## Preparar no Windows

Use o Python 3.12 (`.python-version`). O 3.13 não serve, porque removeu o módulo `audioop`.

```powershell
cd server
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
```

`requirements.txt` fixa as dependências diretas e `requirements-lock.txt`, as demais.
A chave do Gemini e os arquivos da voz estão explicados na seção "Ambiente" do `CLAUDE.md`.

## Iniciar

Com `.\tools\koda_usb.ps1 -Instalar`, na raiz do projeto, a API abre ao plugar o Koda no USB.
Para abrir à mão, também na raiz:

```powershell
.\tools\rocky_launcher.ps1
```

Para conferir se ela está no ar:

```powershell
Invoke-RestMethod http://127.0.0.1:8000/health
```

A API não tem senha: use só na rede de casa.

## Configurar

Estas opções podem ficar em `server/.env` ou no ambiente. O ambiente tem prioridade.

| Variável | Para que serve | Padrão |
| --- | --- | --- |
| `GEMINI_API_KEY` | chave do Gemini | obrigatória |
| `KODA_LLM_PROVIDER` | `gemini` ou `chatgpt_plan` | `gemini` |
| `KODA_GEMINI_MODEL` | modelo principal | `gemini-3.5-flash-lite` |
| `KODA_GEMINI_FALLBACK_MODELS` | reservas, separadas por vírgula; vazia desliga | `gemini-3.1-flash-lite,gemma-4-31b-it` |
| `KODA_VERBOSE` | `1` mostra os diagnósticos | desligado |
| `ROCKY_LOCAL_TTS_PLAYBACK` | `0` impede a API de tocar áudio no PC | ligado no Windows |

O ChatGPT só é usado se for escolhido em `KODA_LLM_PROVIDER`; o Koda não troca para ele sozinho.
O login fica protegido pelo Windows e é feito ao iniciar pelo `rocky_launcher.ps1`.

## Testar

Os testes não usam o Gemini, o microfone nem a voz de verdade:

```powershell
cd server
.\.venv\Scripts\python.exe -m unittest discover -s tests
```

Para rodar só um arquivo, acrescente, por exemplo, `-p test_reminders.py`.
Os testes feitos no robô ficam registrados no `ANDAMENTO.md`.

## Diagnóstico

Com `KODA_VERBOSE=1`, as linhas `[KODA LATENCY]` mostram o tempo de cada etapa.
Os relógios do robô e do PC não são sincronizados: não subtraia o horário de um do horário do outro.
Antes de mudar captura, detecção de fala ou transcrição, compare medições feitas nas mesmas condições.
