"""WRK-05: attach diarization speakers to ASR segments.

Ported from the team prototype AlemLive (backend/internal/httpapi/diarization.go):

* each transcript segment gets the speaker whose turn overlaps it the most;
* if nothing overlaps, the turn that contains the segment's midpoint wins;
* if still nothing, the segment keeps its ASR label;
* raw labels such as ``SPEAKER_00`` become ``Speaker 1``, ``Speaker 2`` ...,
  numbered by first appearance in the transcript.

Rule kept from AlemLive: names are never guessed from speaker order. A mixed
recording cannot prove that "Speaker 1" is a particular person, so real names
only come from a manual mapping by a Member (FR-09).
"""

import re
from dataclasses import replace

from worker.ports import SpeakerTurn, TranscriptSegment

_RAW_LABEL = re.compile(r"^(?:speaker)[\s_-]*(\d+)$", re.IGNORECASE)


def _overlap(a_start: int, a_end: int, b_start: int, b_end: int) -> int:
    return max(0, min(a_end, b_end) - max(a_start, b_start))


def best_speaker(segment: TranscriptSegment, turns: list[SpeakerTurn]) -> str | None:
    start = max(segment.start_ms, 0)
    end = max(segment.end_ms, start + 100)  # zero-length segments still get a speaker
    best, best_overlap = None, 0
    for turn in turns:
        overlap = _overlap(start, end, turn.start_ms, turn.end_ms)
        if overlap > best_overlap:
            best, best_overlap = turn.speaker, overlap
    if best is not None:
        return best
    mid = start + (end - start) // 2
    for turn in turns:
        if turn.start_ms <= mid <= turn.end_ms:
            return turn.speaker
    return None


def clean_turns(turns: list[SpeakerTurn]) -> list[SpeakerTurn]:
    """Drop empty or inverted turns and sort by start time."""
    out = [t for t in turns if t.speaker.strip() and t.end_ms > t.start_ms]
    return sorted(out, key=lambda t: (t.start_ms, t.end_ms))


def assign_speakers(
    segments: list[TranscriptSegment], turns: list[SpeakerTurn]
) -> tuple[list[TranscriptSegment], list[bool]]:
    """Returns the segments with diarization speakers and, per segment,
    whether the label came from diarization (True) or was kept from ASR."""
    turns = clean_turns(turns)
    out: list[TranscriptSegment] = []
    from_diarization: list[bool] = []
    for seg in segments:
        speaker = best_speaker(seg, turns) if turns else None
        out.append(replace(seg, speaker=speaker) if speaker else seg)
        from_diarization.append(speaker is not None)
    return out, from_diarization


def normalize_labels(segments: list[TranscriptSegment]) -> list[TranscriptSegment]:
    """``SPEAKER_00``/``speaker 3`` -> ``Speaker N`` numbered by first appearance.
    Labels that are not raw speaker ids (for example a manual name) are kept."""
    mapping: dict[str, str] = {}
    out = []
    for seg in segments:
        label = " ".join(seg.speaker.replace("_", " ").split())
        if _RAW_LABEL.match(label):
            key = label.lower()
            if key not in mapping:
                mapping[key] = f"Speaker {len(mapping) + 1}"
            label = mapping[key]
        elif not label:
            label = "Speaker"
        out.append(replace(seg, speaker=label))
    return out
