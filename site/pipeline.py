"""Build one video from the form input, with progress counted in real frames."""
import json, os, re, shutil, struct, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import audio as A
import video as V
import brand as B

FPS = 30

# Latin-only strings (a URL, "VirusTotal") drawn in the Arabic font come out as
# empty boxes. Send those to the Latin face instead.
_AR = re.compile(r'[\u0600-\u06FF]')
_orig_text_img = B.text_img


def _text_img(txt, path, size, fill, rtl=True, spacing=0):
    if txt and not _AR.search(txt) and path in (B.F_ARB, B.F_ARS, B.F_BLACK, B.F_KBOLD):
        return _orig_text_img(txt, B.F_LAT, size, fill, False, spacing)
    return _orig_text_img(txt, path, size, fill, rtl, spacing)


B.text_img = _text_img
DEFAULT_LEADS = [0.55, 0.40, 0.35, 0.35, 0.40, 0.40, 0.60]
DEFAULT_TAILS = [0.40, 0.45, 0.40, 0.45, 0.50, 0.55, 1.30]

_CLAUSE = re.compile(r'(?<=[؟!?\.…])\s+|\s*[،؛]\s*')


def clauses(text):
    parts = [p.strip(' .،؛') for p in _CLAUSE.split(text.strip())]
    return [p for p in parts if p]


def split_title(line, head_max=8, sub_max=7):
    """On-screen headline and subtitle taken from the spoken line itself."""
    parts = clauses(line)
    if not parts:
        return line.strip()[:40], ''
    head = parts[0]
    rest = parts[1:]
    while rest and len(head.split()) < 3 and len(head.split()) + len(rest[0].split()) <= head_max:
        head += ' ' + rest.pop(0)
    words = head.split()
    if len(words) > head_max:
        head = ' '.join(words[:head_max])
    sub = ''
    while rest and len(sub.split()) < 3:
        nxt = rest.pop(0)
        sub = (sub + ' ' + nxt).strip()
    if len(sub.split()) > sub_max:
        sub = ' '.join(sub.split()[:sub_max])
    return head, sub


def _norm(s):
    return re.sub(r'\s+', ' ', (s or '').strip())


def build_spec(template, lines, work_dir):
    """Line i is scene i. A line whose text still matches the shipped template
    keeps that template's card (its props and headlines), so reusing the current
    script reproduces the current look exactly. Any other line gets a generic
    card titled with its own words, so a new script never shows old content."""
    tpl_lines = [_norm(l.get('text', '')) for l in template.get('lines', [])]
    tpl_scenes = template.get('scenes', [])
    n = len(lines)
    scenes = []
    for i, line in enumerate(lines):
        same = i < len(tpl_lines) and tpl_lines[i] == _norm(line) and i < len(tpl_scenes)
        if same and not (i == n - 1 and tpl_scenes[i].get('kind') != 'end'):
            sc = dict(tpl_scenes[i])
            sc['text'] = line
        else:
            head, sub = split_title(line)
            if i == 0:
                sc = {'kind': 'hook', 'head': head, 'sub': sub}
            elif i == n - 1:
                sc = {'kind': 'end', 'head': head, 'sub': sub}
            else:
                sc = {'kind': 'panel', 'panel': 'portrait', 'head': head, 'sub': sub,
                      'text': line}
        scenes.append(sc)

    leads = template.get('leads') if len(template.get('leads') or []) == n else None
    tails = template.get('tails') if len(template.get('tails') or []) == n else None
    leads = leads or (DEFAULT_LEADS * 4)[:n]
    tails = tails or (DEFAULT_TAILS * 4)[:n]

    spec = {
        'fps': template.get('fps', FPS),
        'size': template.get('size', [1080, 1920]),
        'tempo': template.get('tempo', 1.0),
        'brand': template.get('brand'),
        'series': template.get('series'),
        'end_card': template.get('end_card', {}),
        'assets_dir': os.path.join(work_dir, 'assets'),
        'work_dir': work_dir,
        'lines': [{'audio': 'l%d' % (i + 1), 'text': t} for i, t in enumerate(lines)],
        'scenes': scenes,
        'leads': leads,
        'tails': tails,
    }
    return spec


def copy_text(lines, template, link):
    """Caption for the post (one short line) and the text for the first comment."""
    first, last = lines[0], lines[-1]
    tpl_lines = [_norm(l.get('text', '')) for l in template.get('lines', [])]
    if tpl_lines and _norm(first) == tpl_lines[0]:
        caption = clauses(first)[0] if clauses(first) else first
    else:
        caption = split_title(first)[0]
    caption = caption.strip(' .،')
    if tpl_lines and _norm(last) == tpl_lines[-1]:
        base = last
    else:
        base = last
    first_comment = base.strip()
    if link:
        first_comment += '\n\n' + link.strip()
    return {
        'caption': caption,
        'hashtags': template.get('hashtags', ''),
        'first_comment': first_comment,
    }


