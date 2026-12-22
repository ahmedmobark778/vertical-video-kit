"""Shadow Exploit video kit — one screen, phone first.

Type one line per scene, give each line its audio, press build. The progress the
page shows is the number of frames actually written to the encoder.
"""
import json, os, re, secrets, shutil, sys, threading, time, uuid
from collections import deque

from flask import Flask, jsonify, request, send_file, send_from_directory

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import pipeline
from pipeline import probe

DATA_DIR = os.environ.get('DATA_DIR', '/tmp/videokit')
JOBS_DIR = os.path.join(DATA_DIR, 'jobs')
CHAR_PATH = os.path.join(DATA_DIR, 'character-head.png')
PRESET_DIR = HERE
MAX_LINES = 20
KEEP_JOBS = 3
AUDIO_EXT = ('.wav', '.mp3', '.m4a', '.aac', '.ogg', '.oga', '.opus', '.flac', '.webm',
             '.mp4', '.mov', '.amr', '.3gp')

app = Flask(__name__, static_folder=None)
app.config['MAX_CONTENT_LENGTH'] = 300 * 1024 * 1024

os.makedirs(JOBS_DIR, exist_ok=True)
os.makedirs(DATA_DIR, exist_ok=True)


def load_presets():
    out = {}
    for name in sorted(os.listdir(PRESET_DIR)):
        if not name.startswith('preset_') or not name.endswith('.json'):
            continue
        with open(os.path.join(PRESET_DIR, name), encoding='utf-8') as f:
            spec = json.load(f)
        out[spec.get('id') or name[:-5]] = spec
    return out


PRESETS = load_presets()


class Job:
    def __init__(self, jid):
        self.id = jid
        self.dir = os.path.join(JOBS_DIR, jid)
        self.lock = threading.Lock()
        self.samples = deque(maxlen=60)
        self.data = {
            'id': jid, 'phase': 'queued', 'frames': 0, 'total': 0,
            'message': 'في الطابور', 'error': None, 'video': None, 'size': None,
            'duration': None, 'seconds': None, 'peak_mb': None, 'prep_seconds': None,
            'created': time.time(),
        }

    def progress(self, **kw):
        with self.lock:
            self.data.update(kw)
            self.data['updated'] = time.time()

    def frame_done(self):
        with self.lock:
            self.data['frames'] += 1
            self.samples.append((time.time(), self.data['frames']))

    def finish(self, path, size, duration, seconds, peak):
        self.progress(phase='done', video=path, size=size, duration=duration,
                      seconds=seconds, peak_mb=peak, message='خلص')

    def fail(self, message):
        self.progress(phase='error', error=message, message=message)

    def snapshot(self):
        with self.lock:
            d = dict(self.data)
            rate = None
            if len(self.samples) >= 6:
                (t0, f0), (t1, f1) = self.samples[0], self.samples[-1]
                if t1 - t0 > 0.4 and f1 > f0:
                    rate = (f1 - f0) / (t1 - t0)
            d['fps'] = round(rate, 2) if rate else None
            total = d.get('total') or 0
            frames = d.get('frames') or 0
            if rate and total > frames:
                d['eta'] = int((total - frames) / rate)
            else:
                d['eta'] = None
            if d.get('created'):
                d['elapsed'] = int(time.time() - d['created'])
            return d


JOBS = {}
ACTIVE = {'id': None}


def _clean_old():
    jobs = sorted((d for d in os.listdir(JOBS_DIR) if os.path.isdir(os.path.join(JOBS_DIR, d))),
                  key=lambda d: os.path.getmtime(os.path.join(JOBS_DIR, d)), reverse=True)
    for old in jobs[KEEP_JOBS:]:
        shutil.rmtree(os.path.join(JOBS_DIR, old), ignore_errors=True)


def _run_job(job, spec, audio_paths, template, link):
    try:
        pipeline.run(job, spec, audio_paths, template, link,
                     log=lambda *a: print('[job %s]' % job.id, *a, flush=True))
    except Exception as exc:  # a sentence, never a stack trace, on the page
        print('[job %s] FAILED %r' % (job.id, exc), flush=True)
        job.fail('الرندر وقف في النص. جرّب تاني، ولو وقف تاني ابعتلي.')
    finally:
        with ACTIVE_LOCK:
            if ACTIVE['id'] == job.id:
                ACTIVE['id'] = None


ACTIVE_LOCK = threading.Lock()


@app.get('/')
def index():
    return send_from_directory(HERE, 'index.html')


@app.get('/healthz')
def healthz():
    return 'ok'


@app.get('/api/presets')
def presets():
    return jsonify([{
        'id': pid,
        'title': spec.get('title') or pid,
        'lines': [l.get('text', '') for l in spec.get('lines', [])],
        'hashtags': spec.get('hashtags', ''),
    } for pid, spec in PRESETS.items()])


