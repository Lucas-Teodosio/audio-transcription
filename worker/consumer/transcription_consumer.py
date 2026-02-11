import json
from pathlib import Path

import pika
from pika.adapters.blocking_connection import BlockingChannel

from app_services.job_store import get_job, save_job
from app_services.audio_converter import convert_to_wav_16k_mono
from app_services.whisper_stt import transcribe_whisper

from shared.constants.job_status import JobStatus
from shared.config.settings import OUTPUTS_DIR

QUEUE_NAME = "stt.transcribe.q"
RETRY_EXCHANGE = "stt.retry.exchange"
RETRY_ROUTING_KEY = "stt.transcribe.retry"

MAX_RETRIES = 3


def _get_retry_count(headers: dict | None) -> int:
    if not headers:
        return 0
    return int(headers.get("x-retry-count", 0))


def _publish_to_retry(channel: BlockingChannel, body: dict, retry_count: int):
    headers = {"x-retry-count": retry_count}

    channel.basic_publish(
        exchange=RETRY_EXCHANGE,
        routing_key=RETRY_ROUTING_KEY,
        body=json.dumps(body),
        properties=pika.BasicProperties(
            content_type="application/json",
            delivery_mode=2,
            headers=headers,
        ),
    )


def on_message(channel: BlockingChannel, method, properties, body: bytes):
    message = json.loads(body)
    job_id = message["jobId"]
    input_path = message["inputPath"]
    language = message.get("language") or "pt"

    retry_count = _get_retry_count(properties.headers)
    print(f"[WORKER] Received job={job_id} retry={retry_count} language={language}")

    try:
        job = get_job(job_id)
        if not job:
            raise RuntimeError(f"Job file not found for jobId={job_id}")

        job.status = JobStatus.PROCESSING
        job.error = None
        save_job(job)

        out_dir: Path = OUTPUTS_DIR / job_id
        wav_path: Path = out_dir / "audio.wav"

        print(f"[FFMPEG] Converting input={input_path} -> output={wav_path}")
        convert_to_wav_16k_mono(input_path=input_path, output_path=str(wav_path))

        job.outputPath = str(wav_path)
        save_job(job)

        print(f"[WHISPER] Transcribing wav={wav_path}")
        text = transcribe_whisper(str(wav_path), language=language)

        job.status = JobStatus.DONE
        job.text = text
        job.error = None
        save_job(job)

        print(f"[WORKER] Job {job_id} done.")
        channel.basic_ack(delivery_tag=method.delivery_tag)

    except Exception as e:
        print(f"[WORKER] Error processing job {job_id}: {e}")

        job = get_job(job_id)
        if job:
            job.status = JobStatus.FAILED
            job.error = str(e)
            save_job(job)

        if retry_count >= MAX_RETRIES:
            print(f"[WORKER] Job {job_id} sent to DLQ")
            channel.basic_nack(delivery_tag=method.delivery_tag, requeue=False)
            return

        _publish_to_retry(channel, message, retry_count + 1)
        channel.basic_ack(delivery_tag=method.delivery_tag)
