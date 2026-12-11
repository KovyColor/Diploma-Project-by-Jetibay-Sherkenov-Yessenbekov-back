import logging

from worker.config import get_settings
from worker.fakes import FakeTranscriber
from worker.runner import run_forever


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
    )


if __name__ == "__main__":
    main()
