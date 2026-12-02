#!/usr/bin/env python3
"""
Fin Pulse · 2026-12-02 Morning Render
Story: US Section 301 Tariff Risk — India $104B Exports
1080×1920 @ 30fps · 45s = 1350 frames
deviceScaleFactor: 1 (Playwright renders native 1080px)
"""
import os, json, math, asyncio
from pathlib import Path
from playwright.async_api import async_playwright

HTML   = Path(__file__).parent / "morning-tariff-risk.html"
OUTDIR = Path(__file__).parent / "frames"
COVER  = Path(__file__).parent / "morning-tariff-risk-cover.jpg"
TOTAL  = 45.0
FPS    = 30
FRAMES = int(TOTAL * FPS)   # 1350

async def render():
    OUTDIR.mkdir(exist_ok=True)
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(args=[
            "--no-sandbox", "--disable-setuid-sandbox",
            "--disable-gpu", "--disable-web-security",
            "--hide-scrollbars", "--mute-audio"
        ])
        ctx = await browser.new_context(
            viewport={"width": 1080, "height": 1920},
            device_scale_factor=1
        )
        page = await ctx.new_page()
        await page.goto(f"file://{HTML.resolve()}", wait_until="networkidle")
        await page.wait_for_timeout(400)

        # Cover at T=0.5
        await page.evaluate("setT(0.5)")
        await page.wait_for_timeout(60)
        await page.screenshot(path=str(COVER), type="jpeg", quality=94,
                              clip={"x":0,"y":0,"width":1080,"height":1920})
        print(f"Cover saved: {COVER}")

        # Render all frames
        for f in range(FRAMES):
            T = round(f / FPS, 6)
            await page.evaluate(f"setT({T})")
            path = OUTDIR / f"frame_{f:05d}.png"
            await page.screenshot(path=str(path), type="png",
                                  clip={"x":0,"y":0,"width":1080,"height":1920})
            if f % 150 == 0:
                print(f"  frame {f}/{FRAMES}  T={T:.2f}s")

        await browser.close()
    print(f"Done. {FRAMES} frames in {OUTDIR}")

asyncio.run(render())
