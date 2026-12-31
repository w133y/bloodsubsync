bloodsubsync
============

Synchronizes subtitles with video, whatever the language. This is a fork of
[ffsubsync](https://github.com/smacke/ffsubsync) by Stephen Macke, rewritten from Python in
[Blood](https://blood-lang.org). It takes the same options, writes the same subtitles, and is a single
1.7 MB program that needs nothing but ffmpeg.

~~~
bloodsubsync video.mp4 -i unsynchronized.srt -o synchronized.srt
~~~

Install
-------
Download the archive for your system from the
[latest release](https://github.com/w133y/bloodsubsync/releases/latest) and unpack it. There is nothing to
set up besides [ffmpeg](https://ffmpeg.org/download.html): `ffmpeg` and `ffprobe` have to be on the `PATH`, or
name their directory with `--ffmpeg-path`.

- Windows 10 or 11, x86-64. The program is not signed, so Windows may ask before it runs it for the first time.
- Linux x86-64 with glibc 2.34 or newer, such as Ubuntu 22.04 or Debian 12.
- macOS 15 or newer. The program is made for Intel Macs; Apple Silicon needs Rosetta 2 to run it, which is
  untested. It is not signed, so allow it once with `xattr -d com.apple.quarantine bloodsubsync`.

Build
-----
You need Blood 0.0.28 and Clang 16 or newer.

~~~
curl -fsSL https://blood-lang.org/install.sh | sh -s -- --version 0.0.28
export PATH="$HOME/.blood/bin:$PATH"

git clone https://github.com/w133y/bloodsubsync
cd bloodsubsync
blood build bloodsubsync.main -o bloodsubsync
~~~

It was tested on Linux x86_64 (Ubuntu 24.04, ffmpeg 6.1), on Windows 11 (ffmpeg 8.0) and on an Intel Mac
(macOS 15, ffmpeg 9.1). Building for Apple Silicon itself is untested.

The Windows program was built on Linux, and building on Windows itself is untested. Blood writes the code
for Windows with

~~~
blood build bloodsubsync.main --emit ir --target x86_64-pc-windows-msvc -o ir-win
~~~

and Clang and `lld-link` turn it into a program with the libraries of the Visual Studio Build Tools and the
Windows SDK. Blood's [Windows guide](https://github.com/anomalyco/blood/blob/dev/docs/windows-bootstrap.md)
has the details.

Blood does not run on Intel Macs either. Linux writes the code for them with `--target x86_64-apple-darwin`,
and `sh bootstrap.sh` in the output directory builds the program on the Mac, as
[this workflow](.github/workflows/macos.yml) does.

Use
---
The reference can be a video, an audio file, or subtitles that are already in sync, even in another
language:

~~~
bloodsubsync reference.srt -i unsynchronized.srt -o synchronized.srt
~~~

Without `-i`, the subtitles that share the video's name are found next to it. Each `movie.en.srt` becomes a
`movie.en.synced.srt`, or is replaced with `--overwrite-input`:

~~~
bloodsubsync movie.mkv
~~~

A URL that ffmpeg can open works too. For long or remote videos, listen to a few segments instead of
everything:

~~~
bloodsubsync https://example.com/video.mp4 -i in.srt -o out.srt --multi-segment-sync
~~~

Srt, ass, ssa, vtt and MicroDVD sub files can be read and written; the extension decides. The encoding of
the input is detected; if the guess is wrong, name it, as in `--encoding windows-1251`. Output is UTF-8
unless `--output-encoding` says otherwise; `same` keeps the encoding of the input.

`bloodsubsync --help` explains every option.

### When the result is off

- Commercials were cut out, scenes were added, or two discs were joined: `--split-penalty` lets the offset
  change along the way. Lower values split more eagerly; 4 to 20 are typical.
- The subtitles are more than a minute off: raise `--max-offset-seconds`.
- The framerate correction is wrong: turn it off with `--no-fix-framerate`, or search for a better ratio
  with `--gss`.
- The sound is poor: try `--vad auditok`, which goes by loudness instead of voice.
- Many files at once: `--skip-sync-on-low-quality` leaves subtitles alone when the match looks wrong.
- Your ffmpeg is version 8 or later with whisper built in: `--whisper-weights ggml-base.en.bin` syncs to a
  transcript.

How it works
------------
Time is cut into windows of 10 ms. For each window the program notes whether anybody speaks: in subtitles
because one is on screen, in sound because WebRTC's voice activity detector says so. Embedded subtitles are
used before sound when the video has any. The offset at which the two signals agree best is found with a
fast Fourier transform, once for each framerate ratio that commonly gets mixed up.

Differences from ffsubsync
--------------------------
Not ported:

- `--vad silero` and `--vad fused`, which need PyTorch;
- the graphical and browser versions, the Python library and the Docker image;
- the encodings ISO-2022 and the three-byte part of EUC-JP.

Changed on purpose:

- The exit code is 1 when a file could not be synchronized or the match is negative. ffsubsync returns 0.
- Subtitles without cues and references without speech are reported as errors instead of getting an
  arbitrary offset.
- `--vad auditok` listens to the sound as one piece. ffsubsync starts over every 100 seconds and marks too
  much as speech.
- `--whisper-weights` takes paths with a colon or a quote, which every full path on Windows has. ffmpeg 8.0
  refuses the filter ffsubsync writes for them.
- `.sub` files can be written, not only read. Extensions may be in upper case, and `.vtt` works as a
  reference.
- The encoding detector is new, so it can guess differently. On 2033 samples it was right 1993 times, the
  detector of ffsubsync (cchardet) 1816 times.
- `--make-test-case` leaves the output file in place, and the log is called `bloodsubsync.log`.

How it was checked
------------------
ffsubsync 0.5.1 served as the reference for every part:

- 38 runs on video, audio and subtitles gave byte-identical files, on Linux and on Windows. Offsets, scores
  and framerate ratios were identical too, except for the score of `--vad auditok`, for the reason above.
- 11 runs on made-up speech gave byte-identical files on an Intel Mac.
- The voice detector gave the same answers as WebRTC's C code on 24,000 windows at each of 8, 16, 32 and
  48 kHz.
- 20,000 random srt files, 6,000 styled scripts written in five formats, 150 merges and 252 random inputs
  for the signal code (alignment, splits, framerate search, loudness) gave no difference.

A video of two hours took 68 seconds against 80 with ffsubsync. Most of that is ffmpeg decoding the sound.

`blood test` runs the unit tests, which need neither ffmpeg nor Python.

License
-------
[MIT](LICENSE), like ffsubsync. The parts that follow other projects are listed in
[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
