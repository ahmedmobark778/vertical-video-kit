# vertical-video-kit

Build a vertical 1080x1920 video for short-form feeds from a script and one audio
file per line: brand frame, Arabic (or any RTL) captions that appear word by word
as they are spoken, a phone mockup that plays a real screen recording or animates
inside your own app screenshot, an end card, and a voiceover mixed onto the
timeline. It writes an mp4 with the `moov` atom first (faststart) and refuses to
finish if that is wrong.

It does not generate speech. You bring the voice: one wav per line.

## Requirements

- Python 3 with Pillow
- ffmpeg with libx264 and aac
- Arabic fonts, at the paths set at the top of `shadowvideo/brand.py`:
  Noto Kufi Arabic (Black, Bold) and Noto Sans Arabic (Bold, SemiBold), plus
  DejaVu Sans (Bold, Mono Bold) for Latin text. On Debian/Ubuntu these come from
  `fonts-noto-core` and `fonts-dejavu-core`.

## Make a video

```bash
python3 make.py specs/example.json
```

That runs the whole build: trim each line and apply the tempo, derive the
timeline from the real audio, render, mix the voiceover, mux with faststart,
and write stills to `out/<spec>/stills/`.

Stages, when you want them separately:

```bash
python3 make.py specs/example.json prep                 # audio + timeline.json
python3 make.py specs/example.json render 0 350 out/a.mp4
python3 make.py specs/example.json mix                  # voiceover wav
python3 make.py specs/example.json mux                  # silent + voice -> spec["out"]
```

## The spec

One entry in `lines` per audio file, one scene per line, in the same order.

```json
{
  "out": "out/example.mp4",
  "tts_dir": "audio_lines",
  "tempo": 1.1,
  "fps": 30,
  "size": [1080, 1920],
  "brand": "YOUR BRAND",
  "series": "SERIES NAME",
  "end_card": {"pill": "link in the first comment", "follow": "follow for more"},
  "lines": [
    {"audio": "l1.wav", "text": "first spoken line, word for word"}
  ],
  "scenes": [
    {"kind": "hook", "head": "BIG OPENING LINE", "sub": "small supporting line"}
  ]
}
```

- `tts_dir` — folder holding the wavs named in `lines`.
- `tempo` — playback rate applied to every line (1.0 leaves it alone).
- `brand` — the wordmark in the top chip.
- `series` — optional pill under the wordmark.
- `leads` / `tails` — optional per-scene seconds of silence before and after each
  line. Defaults are in `make.py`.

Scene kinds:

| kind | what it draws |
| --- | --- |
| `hook` | headline, sub, portrait in a glow |
| `diagram` | phone to server to network, with a pulse |
| `panel` | a card: `bubble`, `urlbar`, `scan`, `grid`, `verdict` or `warn` |
| `app` | your app screenshot in a phone frame, with the connect button animating |
| `recording` | a real screen recording inside the same phone frame |
| `install` | file card with a download arrow and step lines |
| `end` | portrait, pill, follow line |

Any scene can carry `"text"` (panel scenes do): the spoken line, shown word by
word, timed by character count across that scene's audio. The wrap is computed
from the whole line, so nothing jumps as words appear.

## How the timing works

Every scene's duration is `lead + real audio length + tail`, measured from the wav
after trimming edge silence. There is no hand timing: change the audio and the
video follows. The voiceover is mixed at those same offsets.

## Honest limits

- No text-to-speech. You supply the voice.
- The word-by-word timing is estimated by character count within a line, not by
  forced alignment. On a long line the highlight can run slightly ahead or behind
  the voice.
- Captions are one line of text per scene, wrapped; there is no karaoke-style
  per-word highlighting, and no automatic translation.
- The Arabic shaping and RTL order come from Pillow's `libraqm` build. Without it
  Arabic will render disconnected and in the wrong order.
- Rendering is CPU-only and slow: roughly 5 fps at 1080x1920, so a 40 second video
  takes a few minutes.
- The app scene animates a connect button over your screenshot. It does not
  interact with a real app and cannot show real data.

## Artwork

`assets/` ships empty on purpose. Drop in `character-head.png` and
`character-full.png` for the corner portrait and the end card; with no files the
toolkit draws a neutral silhouette. `app-full.png` (your app screenshot) is
optional too. See `assets/README.md`.

## Licence

MIT. See LICENSE.
