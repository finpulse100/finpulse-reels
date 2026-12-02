#!/usr/bin/env python3
"""
Fin Pulse · Evening Reel Render · 2026-12-02
Story: Sensex −852 pts — Strait of Hormuz Oil Crisis + RBI Dec 4 Fears
Hook B (Evening) — Chain Reaction Reveal (Hormuz → Brent $96 → Sensex −852)
Palette: Petroleum dark #060a0f · blobs petroleum-blue / orange / red / teal
Music: miromaxmusic-music-promotion-no-copyright-513944.mp3 (−8.0 LUFS)
RULE 4: CRF 10 · libx264 −preset slow · maxrate 12M · verify >4000 kbps
"""
import os, sys, shutil, subprocess
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT       = Path('/home/claude/finpulse-reels')
DAY        = ROOT / '2026-12-02'
HTML       = DAY  / 'evening-oilshock.html'
MP4        = DAY  / 'evening-oilshock.mp4'
COVER      = DAY  / 'evening-oilshock-cover.jpg'
MUSIC      = ROOT / 'music/miromaxmusic-music-promotion-no-copyright-513944.mp3'
FRAMES     = Path('/tmp/frames_eve_oilshock_1202')
VIDEO_ONLY = Path('/tmp/video_only_eve_oilshock_1202.mp4')

FPS      = 30
DURATION = 45.0
N_FRAMES = int(FPS * DURATION)  # 1350

FRAMES.mkdir(parents=True, exist_ok=True)

print(f'[render] HTML  : {HTML}')
print(f'[render] Music : {MUSIC}')
print(f'[render] Frames: {FRAMES}')
print(f'[render] Output: {MP4}')
print(f'[render] Frames: {N_FRAMES} @ {FPS}fps = {DURATION}s')

if not HTML.exists():
    print(f'[ERROR] HTML not found: {HTML}'); sys.exit(1)
if not MUSIC.exists():
    print(f'[ERROR] Music not found: {MUSIC}'); sys.exit(1)

def render_frames():
    with sync_playwright() as pw:
        browser = pw.chromium.launch(
            args=['--no-sandbox','--disable-gpu','--disable-web-security',
                  '--allow-file-access-from-files']
        )
        ctx = browser.new_context(
            viewport={'width': 1080, 'height': 1920},
            device_scale_factor=1
        )
        page = ctx.new_page()
        page.goto(f'file://{HTML}')
        page.wait_for_load_state('domcontentloaded')
        page.wait_for_timeout(700)

        # Cover frame at T=0.5
        page.evaluate('setT(0.5)')
        page.wait_for_timeout(80)
        cover_bytes = page.screenshot(type='jpeg', quality=92, full_page=False)
        COVER.write_bytes(cover_bytes)
        print(f'[render] Cover written ({len(cover_bytes)//1024}KB): {COVER}')

        # Render all frames
        for f in range(N_FRAMES):
            T = f / FPS
            page.evaluate(f'setT({T:.4f})')
            if f % 2 == 0:
                page.wait_for_timeout(1)
            frame_path = FRAMES / f'{f:05d}.png'
            page.screenshot(path=str(frame_path), type='png', full_page=False)
            if f % 150 == 0:
                print(f'[render] Frame {f}/{N_FRAMES}  T={T:.2f}s')

        browser.close()
    print('[render] All frames rendered ✓')

def encode_video():
    # Step 1: Video-only with CRF 10 (RULE 4)
    frames_glob = str(FRAMES / '%05d.png')
    cmd_video = [
        'ffmpeg', '-y',
        '-framerate', str(FPS),
        '-i', frames_glob,
        '-c:v', 'libx264',
        '-preset', 'slow',
        '-crf', '10',
        '-maxrate', '12M',
        '-bufsize', '24M',
        '-pix_fmt', 'yuv420p',
        '-movflags', '+faststart',
        str(VIDEO_ONLY)
    ]
    print('[encode] Encoding video (CRF 10, preset slow)...')
    r = subprocess.run(cmd_video, capture_output=True, text=True)
    if r.returncode != 0:
        print('[encode] FFMPEG STDERR:', r.stderr[-2000:])
        sys.exit(1)
    size_vo = VIDEO_ONLY.stat().st_size / 1048576
    print(f'[encode] Video-only: {size_vo:.1f} MB ✓')

    # Step 2: Mix music at volume 0.72
    cmd_mix = [
        'ffmpeg', '-y',
        '-i', str(VIDEO_ONLY),
        '-stream_loop', '-1',
        '-i', str(MUSIC),
        '-c:v', 'copy',
        '-c:a', 'aac',
        '-b:a', '192k',
        '-shortest',
        '-filter_complex', '[1:a]volume=0.72[a]',
        '-map', '0:v',
        '-map', '[a]',
        str(MP4)
    ]
    print('[encode] Mixing audio (volume=0.72)...')
    r2 = subprocess.run(cmd_mix, capture_output=True, text=True)
    if r2.returncode != 0:
        print('[encode] MIX STDERR:', r2.stderr[-2000:])
        sys.exit(1)
    size_mp4 = MP4.stat().st_size / 1048576
    print(f'[encode] Final MP4: {size_mp4:.1f} MB at {MP4} ✓')

def verify_bitrate():
    # Try video-stream bitrate first
    cmd = ['ffprobe','-v','error','-select_streams','v:0',
           '-show_entries','stream=bit_rate',
           '-of','default=noprint_wrappers=1:nokey=1', str(MP4)]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode == 0 and r.stdout.strip() and r.stdout.strip().isdigit():
        kbps = int(r.stdout.strip()) // 1000
        status = 'PASS ✓' if kbps >= 4000 else 'FAIL ✗'
        print(f'[verify] RULE 4 {status}: video stream {kbps} kbps (threshold 4000)')
        return kbps
    # Fallback: container bitrate
    cmd2 = ['ffprobe','-v','error','-show_entries','format=bit_rate',
            '-of','default=noprint_wrappers=1:nokey=1', str(MP4)]
    r2 = subprocess.run(cmd2, capture_output=True, text=True)
    if r2.stdout.strip() and r2.stdout.strip().isdigit():
        kbps = int(r2.stdout.strip()) // 1000
        status = 'PASS ✓' if kbps >= 4000 else 'FAIL ✗'
        print(f'[verify] RULE 4 {status}: container {kbps} kbps (threshold 4000)')
        return kbps
    print('[verify] Could not parse bitrate')
    return 0

if __name__ == '__main__':
    print('=== Step 1: Render frames ===')
    render_frames()
    print('\n=== Step 2: Encode video ===')
    encode_video()
    print('\n=== Step 3: Verify bitrate (RULE 4) ===')
    kbps = verify_bitrate()
    size_mb = MP4.stat().st_size / 1048576
    cover_kb = COVER.stat().st_size // 1024
    print(f'\n{"="*50}')
    print(f'[done] MP4   : {MP4}')
    print(f'[done] Cover : {COVER} ({cover_kb}KB)')
    print(f'[done] Size  : {size_mb:.1f} MB · {kbps} kbps')
    print(f'[done] RULE 4: {"PASS ✓" if kbps >= 4000 else "FAIL — recheck encoding"}')
    print(f'{"="*50}')
