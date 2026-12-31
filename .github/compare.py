"""Runs bloodsubsync and ffsubsync on the same made-up video and compares the subtitles they write.

usage: compare.py BLOODSUBSYNC FFSUBSYNC
Needs ffmpeg, and `say` (macOS) or `espeak-ng` to speak.
"""
import os
import random
import shutil
import subprocess
import sys
import tempfile
import wave
from concurrent.futures import ThreadPoolExecutor

RATE = 48000
POOL = ThreadPoolExecutor(min(4, os.cpu_count() or 1))
WORDS = "water river morning letter window garden captain story winter mountain answer music island signal".split()


def speak(text, path):
    if shutil.which("say"):
        command = ["say", "-o", path, f"--data-format=LEI16@{RATE}", text]
    else:
        command = ["espeak-ng", "-w", path + ".wav", text]
    subprocess.run(command, check=True)
    if command[0] != "say":
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", path + ".wav", "-ar", str(RATE), "-ac", "1", path], check=True)
    with wave.open(path) as w:
        return w.readframes(w.getnframes())


def stamp(seconds):
    ms = round(seconds * 1000)
    return "%02d:%02d:%02d,%03d" % (ms // 3600000, ms // 60000 % 60, ms // 1000 % 60, ms % 1000)


def srt(path, cues, clock):
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        for i, (start, end, text) in enumerate(cues):
            f.write(f"{i + 1}\n{stamp(clock(start))} --> {stamp(clock(end))}\n{text}\n\n")


def make(folder):
    """A few minutes of speech with pauses, as sound, as a video with subtitles, and as shifted subtitles."""
    rnd = random.Random(1)
    os.chdir(folder)
    sound = bytearray(RATE * 2 * 12)
    cues = []
    texts = [" ".join(rnd.choices(WORDS, k=rnd.randint(3, 9))) for _ in range(45)]
    for text, spoken in zip(texts, POOL.map(speak, texts, [f"cue{i}.wav" for i in range(45)])):
        start = len(sound) / (2 * RATE)
        sound += spoken
        cues.append((start, len(sound) / (2 * RATE), text))
        sound += bytes(2 * int(RATE * rnd.choice([0.2, 0.6, 1.5, 4.0])))
    with wave.open("sound.wav", "wb") as w:
        w.setparams((1, 2, RATE, 0, "NONE", ""))
        w.writeframes(sound)
    middle = cues[len(cues) // 2][0]
    srt("true.srt", cues, lambda t: t)
    srt("late.srt", cues, lambda t: t + 6.4)
    srt("fast.srt", cues, lambda t: t * 24 / 25)
    srt("split.srt", cues, lambda t: t + (2 if t < middle else 9))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", "sound.wav", "-i", "true.srt", "-c:a", "flac", "-c:s", "srt", "video.mkv"], check=True)


CASES = [
    ["video.mkv", "-i", "late.srt"],
    ["video.mkv", "-i", "late.srt", "--reference-stream", "a:0"],
    ["sound.wav", "-i", "late.srt"],
    ["sound.wav", "-i", "fast.srt"],
    ["sound.wav", "-i", "fast.srt", "--gss"],
    ["sound.wav", "-i", "split.srt", "--split-penalty"],
    ["sound.wav", "-i", "late.srt", "--multi-segment-sync", "--segment-count", "3"],
    ["sound.wav", "-i", "late.srt", "--vad", "webrtc", "--frame-rate", "16000"],
    ["true.srt", "-i", "fast.srt"],
    ["true.srt", "-i", "late.srt", "--merge-with-reference"],
    ["true.srt", "-i", "split.srt", "--split-penalty"],
]


def written(program, case, out):
    subprocess.run([program, *case, "-o", out], stdin=subprocess.DEVNULL, stderr=subprocess.DEVNULL, stdout=subprocess.DEVNULL)
    if os.path.exists(out):
        with open(out, "rb") as f:
            return f.read()


def main():
    programs = [os.path.abspath(shutil.which(p) or p) for p in sys.argv[1:3]]
    different = 0
    with tempfile.TemporaryDirectory() as folder:
        make(folder)
        runs = [[POOL.submit(written, p, case, f"out{i}-{k}.srt") for k, p in enumerate(programs)] for i, case in enumerate(CASES)]
        for case, (ours, theirs) in zip(CASES, runs):
            same = ours.result() is not None and ours.result() == theirs.result()
            different += not same
            print("same     " if same else "DIFFERENT", " ".join(case), flush=True)
        os.chdir("/")
    sys.exit(1 if different else 0)


main()
