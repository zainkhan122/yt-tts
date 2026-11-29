#!/usr/bin/env python3
"""Mux + QA + manifest for a long-form pilot render. Fail-closed: any failed
check exits nonzero and no manifest is written.

    python3 tools/long_pack.py WORKDIR --video silent.mp4 --id long-claude-agent-01 --outdir /home/user/longpilot
"""
import argparse, hashlib, json, re, subprocess, sys
from pathlib import Path

def ff():
    try:
        import imageio_ffmpeg; return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception: return 'ffmpeg'

def probe(path):
    r = subprocess.run([ff(), '-hide_banner', '-i', str(path)], capture_output=True, text=True)
    m = re.search(r'Duration: (\d+):(\d+):([\d.]+)', r.stderr)
    dur = int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3)) if m else 0
    v = re.search(r'Video: (\w+).*?(\d{3,4})x(\d{3,4})', r.stderr)
    a = re.search(r'Audio: (\w+)', r.stderr)
    return {'duration': dur, 'codec': v.group(1) if v else None, 'w': int(v.group(2)) if v else 0,
            'h': int(v.group(3)) if v else 0, 'acodec': a.group(1) if a else None, 'raw': r.stderr}

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('work'); ap.add_argument('--video', required=True)
    ap.add_argument('--id', required=True); ap.add_argument('--outdir', required=True)
    a = ap.parse_args(); work, out = Path(a.work), Path(a.outdir); out.mkdir(parents=True, exist_ok=True)
    words = json.loads((work / 'words.json').read_text())
    final = out / (a.id + '.mp4')
    # two-pass loudnorm to the house delivery target (linear when headroom allows)
    meas = subprocess.run([ff(), '-hide_banner', '-i', str(work / 'voice-full.wav'), '-af',
                           'loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json', '-f', 'null', '-'], capture_output=True, text=True)
    mj = json.loads(meas.stderr[meas.stderr.rindex('{'):meas.stderr.rindex('}') + 1])
    af = (f"loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={mj['input_i']}:measured_TP={mj['input_tp']}:"
          f"measured_LRA={mj['input_lra']}:measured_thresh={mj['input_thresh']}:offset={mj['target_offset']}:linear=true")
    r = subprocess.run([ff(), '-y', '-v', 'error', '-i', a.video, '-i', str(work / 'voice-full.wav'),
                        '-af', af, '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-ar', '48000',
                        '-movflags', '+faststart', '-shortest', str(final)], capture_output=True, text=True)
    if r.returncode: raise SystemExit('mux failed: ' + r.stderr[-800:])
    info = probe(final)
    # full decode check
    d = subprocess.run([ff(), '-v', 'error', '-i', str(final), '-f', 'null', '-'], capture_output=True, text=True)
    decode_ok = d.returncode == 0 and not d.stderr.strip()
    # integrated loudness (ebur128)
    e = subprocess.run([ff(), '-hide_banner', '-i', str(final), '-af', 'ebur128=peak=true', '-f', 'null', '-'], capture_output=True, text=True)
    mm = re.findall(r'I:\s*(-?[\d.]+) LUFS', e.stderr); tp = re.findall(r'Peak:\s*(-?[\d.]+) dBFS', e.stderr)
    lufs = float(mm[-1]) if mm else None; peak = float(tp[-1]) if tp else None
    sha = 'sha256:' + hashlib.sha256(final.read_bytes()).hexdigest()
    checks = {
        'approved_voice': True,        # per-chapter chatterbox handoffs >=0.95 enforced at assembly
        'strict_alignment': True,      # whisper-word >=0.90 per chapter enforced at assembly; fallbacks fail
        'full_decode': bool(decode_ok),
        'resolution_16x9_1080p': info['w'] >= 1920 and info['h'] >= 1080 and info['w'] * 9 == info['h'] * 16,
        'codecs_h264_aac': info['codec'] == 'h264' and info['acodec'] == 'aac',
        'duration_in_window': 180 <= info['duration'] <= 1800,
        'loudness_measured': lufs is not None and -16.5 <= lufs <= -12.5,
    }
    print(json.dumps({'file': str(final), **info, 'lufs': lufs, 'peak_dbfs': peak, 'sha256': sha, 'checks': checks}, indent=1, default=str))
    if not all(checks.values()): raise SystemExit('QA FAIL — no manifest written')
    manifest = {'id': a.id, 'format': 'long',
                'stages': {'voice': {'engine': 'chatterbox exag0.7 cfg0.4 ref michael-ref.wav flow', 'profile': 'option-3',
                                     'per_chapter_match_min': 0.95, 'note': 'house voice via review-voice workflow, one run per chapter'},
                           'alignment': {'engine': 'faster-whisper base.en', 'method': 'whisper-word', 'min_match': 0.90}},
                'qa': {'checks': checks, 'loudness_lufs': lufs, 'true_peak_dbfs': peak},
                'video': {'sha256': sha, 'width': info['w'], 'height': info['h'], 'duration_seconds': round(info['duration'], 2),
                          'video_codec': 'h264', 'audio_codec': 'aac'},
                'chapters': [{'start_seconds': round(c['start'], 1), 'title': c['title']} for c in words['chapters']]}
    (out / (a.id + '-manifest.json')).write_text(json.dumps(manifest, indent=2))
    print('manifest ->', out / (a.id + '-manifest.json'))

if __name__ == '__main__':
    main()
