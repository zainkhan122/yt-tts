#!/usr/bin/env python3
"""Assemble per-chapter house voice + strict faster-whisper alignment into one
long-form narration track with global word/line/chapter timings.

Gates (never weakened): every chapter alignment must be method 'whisper-word'
(a length-weighted fallback fails the build) with match >= 0.90, and the chapter
voice handoff must already carry engine=chatterbox with overall_match >= 0.95.

    python3 tools/long_assemble.py graphics/production/long_claude_agent_01
"""
import json, subprocess, sys, wave
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from align_words import align, tokens  # noqa: E402

GAP_S = 0.35          # breath between chapters
TEMPO = 0.92          # pitch-preserved pace fix (house precedent: FlyDrones 1.16x); disclosed in manifest
LEAD_S = 0.30         # head room before first word
MIN_ALIGN_MATCH = 0.90

def wav_seconds(p):
    with wave.open(str(p), 'rb') as fh:
        return fh.getnframes() / float(fh.getframerate()), fh.getframerate()

def main():
    work = Path(sys.argv[1]).resolve()
    chapters = json.loads((work / 'chapters.json').read_text())
    ffmpeg = None
    try:
        import imageio_ffmpeg; ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        ffmpeg = 'ffmpeg'
    parts, spans, words, lines_out, ch_out = [], [], [], [], []
    t = LEAD_S
    for ci, ch in enumerate(chapters, 1):
        cdir = work / f'voice-ch{ci:02d}'
        vw, timings_p = cdir / 'voice.wav', cdir / 'timings.json'
        doc = json.loads(timings_p.read_text())
        assert doc.get('engine') == 'chatterbox' and doc.get('overall_match', 0) >= .95, f'ch{ci} voice QA gate failed'
        slow = cdir / 'voice-slow.wav'
        subprocess.run([ffmpeg, '-y', '-v', 'error', '-i', str(vw), '-af', f'atempo={TEMPO}', '-ar', '24000', '-ac', '1', str(slow)], check=True)
        vw = slow
        script = ' '.join(ch['lines'])
        al = align(vw, script, model_size='base.en')
        if al['method'] != 'whisper-word' or al['match'] < MIN_ALIGN_MATCH:
            raise SystemExit(f"STRICT ALIGNMENT FAIL ch{ci} ({ch['id']}): method={al['method']} match={al['match']} — fix the script line or re-voice; thresholds not lowered")
        (work / f'alignment-ch{ci:02d}.json').write_text(json.dumps(al, indent=2))
        dur, rate = wav_seconds(vw)
        print(f"ch{ci} {ch['id']}: align {al['match']} words {len(al['words'])} dur {dur:.1f}s", flush=True)
        # group aligned words back onto script lines by token counts
        flat = al['words']; idx = 0; ch_start = t
        for li, line in enumerate(ch['lines']):
            n = len(tokens(line))
            group = flat[idx:idx + n]; idx += n
            if len(group) != n: raise SystemExit(f'ch{ci} line {li} token regroup failed')
            lines_out.append({'chapter': ch['id'], 'line': li, 'text': line,
                              'start': round(t + group[0][1], 3), 'end': round(t + group[-1][2], 3),
                              'words': [[w, round(t + a, 3), round(t + b, 3)] for w, a, b in group]})
            words.extend(lines_out[-1]['words'])
        if idx != len(flat): raise SystemExit(f'ch{ci} alignment word count mismatch')
        ch_out.append({'id': ch['id'], 'title': ch['title'], 'start': round(ch_start, 3), 'end': round(t + dur, 3)})
        spans.append((vw, t)); t += dur + GAP_S
    total = t - GAP_S
    # concat chapter wavs with matching silence at 24 kHz mono (draft_voice output rate)
    sil = work / 'work-gap.wav'; sil.parent.mkdir(exist_ok=True)
    subprocess.run([ffmpeg, '-y', '-v', 'error', '-f', 'lavfi', '-i', 'anullsrc=r=24000:cl=mono', '-t', str(GAP_S), str(sil)], check=True)
    lead = work / 'work-lead.wav'
    subprocess.run([ffmpeg, '-y', '-v', 'error', '-f', 'lavfi', '-i', 'anullsrc=r=24000:cl=mono', '-t', str(LEAD_S), str(lead)], check=True)
    lst = work / 'work-concat.txt'
    seq = [lead]
    for vw, _ in spans: seq += [vw, sil]
    lst.write_text(''.join(f"file '{p}'\n" for p in seq[:-1]))
    out_wav = work / 'voice-full.wav'
    subprocess.run([ffmpeg, '-y', '-v', 'error', '-f', 'concat', '-safe', '0', '-i', str(lst), '-ar', '48000', '-ac', '1', str(out_wav)], check=True)
    doc = {'duration': round(total, 3), 'chapters': ch_out, 'lines': lines_out, 'words': words,
           'voice': {'engine': 'chatterbox', 'profile': 'option-3', 'note': 'per-chapter review-voice handoffs, each >=0.95 match; atempo 0.92 pitch-preserved pace fix applied before alignment; strict faster-whisper alignment per chapter >=0.90 whisper-word'}}
    (work / 'words.json').write_text(json.dumps(doc, indent=2))
    print(f'ASSEMBLED {total:.1f}s · {len(words)} words · {len(ch_out)} chapters -> {out_wav}')

if __name__ == '__main__':
    main()
