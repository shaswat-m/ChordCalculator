import re
from typing import List, Optional, Tuple

import httpx
from bs4 import BeautifulSoup

from .models import Song, LineLyric, LineChordsOverLyrics, ChordToken
from .security import validate_public_http_url


CAPO_RE = re.compile(r"\bcapo\b\D{0,10}(\d{1,2})\b", re.IGNORECASE)

# A permissive chord token regex:
# Root: A-G with optional #/b, then common suffix chars, optional slash bass.
CHORD_TOKEN_RE = re.compile(
    r"""
    (?P<chord>
      (?:                                   # Root note
        [A-G](?:\#|b)?                      # A, Bb, C#, etc.
      )
      (?:                                   # Quality / extensions (optional)
        (?:maj|min|m|dim|aug|sus)?\d*        # m, maj7, dim, sus4, etc.
        (?:\([^)]*\))?                       # optional parenthetical like (add9)
        (?:add\d+)?                           # add9, add11
        (?:sus\d+)?                           # sus2, sus4
        (?:maj\d+)?                           # maj7
        (?:m(?:aj)?\d+)?                      # m7, m9, maj handled above too
        (?:dim\d*)?                           # dim, dim7
        (?:aug\d*)?                           # aug, aug7
        (?:[0-9]+)?                           # bare numbers: 7, 9, 13
        (?:[b#]\d+)*                          # alterations: b5 #9 etc.
        (?:no\d+)?                            # no3 etc.
        (?:\/[A-G](?:\#|b)?)?                 # slash bass
      )?
    )
    """,
    re.VERBOSE
)

def fetch_html(url: str, timeout_s: float = 12.0) -> str:
    validate_public_http_url(url)
    headers = {
        "User-Agent": "capo-offset/1.0 (+educational project)",
        "Accept": "text/html,application/xhtml+xml",
    }
    with httpx.Client(follow_redirects=True, timeout=timeout_s, headers=headers) as client:
        r = client.get(url)
        r.raise_for_status()
        return r.text


def extract_best_text(html: str) -> str:
    soup = BeautifulSoup(html, "html.parser")

    # Prefer <pre> blocks (common for chord sheets)
    pres = soup.find_all("pre")
    if pres:
        chunks = []
        for p in pres:
            t = p.get_text("\n", strip=False)
            if t and len(t.strip()) > 0:
                chunks.append(t)
        if chunks:
            return "\n\n".join(chunks)

    # Remove scripts/styles and take body text
    for tag in soup(["script", "style", "noscript"]):
        tag.decompose()

    body = soup.body or soup
    text = body.get_text("\n", strip=False)
    # Normalize too many blank lines
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip("\n")


def detect_capo(text: str) -> Optional[int]:
    m = CAPO_RE.search(text)
    if not m:
        return None
    try:
        n = int(m.group(1))
        if 0 <= n <= 11:
            return n
    except ValueError:
        return None
    return None

def is_probable_chord_line(line: str) -> bool:
    s = line.rstrip("\n")
    if not s.strip():
        return False

    tokens = list(CHORD_TOKEN_RE.finditer(s))
    if len(tokens) < 1:
        return False

    matched_len = sum(len(m.group("chord")) for m in tokens)
    non_space_len = len(re.sub(r"\s+", "", s))
    if non_space_len == 0:
        return False

    ratio = matched_len / non_space_len

    # chord lines usually have fewer lowercase letters than lyric lines
    letters = [ch for ch in s if ch.isalpha()]
    lower = sum(1 for ch in letters if ch.islower())
    upper = sum(1 for ch in letters if ch.isupper())

    return ratio > 0.40 and lower <= upper + 6

def chord_positions(chord_line: str) -> List[ChordToken]:
    out: List[ChordToken] = []
    for m in CHORD_TOKEN_RE.finditer(chord_line):
        chord = m.group("chord")
        # Filter obvious false positives:
        # single letters that are likely not chords (rare), but keep A-G is valid chord.
        out.append(ChordToken(chord=chord, pos=m.start()))
    return out


def parse_text_to_song(text: str, source_url: Optional[str] = None) -> Song:
    capo = detect_capo(text)

    lines_raw = text.splitlines()
    lines: List[LineLyric | LineChordsOverLyrics] = []

    i = 0
    while i < len(lines_raw):
        line = lines_raw[i].rstrip("\n")

        # Skip huge blocks of junk whitespace, but preserve blank lines as lyric lines for spacing
        if i + 1 < len(lines_raw) and is_probable_chord_line(line):
            next_line = lines_raw[i + 1].rstrip("\n")
            # Pair chord line with following lyric line (even if lyric line is blank, but that’s less useful)
            if next_line.strip():
                chords = chord_positions(line)
                lines.append(LineChordsOverLyrics(type="chordsOverLyrics", lyrics=next_line, chords=chords))
                i += 2
                continue

        # Normal lyric/blank line
        lines.append(LineLyric(type="lyric", text=line))
        i += 1

    # Optional: attempt to detect title/artist from first non-empty lines
    title, artist = _guess_title_artist(lines_raw)

    return Song(
        title=title,
        artist=artist,
        sourceUrl=source_url,
        detectedCapo=capo,
        lines=lines,
        rawText=text
    )


def _guess_title_artist(lines_raw: List[str]) -> Tuple[Optional[str], Optional[str]]:
    # super basic heuristic: first 2 non-empty lines that are short
    non_empty = [l.strip() for l in lines_raw if l.strip()]
    if not non_empty:
        return None, None
    title = non_empty[0][:120]
    artist = None
    if len(non_empty) > 1 and len(non_empty[1]) < 80:
        # if line looks like "Artist - Title" don't double count
        artist = non_empty[1][:120]
    return title, artist


async def parse_song_from_url(url: str) -> Song:
    html = fetch_html(url)
    text = extract_best_text(html)
    return parse_text_to_song(text, source_url=url)
