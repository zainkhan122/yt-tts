#!/usr/bin/env python3
"""Capture-led 16:9 long-form renderer (Pilot #1).

Renders 1920x1080 @30fps H.264 silent video from chapters.json + words.json
(global word timings from tools/long_assemble.py), then muxes voice-full.wav
with loudnorm. Visuals are genuine recordings/stills or clearly-generated
house cards (Anton/Inter, Midnight/Yellow/Sky). Karaoke captions burn the
measured word timings — nothing is estimated from sentence length.

    python3 tools/long_render.py WORKDIR --out final.mp4            # full render
    python3 tools/long_render.py WORKDIR --stills DIR               # one frame per beat
    python3 tools/long_render.py WORKDIR --chapter 3 --out seg.mp4  # one chapter
"""
import argparse, json, math, subprocess, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
FONTS = ROOT / 'templates/_base/fonts'
MIDNIGHT = (5, 11, 31); YELLOW = (255, 214, 10); SKY = (56, 189, 248)
INK = (245, 247, 255); MUTED = (143, 163, 199); PANEL = (10, 22, 52)

def ffmpeg():
    try:
        import imageio_ffmpeg; return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return 'ffmpeg'

class VideoSource:
    """Streaming rawvideo reader for one genuine capture, looped."""
    def __init__(self, path, start, w, h, fps):
        self.w, self.h, self.path, self.start = w, h, path, start
        self._open(fps)
    def _open(self, fps):
        vf = f'scale={self.w}:{self.h}:force_original_aspect_ratio=increase,crop={self.w}:{self.h},fps={fps}'
        self.p = subprocess.Popen([ffmpeg(), '-v', 'error', '-stream_loop', '-1', '-ss', str(self.start), '-i', str(self.path),
                                   '-vf', vf, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'],
                                  stdout=subprocess.PIPE)
        self.buf = self.w * self.h * 3
    def frame(self):
        raw = self.p.stdout.read(self.buf)
        if len(raw) < self.buf:
            self.p.kill(); self._open(30); raw = self.p.stdout.read(self.buf)
        return Image.fromarray(np.frombuffer(raw, dtype=np.uint8).reshape(self.h, self.w, 3).copy())
    def close(self):
        try: self.p.kill()
        except Exception: pass

class Renderer:
    def __init__(self, work, width=1920, height=1080, fps=30):
        self.work, self.W, self.H, self.fps = Path(work), width, height, fps
        self.S = width / 1920.0
        self.chapters = json.loads((self.work / 'chapters.json').read_text())
        self.timing = json.loads((self.work / 'words.json').read_text())
        self.assets = self.work / 'assets'
        self.anton = lambda s: ImageFont.truetype(str(FONTS / 'Anton.ttf'), int(s * self.S))
        self.inter = lambda s: ImageFont.truetype(str(FONTS / 'Inter.ttf'), int(s * self.S))
        self.chmap = {c['id']: c for c in self.timing['chapters']}
        self.sources = {}
    # ---------- helpers ----------
    def line_at(self, t):
        for ln in self.timing['lines']:
            if ln['start'] - 0.05 <= t <= ln['end'] + 0.35: return ln
        return None
    def chapter_at(self, t):
        cur = self.timing['chapters'][0]
        for c in self.timing['chapters']:
            if c['start'] <= t: cur = c
        return cur
    def beat_at(self, ch_id, line_idx):
        for b in self.chmap and self._visuals(ch_id):
            if b['lines'][0] <= line_idx <= b['lines'][1]: return b
        return self._visuals(ch_id)[-1]
    def _visuals(self, ch_id):
        return next(c['visuals'] for c in self.chapters if c['id'] == ch_id)
    def source(self, beat):
        key = (beat['file'], beat.get('start', 0))
        if key not in self.sources:
            self.sources[key] = VideoSource(self.assets / beat['file'], beat.get('start', 0), self.W, self.H, self.fps)
        return self.sources[key]
    def pill(self, d, xy, text, font, fg, bg):
        x, y = xy; box = d.textbbox((0, 0), text, font=font)
        w, h = box[2] - box[0] + 36 * self.S, box[3] - box[1] + 20 * self.S
        d.rounded_rectangle((x, y, x + w, y + h), radius=int(14 * self.S), fill=bg)
        d.text((x + 18 * self.S, y + 8 * self.S), text, font=font, fill=fg)
        return w, h
    # ---------- backgrounds ----------
    def bg_image(self, beat, t, beat_t):
        path = self.assets / beat['file']
        im = Image.open(path).convert('RGB')
        scale = max(self.W / im.width, self.H / im.height) * (1.0 + 0.07 * min(1.0, beat_t / 12.0))
        im = im.resize((int(im.width * scale), int(im.height * scale)), Image.LANCZOS)
        x = (im.width - self.W) // 2; y = (im.height - self.H) // 2
        return im.crop((x, y, x + self.W, y + self.H))
    def bg_video_card(self, beat, t):
        src = self.source(beat); frame = src.frame()
        bg = frame.resize((480, 270)).filter(ImageFilter.GaussianBlur(18)).resize((self.W, self.H))
        bg = Image.blend(bg, Image.new('RGB', (self.W, self.H), MIDNIGHT), 0.45)
        fg_h = int(self.H * 0.82); fg_w = int(fg_h * frame.width / frame.height)
        fg = frame.resize((fg_w, fg_h), Image.LANCZOS)
        bg.paste(fg, ((self.W - fg_w) // 2, int(26 * self.S)))
        d = ImageDraw.Draw(bg)
        d.rounded_rectangle(((self.W - fg_w) // 2 - 4, int(26 * self.S) - 4, (self.W + fg_w) // 2 + 4, int(26 * self.S) + fg_h + 4), radius=18, outline=SKY, width=4)
        return bg
    def bg_cards(self, beat, ch, line_idx, t):
        im = Image.new('RGB', (self.W, self.H), MIDNIGHT)
        d = ImageDraw.Draw(im)
        d.rectangle((0, self.H - int(10 * self.S), self.W, self.H), fill=YELLOW)
        title = ch['title'].upper()
        d.text((90 * self.S, 92 * self.S), title, font=self.anton(74), fill=INK)
        kind = beat['kind']; rows = beat.get('items') or beat.get('stats') or beat.get('rows') or []
        n_lines = max(1, beat['lines'][1] - beat['lines'][0] + 1)
        shown = min(len(rows), 1 + int((line_idx - beat['lines'][0]) / max(1, n_lines) * len(rows)) + (1 if kind == 'stats' else 0))
        shown = max(1, min(len(rows), shown))
        y = 240 * self.S
        for i, row in enumerate(rows[:shown]):
            if kind == 'stats':
                label, value = row
                gx = 90 * self.S + (i % 2) * (self.W / 2 - 60 * self.S); gy = 250 * self.S + (i // 2) * 300 * self.S
                d.text((gx, gy), value, font=self.anton(128), fill=YELLOW)
                d.text((gx + 4 * self.S, gy + 158 * self.S), label, font=self.inter(36), fill=MUTED)
                y = gy
            elif kind == 'receipts':
                label, value = row
                d.rounded_rectangle((90 * self.S, y, self.W - 90 * self.S, y + 74 * self.S), radius=14, fill=PANEL)
                d.text((120 * self.S, y + 16 * self.S), label, font=self.inter(38), fill=MUTED)
                wv = d.textbbox((0, 0), value, font=self.anton(42))[2]
                d.text((self.W - 120 * self.S - wv, y + 12 * self.S), value, font=self.anton(42), fill=INK)
                y += 96 * self.S
            else:  # rules / limits rows
                mark, text = (row[0], row[1]) if kind == 'rules' else ('X', row)
                col = YELLOW if kind == 'rules' else (255, 107, 107)
                d.text((90 * self.S, y), mark, font=self.anton(64), fill=col)
                d.text((190 * self.S, y + 12 * self.S), text, font=self.anton(52), fill=INK)
                y += 118 * self.S
        return im
    def bg_endcard(self, t):
        im = Image.new('RGB', (self.W, self.H), MIDNIGHT)
        d = ImageDraw.Draw(im)
        d.text((self.W // 2, 300 * self.S), 'HYPELESS', font=self.anton(150), fill=YELLOW, anchor='ma')
        d.text((self.W // 2, 480 * self.S), 'AI TOOLS, MINUS THE HYPE.', font=self.anton(56), fill=INK, anchor='ma')
        d.text((self.W // 2, 580 * self.S), 'Full checklist in the description · New deep-dive every Friday', font=self.inter(38), fill=MUTED, anchor='ma')
        d.rounded_rectangle((self.W // 2 - 210 * self.S, 680 * self.S, self.W // 2 + 210 * self.S, 770 * self.S), radius=20, fill=(204, 0, 0))
        d.text((self.W // 2, 700 * self.S), 'SUBSCRIBE', font=self.anton(52), fill=(255, 255, 255), anchor='ma')
        return im
    # ---------- compose ----------
    def draw_frame(self, t):
        ch = self.chapter_at(t); ln = self.line_at(t)
        line_idx = ln['line'] if ln else 0
        beat = self.beat_at(ch['id'], line_idx)
        beat_start = next((x['start'] for x in self.timing['lines'] if x['chapter'] == ch['id'] and x['line'] == beat['lines'][0]), ch['start'])
        kind = beat['kind']
        if kind == 'video': im = self.source(beat).frame()
        elif kind == 'video_card': im = self.bg_video_card(beat, t)
        elif kind == 'image': im = self.bg_image(beat, t, t - beat_start)
        elif kind == 'endcard': im = self.bg_endcard(t)
        else: im = self.bg_cards(beat, ch, line_idx, t)
        d = ImageDraw.Draw(im, 'RGBA')
        cidx = [c['id'] for c in self.timing['chapters']].index(ch['id']) + 1
        if kind in ('video', 'video_card'):
            bw = d.textbbox((0, 0), f"{cidx:02d} · {ch['title'].upper()}", font=self.inter(30))[2] + 84 * self.S
            d.rounded_rectangle((24 * self.S, 20 * self.S, bw, 78 * self.S), radius=12, fill=(5, 11, 31, 185))
        # chapter bug + total progress
        d.text((48 * self.S, 34 * self.S), f"{cidx:02d} · {ch['title'].upper()}", font=self.inter(30), fill=(230, 238, 255, 235))
        total = self.timing['duration']
        d.rectangle((0, self.H - 8 * self.S, self.W * min(1, t / total), self.H), fill=SKY)
        # beat label / live chip
        if beat.get('label'):
            col = (200, 30, 30) if 'REAL RECORDING' in beat['label'] else (8, 20, 48)
            fg = (255, 255, 255) if col == (200, 30, 30) else SKY
            self.pill(d, (self.W - 640 * self.S, 30 * self.S), '● ' + beat['label'], self.inter(28), fg, col)
        chips = beat.get('chips') or {}
        if str(line_idx) in chips:
            self.pill(d, (self.W // 2 - 260 * self.S, 104 * self.S), chips[str(line_idx)], self.anton(44), (5, 11, 31), YELLOW)
        # chapter title splash (first 1.7 s of chapters after the hook)
        if ch['id'] != 'hook' and t - ch['start'] < 1.7 and kind in ('video', 'video_card', 'image'):
            d.rectangle((0, self.H - 420 * self.S, self.W, self.H - 210 * self.S), fill=(5, 11, 31, 200))
            d.text((70 * self.S, self.H - 390 * self.S), ch['title'].upper(), font=self.anton(76), fill=YELLOW)
        # karaoke captions (measured words)
        if ln and kind != 'endcard':
            words = ln['words']
            cur = max([i for i, w in enumerate(words) if w[1] <= t] or [0])
            text_words = ln['text'].split()
            if len(text_words) != len(words):
                text_words = self._display_words(words)
                keep = [i for i, w in enumerate(text_words) if w]
                text_words = [text_words[i] for i in keep]
                cur = keep.index(cur) if cur in keep else 0
                if text_words: text_words[0] = text_words[0][:1].upper() + text_words[0][1:]
            self._captions(d, text_words, cur)
        return im
    def _display_words(self, words):
        toks = [w[0] for w in words]
        # merge digit tokens back into display numbers (4,928 / 166,000 / 99.75%)
        merged = []
        i = 0
        while i < len(toks):
            if toks[i].isdigit() and i + 1 < len(toks) and toks[i + 1].isdigit():
                a, b = toks[i], toks[i + 1]
                if len(b) == 3 and len(a) <= 3: merged += [f'{a},{b}', '']; i += 2; continue
                if len(b) == 2 and i + 2 < len(toks) and toks[i + 2] == 'percent': merged += [f'{a}.{b}%', '', '']; i += 3; continue
            merged.append(toks[i]); i += 1
        toks = merged; out = []
        for i, tk in enumerate(toks):
            if tk == 'fly' and i + 1 < len(toks) and toks[i + 1] == 'drones': out.append('FlyDrones')
            elif tk == 'drones' and i > 0 and toks[i - 1] == 'fly': out.append('')
            elif tk == 'minifly': out.append('MiniFly')
            elif tk == 'malecns': out.append('MaleCNS')
            elif tk == 'hypeless': out.append('Hypeless')
            else: out.append(tk)
        return out
    def _captions(self, d, words, cur):
        font = self.anton(52)
        # wrap into <=2 lines by pixel width
        lines, cur_line, wcur = [], [], None
        for i, w in enumerate(words):
            trial = ' '.join(cur_line + [w])
            if d.textbbox((0, 0), trial, font=font)[2] > self.W - 220 * self.S and cur_line:
                lines.append(cur_line); cur_line = [w]
                if i == cur: wcur = len(lines)
            else: cur_line.append(w)
            if i == cur: wcur = len(lines)
        if cur_line: lines.append(cur_line)
        y = self.H - (196 if len(lines) > 1 else 150) * self.S
        d.rounded_rectangle((40 * self.S, y - 18 * self.S, self.W - 40 * self.S, self.H - 56 * self.S), radius=16, fill=(3, 7, 18, 205))
        idx = 0
        for row in lines[:2]:
            x = 70 * self.S
            for w in row:
                col = YELLOW if idx == cur else (INK if idx < cur else (178, 195, 228))
                d.text((x, y), w, font=font, fill=col)
                x += d.textbbox((0, 0), w + ' ', font=font)[2]
                idx += 1
            y += 62 * self.S
    # ---------- render ----------
    def render_span(self, out, a, b):
        cmd = [ffmpeg(), '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{self.W}x{self.H}', '-r', str(self.fps),
               '-i', '-', '-an', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '19', '-pix_fmt', 'yuv420p', str(out)]
        p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
        f = int(a * self.fps)
        while f < int(b * self.fps):
            p.stdin.write(self.draw_frame(f / self.fps).tobytes()); f += 1
        p.stdin.close(); p.wait()
        for s in self.sources.values(): s.close()
        print('span ->', out)
    def render(self, out, chapters_only=None):
        total = self.timing['duration']
        spans = [(c['start'], c['end']) for c in self.timing['chapters'] if not chapters_only or c['id'] in chapters_only]
        dur = sum(b - a for a, b in spans)
        cmd = [ffmpeg(), '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{self.W}x{self.H}', '-r', str(self.fps),
               '-i', '-', '-an', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '19', '-pix_fmt', 'yuv420p', str(out)]
        p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
        n = int(dur * self.fps); done = 0
        for a, b in spans:
            f = int(a * self.fps)
            while f < int(b * self.fps):
                p.stdin.write(self.draw_frame(f / self.fps).tobytes()); f += 1; done += 1
                if done % 300 == 0: print(f'frame {done}/{n}', flush=True)
        p.stdin.close(); p.wait()
        for s in self.sources.values(): s.close()
        print('silent video ->', out)

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('work')
    ap.add_argument('--out'); ap.add_argument('--chapter', type=int); ap.add_argument('--stills')
    ap.add_argument('--span'); ap.add_argument('--width', type=int, default=1920); ap.add_argument('--height', type=int, default=1080); ap.add_argument('--fps', type=int, default=30)
    a = ap.parse_args(); r = Renderer(a.work, a.width, a.height, a.fps)
    if a.stills:
        out = Path(a.stills); out.mkdir(parents=True, exist_ok=True)
        for c in r.timing['chapters']:
            t = c['start'] + min(4.0, (c['end'] - c['start']) / 2)
            r.draw_frame(t).save(out / f"{c['id']}.jpg", quality=90)
            print('still', c['id'], f'{t:.1f}s')
        for s in r.sources.values(): s.close()
        return
    if a.span:
        x, y = (float(v) for v in a.span.split(':'))
        class _R(type(r)):
            pass
        r.render_span(a.out, x, y); return
    only = None
    if a.chapter: only = {r.timing['chapters'][a.chapter - 1]['id']}
    r.render(a.out, only)

if __name__ == '__main__':
    main()
