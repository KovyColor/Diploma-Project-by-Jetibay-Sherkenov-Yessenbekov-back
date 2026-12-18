import logging

from worker.adapters.diarization_http import HttpDiarizer
from worker.adapters.llm import OpenAICompatibleLLM
from worker.config import Settings, get_settings
from worker.fakes import FakeDiarizer, FakeTranscriber
from worker.ports import Diarizer
from worker.runner import run_forever


def build_diarizer(s: Settings) -> Diarizer | None:
    if s.diarizer == "fake":
        return FakeDiarizer()
    if s.diarizer == "http":
        return HttpDiarizer(
            s.diarization_url, s.diarization_timeout_s, s.min_speakers, s.max_speakers
        )
    if s.diarizer in ("", "none"):
        return None
    raise SystemExit(f"unknown DIARIZER={s.diarizer!r}: use none, fake or http")


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    s = get_settings()
    run_forever(
        s.database_url,
        FakeTranscriber(delay_s=s.fake_delay_s),
        s.media_dir,
        s.worker_id,
        s.poll_interval_s,
        s.stale_after_s,
        diarizer=build_diarizer(s),
        llm=OpenAICompatibleLLM(s.llm_base_url, s.llm_model, s.llm_api_key),
        heartbeat_s=s.heartbeat_s,
    )


if __name__ == "__main__":
    main()
