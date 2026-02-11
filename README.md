# STT Service (Async) — FastAPI + RabbitMQ + Worker + FFmpeg + Whisper

Serviço open source e **plug-and-play** de **Speech-to-Text (STT)** com arquitetura semelhante a produção:

- **API HTTP** (FastAPI) para receber áudio e criar jobs
- **Mensageria** (RabbitMQ) com **exchange explícita**, **retry com TTL** e **DLQ**
- **Worker** separado consumindo fila com **ACK manual**
- **Conversão de áudio** com **FFmpeg** (WhatsApp-friendly: `ogg/opus`)
- **Transcrição** com **faster-whisper** (CPU)
- **Persistência simples** em disco (JSON por job), pronta para evoluir para SQLite/Postgres

---

## Índice

- [Arquitetura (alto nível)](#arquitetura-alto-nível)
- [Status de Job](#status-de-job)
- [Estrutura do projeto](#estrutura-do-projeto)
- [Requisitos](#requisitos)
- [Como rodar](#como-rodar)
- [API](#api)
- [Mensageria (RabbitMQ)](#mensageria-rabbitmq)
- [Retry / tentativas](#retry--tentativas)
- [Conversão de áudio (FFmpeg)](#conversão-de-áudio-ffmpeg)
- [Whisper (faster-whisper)](#whisper-faster-whisper)
- [Persistência atual](#persistência-atual)
- [Troubleshooting](#troubleshooting)

---

## Arquitetura (alto nível)

### Processo 1 — API

1. Recebe `POST /v1/transcriptions` com upload do áudio
2. Gera `jobId`
3. Salva arquivo em: `data/uploads/{jobId}/original.<ext>`
4. Cria job em: `data/jobs/{jobId}.json` com status `queued`
5. Publica mensagem no RabbitMQ (**exchange** `stt.exchange`, **routing key** `stt.transcribe`)
6. Retorna `{ jobId }` (e metadados)

### Processo 2 — Worker

1. Consome mensagens da fila `stt.transcribe.q` (**ACK manual**)
2. Atualiza job → `processing`
3. Converte áudio com FFmpeg para WAV PCM 16k mono:
   - `data/outputs/{jobId}/audio.wav`
4. Executa Whisper (faster-whisper) e salva `text`
5. Atualiza job → `done` (ou `failed`)
6. Em falha:
   - retry com TTL via `stt.retry.exchange` / `stt.transcribe.retry.q`
   - após **N tentativas**: DLQ (`stt.transcribe.dlq`)

---

## Status de Job

Um job sempre está em um destes estados:

- `queued`
- `processing`
- `done`
- `failed`

---

## Estrutura do projeto

```text
.
├── api/
│   ├── main.py
│   ├── routes/
│   ├── services/
│   ├── rabbitmq/
│   └── requirements.txt
├── worker/
│   ├── main.py
│   ├── consumer/
│   ├── app_services/
│   └── requirements.txt
├── shared/
│   ├── config/
│   ├── constants/
│   └── schemas/
├── rabbitmq/
│   ├── definitions.json
│   └── rabbitmq.conf
├── docker/
│   ├── api.Dockerfile
│   └── worker.Dockerfile
├── data/
│   ├── uploads/
│   ├── outputs/
│   ├── jobs/
│   └── models/
└── docker-compose.yml
```

---

## Requisitos

- Docker + Docker Compose
- Portas livres:
  - API: `8000`
  - RabbitMQ AMQP: `5672`
  - RabbitMQ UI: `15672`

---

## Como rodar

### 1) Criar estrutura de dados (uma vez)

Na raiz do projeto:

```bash
mkdir -p data/uploads data/outputs data/jobs data/models
```

### 2) Subir tudo

```bash
docker compose up --build
```

### 3) Acessar

- Swagger: `http://localhost:8000/docs`
- RabbitMQ Management UI: `http://localhost:15672`
  - user: `stt`
  - pass: `stt`

---

## API

### `POST /v1/transcriptions`

**Envio:** `multipart/form-data` com campo `file`

**Retorno (exemplo):**

```json
{
  "jobId": "a319b117-4ee7-4acd-b4e8-7a3940b0d3ea",
  "status": "queued",
  "inputPath": "/app/data/uploads/a319b117-4ee7-4acd-b4e8-7a3940b0d3ea/original.ogg",
  "outputPath": null,
  "text": null,
  "error": null
}
```

### `GET /v1/transcriptions/{jobId}`

**Retorno (exemplo quando pronto):**

```json
{
  "jobId": "a319b117-4ee7-4acd-b4e8-7a3940b0d3ea",
  "status": "done",
  "inputPath": "/app/data/uploads/a319b117-4ee7-4acd-b4e8-7a3940b0d3ea/original.ogg",
  "outputPath": "/app/data/outputs/a319b117-4ee7-4acd-b4e8-7a3940b0d3ea/audio.wav",
  "text": "texto transcrito ...",
  "error": null
}
```

---

## Mensageria (RabbitMQ)

### Exchanges

- `stt.exchange` (principal — direct)
- `stt.retry.exchange` (retry — direct)
- `stt.dlx.exchange` (dead-letter — direct)

### Queues

- `stt.transcribe.q` (principal)
- `stt.transcribe.retry.q` (retry com TTL)
- `stt.transcribe.dlq` (DLQ final)

### Binding keys

**Principal**

- exchange: `stt.exchange`
- routing key: `stt.transcribe`
- queue: `stt.transcribe.q`

**Retry**

- exchange: `stt.retry.exchange`
- routing key: `stt.transcribe.retry`
- queue: `stt.transcribe.retry.q` (com TTL, depois volta pra principal)

**DLQ**

- exchange: `stt.dlx.exchange`
- routing key: `stt.transcribe.dlq`
- queue: `stt.transcribe.dlq`

---

## Retry / tentativas

- O worker usa header: `x-retry-count`
- Se exceder `MAX_RETRIES`, a mensagem vai para DLQ via `basic_nack(requeue=False)`

---

## Conversão de áudio (FFmpeg)

### Entrada suportada

- `.ogg` (WhatsApp)
- `.opus`
- `.mp3`
- `.wav`
- `.m4a`

### Saída padrão

WAV PCM 16-bit, 16kHz, mono:

- `data/outputs/{jobId}/audio.wav`

---

## Whisper (faster-whisper)

- Modelo inicial: `small`
- Download/cache em: `data/models/`
- O primeiro job pode demorar mais (download do modelo)

---

## Persistência atual

Por enquanto usamos **JSON file store**, compartilhado entre API e Worker:

- Job: `data/jobs/{jobId}.json`
- Upload: `data/uploads/{jobId}/original.<ext>`
- Output WAV: `data/outputs/{jobId}/audio.wav`
- Modelos: `data/models/`

**Evolução planejada:**

- File store → SQLite → Postgres

---

## Troubleshooting

### 1) “Form data requires python-multipart”

Garanta que `python-multipart` está no `api/requirements.txt` e faça rebuild:

```bash
docker compose up --build
```

### 2) Mensagens não somem da fila

- Confirme que o worker está rodando
- Veja logs do worker
- Confira a queue `stt.transcribe.q` no RabbitMQ UI

### 3) Whisper falha ao baixar modelo

- Verifique se `data/models` está montado via `./data:/app/data`
- Confira se `requests` está instalado no worker
- Rebuild:

```bash
docker compose up --build
```
