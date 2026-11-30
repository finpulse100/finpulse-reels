#!/usr/bin/env python3
"""Render evening GDP/RBI reel — 2026-11-30 — 45s at 30fps CRF 10."""
import asyncio, os, subprocess, sys
from playwright.async_api import async_playwright

HTML = os.path.abspath('2026-11-30/evening-gdp-rbi-reel.html')
FRAMES_DIR = '2026-11-30/frames_evening_1130'
OUTPUT_MP4 = '2026-11-30/evening-gdp-rbi.mp4'
COVER_JPG  = '2026-11-30/evening-gdp-rbi-cover.jpg'
MUSIC_FILE = 'music/atlasaudio-soft-509813.mp3'
TOTAL = 45.0
FPS = 30
TOTAL_FRAMES = int(TOTAL * FPS)   # 1350

async def main():
    os.makedirs(FRAMES_DIR, exist_ok=True)
    async with async_playwright() as p:
        browser = await p.chromium.launch(args=['--disable-web-security','--no-sandbox'])
        page = await browser.new_page(viewport={'width':1080,'height':1920}, device_scale_factor=1)
        await page.goto(f'file://{HTML}', wait_until='domcontentloaded')
        await asyncio.sleep(0.5)

        # Thumbnail frame
        await page.evaluate('setT(0.5)')
        await page.screenshot(path=COVER_JPG, type='jpeg', quality=95,
                              clip={'x':0,'y':0,'width':1080,'height':1920})
        print('Cover saved.')

        # Render all frames
        for i in range(TOTAL_FRAMES):
            T = round(i / FPS, 6)
            await page.evaluate(f'setT({T})')
            await page.screenshot(
                path=f'{FRAMES_DIR}/frame_{i:05d}.png',
                clip={'x':0,'y':0,'width':1080,'height':1920}
            )
            if i % 150 == 0:
                print(f'  frame {i}/{TOTAL_FRAMES}  T={T:.1f}s')

        await browser.close()
    print('Frames done. Encoding with FFmpeg…')

    cmd = [
        'ffmpeg', '-y',
        '-framerate', str(FPS),
        '-i', f'{FRAMES_DIR}/frame_%05d.png',
        '-i', MUSIC_FILE,
        '-c:v', 'libx264', '-preset', 'slow', '-crf', '10',
        '-maxrate', '12M', '-bufsize', '24M',
        '-c:a', 'aac', '-b:a', '192k',
        '-shortest', '-pix_fmt', 'yuv420p',
        OUTPUT_MP4
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        print('FFmpeg STDERR:', result.stderr[-2000:])
        sys.exit(1)

    # Check bitrate
    probe = subprocess.run(
        ['ffprobe','-v','error','-show_entries','format=bit_rate',
         '-of','default=noprint_wrappers=1', OUTPUT_MP4],
        capture_output=True, text=True
    )
    bps = int(probe.stdout.strip().split('=')[-1])
    mbps = bps/1_000_000
    size_mb = os.path.getsize(OUTPUT_MP4)/1_048_576
    print(f'Output: {OUTPUT_MP4}')
    print(f'Size: {size_mb:.1f} MB  Bitrate: {mbps:.2f} Mbps')
    if mbps < 4.0:
        print('WARNING: bitrate below 4 Mbps — RULE 4 FAIL')
        sys.exit(2)
    print('RULE 4 PASS — bitrate OK')

asyncio.run(main())
