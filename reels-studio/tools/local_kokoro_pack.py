#!/usr/bin/env python3
"""Create per-scene local Kokoro voice files for a brief with the bundled HyperFrames TTS CLI.

Usage: python3 tools/local_kokoro_pack.py briefs/<id>.json
This is a LOCAL render path only. Cloud renders continue to use Chatterbox.
"""
import json, shutil, subprocess, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]

def main():
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    brief_path = Path(sys.argv[1])
    if not brief_path.is_absolute():
        brief_path = ROOT / brief_path
    brief = json.loads(brief_path.read_text(encoding='utf-8'))
    if shutil.which('hyperframes') is None:
        raise SystemExit('hyperframes CLI missing; run bash ~/yt-tts/reels-studio/bootstrap.sh first')
    voice = brief.get('kokoro_voice', 'am_michael')
    speed = str(brief.get('speed', 1.15))
    lang = brief.get('lang', 'en-us')
    vo_dir = brief_path.parent / brief.get('vo_dir', 'vo')
    vo_dir.mkdir(parents=True, exist_ok=True)
    made = 0
    for scene in brief.get('scenes', []):
        text = scene.get('say') or scene.get('text')
        if not text:
            continue
        out = vo_dir / f"{scene['id']}.wav"
        scene_speed = str(scene.get('speed', speed))
        cmd = ['hyperframes','tts', text, '--voice', voice, '--speed', scene_speed, '--lang', lang, '--output', str(out)]
        subprocess.run(cmd, check=True, cwd=ROOT)
        if not out.is_file() or out.stat().st_size < 1000:
            raise SystemExit(f'no usable speech clip produced for scene {scene["id"]}')
        made += 1
        print(f"VOICE_FILE {scene['id']} {out.relative_to(ROOT)} {out.stat().st_size} bytes")
    if not made:
        raise SystemExit('brief has no spoken scenes')
    brief['voice'] = 'files'
    brief['vo_dir'] = brief.get('vo_dir', 'vo')
    brief['local_tts'] = 'kokoro'
    brief['kokoro_voice'] = voice
    brief_path.write_text(json.dumps(brief, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    print(f'LOCAL_KOKORO_PACK_OK {made} clips; brief updated for local render (cloud remains Chatterbox)')

if __name__ == '__main__':
    main()
