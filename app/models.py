from pydantic import BaseModel, Field
from typing import List, Optional, Literal


class ChordToken(BaseModel):
    chord: str
    pos: int = Field(..., ge=0)


class LineLyric(BaseModel):
    type: Literal["lyric"]
    text: str


class LineChordsOverLyrics(BaseModel):
    type: Literal["chordsOverLyrics"]
    lyrics: str
    chords: List[ChordToken]


SongLine = LineLyric | LineChordsOverLyrics


class Song(BaseModel):
    title: Optional[str] = None
    artist: Optional[str] = None
    sourceUrl: Optional[str] = None
    detectedCapo: Optional[int] = Field(default=None, ge=0, le=11)
    lines: List[SongLine]
    rawText: Optional[str] = None  # for debugging / fallback


class ParseUrlRequest(BaseModel):
    url: str


class ParseTextRequest(BaseModel):
    text: str
    sourceUrl: Optional[str] = None
