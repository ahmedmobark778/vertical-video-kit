# أداة الفيديو — شادو إكسبلويت

One screen: type the script (one line per scene), give each line its audio, press
build. It renders a vertical 1080x1920 mp4 with the channel's frame, word-by-word
captions, the end card, and the voiceover mixed onto the timeline.

Built on [vertical-video-kit](https://github.com/ahmedmobark778/vertical-video-kit)
(MIT). The renderer is the repo's `shadowvideo` package, unmodified; `pipeline.py`
drives it and counts frames as they are written, so the progress bar on the page is
the real encoder position, not a timer.

## Endpoints

- `GET /` — the page
- `POST /api/build` — multipart: `preset`, `lines` (JSON array), `link`, `audio0..N`,
  optional `character`
- `GET /api/jobs/<id>` — phase, frames written, total frames, eta
- `GET /api/jobs/<id>/video` — the mp4 (`?download=1` to save it)

One render at a time, jobs kept in `/tmp` (ephemeral). Free CPU instance: 2 vCPU,
16 GB. A 45 second video is ~1360 frames.

## Run it

Free CPU instance: 2 vCPU, 16 GB. One render at a time. A 45 s video is ~1360 frames.

- **Docker, anywhere:** `docker build -t video-kit . && docker run -p 7860:7860 video-kit`
- **Phone, no host:** `./termux.sh` in Termux (needs Python, ffmpeg, Pillow with libraqm,
  and the Noto Arabic + DejaVu fonts).
- **Render:** the repo ships `render.yaml`. The free instance is 0.1 CPU / 512 MB, which
  renders a 45 s video in roughly 15-20 minutes; the $7 Starter (0.5 CPU) does it in 4-5.

Measured on one vCPU (Xeon 8375C, x264 medium crf19): 651 frames in 50 s = 13 fps,
peak RSS 164 MB for a 21.7 s video, 300 MB-ish for 45 s.