@app.post('/api/build')
def build():
    preset_id = request.form.get('preset', '')
    template = PRESETS.get(preset_id)
    if not template:
        return jsonify({'errors': ['القالب مش معروف. حدّث الصفحة وجرّب تاني.']}), 400
    try:
        lines = [str(l).strip() for l in json.loads(request.form.get('lines', '[]'))]
    except ValueError:
        return jsonify({'errors': ['السكريبت مش مقروء. حدّث الصفحة وجرّب تاني.']}), 400
    lines = [l for l in lines if l]
    link = (request.form.get('link') or '').strip()

    errors = []
    if len(lines) < 2:
        errors.append('لازم سطرين على الأقل: أول سطر هوك، وآخر سطر كارت النهاية.')
    if len(lines) > MAX_LINES:
        errors.append('الحد الأقصى %d سطر.' % MAX_LINES)

    files = []
    for i in range(len(lines)):
        f = request.files.get('audio%d' % i)
        if f is None or not f.filename:
            errors.append('السطر %d مالوش صوت — اختار ملف.' % (i + 1))
        else:
            files.append((i, f))

    if len(files) != len(lines) and not errors:
        errors.append('عدد الملفات مش قد عدد السطور: فيه %d سطور و%d ملفات صوت.'
                      % (len(lines), len(files)))

    if errors:
        return jsonify({'errors': errors}), 400

    with ACTIVE_LOCK:
        if ACTIVE['id']:
            return jsonify({'errors': ['فيه فيديو بيترندر دلوقتي. استنى يخلص وبعدها ابعت التاني.']}), 429
        jid = time.strftime('%Y%m%d-') + secrets.token_urlsafe(12)
        ACTIVE['id'] = jid

    job = Job(jid)
    JOBS[jid] = job
    work = job.dir
    os.makedirs(os.path.join(work, 'up'), exist_ok=True)

    audio_paths = []
    for i, f in files:
        ext = os.path.splitext(f.filename)[1].lower()
        if ext not in AUDIO_EXT:
            ext = '.wav'
        path = os.path.join(work, 'up', 'l%d%s' % (i + 1, ext))
        f.save(path)
        dur, ok = probe(path)
        if not ok:
            shutil.rmtree(work, ignore_errors=True)
            JOBS.pop(jid, None)
            with ACTIVE_LOCK:
                ACTIVE['id'] = None
            return jsonify({'errors': ['الملف اللي في السطر %d (%s) مش ملف صوت.'
                                       % (i + 1, f.filename)]}), 400
        if dur < 0.25:
            shutil.rmtree(work, ignore_errors=True)
            JOBS.pop(jid, None)
            with ACTIVE_LOCK:
                ACTIVE['id'] = None
            return jsonify({'errors': ['الملف اللي في السطر %d فاضي أو مش مقروء.' % (i + 1)]}), 400
        if dur > 150:
            shutil.rmtree(work, ignore_errors=True)
            JOBS.pop(jid, None)
            with ACTIVE_LOCK:
                ACTIVE['id'] = None
            return jsonify({'errors': ['السطر %d أطول من دقيقتين ونص — قصّره.' % (i + 1)]}), 400
        audio_paths.append(path)

    char = request.files.get('character')
    if char and char.filename:
        char.save(CHAR_PATH)
    assets = os.path.join(work, 'assets')
    os.makedirs(assets, exist_ok=True)
    if os.path.exists(CHAR_PATH):
        shutil.copy(CHAR_PATH, os.path.join(assets, 'character-head.png'))
        shutil.copy(CHAR_PATH, os.path.join(assets, 'character-full.png'))

    spec = pipeline.build_spec(template, lines, work)
    spec['assets_dir'] = assets
    texts = pipeline.copy_text(lines, template, link)
    job.progress(caption=texts['caption'], hashtags=texts['hashtags'],
                 first_comment=texts['first_comment'], lines=lines)
    job.progress(phase='prep', message='بجهز الصوت')

    t = threading.Thread(target=_run_job, args=(job, spec, audio_paths, template, link),
                         daemon=True)
    t.start()
    _clean_old()
    return jsonify({'job_id': jid})


@app.get('/api/jobs/<jid>')
def job_state(jid):
    job = JOBS.get(jid)
    if not job:
        return jsonify({'error': 'الرندر ده مش موجود — يمكن السيرفر اتعاد تشغيله. جرّب تاني.'}), 404
    d = job.snapshot()
    d['video_url'] = '/api/jobs/%s/video' % jid if d.get('phase') == 'done' else None
    d.pop('video', None)
    return jsonify(d)


@app.get('/api/jobs/<jid>/video')
def job_video(jid):
    job = JOBS.get(jid)
    if not job or job.snapshot().get('phase') != 'done':
        return jsonify({'error': 'الفيديو مش جاهز'}), 404
    path = os.path.join(job.dir, 'out.mp4')
    if not os.path.exists(path):
        return jsonify({'error': 'الملف اتمسح من السيرفر. اعمل الفيديو تاني.'}), 404
    name = 'shadow.mp4'
    if request.args.get('download'):
        name = 'shadow-%s.mp4' % time.strftime('%Y%m%d')
    return send_file(path, mimetype='video/mp4', as_attachment=bool(request.args.get('download')),
                     download_name=name, conditional=True)


if __name__ == '__main__':
    port = int(os.environ.get('PORT', '7860'))
    print('presets:', ', '.join(PRESETS), flush=True)
    app.run(host='0.0.0.0', port=port, threaded=True)
