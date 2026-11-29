"""Split house voice into body + CTA; strict word alignment on the body.

Body lines 0-5, CTA line 6 (house outro). Voice take is 33.58s at 149 wpm;
atempo 1.16x brings body to ~171 wpm (house pace benchmark) and the total
inside 25-30s. CTA word timings are rescaled mathematically by the same
factor (AI Director precedent); body alignment runs on the sped audio.
"""
import json, subprocess, sys
from pathlib import Path
import av

D = Path(__file__).resolve().parent
sys.path.insert(0, '/home/user/yt-tts/reels-studio')
SPEED = 1.16

def dur_of(p):
    c = av.open(str(p)); d = float(c.duration / av.time_base); c.close(); return d

def main():
    import imageio_ffmpeg
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    narration = json.loads((D / 'narration.json').read_text())
    body_lines = narration[:6]
    tim = json.loads((D / 'timings.json').read_text())
    scenes = tim['scenes']
    assert len(scenes) == 7, f"expected 7 scenes, got {len(scenes)}"
    bw = [w for s in scenes[:6] for w in s['words']]
    cw = scenes[6]['words']
    body_end = max(float(w[2]) for w in bw)
    cta_start = min(float(w[1]) for w in cw)
    split = (body_end + cta_start) / 2
    total = dur_of(D / 'voice.wav')
    print(f"split={split:.3f} body_end={body_end:.3f} cta_start={cta_start:.3f} total={total:.2f}")
    subprocess.run([ff, '-y', '-v', 'error', '-i', str(D / 'voice.wav'), '-t', f'{split:.3f}',
                    '-af', f'atrim=0:{split:.3f},asetpts=PTS-STARTPTS,atempo={SPEED}', str(D / 'voice-body.wav')], check=True)
    off = cta_start - 0.08
    subprocess.run([ff, '-y', '-v', 'error', '-ss', f'{off:.3f}', '-i', str(D / 'voice.wav'),
                    '-af', f'atempo={SPEED}', str(D / 'voice-cta.wav')], check=True)
    cta_tim = dict(tim); cta_scenes = []
    for s in scenes[6:]:
        ns = dict(s)
        ns['words'] = [[str(w[0]).strip('"'), round((float(w[1]) - off) / SPEED, 3), round((float(w[2]) - off) / SPEED, 3)] for w in s['words']]
        cta_scenes.append(ns)
    cta_tim['scenes'] = cta_scenes
    cta_tim['duration'] = round((total - off) / SPEED, 3)
    (D / 'timings-cta.json').write_text(json.dumps(cta_tim, indent=2))
    print('cta duration sped:', cta_tim['duration'], 'body sped dur:', round(dur_of(D / 'voice-body.wav'), 3))
    from graphics.production.alignment import run_alignment, FasterWhisperBackend, require_verified
    # spoken form: Chatterbox pronounces the brand as two words ("Fly Drones");
    # display form "FlyDrones" is restored in the render's caption mapping.
    transcript = ' '.join(body_lines).replace('FlyDrones', 'Fly Drones')
    report = run_alignment(D / 'voice-body.wav', transcript, FasterWhisperBackend('small.en'))
    verified = require_verified(report, D / 'voice-body.wav', transcript)
    (D / 'alignment-body.json').write_text(json.dumps(verified, indent=2))
    print(json.dumps({'body_duration': verified['audio_duration'], 'words': len(verified['words']),
                      'exact_match': verified['exact_match'], 'eligible': verified['eligible']}, indent=2))

if __name__ == '__main__':
    main()
