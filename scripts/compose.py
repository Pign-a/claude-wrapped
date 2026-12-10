"""Soundtrack for wrapped.html, built only from the recordings in ./sounds (VCSL, CC0; Earshot, MIT).

Music: a 100 BPM piece played with real instrument notes (VCSL, CC0). Effects: UISFX/VCSL/Earshot
files from the same library, placed on the picture's cue times. Nothing is synthesized here: notes are
only trimmed, repitched by resampling, levelled and mixed. Writes soundtrack.wav next to this file.
"""
import json
import math
import re
import subprocess
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.signal import resample_poly

HERE = Path(__file__).resolve().parent
LIB = HERE / "sounds"                   # bundled recordings: VCSL (CC0) and Earshot (MIT)
VCSL = LIB / "07-Instrumentos" / "VCSL"
EAR = LIB / "08-Sintetizados-Earshot"
SR = 48000
BEAT = 0.5
BAR = 4 * BEAT
TIMING = json.loads((HERE / "timing.json").read_text())
cards, KEYS = TIMING["cards"], TIMING["keys"]
at_key = lambda k: starts[KEYS.index(k)] if k in KEYS else None
TOTAL = sum(cards)
starts = [sum(cards[:i]) for i in range(len(cards))]
mix = np.zeros((int(TOTAL * SR) + SR, 2))
used = set()
cache = {}


