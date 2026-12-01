#!/usr/bin/env python3
"""
Fin Pulse · Evening Reel Render · 2026-12-01
Story: SEBI New Commodity Margin Rules (6%/8%/10%) — effective Dec 1, 2026
Hook B (Evening) — Triple blur reveal of tier percentages
Palette: Crimson dark #1a0005
Music: atlasaudio-soft-corporate-613334.mp3
"""
import os, sys, shutil, json, subprocess
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT   = Path('/home/claude/finpulse-reels')
DAY    = ROOT / '2026-12-01'
HTML   = DAY  / 'evening-sebi-margin.html'
MP4    = DAY  / 'evening-sebi-margin.mp4'
COVER  = DAY  / 'evening-sebi-margin-cover.jpg'
MUSIC  = ROOT / 'music/atlasaudio-soft-corporate-613334.mp3'
FRAMES = Path('/tmp/frames_sebi_1201')
VIDEO_ONLY = Path('/tmp/video_only_eve_1201.mp4')

FPS      = 30
DURATION = 45.0
N_FRAMES = int(FPS * DURATION)  # 1350

FRAMES.mkdir(parents=True, exist_ok=True)

print(f'[render] HTML  : {HTML}')
print(f'[render] Music : {MUSIC}')
print(f'[render] Frames: {FRAMES}')
print(f'[render] Output: {MP4}')

def render_frames():
    with sync_playwright() as pw:
        browser = pw.chromium.launch(
            args=['--no-sandbox','--disable-gpu','--disable-web-security',
                  '--allow-file-access-from-files']
        )
        ctx = browser.new_context(viewport={'width':1080,'height':1920},
                                  device_scale_factor=1)
        page = ctx.new_page()
        page.goto(f'file://{HTML}')
        page.wait_for_load_state('domcontentloaded')
        page.wait_for_timeout(600)

        # Render cover at T=0.5
        page.evaluate('setT(0.5)')
        page.wait_for_timeout(80)
        cover_bytes = page.screenshot(type='jpeg', quality=92, full_page=False)
        COVER.write_bytes(cover_bytes)
        print(f'[render] Cover written: {COVER}')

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
    # Step 1: Build video-only MP4 with libx264 CRF 10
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
    print('[encode] Encoding video (CRF 10)...')
    r = subprocess.run(cmd_video, capture_output=True, text=True)
    if r.returncode != 0:
        print('[encode] FFMPEG STDERR:', r.stderr[-2000:])
        sys.exit(1)
    print('[encode] Video encoded ✓')

    # Step 2: Mix with music at volume 0.72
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
    print('[encode] Mixing audio...')
    r2 = subprocess.run(cmd_mix, capture_output=True, text=True)
    if r2.returncode != 0:
        print('[encode] MIX STDERR:', r2.stderr[-2000:])
        sys.exit(1)
    print(f'[encode] Final MP4: {MP4} ✓')

def verify_bitrate():
    cmd = ['ffprobe','-v','error','-select_streams','v:0',
           '-show_entries','stream=bit_rate',
           '-of','default=noprint_wrappers=1:nokey=1', str(MP4)]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode == 0 and r.stdout.strip():
        raw = r.stdout.strip()
        if raw.isdigit():
            bps = int(raw)
            kbps = bps // 1000
            print(f'[verify] Video stream bitrate: {kbps} kbps')
            if kbps < 4000:
                print(f'[verify] WARNING: bitrate {kbps} kbps < 4000 kbps floor (RULE 4 FAIL)')
            else:
                print(f'[verify] RULE 4 PASS: {kbps} kbps > 4000 kbps ✓')
            return kbps
    # Fallback: overall container bitrate
    cmd2 = ['ffprobe','-v','error','-show_entries','format=bit_rate',
            '-of','default=noprint_wrappers=1:nokey=1', str(MP4)]
    r2 = subprocess.run(cmd2, capture_output=True, text=True)
    if r2.stdout.strip() and r2.stdout.strip().isdigit():
        bps = int(r2.stdout.strip())
        kbps = bps // 1000
        print(f'[verify] Overall bitrate: {kbps} kbps')
        if kbps < 4000:
            print(f'[verify] WARNING: overall {kbps} kbps < 4000 kbps floor (RULE 4 FAIL)')
        else:
            print(f'[verify] RULE 4 PASS (overall): {kbps} kbps ✓')
        return kbps
    print('[verify] Could not determine bitrate')
    return 0

if __name__ == '__main__':
    print('=== Step 1: Render frames ===')
    render_frames()
    print('=== Step 2: Encode video ===')
    encode_video()
    print('=== Step 3: Verify bitrate ===')
    kbps = verify_bitrate()
    size_mb = MP4.stat().st_size / 1048576
    print(f'\n[done] MP4   : {MP4}')
    print(f'[done] Cover : {COVER}')
    print(f'[done] Size  : {size_mb:.1f} MB · {kbps} kbps')