def probe(path):
    """(duration, is_audio). A file that ffprobe cannot read as audio is not audio."""
    p = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'a:0',
                        '-show_entries', 'stream=codec_type:format=duration,format_name',
                        '-of', 'json', path], capture_output=True, text=True)
    if p.returncode != 0:
        return 0.0, False
    try:
        data = json.loads(p.stdout or '{}')
    except ValueError:
        return 0.0, False
    streams = data.get('streams') or []
    dur = data.get('format', {}).get('duration')
    if not streams or not dur:
        return 0.0, False
    try:
        return float(dur), True
    except ValueError:
        return 0.0, False


_ASSETS = {'dir': ''}
_SERIES_DY = {'dy': 0}
_orig_end_card = B.end_card
_orig_header = B.header


def _end_card(img, assets_dir, head, sub, pill, follow, t_local, brand=None):
    """The end card draws its own header at y=300, so a series pill (y=250) runs
    under a long title. Push that header down by the same band the other scenes use."""
    dy = _SERIES_DY['dy'] + 20

    def header(im, ad, h, s, tl, y=300, avatar_xy=None, brand=None):
        return _orig_header(im, ad, h, s, tl, y=y + dy, avatar_xy=avatar_xy, brand=brand)

    B.header = header
    try:
        return _orig_end_card(img, assets_dir, head, sub, pill, follow, t_local, brand=brand)
    finally:
        B.header = _orig_header


B.end_card = _end_card



def _install_portrait_panel():
    """A card for a new script's middle lines: the character in the glow, with the
    spoken line captioned under it. No props from someone else's episode."""
    orig = V.panel

    def panel(img, sc, t):
        if sc.get('panel') != 'portrait':
            return orig(img, sc, t)
        cy = 890
        B.glow_circle(img, B.W / 2, cy, 250, B.ACC, 0.55)
        av = B.avatar(_ASSETS['dir'], 300)
        img.alpha_composite(av, (int(B.W / 2 - av.width / 2), int(cy - av.height / 2)))
        return img

    V.panel = panel


_install_portrait_panel()


def _peak_mb():
    try:
        with open('/proc/self/status') as f:
            for line in f:
                if line.startswith('VmHWM:'):
                    return int(line.split()[1]) // 1024
    except OSError:
        pass
    return 0


def run(job, spec, audio_paths, template, link, log=print):
    """Render the whole thing. job.update_progress() is called with real counts."""
    work = spec['work_dir']
    t0 = time.time()
    fps = spec['fps']
    assets = spec['assets_dir']
    _ASSETS['dir'] = assets
    _SERIES_DY['dy'] = 55 if spec.get('series') else 0
    os.makedirs(assets, exist_ok=True)
    for name in ('character-head.png', 'character-full.png', 'app-full.png'):
        src = os.path.join(HERE, 'assets', name)
        dst = os.path.join(assets, name)
        if os.path.exists(src) and not os.path.exists(dst):
            shutil.copy(src, dst)

    job.progress(phase='prep', message='بجهز الصوت')
    in_dir = os.path.join(work, 'in')
    os.makedirs(in_dir, exist_ok=True)
    names = []
    for i, src in enumerate(audio_paths):
        ext = os.path.splitext(src)[1] or '.wav'
        dst = os.path.join(in_dir, 'l%d%s' % (i + 1, ext))
        shutil.copy(src, dst)
        names.append(os.path.basename(dst))
    durs = A.prepare(names, in_dir, os.path.join(work, 'audio'), spec.get('tempo', 1.0))
    tl = A.timeline(durs, spec['leads'], spec['tails'])
    total = int(round(tl['total'] * fps))
    job.progress(phase='render', frames=0, total=total, message='بترندر',
                 duration=round(tl['total'], 2), prep_seconds=round(time.time() - t0, 1))
    log('timeline %s total %.2fs frames %d' % (durs, tl['total'], total))

    silent = os.path.join(work, 'silent.mp4')
    W, H = spec['size']
    ff = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo',
                           '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', str(fps),
                           '-i', '-', '-c:v', 'libx264', '-preset', 'medium', '-crf', '19',
                           '-pix_fmt', 'yuv420p', '-movflags', '+faststart', silent],
                          stdin=subprocess.PIPE)
    for f in range(total):
        ff.stdin.write(V.frame_at(f / fps, spec, tl, assets).tobytes())
        job.frame_done()
    ff.stdin.close()
    ff.wait()
    if ff.returncode != 0:
        raise RuntimeError('ffmpeg render failed')
    job.progress(phase='mix', frames=total, total=total, message='بيخلط الصوت')
    vo = os.path.join(work, 'vo.wav')
    A.mix(tl, os.path.join(work, 'audio'), vo)
    job.progress(phase='mux', frames=total, total=total, message='بجهز الملف')
    out = os.path.join(work, 'out.mp4')
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', silent, '-i', vo, '-c:v', 'copy',
                    '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart',
                    out], check=True)
    _check_faststart(out)
    size = os.path.getsize(out)
    job.finish(out, size, round(tl['total'], 2), round(time.time() - t0, 1), _peak_mb())
    log('done %s %.1fMB total %.1fs peak %dMB' % (out, size / 1e6, time.time() - t0, _peak_mb()))


def _check_faststart(path):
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
    if order[:2] != ['ftyp', 'moov']:
        raise RuntimeError('moov is not right after ftyp')
