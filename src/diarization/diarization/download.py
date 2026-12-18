"""models-init job (ADR-002): download the diarization weights once, at install.

This is the only step that needs the internet. It runs on the separate
``install`` network and writes to the ``hf-cache`` volume; the diarization
service then loads the model with HF_HUB_OFFLINE=1 on the internal ``ai``
network. The pyannote model is gated: accept its conditions on Hugging Face
and pass HF_TOKEN for this one run.
"""

import os
import sys

os.environ.setdefault("PYANNOTE_METRICS_ENABLED", "false")


def main() -> None:
    from pyannote.audio import Pipeline

    from diarization.app import MODEL_NAME

    token = os.environ.get("HF_TOKEN")
    if not token:
        sys.exit("HF_TOKEN is required once to download the gated model " + MODEL_NAME)
    if Pipeline.from_pretrained(MODEL_NAME, token=token) is None:
        sys.exit("model download failed: check that the model conditions are accepted")
    print(f"downloaded {MODEL_NAME} to the local cache")


if __name__ == "__main__":
    main()
