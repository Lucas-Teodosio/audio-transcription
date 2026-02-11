import time


def transcribe_mock(input_path: str) -> str:
    print(f"[STT MOCK] Transcribing file: {input_path}")
    time.sleep(2)
    return f"Mock transcription for file: {input_path}"
