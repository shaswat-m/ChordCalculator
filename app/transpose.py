import re

_NOTE_INDEX = {
    "C": 0, "B#": 0,
    "C#": 1, "DB": 1,
    "D": 2,
    "D#": 3, "EB": 3,
    "E": 4, "FB": 4,
    "F": 5, "E#": 5,
    "F#": 6, "GB": 6,
    "G": 7,
    "G#": 8, "AB": 8,
    "A": 9,
    "A#": 10, "BB": 10,
    "B": 11, "CB": 11,
}

_SHARPS = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
_FLATS  = ["C", "Db", "D", "Eb", "E", "F", "Gb", "G", "Ab", "A", "Bb", "B"]

_ROOT_RE = re.compile(r"^([A-G])([#b]?)")


def transpose_note(note: str, semitones: int, prefer_flats: bool = False) -> str:
    key = note.upper()
    if key not in _NOTE_INDEX:
        return note
    idx = _NOTE_INDEX[key]
    nxt = (idx + semitones) % 12
    return _FLATS[nxt] if prefer_flats else _SHARPS[nxt]


def transpose_chord(chord: str, semitones: int, prefer_flats: bool = False) -> str:
    c = chord.strip()
    if not c:
        return c
    if re.match(r"^(N\.?C\.?|NO\s*CHORD)$", c, re.IGNORECASE):
        return c

    if "/" in c:
        main, bass = c.split("/", 1)
        return f"{_transpose_part(main, semitones, prefer_flats)}/{_transpose_part(bass, semitones, prefer_flats)}"
    return _transpose_part(c, semitones, prefer_flats)


def _transpose_part(part: str, semitones: int, prefer_flats: bool) -> str:
    m = _ROOT_RE.match(part)
    if not m:
        return part
    root = (m.group(1) + (m.group(2) or "")).strip()
    rest = part[m.end():]
    new_root = transpose_note(root, semitones, prefer_flats)
    return f"{new_root}{rest}"

