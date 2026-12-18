from worker.ports import SpeakerTurn, TranscriptSegment
from worker.speakers import assign_speakers, best_speaker, normalize_labels


def seg(start: int, end: int, speaker: str = "SPEAKER_00") -> TranscriptSegment:
    return TranscriptSegment(start, end, speaker, "text")


def test_largest_overlap_wins() -> None:
    turns = [SpeakerTurn(0, 3000, "A"), SpeakerTurn(3000, 10000, "B")]
    assert best_speaker(seg(2000, 6000), turns) == "B"  # 1 s with A, 3 s with B


def test_midpoint_fallback_for_zero_length_segment() -> None:
    turns = [SpeakerTurn(1000, 2000, "A")]
    assert best_speaker(seg(1500, 1500), turns) == "A"


def test_segment_outside_all_turns_keeps_asr_label() -> None:
    out, flags = assign_speakers([seg(5000, 6000, "SPEAKER_07")], [SpeakerTurn(0, 1000, "A")])
    assert out[0].speaker == "SPEAKER_07" and flags == [False]


def test_bad_turns_are_ignored() -> None:
    turns = [SpeakerTurn(0, 0, "A"), SpeakerTurn(500, 100, "B"), SpeakerTurn(0, 1000, " ")]
    out, flags = assign_speakers([seg(0, 1000)], turns)
    assert flags == [False]


def test_labels_are_numbered_by_first_appearance() -> None:
    segs = [seg(0, 1, "SPEAKER_01"), seg(1, 2, "SPEAKER_00"), seg(2, 3, "speaker_01")]
    assert [s.speaker for s in normalize_labels(segs)] == ["Speaker 1", "Speaker 2", "Speaker 1"]


def test_names_are_never_invented() -> None:
    # A label that is not a raw id (e.g. a manual mapping) is kept as is,
    # and raw ids never turn into names.
    segs = [seg(0, 1, "Айгерим"), seg(1, 2, "SPEAKER_00"), seg(2, 3, "")]
    assert [s.speaker for s in normalize_labels(segs)] == ["Айгерим", "Speaker 1", "Speaker"]
