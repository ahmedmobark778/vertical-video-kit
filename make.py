#!/usr/bin/env python3
"""Shadow Exploit video toolkit — single entry point.

    python3 make.py spec.json              # full build
    python3 make.py spec.json prep         # audio prep + timeline only
    python3 make.py spec.json render 0 350 out.mp4
    python3 make.py spec.json mix          # voiceover wav only
    python3 make.py spec.json mux          # silent + vo -> final, faststart checked

A spec describes the video: output path, the audio lines, the scenes, and the
end card. See README.md and specs/app-promo.json.
"""
import json, os, subprocess, struct, sys, glob

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from shadowvideo import audio as A
from shadowvideo import video as V

DEFAULT_LEADS = [0.55, 0.40, 0.35, 0.35, 0.40, 0.40, 0.60]
DEFAULT_TAILS = [0.40, 0.45, 0.40, 0.45, 0.50, 0.55, 1.30]

def load_spec(path):
    spec = json.load(open(path))
    spec.setdefault('assets_dir', os.path.join(HERE, 'assets'))
    spec.setdefault('work_dir', os.path.join(HERE, 'out', os.path.basename(path).replace('.json', '')))
    spec.setdefault('fps', 30)
    spec.setdefault('size', [1080, 1920])
    os.makedirs(spec['work_dir'], exist_ok=True)
    n = len(spec['scenes'])
    leads = spec.get('leads') or (DEFAULT_LEADS * 4)[:n]
    tails = spec.get('tails') or (DEFAULT_TAILS * 4)[:n]
    spec['_leads'], spec['_tails'] = leads, tails
    return spec

def timeline_path(spec):
    return os.path.join(spec['work_dir'], 'timeline.json')

def cmd_prep(spec):
    lines = [s['audio'] for s in spec['lines']]
    src = spec.get('tts_dir', spec['work_dir'])
    audio_dir = os.path.join(spec['work_dir'], 'audio')
    durs = A.prepare(lines, src, audio_dir, spec.get('tempo', 1.0))
    tl = A.timeline(durs, spec['_leads'], spec['_tails'])
    json.dump(tl, open(timeline_path(spec), 'w'), indent=1)
    print(json.dumps(tl, indent=1))
    return tl

def get_timeline(spec):
    p = timeline_path(spec)
    if not os.path.exists(p):
        return cmd_prep(spec)
    return json.load(open(p))

def cmd_render(spec, start, end, out):
    tl = get_timeline(spec)
    return V.render(spec, tl, spec['assets_dir'], start, end, out)

def cmd_mix(spec):
    tl = get_timeline(spec)
    vo = os.path.join(spec['work_dir'], 'vo.wav')
    starts = A.mix(tl, os.path.join(spec['work_dir'], 'audio'), vo)
    print('starts', starts, 'total', tl['total'])
    return vo

def check_faststart(path):
    order = []
    with open(path, 'rb') as f:
        while True:
            h = f.read(8)
            if len(h) < 8:
                break
            sz, typ = struct.unpack('>I4s', h)
            if sz == 1:
                sz = struct.unpack('>Q', f.read(8))[0]
                f.seek(sz - 16, 1)
            else:
                f.seek(sz - 8, 1)
            order.append(typ.decode('latin1'))
    print('atom order:', ' '.join(order[:5]))
    if order[:2] != ['ftyp', 'moov']:
        raise SystemExit('FAIL: moov is not right after ftyp — the file will not stream')
    return True

def cmd_mux(spec, silent=None):
    vo = os.path.join(spec['work_dir'], 'vo.wav')
    silent = silent or os.path.join(spec['work_dir'], 'silent.mp4')
    out = spec['out']
    os.makedirs(os.path.dirname(out) or '.', exist_ok=True)
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', silent, '-i', vo, '-c:v', 'copy',
                    '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', out],
                   check=True)
    check_faststart(out)
    print('wrote', out, os.path.getsize(out), 'bytes')
    return out

def cmd_all(spec):
    tl = get_timeline(spec)
    total_frames = int(tl['total'] * spec['fps'])
    chunk = spec.get('chunk_frames', 350)
    segs = []
    for i, start in enumerate(range(0, total_frames, chunk)):
        end = min(total_frames, start + chunk)
        seg = os.path.join(spec['work_dir'], f'seg{i}.mp4')
        cmd_render(spec, start, end, seg)
        segs.append(seg)
    listing = os.path.join(spec['work_dir'], 'segs.txt')
    with open(listing, 'w') as f:
        for s in segs:
            f.write(f"file '{s}'\n")
    silent = os.path.join(spec['work_dir'], 'silent.mp4')
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-f', 'concat', '-safe', '0', '-i', listing,
                    '-c', 'copy', silent], check=True)
    cmd_mix(spec)
    cmd_mux(spec, silent)
    stills = os.path.join(spec['work_dir'], 'stills')
    V.render(spec, tl, spec['assets_dir'], 0, 1, os.path.join(spec['work_dir'], 'ignore.mp4'),
             stills_dir=stills)
    print('stills in', stills)

def main():
    spec = load_spec(sys.argv[1])
    cmd = sys.argv[2] if len(sys.argv) > 2 else 'all'
    if cmd == 'prep':
        cmd_prep(spec)
    elif cmd == 'render':
        cmd_render(spec, int(sys.argv[3]), int(sys.argv[4]), sys.argv[5])
    elif cmd == 'mix':
        cmd_mix(spec)
    elif cmd == 'mux':
        cmd_mux(spec)
    elif cmd == 'all':
        cmd_all(spec)
    else:
        raise SystemExit(f'unknown command {cmd}')

if __name__ == '__main__':
    main()
