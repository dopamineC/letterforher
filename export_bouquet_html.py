"""
Export ascii_bouquet.py into a single, self-contained HTML file (BlueBouquet.html).
Plays the bloom-formation intro once, then loops 360° rotation seamlessly forever.
"""

from __future__ import annotations

import base64
import math
import struct
import time
from pathlib import Path
import numpy as np

import ascii_bouquet as ab


EXPORT_FPS = 24
BLOOM_DUR = 4.2
LOOP_FRAMES = 243  # ~10.125s full 360-degree turn (2*pi / 0.62)
OUT_HTML = Path(__file__).resolve().parent / "BlueBouquet.html"


def bake_bouquet_delta() -> tuple[bytes, int, int]:
    renderer = ab.BouquetRenderer(ab.GRID_COLS, ab.GRID_ROWS, ss=ab.SUPERSAMPLE)
    bloom_frames = int(round(BLOOM_DUR * EXPORT_FPS))
    total_frames = bloom_frames + LOOP_FRAMES

    chunks: list[bytes] = [
        struct.pack("<HHBHH", ab.GRID_COLS, ab.GRID_ROWS, EXPORT_FPS, total_frames, bloom_frames)
    ]

    prev_ch = np.full((ab.GRID_ROWS, ab.GRID_COLS), " ", dtype="<U1")
    prev_rgb = np.zeros((ab.GRID_ROWS, ab.GRID_COLS, 3), dtype=np.uint8)

    tilt = 0.30
    yaw_after_bloom = BLOOM_DUR * 0.62

    t0 = time.perf_counter()
    for i in range(total_frames):
        if i < bloom_frames:
            t = i / EXPORT_FPS
            u_b = min(1.0, t / BLOOM_DUR)
            build = u_b * u_b * (3.0 - 2.0 * u_b)
            yaw = t * 0.62
        else:
            loop_i = i - bloom_frames
            yaw = yaw_after_bloom + (loop_i / LOOP_FRAMES) * (2.0 * math.pi)
            build = 1.0
            t = BLOOM_DUR + loop_i / EXPORT_FPS

        chars, rgb_q = renderer.render_frame(yaw, tilt, t, scale=1.0, build=build)
        diff_ch = chars != prev_ch
        diff_col = (chars != " ") & np.any(rgb_q != prev_rgb, axis=2)
        changed = diff_ch | diff_col
        ys, xs = np.where(changed)
        count = len(ys)
        chunks.append(struct.pack("<I", count))
        if count > 0:
            codes = chars[ys, xs].view(np.uint32).astype(np.uint16)
            cols_u8 = rgb_q[ys, xs]
            rec = np.empty(
                count,
                dtype=[
                    ("r", "<u1"),
                    ("c", "<u1"),
                    ("code", "<u2"),
                    ("rgb", "<u1", (3,)),
                ],
            )
            rec["r"] = ys.astype(np.uint8)
            rec["c"] = xs.astype(np.uint8)
            rec["code"] = codes
            rec["rgb"] = cols_u8
            chunks.append(rec.tobytes())

        prev_ch[:] = chars
        prev_rgb[:] = rgb_q

        if (i + 1) % 100 == 0 or i + 1 == total_frames:
            print(f"  Baked {i + 1}/{total_frames} frames ({time.perf_counter() - t0:.1f}s)")

    raw = b"".join(chunks)
    print(f"Delta binary size: {len(raw) / 1024:.1f} KB")
    return raw, bloom_frames, total_frames


HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="vi">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>360° Blue ASCII Bouquet</title>
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  html, body {
    width: 100%; height: 100%;
    background: #050508;
    color: #cbd5e1;
    font-family: system-ui, -apple-system, sans-serif;
    overflow: hidden;
    display: flex; align-items: center; justify-content: center;
  }
  #stage-wrap {
    width: 100vw; height: 100vh;
    display: flex; align-items: center; justify-content: center;
    padding: 12px;
  }
  canvas {
    max-width: 100%;
    max-height: 100%;
    object-fit: contain;
    background: #050508;
    border-radius: 6px;
  }
  #controls {
    position: fixed;
    bottom: 14px; left: 50%;
    transform: translateX(-50%);
    display: flex; align-items: center; gap: 10px;
    padding: 7px 14px;
    background: rgba(12, 14, 22, 0.80);
    border: 1px solid rgba(140, 175, 255, 0.22);
    border-radius: 999px;
    opacity: 0.20;
    transition: opacity 0.25s ease;
    font-size: 12px;
    user-select: none;
  }
  #controls:hover { opacity: 0.96; }
  button {
    background: rgba(96, 165, 250, 0.18);
    color: #e2e8f0;
    border: 1px solid rgba(147, 197, 253, 0.35);
    border-radius: 999px;
    padding: 4px 12px;
    cursor: pointer;
    font-size: 12px;
  }
  button:hover { background: rgba(96, 165, 250, 0.36); }
  #err {
    position: fixed; inset: 0;
    display: none; align-items: center; justify-content: center;
    background: #050508; color: #f87171; padding: 24px; text-align: center;
    font-family: monospace; white-space: pre-wrap; z-index: 20;
  }
</style>
</head>
<body>
<div id="err"></div>
<div id="stage-wrap">
  <canvas id="c"></canvas>
</div>
<div id="controls">
  <button id="btn-play">Pause</button>
  <button id="btn-replay">Replay</button>
</div>
<script>
const DATA_B64 = "__DATA_B64__";

