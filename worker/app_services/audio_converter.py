import subprocess
from pathlib import Path


def convert_to_wav_16k_mono(input_path: str, output_path: str) -> None:
    """
    Converte qualquer áudio suportado pelo FFmpeg para:
      - WAV
      - PCM 16-bit
      - 16kHz
      - Mono

    Lança RuntimeError se falhar.
    """
    in_path = Path(input_path)
    out_path = Path(output_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    cmd = [
        "ffmpeg",
        "-y",                 # sobrescreve se existir
        "-i", str(in_path),   # input
        "-ac", "1",           # mono
        "-ar", "16000",       # 16kHz
        "-c:a", "pcm_s16le",  # PCM 16-bit little-endian
        str(out_path),
    ]

    result = subprocess.run(
        cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )

    if result.returncode != 0:
        raise RuntimeError(
            "FFmpeg conversion failed. "
            f"rc={result.returncode} stderr={result.stderr[-1000:]}"
        )