def load(path):
    if path not in cache:
        data, sr = sf.read(path, always_2d=True)
        if data.shape[1] == 1:
            data = np.repeat(data, 2, axis=1)
        data = data[:, :2]
        if sr != SR:
            g = math.gcd(sr, SR)
            data = resample_poly(data, SR // g, sr // g, axis=0)
        loud = np.flatnonzero(np.abs(data).max(axis=1) > 0.02 * np.abs(data).max())
        data = data[max(0, loud[0] - 48):]
        cache[path] = data / (np.abs(data).max() or 1)
    used.add(path)
    return cache[path]


def place(path, at, db, semitones=0.0, length=None, pan=0.0, apex=False):
    data = load(path)
    if semitones:
        ratio = 2 ** (semitones / 12)
        x = np.arange(0, len(data) - 1, ratio)
        data = np.stack([np.interp(x, np.arange(len(data)), data[:, c]) for c in (0, 1)], axis=1)
    if length:
        data = data[: int(length * SR)].copy()
        fade = min(len(data), int(0.12 * SR))
        data[-fade:] *= np.linspace(1, 0, fade)[:, None]
    if apex:
        at -= int(np.argmax(np.abs(data).max(axis=1))) / SR
    i = max(0, int(at * SR))
    chunk = data[: len(mix) - i] * 10 ** (db / 20)
    mix[i : i + len(chunk)] += chunk * [min(1, 1 - pan), min(1, 1 + pan)]


NOTES = {"C": 0, "C#": 1, "D": 2, "D#": 3, "E": 4, "F": 5, "F#": 6, "G": 7, "G#": 8, "A": 9, "A#": 10, "B": 11}


def bank(folder, contains=""):
    out = {}
    for p in sorted((VCSL / folder).glob("*.wav")):
        m = re.search(r"_([A-G]#?)(\d)_", p.name)
        if m and contains in p.name:
            out.setdefault(NOTES[m.group(1)] + 12 * int(m.group(2)), p)
    return out


marimba = bank("Marimba", "_med") or bank("Marimba")
harp = bank("Folk Harp", "_v2")
glock = bank("Glockenspiel", "medium")
kalimba = bank("Kalimba, Kenya")


def note(instrument, midi, at, db, length=None, pan=0.0):
    near = min(instrument, key=lambda k: abs(k - midi))
    place(instrument[near], at, db, midi - near, length, pan)


def files(folder, pattern="*.wav"):
    found = sorted((VCSL / folder).glob(pattern))
    if not found:
        raise SystemExit(f"no samples in {folder}")
    return found


kick = files("Bass Drum 1", "*v3_rr1*")[0]
clap = files("Claps", "Clap_rr*.wav")
shaker = files("Shaker, Small", "*Faster_Down*.wav") + files("Shaker, Small", "*Faster_Up*.wav")

# The piece moves through sections instead of looping one bar pattern: intro, verse, a second part on other
# chords, the build into the tokens card, the drop, a quiet breakdown, a lift and a last chorus.
CH = {"Am": (("A", 2), ("C", 4), ("E", 4), ("A", 4)), "F": (("F", 2), ("C", 4), ("F", 4), ("A", 4)),
      "C": (("C", 2), ("C", 4), ("E", 4), ("G", 4)), "G": (("G", 2), ("B", 3), ("D", 4), ("G", 4)),
      "Em": (("E", 2), ("B", 3), ("E", 4), ("G", 4))}
mid = lambda n: NOTES[n[0]] + 12 * n[1]
HA = {"Am": [(0, ("E", 4)), (1.5, ("A", 4)), (2.5, ("G", 4))], "F": [(0, ("F", 4)), (1.5, ("C", 4)), (3, ("D", 4))],
      "C": [(0, ("E", 4)), (1.5, ("G", 4)), (2.5, ("C", 4))], "G": [(0, ("D", 4)), (2, ("B", 3)), (3, ("G", 3))]}
HB = {"F": [(0, ("C", 5)), (1.5, ("A", 4)), (3, ("F", 4))], "G": [(0, ("D", 5)), (1.5, ("B", 4)), (2.5, ("G", 4))],
      "Em": [(0, ("B", 4)), (1, ("G", 4)), (2.5, ("E", 4))], "Am": [(0, ("C", 5)), (1.5, ("B", 4)), (2, ("A", 4)), (3, ("E", 4))],
      "C": [(0, ("E", 5)), (1, ("D", 5)), (1.5, ("C", 5)), (3, ("G", 4))]}
P1, P2, P3 = [1, 2, 3, 2, 1, 2, 3, 2], [1, 3, 2, 3, 1, 3, 2, 3], [3, 2, 1, None, 3, 1, 2, None]
DROP = int(round(starts[TIMING["drop"]] / BAR))   # the tokens card (or the middle one)
END = int(round(starts[-1] / BAR))               # the summary card
# from bar, chords, hook, hook octave, hook instrument, arpeggio, bass, shaker, drums, harp.
# The plan stretches to any number of cards: intro, verse blocks that alternate two progressions, a one-bar
# build into the drop, the drop, a quiet breakdown, a lift and a last chorus.
SECTIONS = []
b = 0
if DROP >= 6:
    SECTIONS += [(0, ["Am", "F"], HA, 0, kalimba, P1, False, False, None, False),
                 (2, ["C", "G"], None, 0, kalimba, P1, True, True, None, False)]
    b = 4
blocks = [(["Am", "F", "C", "G"], HA, P1, "full"), (["F", "G", "Em", "Am"], HB, P2, "light")]
k = 0
while b < DROP - 1:
    chords, hook, arp, drums = blocks[k % 2]
    length = min(4, DROP - 1 - b)
    if length < 4:
        chords, hook, arp, drums = ["F", "C", "G", "C"][:length], HA, P3, "full"
    SECTIONS.append((b, chords[:length], hook, 0, kalimba, arp, True, True, drums, False))
    b += length
    k += 1
SECTIONS.append((DROP - 1, ["G"], None, 0, kalimba, P1, True, True, "build", False))
L = END - DROP
final = 4 if L >= 10 else 0
mid_bars = L - final
drop_len = min(8, mid_bars)
brk = min(4, mid_bars - drop_len)
lift = mid_bars - drop_len - brk
SECTIONS.append((DROP, (["Am", "F", "C", "G"] * 4)[:drop_len], HA, 12, kalimba, P1, True, True, "full", True))
if brk:
    SECTIONS.append((DROP + drop_len, ["F", "G", "Em", "Am"][:brk], HB, 12, glock, P3, True, False, None, True))
if lift:
    SECTIONS.append((DROP + drop_len + brk, (["F", "G", "C", "G"] * 4)[:lift], HB, 12, kalimba, P2, True, True, "light", True))
if final:
    SECTIONS.append((END - 4, ["Am", "F", "C", "G"], HA, 12, kalimba, P1, True, True, "full", True))
for k, (b0, chords, hook, octave, inst, arp, bass, shake, drums, harp_on) in enumerate(SECTIONS):
    b1 = SECTIONS[k + 1][0] if k + 1 < len(SECTIONS) else END
    for bar in range(b0, min(b1, END)):
        t0, name = bar * BAR, chords[(bar - b0) % len(chords)]
        chord = CH[name]
        soft = drums is None and bar >= DROP              # the breakdown is quieter
        for step, index in enumerate(arp):
            if index is not None:
                note(marimba, mid(chord[index]), t0 + step * BEAT / 2, (-17 if step % 2 else -14) - (4 if soft else 0), 0.7, -0.25)
        if bass:
            for beat in ((0, 2.5) if drums != "light" else (0, 1.5, 2.5)):
                note(marimba, mid(chord[0]), t0 + beat * BEAT, -9 - (3 if soft else 0), 1.1)
        if hook and name in hook:
            for beat, n in hook[name]:
                note(inst, mid(n) + octave, t0 + beat * BEAT, -12 if inst is kalimba else -16, 1.2, 0.25)
        if shake:
            for i in range(8):
                if drums == "light" and i % 2:
                    continue
                place(shaker[(bar + i) % len(shaker)], t0 + i * BEAT / 2, -27 if i % 2 else -23, pan=0.35, length=0.25)
        if drums == "full":
            for beat in ((0, 2) if bar % 4 != 3 else (0, 1.5, 2)):   # a pickup kick every fourth bar
                place(kick, t0 + beat * BEAT, -13, length=0.5)
            for beat in (1, 3):
                place(clap[(bar + beat) % len(clap)], t0 + beat * BEAT, -21, length=0.35)
            if bar == b1 - 1 and b1 < END:                # fill into the next section
                for i in range(4):
                    place(clap[i % len(clap)], t0 + 3 * BEAT + i * BEAT / 4, -26 + i * 1.5, length=0.2)
        elif drums == "light":
            place(kick, t0, -15, length=0.5)
            place(clap[bar % len(clap)], t0 + 3 * BEAT, -24, length=0.35)
        elif drums == "build":
            for i in range(8):
                place(clap[i % len(clap)], t0 + 2 * BEAT + i * BEAT / 4, -28 + i * 1.6, length=0.2)
        if harp_on:
            note(harp, mid(chord[1]) - 12, t0, -17, 2.4, -0.1)
            if b0 == END - 4:                           # last chorus: a high answer on beat 3
                note(glock, mid(chord[3]) + 12, t0 + 2 * BEAT, -24, 1.0, -0.2)

# ending: one rolled C chord that rings out
for i, n in enumerate([("C", 2), ("G", 2), ("C", 3), ("E", 3), ("G", 3), ("C", 4), ("E", 4)]):
    note(harp, mid(n), END * BAR + i * 0.055, -11, 4.6)
note(marimba, mid(("C", 2)), END * BAR, -9, 2.5)
place(kick, END * BAR, -12, length=1.2)
note(glock, mid(("C", 6)), END * BAR + 0.45, -22, 3.0)
music = mix

def chord_at(bar):
    """The chord the music plays at a bar, so a chime on a card always belongs to it."""
    for k in range(len(SECTIONS) - 1, -1, -1):
        b0, chords = SECTIONS[k][0], SECTIONS[k][1]
        if bar >= b0:
            return chords[(bar - b0) % len(chords)] if bar < END else "C"
    return "Am"

mix = np.zeros_like(music)                            # effects go to their own bus


def effect(folder, pattern="*.wav"):
    found = sorted((EAR / folder).glob(pattern))
    if not found:
        raise SystemExit(f"no effect in {folder}")
    return found[0]


swoosh = effect("whoosh_fast")
for start in starts[1:]:
    place(swoosh, start - 0.05, -22, apex=True, length=0.7)
for i, start in enumerate(starts[:-1]):
    note(glock, mid(CH[chord_at(int((start + 0.35) / BAR))][2]) + 12, start + 0.35, -25, 1.2, 0.15)
pop = effect("pro_pop")
for i in range(TIMING.get("milestones", 0)):        # each milestone of the timeline lands
    place(pop, starts[KEYS.index("milestones")] + 0.95 + TIMING["milestone_gap"] * i, -19, length=0.4, semitones=i)
for key in ("prompts", "hours", "record", "streak", "commits", "tools", "topics"):   # a counter lands on its number
    if at_key(key) is not None:
        place(pop, at_key(key) + 1.5, -17, length=0.4)
if at_key("plugin") is not None:                     # plugin tiles
    for i in range(2):
        place(pop, at_key("plugin") + 1.8 + 0.12 * i, -19, length=0.4, semitones=i * 2)
if at_key("agents") is not None:                     # agent tiles (they glide in from the tools card when it comes right before)
    a0 = 0.45 if KEYS.index("agents") > 0 and KEYS[KEYS.index("agents") - 1] == "tools" else 0.95
    for i in range(4):
        place(pop, at_key("agents") + a0 + 0.06 * i, -20, length=0.4, semitones=i * 2)
riser = effect("pro_riser")
data = load(riser)
place(riser, starts[TIMING["drop"]] - len(data) / SR - 0.06, -21)
place(effect("pro_impact"), starts[TIMING["drop"]], -15, length=1.8)

MUSIC_DB = -6                                         # the music sits this far under where it used to be


def finish(x):
    x = x[: int(TOTAL * SR)].copy()
    tail = int(2.0 * SR)
    x[-tail:] *= np.linspace(1, 0, tail)[:, None] ** 1.5
    center, side = (x[:, 0] + x[:, 1]) / 2, (x[:, 0] - x[:, 1]) / 2 * 0.45   # narrower stereo
    return np.stack([center + side, center - side], axis=1)


def lufs(x):
    tmp = HERE / "_lufs.wav"
    sf.write(tmp, x, SR, subtype="FLOAT")
    err = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(tmp), "-af", "ebur128", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    tmp.unlink()
    return float(re.findall(r"I:\s+(-?[\d.]+) LUFS", err)[-1])


# One gain for both buses, the one the full-level mix needs to reach -24 LUFS: the effects stay exactly as loud as
# before and only the music drops by MUSIC_DB (normalizing the quieter sum would just push the music back up).
gain = 10 ** ((-23.3 - lufs(finish(music + mix))) / 20)
mix = finish(music * 10 ** (MUSIC_DB / 20) + mix) * gain
peak = np.abs(mix).max()
if peak > 0.7:                                        # keep about -3 dB of headroom
    mix *= 0.7 / peak
sf.write(HERE / "soundtrack.wav", mix, SR, subtype="PCM_16")
(HERE / "sounds_used.txt").write_text("\n".join(sorted(str(p.relative_to(LIB)) for p in used)), encoding="utf-8")
print(f"{TOTAL:.1f} s | drop en {starts[TIMING['drop']]:.1f} s | final en {END * BAR:.1f} s | {len(used)} grabaciones")
