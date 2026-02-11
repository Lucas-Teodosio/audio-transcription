from faster_whisper import WhisperModel
from shared.config.settings import MODELS_DIR


# Carrega modelo uma vez (singleton simples)
_model = None


def _get_model():
    global _model
    if _model is None:
        # modelo pequeno pra começar (rápido e leve)
        # depois você pode trocar para "medium" ou "large-v3"
        _model = WhisperModel(
            "small",
            device="cpu",
            compute_type="int8",
            download_root=str(MODELS_DIR),
        )
    return _model


def transcribe_whisper(wav_path: str, language: str | None = "pt") -> str:
    model = _get_model()

    segments, info = model.transcribe(
        wav_path,
        language=language,
        vad_filter=True,
    )

    text_parts = []
    for seg in segments:
        text_parts.append(seg.text)

    return "".join(text_parts).strip()
