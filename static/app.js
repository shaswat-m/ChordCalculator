let currentSong = null;

const modeEl = document.getElementById("mode");
const urlBox = document.getElementById("urlBox");
const pasteBox = document.getElementById("pasteBox");
const urlInput = document.getElementById("urlInput");
const textInput = document.getElementById("textInput");
const loadBtn = document.getElementById("loadBtn");
const statusEl = document.getElementById("status");

const detectedCapoEl = document.getElementById("detectedCapo");
const sourceUrlEl = document.getElementById("sourceUrl");
const targetCapoEl = document.getElementById("targetCapo");
const preferFlatsEl = document.getElementById("preferFlats");

const songTitleEl = document.getElementById("songTitle");
const songArtistEl = document.getElementById("songArtist");
const songViewEl = document.getElementById("songView");

const SHARPS = ["C","C#","D","D#","E","F","F#","G","G#","A","A#","B"];
const FLATS  = ["C","Db","D","Eb","E","F","Gb","G","Ab","A","Bb","B"];
const NOTE_INDEX = {
  "C":0, "B#":0,
  "C#":1, "DB":1,
  "D":2,
  "D#":3, "EB":3,
  "E":4, "FB":4,
  "F":5, "E#":5,
  "F#":6, "GB":6,
  "G":7,
  "G#":8, "AB":8,
  "A":9,
  "A#":10, "BB":10,
  "B":11, "CB":11
};

function transposeNote(note, semitones, preferFlats=false) {
  const key = String(note).toUpperCase();
  if (!(key in NOTE_INDEX)) return note;
  const idx = NOTE_INDEX[key];
  let nxt = (idx + semitones) % 12;
  if (nxt < 0) nxt += 12;
  return preferFlats ? FLATS[nxt] : SHARPS[nxt];
}

function transposeChord(chord, semitones, preferFlats=false) {
  const c = String(chord || "").trim();
  if (!c) return c;
  if (/^(N\.?C\.?|NO\s*CHORD)$/i.test(c)) return c;

  const parts = c.split("/");
  const main = parts[0];
  const bass = parts.length > 1 ? parts[1] : null;
  const tMain = transposeChordPart(main, semitones, preferFlats);
  if (!bass) return tMain;
  const tBass = transposeChordPart(bass, semitones, preferFlats);
  return `${tMain}/${tBass}`;
}

function transposeChordPart(part, semitones, preferFlats) {
  const m = /^([A-G])([#b]?)/.exec(part);
  if (!m) return part;
  const root = `${m[1]}${m[2] || ""}`;
  const rest = part.slice(m[0].length);
  return `${transposeNote(root, semitones, preferFlats)}${rest}`;
}

function setStatus(msg) { statusEl.textContent = msg || ""; }

function populateCapoSelect() {
  targetCapoEl.innerHTML = "";
  for (let i = 0; i <= 11; i++) {
    const opt = document.createElement("option");
    opt.value = String(i);
    opt.textContent = String(i);
    targetCapoEl.appendChild(opt);
  }
  targetCapoEl.value = "0";
}

function toggleModeUI() {
  const mode = modeEl.value;
  urlBox.classList.toggle("hidden", mode !== "url");
  pasteBox.classList.toggle("hidden", mode !== "paste");
}

modeEl.addEventListener("change", toggleModeUI);

loadBtn.addEventListener("click", async () => {
  setStatus("Loading...");
  try {
    const mode = modeEl.value;
    let song = null;

    if (mode === "url") {
      const url = urlInput.value.trim();
      const res = await fetch("/api/parse/url", {
        method: "POST",
        headers: {"Content-Type":"application/json"},
        body: JSON.stringify({ url })
      });
      if (!res.ok) throw new Error((await res.json()).detail || "Failed");
      song = await res.json();
    } else {
      const text = textInput.value;
      const res = await fetch("/api/parse/text", {
        method: "POST",
        headers: {"Content-Type":"application/json"},
        body: JSON.stringify({ text })
      });
      if (!res.ok) throw new Error((await res.json()).detail || "Failed");
      song = await res.json();
    }

    currentSong = song;
    setStatus("Loaded.");
    renderSong();
  } catch (e) {
    setStatus(`Error: ${e.message || e}`);
  }
});

targetCapoEl.addEventListener("change", renderSong);
preferFlatsEl.addEventListener("change", renderSong);

function renderSong() {
  if (!currentSong) return;

  const detectedCapo = (currentSong.detectedCapo ?? 0);
  const targetCapo = parseInt(targetCapoEl.value, 10);
  const semitones = targetCapo - detectedCapo;
  const preferFlats = !!preferFlatsEl.checked;

  detectedCapoEl.textContent = String(currentSong.detectedCapo ?? "—");
  sourceUrlEl.textContent = currentSong.sourceUrl ?? "—";

  songTitleEl.textContent = currentSong.title || "—";
  songArtistEl.textContent = currentSong.artist || "";

  const out = [];

  for (const line of currentSong.lines) {
    if (line.type === "lyric") {
      out.push(line.text);
      continue;
    }

    if (line.type === "chordsOverLyrics") {
      const lyrics = line.lyrics || "";
      const chordLine = buildChordLine(lyrics.length, line.chords, semitones, preferFlats);
      out.push(chordLine);
      out.push(lyrics);
      continue;
    }
  }

  songViewEl.textContent = out.join("\n");
}

function buildChordLine(width, chords, semitones, preferFlats) {
  // build a monospace line by placing chord strings at positions
  let buf = Array(Math.max(0, width)).fill(" ");
  for (const token of chords) {
    const chord = transposeChord(token.chord, semitones, preferFlats);
    const pos = Math.max(0, Math.min(width, token.pos));
    // write chord into buffer
    for (let i = 0; i < chord.length; i++) {
      const idx = pos + i;
      if (idx >= buf.length) buf.push(" ");
      buf[idx] = chord[i];
    }
  }
  return buf.join("").replace(/\s+$/g, "");
}

// init
populateCapoSelect();
toggleModeUI();

// Provide a default example in paste box
textInput.value = `Capo 2

G            D
Hello darkness my old friend
Em              C
I've come to talk with you again
`;
