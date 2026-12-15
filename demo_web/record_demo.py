"""Quay video dự phòng từ Live Web Demo (5 nhịp, 1280×720 H.264 MP4) bằng Chrome CDP + ffmpeg."""
from __future__ import annotations

import asyncio
import base64
import json
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

import imageio_ffmpeg
import websockets

LAB = Path(__file__).resolve().parent.parent
OUT_MP4 = LAB / "submission" / "demo_backup.mp4"
FRAMES_DIR = Path(
    r"C:\Users\Admin\.gemini\antigravity\brain\ae6f8342-be19-4a64-973b-e623eba399db\scratch\demo_frames"
)
CHROME_CANDIDATES = [
    Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
    Path(r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"),
    Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
    Path(r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"),
]
FPS = 10
SERVER_URL = "http://127.0.0.1:8765"
CDP_PORT = 9333


def find_browser() -> Path:
    for p in CHROME_CANDIDATES:
        if p.exists():
            return p
    raise FileNotFoundError("Không tìm thấy Chrome hoặc Edge để quay màn hình web.")


def wait_http(url: str, timeout: float = 20.0) -> None:
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=2) as resp:
                if resp.status == 200:
                    return
        except Exception:
            time.sleep(0.25)
    raise TimeoutError(f"Timeout chờ {url}")


def wait_cdp_ws(port: int, timeout: float = 20.0) -> str:
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/json/list", timeout=2) as resp:
                targets = json.loads(resp.read().decode("utf-8"))
                for t in targets:
                    if t.get("type") == "page" and SERVER_URL in t.get("url", "") and t.get("webSocketDebuggerUrl"):
                        return t["webSocketDebuggerUrl"]
                for t in targets:
                    if t.get("type") == "page" and t.get("webSocketDebuggerUrl"):
                        return t["webSocketDebuggerUrl"]
        except Exception:
            time.sleep(0.25)
    raise TimeoutError("Không kết nối được CDP WebSocket của Chrome.")


class CDPClient:
    def __init__(self, ws):
        self.ws = ws
        self.seq = 0

    async def call(self, method: str, params: dict | None = None) -> dict:
        self.seq += 1
        cid = self.seq
        await self.ws.send(json.dumps({"id": cid, "method": method, "params": params or {}}))
        while True:
            raw = await self.ws.recv()
            msg = json.loads(raw)
            if msg.get("id") == cid:
                if "error" in msg:
                    raise RuntimeError(f"CDP error {method}: {msg['error']}")
                return msg.get("result", {})

    async def eval_js(self, expr: str):
        res = await self.call(
            "Runtime.evaluate",
            {"expression": expr, "awaitPromise": True, "returnByValue": True},
        )
        return res.get("result", {}).get("value")

    async def screenshot_png(self) -> bytes:
        res = await self.call("Page.captureScreenshot", {"format": "png"})
        return base64.b64decode(res["data"])


async def record() -> None:
    browser = find_browser()
    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    FRAMES_DIR.mkdir(parents=True, exist_ok=True)
    OUT_MP4.parent.mkdir(parents=True, exist_ok=True)
    user_data = Path(tempfile.mkdtemp(prefix="logix_chrome_"))

    server_proc = subprocess.Popen(
        [sys.executable, str(LAB / "demo_web" / "app.py")],
        cwd=str(LAB),
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    chrome_proc = None
    ffmpeg_proc = None
    try:
        wait_http(f"{SERVER_URL}/api/overview", timeout=20.0)
        chrome_proc = subprocess.Popen(
            [
                str(browser),
                "--headless=new",
                "--disable-gpu",
                "--no-first-run",
                "--no-default-browser-check",
                "--window-size=1280,720",
                "--force-device-scale-factor=1",
                f"--remote-debugging-port={CDP_PORT}",
                "--remote-allow-origins=*",
                f"--user-data-dir={user_data}",
                f"{SERVER_URL}/",
            ],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        ws_url = wait_cdp_ws(CDP_PORT, timeout=20.0)

        ffmpeg_proc = subprocess.Popen(
            [
                ffmpeg_exe,
                "-y",
                "-f",
                "image2pipe",
                "-vcodec",
                "png",
                "-r",
                str(FPS),
                "-i",
                "-",
                "-c:v",
                "libx264",
                "-pix_fmt",
                "yuv420p",
                "-crf",
                "22",
                "-movflags",
                "+faststart",
                str(OUT_MP4),
            ],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )

        async with websockets.connect(ws_url, max_size=20 * 1024 * 1024) as ws:
            cdp = CDPClient(ws)
            await cdp.call("Page.enable")
            await cdp.call(
                "Emulation.setDeviceMetricsOverride",
                {"width": 1280, "height": 720, "deviceScaleFactor": 1, "mobile": False},
            )
            # Chờ init() hoàn tất nạp danh sách ca và chạy ca mẫu
            for _ in range(30):
                ready = await cdp.eval_js(
                    "Boolean(window.demoController && document.getElementById('live-case-select').options.length >= 40)"
                )
                if ready:
                    break
                await asyncio.sleep(0.25)
            await asyncio.sleep(0.5)

            def push_frames(png_bytes: bytes, seconds: float, keyframe: str | None = None) -> None:
                if keyframe:
                    (FRAMES_DIR / keyframe).write_bytes(png_bytes)
                n_frames = max(1, round(seconds * FPS))
                for _ in range(n_frames):
                    ffmpeg_proc.stdin.write(png_bytes)

            # Nhịp 1: 9s
            await cdp.eval_js("window.demoController.goToBeat(1)")
            await asyncio.sleep(0.2)
            push_frames(await cdp.screenshot_png(), 9.0, "beat1.png")

            # Nhịp 2: 18s (live run C-028 + step-by-step highlights + full pass)
            await cdp.eval_js("window.demoController.goToBeat(2)")
            await cdp.eval_js("window.demoController.runLiveNormal('C-028', 11)")
            await asyncio.sleep(0.2)
            push_frames(await cdp.screenshot_png(), 2.0)
            for s in range(1, 7):
                await cdp.eval_js(f"window.demoController.highlightStep({s})")
                await asyncio.sleep(0.15)
                push_frames(await cdp.screenshot_png(), 1.6)
            await cdp.eval_js("window.demoController.runLiveNormal('C-028', 11)")
            await asyncio.sleep(0.2)
            push_frames(await cdp.screenshot_png(), 6.4, "beat2.png")

            # Nhịp 3: 19s (live poison C-011 v0 vs product)
            await cdp.eval_js("window.demoController.goToBeat(3)")
            await cdp.eval_js("window.demoController.runLivePoison()")
            await asyncio.sleep(0.25)
            push_frames(await cdp.screenshot_png(), 19.0, "beat3.png")

            # Nhịp 4: 11s (metrics & CI)
            await cdp.eval_js("window.demoController.goToBeat(4)")
            await asyncio.sleep(0.2)
            push_frames(await cdp.screenshot_png(), 11.0, "beat4.png")

            # Nhịp 5: 10s (readiness gate READY & rollback)
            await cdp.eval_js("window.demoController.goToBeat(5)")
            await asyncio.sleep(0.2)
            push_frames(await cdp.screenshot_png(), 10.0, "beat5.png")

        ffmpeg_proc.stdin.close()
        _, err = ffmpeg_proc.communicate(timeout=60)
        if ffmpeg_proc.returncode != 0:
            raise RuntimeError(f"ffmpeg thất bại: {err.decode('utf-8', errors='ignore')}")
        print(f"Đã ghi video thành công: {OUT_MP4} ({OUT_MP4.stat().st_size} bytes)")
    finally:
        if chrome_proc and chrome_proc.poll() is None:
            chrome_proc.terminate()
            chrome_proc.wait(timeout=5)
        if server_proc and server_proc.poll() is None:
            server_proc.terminate()
            server_proc.wait(timeout=5)
        shutil.rmtree(user_data, ignore_errors=True)


if __name__ == "__main__":
    asyncio.run(record())
