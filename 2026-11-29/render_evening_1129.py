#!/usr/bin/env python3
"""
Fin Pulse · Evening Reel · 2026-11-29
Story: India Q2 FY27 GDP preview (data drops Nov 30 5:30 PM IST)
Hook B: Blurred reveal → 7.6%
Palette: Deep purple #0a0010
Music: miromaxmusic-music-promotion-no-copyright-513944.mp3
CRF: 10, maxrate 12M — grain canvas keeps bitrate >4 Mbps
"""
import asyncio, os, subprocess, shutil, json

REPO    = "/home/claude/finpulse-reels"
HTML    = f"{REPO}/2026-11-29/evening-gdp-reel.html"
MUSIC   = f"{REPO}/music/miromaxmusic-music-promotion-no-copyright-513944.mp3"
SCRATCHPAD = "/tmp/claude-0/-home-claude-finpulse-reels/47c030dc-c6b7-54f1-afaa-024299169ce5/scratchpad"
FRAMES  = f"{SCRATCHPAD}/eve_frames_1129"
OUT     = f"{REPO}/2026-11-29/evening-gdp-reel.mp4"
COVER   = f"{REPO}/2026-11-29/evening-gdp-reel-cover.jpg"
FPS     = 30
TOTAL   = 45
NFRAMES = FPS * TOTAL  # 1350
COVER_T = 0.5

async def render():
    from playwright.async_api import async_playwright

    os.makedirs(FRAMES, exist_ok=True)
    for f in os.listdir(FRAMES):
        os.remove(os.path.join(FRAMES, f))

    async with async_playwright() as p:
        browser = await p.chromium.launch(args=['--disable-web-security'])
        ctx = await browser.new_context(
            viewport={'width': 1080, 'height': 1920},
            device_scale_factor=1
        )
        page = await ctx.new_page()
        await page.goto(f"file://{HTML}", wait_until='networkidle')
        await page.wait_for_timeout(500)

        print(f"Rendering {NFRAMES} frames at {FPS}fps ({TOTAL}s)…")
        for i in range(NFRAMES):
            t = i / FPS
            await page.evaluate(f'window.setT({t:.5f})')
            frame_path = os.path.join(FRAMES, f"f{i:05d}.png")
            await page.screenshot(
                path=frame_path,
                clip={'x': 0, 'y': 0, 'width': 1080, 'height': 1920}
            )
            if i % 150 == 0:
                print(f"  frame {i}/{NFRAMES}  T={t:.2f}s")

        # Capture cover at COVER_T
        print(f"\nCapturing cover at T={COVER_T}s…")
        await page.evaluate(f'window.setT({COVER_T:.5f})')
        await page.screenshot(
            path=COVER,
            clip={'x': 0, 'y': 0, 'width': 1080, 'height': 1920}
        )

        await browser.close()
    print("Frames done.\n")

def encode():
    if not os.path.isfile(MUSIC):
        raise FileNotFoundError(f"Music not found: {MUSIC}")

    cmd = [
        'ffmpeg', '-y',
        '-framerate', str(FPS),
        '-i', os.path.join(FRAMES, 'f%05d.png'),
        '-i', MUSIC,
        '-c:v', 'libx264',
        '-preset', 'slow',
        '-crf', '10',
        '-maxrate', '12M', '-bufsize', '24M',
        '-pix_fmt', 'yuv420p',
        '-c:a', 'aac', '-b:a', '192k',
        '-shortest',
        '-movflags', '+faststart',
        OUT
    ]
    print("Encoding MP4…")
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        print("FFMPEG stderr:", result.stderr[-3000:])
        raise RuntimeError("ffmpeg encode failed")
    print(f"Encoded: {OUT}")

def verify():
    result = subprocess.run(
        ['ffprobe', '-v', 'quiet', '-print_format', 'json',
         '-show_format', '-show_streams', OUT],
        capture_output=True, text=True
    )
    data = json.loads(result.stdout)
    fmt      = data['format']
    duration = float(fmt['duration'])
    bitrate  = int(fmt['bit_rate'])
    size_mb  = int(fmt['size']) / 1e6
    print(f"\n--- VERIFY ---")
    print(f"Duration: {duration:.3f}s  (expected {TOTAL}.0)")
    print(f"Bitrate:  {bitrate//1000} kbps  (must be >4000)")
    print(f"Size:     {size_mb:.1f} MB")
    for s in data.get('streams', []):
        if s['codec_type'] == 'video':
            print(f"Video:    {s['codec_name']} {s['width']}x{s['height']} @ {s.get('r_frame_rate','')} fps")
        elif s['codec_type'] == 'audio':
            print(f"Audio:    {s['codec_name']}  {s.get('bit_rate','')} bps")
    if bitrate < 4_000_000:
        print("⚠ WARNING: bitrate BELOW 4 Mbps floor!")
    else:
        print(f"Bitrate OK ✓  ({bitrate//1000} kbps)")
    return bitrate

if __name__ == '__main__':
    asyncio.run(render())
    encode()
    bitrate = verify()
    print(f"\nDone! MP4: {OUT}")
    print(f"Cover:  {COVER}")