(function () {
  const errEl = document.getElementById("err");
  try {
    const bin = atob(DATA_B64);
    const buf = new Uint8Array(bin.length);
    for (let i = 0; i < bin.length; i++) buf[i] = bin.charCodeAt(i);

    const dv = new DataView(buf.buffer);
    let off = 0;
    const cols = dv.getUint16(off, true); off += 2;
    const rows = dv.getUint16(off, true); off += 2;
    const fps = dv.getUint8(off); off += 1;
    const totalFrames = dv.getUint16(off, true); off += 2;
    const bloomFrames = dv.getUint16(off, true); off += 2;
    const loopLen = totalFrames - bloomFrames;

    const frameOff = new Int32Array(totalFrames);
    const frameCnt = new Int32Array(totalFrames);
    for (let f = 0; f < totalFrames; f++) {
      const cnt = dv.getUint32(off, true); off += 4;
      frameCnt[f] = cnt;
      frameOff[f] = off;
      off += cnt * 7;
    }

    const canvas = document.getElementById("c");
    const ctx = canvas.getContext("2d", { alpha: false });
    const cellW = 10;
    const cellH = 19;
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    canvas.width = cols * cellW * dpr;
    canvas.height = rows * cellH * dpr;
    ctx.scale(dpr, dpr);
    ctx.font = "bold 15px Consolas, 'Courier New', monospace";
    ctx.textBaseline = "top";

    const colorCache = new Map();
    function getCol(r, g, b) {
      const k = (r << 16) | (g << 8) | b;
      let s = colorCache.get(k);
      if (!s) { s = `rgb(${r},${g},${b})`; colorCache.set(k, s); }
      return s;
    }

    const totalCells = rows * cols;
    const gridCode = new Uint16Array(totalCells);
    const gridR = new Uint8Array(totalCells);
    const gridG = new Uint8Array(totalCells);
    const gridB = new Uint8Array(totalCells);
    gridCode.fill(32);

    ctx.fillStyle = "#050508";
    ctx.fillRect(0, 0, cols * cellW, rows * cellH);

    let appliedFrame = -1;

    function applyFrameDelta(f, drawChanges) {
      let p = frameOff[f];
      const cnt = frameCnt[f];
      for (let i = 0; i < cnt; i++) {
        const r = buf[p++];
        const c = buf[p++];
        const code = buf[p] | (buf[p + 1] << 8); p += 2;
        const cr = buf[p++], cg = buf[p++], cb = buf[p++];
        const gi = r * cols + c;
        gridCode[gi] = code;
        gridR[gi] = cr;
        gridG[gi] = cg;
        gridB[gi] = cb;
        if (drawChanges) {
          const x = c * cellW, y = r * cellH;
          ctx.fillStyle = "#050508";
          ctx.fillRect(x, y, cellW, cellH);
          if (code !== 32) {
            ctx.fillStyle = getCol(cr, cg, cb);
            ctx.fillText(String.fromCharCode(code), x, y);
          }
        }
      }
    }

    function redrawFullGrid() {
      ctx.fillStyle = "#050508";
      ctx.fillRect(0, 0, cols * cellW, rows * cellH);
      for (let r = 0; r < rows; r++) {
        const base = r * cols;
        const y = r * cellH;
        for (let c = 0; c < cols; c++) {
          const gi = base + c;
          const code = gridCode[gi];
          if (code !== 32) {
            ctx.fillStyle = getCol(gridR[gi], gridG[gi], gridB[gi]);
            ctx.fillText(String.fromCharCode(code), c * cellW, y);
          }
        }
      }
    }

    function seekToFrame(targetIdx) {
      if (targetIdx < appliedFrame) {
        gridCode.fill(32);
        appliedFrame = -1;
      }
      const gap = targetIdx - appliedFrame;
      if (gap === 0) return;
      if (gap <= 4) {
        while (appliedFrame < targetIdx) {
          appliedFrame++;
          applyFrameDelta(appliedFrame, true);
        }
      } else {
        while (appliedFrame < targetIdx) {
          appliedFrame++;
          applyFrameDelta(appliedFrame, false);
        }
        redrawFullGrid();
      }
    }

    let elapsed = 0;
    let paused = false;
    let last = performance.now();

    const btnPlay = document.getElementById("btn-play");
    const btnReplay = document.getElementById("btn-replay");

    btnPlay.onclick = () => {
      paused = !paused;
      btnPlay.textContent = paused ? "Play" : "Pause";
      last = performance.now();
    };
    btnReplay.onclick = () => {
      elapsed = 0;
      paused = false;
      btnPlay.textContent = "Pause";
      last = performance.now();
      seekToFrame(0);
    };
    window.addEventListener("keydown", (e) => {
      if (e.code === "Space") { e.preventDefault(); btnPlay.click(); }
      else if (e.key === "r" || e.key === "R") btnReplay.click();
    });

    function tick(now) {
      const dt = Math.min((now - last) / 1000, 0.1);
      last = now;
      if (!paused) elapsed += dt;

      const rawIdx = Math.floor(elapsed * fps);
      const idx = rawIdx < bloomFrames
        ? rawIdx
        : bloomFrames + ((rawIdx - bloomFrames) % loopLen);

      seekToFrame(idx);
      requestAnimationFrame(tick);
    }

    seekToFrame(0);
    requestAnimationFrame(tick);
  } catch (e) {
    errEl.style.display = "flex";
    errEl.textContent = "Lỗi khởi chạy HTML:\\n" + (e && e.stack ? e.stack : String(e));
  }
})();
</script>
</body>
</html>
"""


def main():
    raw, _, _ = bake_bouquet_delta()
    b64 = base64.b64encode(raw).decode("ascii")
    html = HTML_TEMPLATE.replace("__DATA_B64__", b64)
    OUT_HTML.write_text(html, encoding="utf-8")
    print(f"Wrote {OUT_HTML} ({OUT_HTML.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    main()

