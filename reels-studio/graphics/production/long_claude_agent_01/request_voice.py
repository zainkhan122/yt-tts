"""Per-chapter house voice via the existing review-voice workflow (review-only, no publishing).
Usage: request_voice.py dispatch <chapter_no> | collect <chapter_no>
State is pinned per chapter; an uncertain dispatch is never repeated."""
import hashlib, io, json, sys, time, uuid, zipfile
from pathlib import Path
import requests
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from lib.secrets import gh_token

ROOT = Path(__file__).resolve().parents[3]
D = Path(__file__).resolve().parent
BASE = 'https://api.github.com/repos/zainkhan122/yt-tts'

def session():
    t = gh_token()
    if not t: raise RuntimeError('House voice workflow credential unavailable')
    s = requests.Session(); s.headers.update({'Authorization': 'Bearer ' + t, 'Accept': 'application/vnd.github+json'})
    return s

def load(ch):
    script = json.loads((D / f'chapter-{ch:02d}.json').read_text())
    fp = hashlib.sha256(json.dumps(script, ensure_ascii=False, separators=(',', ':')).encode()).hexdigest()
    state_p = D / f'voice-ch{ch:02d}.json'
    state = json.loads(state_p.read_text()) if state_p.exists() else None
    if state and state['script_sha256'] != fp: raise RuntimeError(f'Chapter {ch} script changed after dispatch; refusing')
    return script, fp, state_p, state

def dispatch(ch):
    script, fp, state_p, state = load(ch)
    if state and state.get('run_id'): print(f'ch{ch:02d} already dispatched run', state['run_id']); return
    s = session()
    if not state:
        state = {'script_sha256': fp, 'key': uuid.uuid4().hex[:16], 'run_id': None, 'status': 'dispatching'}
        state_p.write_text(json.dumps(state, indent=2))
        r = s.post(BASE + '/actions/workflows/review-voice.yml/dispatches',
                   json={'ref': 'main', 'inputs': {'request_key': state['key'], 'script_json': json.dumps(script, ensure_ascii=False)}}, timeout=45)
        r.raise_for_status()
    run = None
    for _ in range(40):
        r = s.get(BASE + '/actions/workflows/review-voice.yml/runs?per_page=100', timeout=45); r.raise_for_status()
        m = [x for x in r.json()['workflow_runs'] if x['display_title'] == 'House voice review ' + state['key']]
        if len(m) > 1: raise RuntimeError('Ambiguous voice run, no redispatch')
        if m: run = m[0]['id']; break
        time.sleep(3)
    if not run: raise RuntimeError('Voice dispatch uncertain, no redispatch')
    state.update(run_id=run, status='dispatched'); state_p.write_text(json.dumps(state, indent=2))
    print(f'ch{ch:02d} dispatched run', run, flush=True)

def collect(ch):
    script, fp, state_p, state = load(ch)
    if not state or not state.get('run_id'): raise RuntimeError(f'ch{ch:02d} not dispatched')
    run = state['run_id']; s = session()
    for _ in range(240):
        r = s.get(BASE + '/actions/runs/' + str(run), timeout=45); r.raise_for_status(); d = r.json()
        if d['status'] == 'completed':
            if d['conclusion'] != 'success': raise RuntimeError(f'ch{ch:02d} voice failed: ' + str(d['conclusion']))
            break
        time.sleep(15)
    else: raise RuntimeError(f'ch{ch:02d} voice still pending')
    r = s.get(BASE + '/actions/runs/' + str(run) + '/artifacts', timeout=45); r.raise_for_status()
    a = [x for x in r.json()['artifacts'] if x['name'] == 'review-house-voice' and not x['expired']]
    if len(a) != 1: raise RuntimeError('Missing or ambiguous voice artifact')
    r = s.get(a[0]['archive_download_url'], timeout=120); r.raise_for_status()
    z = zipfile.ZipFile(io.BytesIO(r.content)); out = D / f'voice-ch{ch:02d}'; out.mkdir(exist_ok=True)
    for name in ['voice.wav', 'timings.json']:
        hits = [n for n in z.namelist() if Path(n).name == name]
        if len(hits) != 1: raise RuntimeError('Missing voice file ' + name)
        (out / name).write_bytes(z.read(hits[0]))
    doc = json.loads((out / 'timings.json').read_text())
    if doc.get('script_sha256') != fp or doc.get('overall_match', 0) < .95 or doc.get('engine') != 'chatterbox':
        raise RuntimeError(f'ch{ch:02d} house voice handoff failed QA')
    state['status'] = 'complete'; state_p.write_text(json.dumps(state, indent=2))
    print(f'ch{ch:02d} voice OK match', doc['overall_match'], 'duration', round(doc['duration'], 2), flush=True)

if __name__ == '__main__':
    mode, ch = sys.argv[1], int(sys.argv[2])
    (dispatch if mode == 'dispatch' else collect)(ch)
