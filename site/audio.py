"""Audio: trim silence, optional tempo, timeline, and the voiceover mix."""
import json, os, subprocess, wave, struct

SR = 48000

def dur(path):
    return float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration',
                                 '-of', 'csv=p=0', path], capture_output=True, text=True).stdout.strip())

def prepare(lines, src_dir, out_dir, tempo=1.0):
    """Trim edge silence off each line, apply tempo, write 48k mono copies."""
    os.makedirs(out_dir, exist_ok=True)
    out = []
    for i, name in enumerate(lines, start=1):
        src = name if os.path.isabs(name) else f'{src_dir}/{name}'
        dst = f'{out_dir}/l{i}.wav'
        af = ("silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.05,"
              "areverse,silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.05,areverse")
        if tempo != 1.0:
            af += f",atempo={tempo}"
        subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', src, '-af', af,
                        '-ar', str(SR), '-ac', '1', dst], check=True)
        out.append(round(dur(dst), 3))
    return out

def timeline(lines, leads, tails):
    scenes = [round(leads[i] + lines[i] + tails[i], 3) for i in range(len(lines))]
    return dict(scenes=scenes, leads=leads, lines=lines, total=round(sum(scenes), 3))

def _read(path):
    with wave.open(path, 'rb') as w:
        assert w.getframerate() == SR, w.getframerate()
        n, ch, sw = w.getnframes(), w.getnchannels(), w.getsampwidth()
        raw = w.readframes(n)
    assert sw == 2
    data = struct.unpack('<%dh' % (n * ch), raw)
    if ch > 1:
        data = [sum(data[i:i + ch]) / ch for i in range(0, len(data), ch)]
    return list(data)

def mix(tl, audio_dir, out_path):
    n = int(tl['total'] * SR)
    mixbuf = [0.0] * n
    acc, starts = 0.0, []
    for i, _ in enumerate(tl['lines']):
        seg = _read(f'{audio_dir}/l{i + 1}.wav')
        st = acc + tl['leads'][i]
        starts.append(round(st, 2))
        off = int(st * SR)
        for j, v in enumerate(seg):
            k = off + j
            if k < n:
                mixbuf[k] += v
        acc += tl['scenes'][i]
    peak = max(1.0, max(abs(v) for v in mixbuf))
    g = 0.89 * 32767 / peak
    out = struct.pack('<%dh' % n, *[int(max(-32768, min(32767, v * g))) for v in mixbuf])
    with wave.open(out_path, 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes(out)
    return starts
