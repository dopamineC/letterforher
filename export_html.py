"""
Export ascii_gift.py into a single, self-contained interactive HTML file (Cinematic_ASCII_Gift.html).
Supports the full interactive experience:
  - Act I: Person sits in armchair -> turns on TV -> zooms into Eye
  - Act II: Daisy ('Loves me!') -> glides down -> scrambles into 'I love you'
  - Act III: 50 languages slow->fast -> converge -> 3D Heart
  - Act IV: Heart morphs into Letter 1
  - Act V: 4-page Letter 1 with clickable '[ < Trang trước ]', '[ Trang sau > ]',
           '[ 1. Đọc tiếp ]' (Candlelight Letter 2 with wind-blown transitions & blow-out ending),
           and '[ 2. Dừng lại ]' (Eye zoom-out & close outro).
"""

from __future__ import annotations

import base64
import struct
import time
from pathlib import Path
import numpy as np

import ascii_gift as ag


EXPORT_FPS = 20
OUT_HTML = Path(__file__).resolve().parent / "Cinematic_ASCII_Gift.html"


def _encode_frames(frames: list[tuple[np.ndarray, np.ndarray]], cols: int, rows: int, fps: int) -> bytes:
    """Delta-encode a sequence of (chars, rgb_q) frames."""
    chunks: list[bytes] = [struct.pack("<HHBH", cols, rows, fps, len(frames))]
    prev_ch = np.full((rows, cols), " ", dtype="<U1")
    prev_rgb = np.zeros((rows, cols, 3), dtype=np.uint8)

    for chars, rgb_q in frames:
        diff_ch = chars != prev_ch
        diff_col = (chars != " ") & np.any(rgb_q != prev_rgb, axis=2)
        ys, xs = np.where(diff_ch | diff_col)
        cnt = len(ys)
        chunks.append(struct.pack("<I", cnt))
        if cnt > 0:
            codes = chars[ys, xs].view(np.uint32).astype(np.uint16)
            rec = np.empty(
                cnt,
                dtype=[("r", "<u1"), ("c", "<u1"), ("code", "<u2"), ("rgb", "<u1", (3,))],
            )
            rec["r"] = ys.astype(np.uint8)
            rec["c"] = xs.astype(np.uint8)
            rec["code"] = codes
            rec["rgb"] = rgb_q[ys, xs]
            chunks.append(rec.tobytes())
        prev_ch[:] = chars
        prev_rgb[:] = rgb_q

    return b"".join(chunks)


def bake_all_segments(fps: int = EXPORT_FPS) -> tuple[dict[str, str], dict]:
    """Bake all timeline & interactive branch segments into Base64 delta streams."""
    t0 = time.perf_counter()
    stage = ag.GiftStageRenderer(interactive=True)
    cols, rows = stage.cols, stage.rows

    # 1. Act I: Intro (0 -> T_INTRO_END)
    print("Baking Act I (Intro)...")
    intro_frames: list[tuple[np.ndarray, np.ndarray]] = []
    n_intro = int(round(ag.T_INTRO_END * fps))
    for i in range(n_intro):
        ch, rgb, _ = stage.render_frame(i / fps)
        intro_frames.append((ch.copy(), rgb.copy()))

    # 2. Act II: Interactive Loves Me (enter -> 11 idle states -> lm_done; falling petals rendered cleanly in JS)
    print("Baking Act II (Interactive Loves Me petals)...")
    import math
    lm_period = 2.0 * math.pi / 1.8  # exact 1 full flower sway cycle (~3.49s)
    t_base = math.pi / 1.8           # ~1.745s: appear=1.0 and sway_x=0.0

    lm_enter_frames: list[tuple[np.ndarray, np.ndarray]] = []
    stage.lm_plucked_times = []
    stage.lm_done_time = None
    n_lm_enter = int(round(t_base * fps))
    for i in range(n_lm_enter):
        ch, rgb, _ = stage.render_loves_me(ag.T_INTRO_END + 1.0, lm_clock=i / fps)
        lm_enter_frames.append((ch.copy(), rgb.copy()))

    n_lm_idle = int(round(lm_period * fps))  # 70 frames = 1 full seamless sway cycle
    lm_idle_frames: list[tuple[np.ndarray, np.ndarray]] = []
    for k in range(stage.lm_n):
        stage.lm_plucked_times = [-5.0] * k
        stage.lm_done_time = None
        for i in range(n_lm_idle):
            ch, rgb, _ = stage.render_loves_me(ag.T_INTRO_END + 1.0, lm_clock=t_base + i / fps)
            lm_idle_frames.append((ch.copy(), rgb.copy()))

    # Final 11th pluck -> "Loves me!" glides down -> scrambles into "I love you" (6.90s)
    stage.lm_plucked_times = [-5.0] * stage.lm_n
    stage.lm_done_time = t_base
    n_lm_done = int(round(6.90 * fps))
    lm_done_frames: list[tuple[np.ndarray, np.ndarray]] = []
    for i in range(n_lm_done):
        ch, rgb, _ = stage.render_loves_me(ag.T_INTRO_END + 1.0, lm_clock=t_base + i / fps)
        lm_done_frames.append((ch.copy(), rgb.copy()))

    # 3. Act III + IV: Heart + Morph into Letter 1 (T_LOVES_END -> T_ENVELOPE_END)
    print("Baking Act III & IV (Heart -> Morph)...")
    hm_dur = ag.T_ENVELOPE_END - ag.T_LOVES_END
    n_hm = int(round(hm_dur * fps))
    hm_frames: list[tuple[np.ndarray, np.ndarray]] = []
    for i in range(n_hm):
        ch, rgb, _ = stage.render_frame(ag.T_LOVES_END + i / fps)
        hm_frames.append((ch.copy(), rgb.copy()))

    print(f"  Opening + Act II + Heart/Morph baked ({time.perf_counter() - t0:.1f}s)")

    # 4. Letter 1: page flip fade-ins (pages 1..3, 0.9s each) + live twinkling stars/embers loop (3.0s per page)
    print("Baking Letter 1 (page transitions + twinkling embers)...")
    n_l1_enter = int(round(0.9 * fps))
    l1_enter_frames = []
    for p in range(1, 4):
        for i in range(n_l1_enter):
            ch, rgb, _ = stage.render_frame(ag.T_ENVELOPE_END + i / fps, letter_page=p, letter_page_t=i / fps)
            l1_enter_frames.append((ch.copy(), rgb.copy()))

    n_l1_loop = int(round(3.0 * fps))
    l1_loop_frames = []
    for p in range(4):
        for i in range(n_l1_loop):
            ch, rgb, _ = stage.render_frame(ag.T_ENVELOPE_END + i / fps, letter_page=p, letter_page_t=5.0)
            l1_loop_frames.append((ch.copy(), rgb.copy()))

    # 5. Story Intro: TV off -> dark -> spark lights candle -> Letter 2 Page 1 (0 -> 7.8s)
    print("Baking Candlelight Letter 2 sequence...")
    story_intro_frames = []
    n_si = int(round(7.8 * fps))
    for i in range(n_si):
        ch, rgb, _ = stage.render_story_candle(i / fps, page=0, prev_page=0, blow_t=10.0)
        story_intro_frames.append((ch.copy(), rgb.copy()))

    # 6. Letter 2 pages (live flickering candle loop 2.5s per page + 5 forward wind-blow transitions of 1.3s each)
    n_l2 = len(ag.LETTER2_PAGES)
    n_l2_loop = int(round(2.5 * fps))
    l2_loop_frames = []
    for p in range(n_l2):
        for i in range(n_l2_loop):
            ch, rgb, _ = stage.render_story_candle(7.8 + i / fps, page=p, prev_page=p, blow_t=10.0)
            l2_loop_frames.append((ch.copy(), rgb.copy()))

    blow_dur = 1.30
    n_blow = int(round(blow_dur * fps))
    l2_blow_frames = []
    for p in range(n_l2 - 1):
        for i in range(n_blow):
            ch, rgb, _ = stage.render_story_candle(8.5 + i / fps, page=p + 1, prev_page=p, blow_t=i / fps)
            l2_blow_frames.append((ch.copy(), rgb.copy()))

    # 5. Story Melt Enter (1.4s): Page 7 blows into embers while candle rises to upper-center
    print("Baking Story Melt & Ending...")
    story_melt_enter_frames = []
    n_sme = int(round(1.4 * fps))
    for i in range(n_sme):
        ch, rgb, _ = stage.render_story_melt_enter(i / fps)
        story_melt_enter_frames.append((ch.copy(), rgb.copy()))

    # 5b. Story Melt: 20 melt stages x 20 flicker frames (candle burns down with end2.mp3)
    n_melt_stages = 20
    n_melt_loop = int(round(1.0 * fps))
    story_melt_frames = []
    for m_idx in range(n_melt_stages):
        melt_val = m_idx / max(1, n_melt_stages - 1)
        for i in range(n_melt_loop):
            ch, rgb, _ = stage.render_story_melt(i / fps, melt=melt_val)
            story_melt_frames.append((ch.copy(), rgb.copy()))

    # 5c. Story Ending: Melted candle stub flickers out into red ember + smoke when song ends
    story_end_frames = []
    n_se = int(round(3.8 * fps))
    for i in range(n_se):
        ch, rgb, _ = stage.render_story_ending(i / fps, cx=0.50, cy=-0.18, scale=1.05, melt=1.0, blow_page=False)
        story_end_frames.append((ch.copy(), rgb.copy()))

    # 6. Eye Outro (for Choice 2 on Page 4): Zoom out -> close Eye -> sleeping cat on TV + 60fps JS TV credits
    print("Baking Eye-close Outro & Sleeping Cat loop...")
    outro_frames = []
    n_out = int(round(8.2 * fps))
    for i in range(n_out):
        ch, rgb, _ = stage.render_outro(i / fps, draw_credits=False)
        outro_frames.append((ch.copy(), rgb.copy()))

    outro_loop_frames = []
    n_out_loop = int(round(3.2 * fps))
    for i in range(n_out_loop):
        ch, rgb, _ = stage.render_outro(8.2 + i / fps, draw_credits=False)
        outro_loop_frames.append((ch.copy(), rgb.copy()))

    outro_off_frames = []
    n_out_off = int(round(1.6 * fps))
    for i in range(n_out_off):
        ch, rgb, _ = stage.render_outro_off(i / fps)
        outro_off_frames.append((ch.copy(), rgb.copy()))

    segments_raw = {
        "intro": _encode_frames(intro_frames, cols, rows, fps),
        "lm_enter": _encode_frames(lm_enter_frames, cols, rows, fps),
        "lm_idle": _encode_frames(lm_idle_frames, cols, rows, fps),
        "lm_done": _encode_frames(lm_done_frames, cols, rows, fps),
        "heart_morph": _encode_frames(hm_frames, cols, rows, fps),
        "l1_enter": _encode_frames(l1_enter_frames, cols, rows, fps),
        "l1_loop": _encode_frames(l1_loop_frames, cols, rows, fps),
        "story_intro": _encode_frames(story_intro_frames, cols, rows, fps),
        "l2_loop": _encode_frames(l2_loop_frames, cols, rows, fps),
        "l2_blow": _encode_frames(l2_blow_frames, cols, rows, fps),
        "story_melt_enter": _encode_frames(story_melt_enter_frames, cols, rows, fps),
        "story_melt": _encode_frames(story_melt_frames, cols, rows, fps),
        "story_end": _encode_frames(story_end_frames, cols, rows, fps),
        "outro": _encode_frames(outro_frames, cols, rows, fps),
        "outro_loop": _encode_frames(outro_loop_frames, cols, rows, fps),
        "outro_off": _encode_frames(outro_off_frames, cols, rows, fps),
    }

    total_mb = sum(len(v) for v in segments_raw.values()) / (1024 * 1024)
    print(f"Total delta binary size: {total_mb:.2f} MB (elapsed {time.perf_counter() - t0:.1f}s)")

    segments_b64 = {k: base64.b64encode(v).decode("ascii") for k, v in segments_raw.items()}

    # Capture exact canvas button hitboxes for JS click detection
    stage.render_frame(ag.T_ENVELOPE_END + 1.0, letter_page=0, letter_page_t=5.0)
    l1_p1_prev = stage.letter_prev_range
    l1_p1_next = stage.letter_next_range
    stage.render_frame(ag.T_ENVELOPE_END + 1.0, letter_page=3, letter_page_t=5.0)
    l1_p4_row = stage.letter_btn_row
    l1_p4_prev = stage.letter_prev_range
    l1_choice_row = stage.letter_choice_row
    l1_c1 = stage.letter_choice1_range
    l1_c2 = stage.letter_choice2_range

    stage.render_story_candle(8.5, page=0, prev_page=0, blow_t=10.0)
    l2_row = stage.letter_btn_row
    l2_prev = stage.letter_prev_range
    l2_next = stage.letter_next_range
    stage.render_story_candle(8.5, page=n_l2 - 1, prev_page=n_l2 - 1, blow_t=10.0)
    l2_end_next = stage.letter_choice2_range

    meta = {
        "aspect": float(stage.aspect),
        "ascii_ramp": "".join(ag.ASCII_RAMP),
        "lm_n": stage.lm_n,
        "lm_order": [int(x) for x in stage.lm_order],
        "lm_lens": [float(x) for x in stage.lm_lens],
        "lm_bends": [float(x) for x in stage.lm_bends],
        "lm_phases": [float(x) for x in stage.lm_phases],
        "lm_drifts": [float(x) for x in stage.lm_drifts],
        "n_lm_idle": n_lm_idle,
        "n_heart": int(round((ag.T_HEART_END - ag.T_LOVES_END) * fps)),
        "n_l1_enter": n_l1_enter,
        "n_l1_loop": n_l1_loop,
        "n_l2_loop": n_l2_loop,
        "n_blow": n_blow,
        "n_l2": n_l2,
        "n_melt_stages": n_melt_stages,
        "n_melt_loop": n_melt_loop,
        "l1_btn_row": l1_p4_row,
        "l1_prev": l1_p1_prev,
        "l1_next": l1_p1_next,
        "l1_p4_prev": l1_p4_prev,
        "l1_choice_row": l1_choice_row,
        "l1_c1": l1_c1,
        "l1_c2": l1_c2,
        "l2_row": l2_row,
        "l2_prev": l2_prev,
        "l2_next": l2_next,
        "l2_end_next": l2_end_next,
    }
    return segments_b64, meta


HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="vi">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>for you</title>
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
    padding: 10px;
  }
  canvas {
    max-width: 100%;
    max-height: 100%;
    object-fit: contain;
    background: #050508;
    border-radius: 6px;
    cursor: default;
  }
  #controls {
    position: fixed;
    bottom: 16px; left: 50%;
    transform: translateX(-50%);
    display: flex; align-items: center; gap: 6px;
    padding: 5px 8px;
    background: rgba(10, 12, 20, 0.72);
    backdrop-filter: blur(12px);
    -webkit-backdrop-filter: blur(12px);
    border: 1px solid rgba(255, 255, 255, 0.10);
    border-radius: 999px;
    box-shadow: 0 8px 28px rgba(0, 0, 0, 0.45);
    opacity: 0.14;
    transition: opacity 0.28s ease, transform 0.28s ease;
    font-size: 12px;
    user-select: none;
  }
  #controls:hover { opacity: 0.96; }
  button {
    background: transparent;
    color: rgba(226, 232, 240, 0.88);
    border: 1px solid transparent;
    border-radius: 999px;
    padding: 5px 13px;
    cursor: pointer;
    font-size: 12px;
    font-weight: 500;
    letter-spacing: 0.02em;
    transition: background 0.18s ease, color 0.18s ease, border-color 0.18s ease;
  }
  button:hover {
    background: rgba(255, 255, 255, 0.09);
    border-color: rgba(255, 255, 255, 0.14);
    color: #ffffff;
  }
  .sep {
    width: 1px;
    height: 14px;
    background: rgba(255, 255, 255, 0.10);
  }
</style>
</head>
<body>
<div id="stage-wrap">
  <canvas id="c"></canvas>
</div>
<div id="controls">
  <button id="btn-play">⏸ Tạm dừng</button>
  <span class="sep"></span>
  <button id="btn-next">⏭ Tiếp theo</button>
  <span class="sep"></span>
  <button id="btn-replay">↻ Xem lại</button>
  <span class="sep"></span>
  <button id="btn-mute">🔊 Nhạc</button>
</div>
<audio id="ending-audio" src="end1.mp3" preload="auto"></audio>
<audio id="end2-audio" src="end2.mp3" preload="auto"></audio>
<script>
const SEGS_B64 = __SEGS_JSON__;
const META = __META_JSON__;

(function () {
  function decodeSeg(b64) {
    const bin = atob(b64);
    const buf = new Uint8Array(bin.length);
    for (let i = 0; i < bin.length; i++) buf[i] = bin.charCodeAt(i);
    const dv = new DataView(buf.buffer);
    let off = 0;
    const cols = dv.getUint16(off, true); off += 2;
    const rows = dv.getUint16(off, true); off += 2;
    const fps = dv.getUint8(off); off += 1;
    const nFrames = dv.getUint16(off, true); off += 2;
    const frameOff = new Int32Array(nFrames);
    const frameCnt = new Int32Array(nFrames);
    for (let f = 0; f < nFrames; f++) {
      const cnt = dv.getUint32(off, true); off += 4;
      frameCnt[f] = cnt;
      frameOff[f] = off;
      off += cnt * 7;
    }
    return { buf, cols, rows, fps, nFrames, frameOff, frameCnt };
  }

  const segs = {};
  for (const k of Object.keys(SEGS_B64)) segs[k] = decodeSeg(SEGS_B64[k]);

  const { cols, rows, fps } = segs.intro;
  const canvas = document.getElementById("c");
  const ctx = canvas.getContext("2d", { alpha: false });
  const cellW = 10;
  const cellH = 19;
  const dpr = Math.min(window.devicePixelRatio || 1, 2);
  canvas.width = cols * cellW * dpr;
  canvas.height = rows * cellH * dpr;
  ctx.scale(dpr, dpr);
  ctx.font = "bold 14px Consolas, 'Courier New', 'Segoe UI', 'Meiryo', 'Malgun Gothic', monospace";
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

  let curSegName = "";
  let appliedFrame = -1;

  function applyDelta(seg, f, draw) {
    let p = seg.frameOff[f];
    const cnt = seg.frameCnt[f];
    const b = seg.buf;
    for (let i = 0; i < cnt; i++) {
      const r = b[p++];
      const c = b[p++];
      const code = b[p] | (b[p + 1] << 8); p += 2;
      const cr = b[p++], cg = b[p++], cb = b[p++];
      const gi = r * cols + c;
      gridCode[gi] = code;
      gridR[gi] = cr;
      gridG[gi] = cg;
      gridB[gi] = cb;
      if (draw) {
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

  function redrawFull() {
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
          ctx.fillText(String.fromCharCode(code), c * cellW, y, cellW);
        }
      }
    }
  }

  function showSegFrame(segName, targetIdx) {
    const seg = segs[segName];
    const idx = Math.max(0, Math.min(seg.nFrames - 1, targetIdx));
    if (segName !== curSegName || idx < appliedFrame) {
      gridCode.fill(32);
      appliedFrame = -1;
      curSegName = segName;
    }
    const gap = idx - appliedFrame;
    if (gap === 0) return false;
    while (appliedFrame < idx) {
      appliedFrame++;
      applyDelta(seg, appliedFrame, false);
    }
    redrawFull();
    return true;
  }

  // State machine matching ascii_gift.py:
  // mode: "start" | "start_exit" | "intro" | "lm_enter" | "lm_idle" | "lm_done" | "heart_morph"
  //     | "l1_enter" | "l1" | "story_intro" | "l2" | "l2_blow" | "story_end" | "outro"
  let mode = "start";
  let segTime = 0;
  let lmPlucked = 0;
  let fallingPetals = []; // { idx, age } - multiple petals can fall simultaneously
  let l1Page = 0;
  let l2Page = 0;
  let blowIdx = 0;
  let startHover = false;
  let paused = false;
  let last = performance.now();

  const controlsEl = document.getElementById("controls");
  controlsEl.style.display = "none";

  const START_STARS = Array.from({ length: 78 }, (_, i) => ({
    r: ((i * 37 + 13) % (rows - 4)) + 2,
    c: ((i * 73 + 29) % (cols - 6)) + 3,
    phase: (i * 1.37) % 6.28,
    speed: 0.9 + (i % 5) * 0.35,
    drift: 0.4 + (i % 4) * 0.25,
    ch: ["·", ".", "+", "*", "✦"][i % 5],
    warm: i % 3 === 0,
  }));

  function drawAsciiStartScreen(t, exitU) {
    ctx.fillStyle = "#050508";
    ctx.fillRect(0, 0, cols * cellW, rows * cellH);

    const fadeAll = 1.0 - smoothstepJS(0.35, 1.0, exitU);
    if (fadeAll <= 0.01) return;

    const fadeIn = smoothstepJS(0.0, 1.2, t);
    ctx.textAlign = "left";
    ctx.textBaseline = "top";
    ctx.font = "14px Consolas, 'Courier New', monospace";

    // Soft radial ambient glow behind the ASCII start box
    const cxPx = (cols * 0.5) * cellW;
    const cyPx = (rows * 0.5) * cellH;
    const rad = ctx.createRadialGradient(cxPx, cyPx, 10, cxPx, cyPx, 280);
    const glowBoost = startHover ? 0.14 : 0.08;
    rad.addColorStop(0, `rgba(255, 200, 165, ${(glowBoost * fadeIn * fadeAll).toFixed(3)})`);
    rad.addColorStop(0.55, `rgba(140, 165, 225, ${(0.04 * fadeIn * fadeAll).toFixed(3)})`);
    rad.addColorStop(1, "rgba(5, 5, 8, 0)");
    ctx.fillStyle = rad;
    ctx.fillRect(0, 0, cols * cellW, rows * cellH);

    // Twinkling ASCII stars
    for (const s of START_STARS) {
      const rr = (s.r - t * s.drift + rows * 10) % rows;
      const rrInt = Math.floor(rr);
      if (rrInt >= 19 && rrInt <= 25 && s.c >= 54 && s.c <= 81) continue;
      const tw = 0.22 + 0.55 * (0.5 + 0.5 * Math.sin(t * s.speed + s.phase));
      const a = tw * fadeIn * fadeAll;
      if (a <= 0.03) continue;
      const dy = exitU > 0 ? -exitU * (18 + (s.phase * 5)) : 0;
      ctx.fillStyle = s.warm
        ? `rgba(255, 220, 185, ${a.toFixed(3)})`
        : `rgba(195, 215, 250, ${a.toFixed(3)})`;
      ctx.fillText(s.ch, s.c * cellW, rrInt * cellH + dy, cellW);
    }

    // Subtle CRT frame corners
    const cornerA = 0.24 * fadeIn * fadeAll;
    ctx.fillStyle = `rgba(165, 180, 215, ${cornerA.toFixed(3)})`;
    const corners = [
      [2, 4, "╭───"], [2, cols - 8, "───╮"],
      [rows - 3, 4, "╰───"], [rows - 3, cols - 8, "───╯"],
    ];
    for (const [cr, cc, txt] of corners) {
      for (let i = 0; i < txt.length; i++) {
        ctx.fillText(txt[i], (cc + i) * cellW, cr * cellH, cellW);
      }
    }

    // Centered ASCII START button box (rows 21..23, cols 57..77)
    const boxLines = [
      "╭───────────────────╮",
      "│     ▶  START      │",
      "╰───────────────────╯",
    ];
    const r0 = 21;
    const c0 = Math.floor((cols - boxLines[0].length) / 2);
    const pulse = 0.76 + 0.24 * Math.sin(t * 2.4);
    const emberGlyphs = "*·+':░";

    ctx.font = "bold 14px Consolas, 'Courier New', monospace";
    for (let li = 0; li < boxLines.length; li++) {
      const line = boxLines[li];
      const rr = r0 + li;
      for (let ci = 0; ci < line.length; ci++) {
        const ch = line[ci];
        if (ch === " ") continue;
        const cc = c0 + ci;
        if (exitU > 0) {
          const hSeed = ((rr * 31 + cc * 17) % 100) / 100.0;
          const locU = Math.max(0, Math.min(1, (exitU - 0.18 * hSeed) / 0.82));
          const fE = (1.0 - smoothstepJS(0.35, 1.0, locU)) * fadeIn;
          if (fE <= 0.04) continue;
          const dx = (Math.sin(hSeed * 6.28) * 18) * locU;
          const dy = -(12 + 24 * hSeed) * locU;
          const gCh = locU < 0.25 ? ch : emberGlyphs[(rr + ci) % emberGlyphs.length];
          const gCol = Math.round(232 * (1 - 0.5 * locU));
          const bCol = Math.round(200 * (1 - 0.85 * locU));
          ctx.fillStyle = `rgba(255, ${gCol}, ${bCol}, ${fE.toFixed(3)})`;
          ctx.fillText(gCh, cc * cellW + dx, rr * cellH + dy, cellW);
        } else {
          const isText = li === 1 && ci >= 5 && ci <= 15;
          const baseA = (isText ? 0.98 : (startHover ? 0.90 : 0.58)) * pulse * fadeIn;
          ctx.fillStyle = isText
            ? `rgba(255, 240, 220, ${baseA.toFixed(3)})`
            : (startHover
              ? `rgba(255, 210, 170, ${baseA.toFixed(3)})`
              : `rgba(195, 210, 235, ${baseA.toFixed(3)})`);
          ctx.fillText(ch, cc * cellW, rr * cellH, cellW);
        }
      }
    }

    // Subtle hover sparkles beside the ASCII box
    if (startHover && exitU <= 0) {
      const spA = (0.55 + 0.45 * Math.sin(t * 7.0)) * fadeIn;
      ctx.fillStyle = `rgba(255, 220, 175, ${spA.toFixed(3)})`;
      ctx.fillText("✦", (c0 - 3) * cellW, (r0 + 1) * cellH, cellW);
      ctx.fillText("✦", (c0 + boxLines[0].length + 2) * cellW, (r0 + 1) * cellH, cellW);
    }
  }

  function beginExperience() {
    if (mode !== "start") return;
    mode = "start_exit";
    segTime = 0;
    startHover = false;
    canvas.style.cursor = "default";
  }

  const btnPlay = document.getElementById("btn-play");
  const btnNext = document.getElementById("btn-next");
  const btnReplay = document.getElementById("btn-replay");

  function smoothstepJS(e0, e1, x) {
    const t = Math.max(0, Math.min(1, (x - e0) / (e1 - e0)));
    return t * t * (3 - 2 * t);
  }

  function drawFallingPetals() {
    if (fallingPetals.length === 0) return;
    const ramp = META.ascii_ramp;
    const rampMax = ramp.length - 1;
    const aspect = META.aspect;
    const sw = Math.max(0, Math.min(1, (mode === "lm_done") ? (1.0 - smoothstepJS(0.8, 3.8, segTime)) : 1.0));
    if (sw <= 0.02) return;

    for (const p of fallingPetals) {
      const age = p.age;
      if (age < 0 || age > 4.5) continue;
      const idx = p.idx;
      const baseAng = (idx / META.lm_n) * (Math.PI * 2) - Math.PI / 2;
      const phase = META.lm_phases[idx];
      const drift = META.lm_drifts[idx];
      const len0 = META.lm_lens[idx];
      const bend0 = META.lm_bends[idx];
      const px = Math.cos(baseAng) * 0.06 * Math.min(1, age * 2.5) + 0.12 * Math.sin(age * 2.6 + phase) * Math.min(1, age * 1.5);
      const py = 0.02 + Math.sin(baseAng) * 0.04 * Math.min(1, age * 2.5) - 0.18 * age;
      if (py < -0.95) continue;

      const angF = baseAng + drift * Math.min(1, age * 1.4) + 0.25 * Math.sin(age * 2.6 + phase);
      const shrink = Math.max(0.76, 1.0 - age * 0.05);
      const pLen = len0 * shrink;
      const pWid = 0.125 * shrink;
      const bend = bend0 + 0.018 * Math.sin(age * 3.0 + phase);
      const fadeP = sw * (1.0 - smoothstepJS(3.4, 4.5, age));
      if (fadeP <= 0.04) continue;

      const ca = Math.cos(angF), sa = Math.sin(angF);
      const pad = pLen + 0.14;
      const cMin = Math.max(5, Math.floor(((px - pad) / aspect + 1) * 0.5 * cols));
      const cMax = Math.min(cols - 7, Math.ceil(((px + pad) / aspect + 1) * 0.5 * cols));
      const rMin = Math.max(2, Math.floor((1 - (py + pad)) * 0.5 * rows));
      const rMax = Math.min(rows - 3, Math.ceil((1 - (py - pad)) * 0.5 * rows));

      for (let r = rMin; r <= rMax; r++) {
        const v = 1.0 - ((r + 0.5) / rows) * 2.0;
        for (let c = cMin; c <= cMax; c++) {
          const u = (((c + 0.5) / cols) * 2.0 - 1.0) * aspect;
          const du = u - px, dv = v - py;
          const lx = ca * du + sa * dv;
          if (lx < 0.03 || lx > pLen + 0.015) continue;
          const lyRaw = -sa * du + ca * dv;
          const up = Math.max(0, Math.min(1, (lx - 0.04) / Math.max(pLen - 0.04, 1e-4)));
          const ly = lyRaw - bend * Math.pow(up, 1.6);
          const hw = 0.5 * pWid * Math.pow(Math.max(0, Math.sin(up * Math.PI)), 0.62) * (0.42 + 0.58 * Math.sqrt(up));
          const aly = Math.abs(ly);
          if (aly > hw + 0.014) continue;

          const x = c * cellW, y = r * cellH;
          if (lx < 0.04 || lx > pLen || aly > hw) {
            // Subtle dark rim around petal so it stays crisp over grass/stars
            ctx.fillStyle = "rgba(5,5,8,0.75)";
            ctx.fillRect(x, y, cellW, cellH);
            continue;
          }

          const edge = Math.max(0.48, Math.min(1.0, 1.0 - Math.pow(aly / (hw + 1e-5), 3.2)));
          const lightBias = 0.82;
          const baseScale = (0.82 + 0.18 * lightBias);
          const tipScale = (0.86 + 0.14 * lightBias);
          const rr = (baseScale * (1 - up) + tipScale * up) * edge * fadeP;
          const gg = (0.88 * baseScale * (1 - up) + tipScale * up) * edge * fadeP;
          const bb = (0.93 * baseScale * (1 - up) + tipScale * up) * edge * fadeP;
          const lum = 0.2126 * rr + 0.7152 * gg + 0.0722 * bb;
          const ri = Math.max(0, Math.min(rampMax, Math.floor(Math.pow(Math.max(0, Math.min(1, lum)), 0.84) * rampMax)));
          const ch = ramp[ri];

          ctx.fillStyle = "#050508";
          ctx.fillRect(x, y, cellW, cellH);
          if (ch !== " ") {
            const cr = Math.min(255, Math.floor(rr * 255));
            const cg = Math.min(255, Math.floor(gg * 255));
            const cb = Math.min(255, Math.floor(bb * 255));
            ctx.fillStyle = getCol(cr, cg, cb);
            ctx.fillText(ch, x, y, cellW);
          }
        }
      }
    }
  }

  const LRC_LYRICS = [
    [12.37, "Staring at stars, watching the moon"],
    [18.49, "Hoping that one day they'll lead me to you"],
    [24.48, "Wait every night 'cause if a star falls"],
    [30.02, "I'll wish to go back to the times that I loved"],
    [36.32, "Why do the stars shine so bright in the sky"],
    [41.88, "If most of the people are sleeping at night?"],
    [48.48, "Why do we only have one chance at life?"],
    [53.90, "I wish I could go back in time"],
    [60.25, "♪   ·   ·   ·   ♪"],
    [72.40, "Pictures remind me of things I forgot"],
    [77.96, "But also of all of the things that I've lost"],
    [84.33, "Can't get them back, they won't fall from above"],
    [89.86, "So I try to forget all the times that I loved"],
    [96.52, "Why do we remember beautiful lies?"],
    [101.85, "We end up regretting them most of our lives"],
    [108.25, "Why do we only have one chance to try?"],
    [113.98, "I wish I could go back in time"],
    [118.77, "Each time I fall asleep"],
    [123.36, "I always see you there in my dreams"],
    [128.87, "It's like going back in a time machine"],
    [134.96, "I know when I wake up, your time with me will end"],
    [142.13, "So don't let me fall asleep"],
    [146.81, "I don't wanna meet you there in my dreams"],
    [152.85, "I know that we'll never build a time machine"],
    [158.84, "It's time for me to try and wake up again"],
    [167.98, "I fall asleep"],
    [169.45, "But honestly"],
    [174.19, "I wanna see you in my dreams"],
    [185.82, "I'm trying to wake up again"],
    [194.38, "♪   ·   ·   ·   ♪"],
  ];

  const LRC_END2 = [
    [6.05, "Con chim một mình vẫn sẽ hát hay"],
    [8.65, "Dù cho người xem yêu thương tầm thường"],
    [12.28, "Anh đây một mình vẫn sẽ vỗ tay khi nghe những điều khờ dại yêu đương"],
    [17.32, "Dù anh biết trước"],
    [18.62, "Sẽ có lẽ mất tất cả khi dám nói những câu thề"],
    [21.93, "Và con chim kia ra đi anh vẫn tin sẽ có lúc quay về"],
    [26.88, "Nên sau tất cả mà vẫn thiết tha trong mỗi lần yêu như yêu lần đầu"],
    [32.83, "Sai lầm là điều đã qua nhưng vẫn sai phạm những lần như nhau"],
    [37.80, "Dù anh biết trước"],
    [39.63, "Bao năm sau em bỗng chợt yêu ai như yêu lần đầu"],
    [42.93, "Từ đây cho đến lúc đấy anh vẫn muốn sẽ cứ thế bắt đầu"],
    [47.78, "Dù anh biết trước"],
    [53.97, "Anh vẫn đặt trái tim lên bàn"],
    [58.75, "Nếu em không màng"],
    [62.29, "Anh có mỗi hai bàn tay"],
    [66.23, "Có gì để bàn đây"],
    [69.17, "Anh vẫn đặt trái tim lên bàn"],
    [73.46, "Đã luôn sẵn sàng"],
    [76.86, "Anh biết sau mỗi lần đau"],
    [80.53, "Thì có thể có lần sau"],
    [83.55, "Anh vẫn đặt trái tim lên bàn"],
    [90.64, "Đặt trái tim lên bàn"],
    [97.10, "Anh vẫn đặt trái tim lên bàn"],
    [104.76, "Đặt trái tim lên bàn"],
    [114.77, "Em mang về nhà hoặc là bỏ qua, con chim vẫn ca bài ca bình thường"],
    [121.11, "Sau cùng là chuyện chúng ta, có dám vỡ vụn để lại yêu thương"],
    [125.88, "Và em biết trước"],
    [126.75, "Có những lúc thấy đúng và đôi khi không nhưng bởi vì"],
    [131.21, "Yêu nên sẽ luôn yêu cho dù mọi thứ chẳng có lý gì"],
    [135.44, "Sau ba thập kỷ mà mình đã đi ta không còn lo mất thêm điều gì"],
    [141.42, "Ta chỉ thường chẳng thể dám yêu khi không có gì để mà cho đi"],
    [146.88, "Và em biết trước"],
    [148.49, "Anh đã ước em bước về đi nhưng em đã không hề"],
    [151.99, "Học yêu khi ta cho đi nhưng cũng đôi lúc biết cách nhận về"],
    [156.69, "Và em biết trước"],
    [161.92, "Anh sẽ đặt trái tim lên bàn"],
    [166.63, "Nếu em không màng"],
    [169.68, "Anh có mỗi hai bàn tay"],
    [173.55, "Có gì để bàn đây"],
    [176.84, "Anh vẫn đặt trái tim lên bàn"],
    [180.60, "Đã luôn sẵn sàng"],
    [183.99, "Anh biết sau mỗi lần đau"],
    [187.62, "Thì có thể có lần sau"],
    [190.48, "Anh vẫn đặt trái tim lên đôi tay em, đừng nói gì"],
    [198.35, "(Nếu đem về thì"],
    [201.42, "Trái tim nhiều khi)"],
    [204.71, "Có con chim về bên nơi đây chẳng còn muốn đi"],
    [212.02, "(Cánh chim của trời sẽ bay về nơi có em)"],
    [222.29, "Biết yêu trong đời"],
    [225.77, "Chỉ khi qua rồi, chỉ khi xong xuôi, chỉ khi đã muộn rồi"],
    [235.55, "Giữ trái tim này"],
    [239.34, "Nếu trong một ngày"],
    [242.81, "Bỗng thấy giật mình"],
    [246.05, "Tình yêu đi qua"],
    [256.10, "(Ho-ho-ho-ho"],
    [262.88, "Ho-ho-ho-ho"],
    [269.46, "Ho-ho-ho-ho)"],
    [275.18, "Anh vẫn đặt trái tim lên bàn"],
    [280.14, "Nếu em không màng"],
    [283.48, "Anh có mỗi hai bàn tay"],
    [287.22, "Có gì để bàn đây"],
    [289.95, "Anh vẫn đặt trái tim lên bàn"],
    [293.86, "Đã luôn sẵn sàng"],
    [296.91, "Anh biết sau mỗi lần đau"],
    [300.45, "Thì có thể có lần sau"],
    [303.75, "Anh vẫn đặt trái tim"],
    [310.43, "Vẫn đặt trái tim"],
    [317.38, "Anh vẫn đặt trái tim"],
    [324.64, "Vẫn đặt trái tim"],
    [334.19, "♪   ·   ·   ·   ♪"],
  ];

  const endingAudio = document.getElementById("ending-audio");
  const end2Audio = document.getElementById("end2-audio");
  const btnMute = document.getElementById("btn-mute");
  btnMute.onclick = () => {
    const m = !endingAudio.muted;
    endingAudio.muted = m;
    end2Audio.muted = m;
    btnMute.textContent = m ? "🔇 Tắt tiếng" : "🔊 Nhạc";
  };

  let lyricScrollY = -1000.0;
  let end2ScrollY = -1000.0;
  let prevEnd2Idx = -1;
  let end2BurnIdx = -1;
  let end2BurnStart = -10.0;
  let end2Embers = [];
  let endOutStart = -1.0;

  function wrapLyricLine(txt, maxW) {
    if (ctx.measureText(txt).width <= maxW) return [txt];
    const words = txt.split(" ");
    const out = [];
    let cur = "";
    for (const w of words) {
      const cand = cur ? cur + " " + w : w;
      if (ctx.measureText(cand).width <= maxW) cur = cand;
      else {
        if (cur) out.push(cur);
        cur = w;
      }
    }
    if (cur) out.push(cur);
    return out;
  }

  function renderSpotifyLyrics(lyrics, songT, t, box, prevScrollY, palette, introTxt, masterAlpha, burnOpts) {
    const { scrL, scrR, scrT, scrB, padX, maxLineW } = box;
    const textX = scrL + padX;
    const anchorY = scrT + (scrB - scrT) * 0.38;
    const subLineH = 24;
    const itemGap = 14;

    let activeIdx = -1;
    for (let i = 0; i < lyrics.length; i++) {
      if (songT >= lyrics[i][0]) activeIdx = i;
      else break;
    }

    if (burnOpts && activeIdx !== prevEnd2Idx) {
      if (prevEnd2Idx >= 0) {
        end2BurnIdx = prevEnd2Idx;
        end2BurnStart = t;
        const emberChars = ["*", "·", "+", "'", ":", "░"];
        const lineTxt = lyrics[prevEnd2Idx][1] || "";
        const spawnCount = Math.min(48, Math.max(18, lineTxt.length));
        const lineW = Math.min(maxLineW, ctx.measureText(lineTxt).width + 20);
        for (let k = 0; k < spawnCount; k++) {
          const frac = (k + Math.random()) / spawnCount;
          end2Embers.push({
            x: textX + frac * lineW + (Math.random() - 0.5) * 14,
            y: anchorY + (Math.random() - 0.5) * 14,
            vx: 10 + Math.random() * 24,
            vy: -(18 + Math.random() * 34),
            life: 0.0,
            maxLife: 0.85 + Math.random() * 0.75,
            ch: emberChars[(k + Math.floor(Math.random() * 6)) % emberChars.length],
            seed: Math.random() * 6.28,
          });
        }
      }
      prevEnd2Idx = activeIdx;
    }

    ctx.save();
    ctx.beginPath();
    ctx.rect(scrL, scrT - (burnOpts ? 34 : 0), scrR - scrL, scrB - scrT + (burnOpts ? 34 : 0));
    ctx.clip();
    ctx.textAlign = "left";
    ctx.textBaseline = "middle";
    ctx.font = "bold 14.5px Consolas, 'Courier New', 'Segoe UI', monospace";

    const wrapped = [];
    let curY = 0;
    for (let i = 0; i < lyrics.length; i++) {
      const subs = wrapLyricLine(lyrics[i][1], maxLineW);
      wrapped.push({ y0: curY, subs });
      curY += subs.length * subLineH + itemGap;
    }

    const targetY = activeIdx >= 0 ? wrapped[activeIdx].y0 : -subLineH;
    let scrollY = (prevScrollY < -500 || (activeIdx < 0 && prevScrollY > 50))
      ? targetY
      : prevScrollY + (targetY - prevScrollY) * 0.10;

    if (activeIdx < 0 && introTxt) {
      const pulse = (0.55 + 0.35 * Math.sin(t * 2.5)) * masterAlpha;
      ctx.fillStyle = `rgba(${palette.intro},${pulse.toFixed(3)})`;
      ctx.fillText(introTxt, textX, anchorY - 12);
    }

    const burnAge = burnOpts ? (t - end2BurnStart) : 99.0;
    const emberGlyphs = "*·+':░";

    for (let i = 0; i < lyrics.length; i++) {
      const item = wrapped[i];
      const baseItemY = anchorY + (item.y0 - scrollY);
      const itemH = item.subs.length * subLineH;
      if (baseItemY + itemH < scrT - 20 || baseItemY > scrB + 20) continue;

      const isActive = (i === activeIdx);
      const isPast = (i < activeIdx);
      const isBurning = burnOpts && (i === end2BurnIdx) && (burnAge >= 0 && burnAge < 1.15);

      for (let sIdx = 0; sIdx < item.subs.length; sIdx++) {
        const sub = item.subs[sIdx];
        const y = baseItemY + sIdx * subLineH;
        if (y < scrT - subLineH || y > scrB + subLineH) continue;

        const edgeA = Math.min(
          smoothstepJS(scrT, scrT + 46, y),
          smoothstepJS(scrB, scrB - 54, y)
        ) * masterAlpha;
        if (edgeA <= 0.03) continue;

        if (isBurning) {
          const bu = Math.min(1.0, burnAge / 1.15);
          ctx.font = "bold 14px Consolas, 'Courier New', 'Segoe UI', monospace";
          let cx = textX;
          for (let ci = 0; ci < sub.length; ci++) {
            const ch = sub[ci];
            const cw = ctx.measureText(ch).width;
            if (ch !== " ") {
              const hSeed = ((i * 37 + ci * 19 + sIdx * 11) % 100) / 100.0;
              const locU = Math.max(0.0, Math.min(1.0, (bu - 0.25 * hSeed) / 0.75));
              const fadeC = (1.0 - smoothstepJS(0.35, 1.0, locU)) * edgeA;
              if (fadeC > 0.04) {
                const glyph = locU < 0.35 ? ch : emberGlyphs[(ci + Math.floor(bu * 8)) % emberGlyphs.length];
                const dy = -(locU * (10 + 12 * hSeed));
                const dx = Math.sin(locU * 6.0 + hSeed * 6.28) * 3.0;
                const rCol = 255;
                const gCol = Math.round(215 * (1.0 - 0.65 * locU));
                const bCol = Math.round(130 * (1.0 - 0.90 * locU));
                ctx.fillStyle = `rgba(${rCol},${gCol},${bCol},${fadeC.toFixed(3)})`;
                ctx.fillText(glyph, cx + dx, y + dy);
              }
            }
            cx += cw;
          }
        } else if (isActive) {
          ctx.font = "bold 14.5px Consolas, 'Courier New', 'Segoe UI', monospace";
          if (burnOpts) {
            const flick = 0.88 + 0.12 * Math.sin(t * 11.0 + i);
            ctx.save();
            ctx.shadowColor = `rgba(255,145,45,${(0.55 * edgeA).toFixed(3)})`;
            ctx.shadowBlur = 10;
            ctx.fillStyle = `rgba(${palette.active},${(edgeA * flick).toFixed(3)})`;
            ctx.fillText(sub, textX, y);
            ctx.restore();
          } else {
            ctx.fillStyle = `rgba(${palette.active},${edgeA.toFixed(3)})`;
            ctx.fillText(sub, textX, y);
          }
        } else {
          ctx.font = "bold 13.5px Consolas, 'Courier New', 'Segoe UI', monospace";
          const a = edgeA * (isPast ? 0.36 : 0.56);
          ctx.fillStyle = isPast
            ? `rgba(${palette.past},${a.toFixed(3)})`
            : `rgba(${palette.next},${a.toFixed(3)})`;
          ctx.fillText(sub, textX, y);
        }
      }
    }

    if (burnOpts && end2Embers.length > 0) {
      ctx.font = "bold 13px Consolas, 'Courier New', 'Segoe UI', monospace";
      const dtEmber = 1 / 60;
      const alive = [];
      for (const em of end2Embers) {
        em.life += dtEmber;
        if (em.life >= em.maxLife) continue;
        const u = em.life / em.maxLife;
        em.x += (em.vx + Math.sin(t * 5.5 + em.seed) * 14) * dtEmber;
        em.y += em.vy * dtEmber;
        const a = (1.0 - smoothstepJS(0.35, 1.0, u)) * masterAlpha * 0.92;
        if (a > 0.03) {
          const g = Math.round(220 * (1.0 - 0.72 * u));
          const b = Math.round(120 * (1.0 - 0.95 * u));
          ctx.fillStyle = `rgba(255,${g},${b},${a.toFixed(3)})`;
          ctx.fillText(em.ch, em.x, em.y);
        }
        alive.push(em);
      }
      end2Embers = alive;
    }

    ctx.restore();
    return scrollY;
  }

  function drawOutroCredits(t) {
    const songT = (endingAudio && !endingAudio.paused && endingAudio.readyState >= 1)
      ? endingAudio.currentTime
      : (8.2 + t);
    lyricScrollY = renderSpotifyLyrics(
      LRC_LYRICS,
      songT,
      t,
      { scrL: 30 * cellW, scrR: 104 * cellW, scrT: 18 * cellH, scrB: 42 * cellH, padX: 32, maxLineW: 40 * cellW },
      lyricScrollY,
      { intro: "255,200,225", active: "255,240,248", past: "145,155,185", next: "190,205,235" },
      "♪  Chúc em ngủ ngon...",
      1.0,
      false
    );
  }

  function drawEnd2Lyrics(t, songProg) {
    const fadeIn = smoothstepJS(1.4, 2.4, t);
    const fadeOut = 1.0 - smoothstepJS(0.982, 0.998, songProg || 0);
    const alpha = fadeIn * fadeOut;
    if (alpha <= 0.02) return;
    const songT = (end2Audio && !end2Audio.paused && end2Audio.readyState >= 1)
      ? end2Audio.currentTime
      : t;
    end2ScrollY = renderSpotifyLyrics(
      LRC_END2,
      songT,
      t,
      { scrL: 10 * cellW, scrR: 82 * cellW, scrT: 8 * cellH, scrB: 40 * cellH, padX: 16, maxLineW: 66 * cellW },
      end2ScrollY,
      { intro: "255,205,165", active: "255,238,215", past: "145,130,120", next: "210,180,155" },
      "♪  ...",
      alpha,
      true
    );
  }

  function pluckNextPetal() {
    if (lmPlucked >= META.lm_n) return;
    const pIdx = META.lm_order[lmPlucked];
    fallingPetals.push({ idx: pIdx, age: 0.0 });
    lmPlucked++;
    if (lmPlucked >= META.lm_n) {
      mode = "lm_done";
      segTime = 0;
    } else if (mode === "lm_enter") {
      mode = "lm_idle";
      segTime = 0;
    }
    // Note: when already in lm_idle, segTime is NOT reset so flower sway stays 100% continuous!
  }

  function startContinue() {
    mode = "story_intro";
    segTime = 0;
    l2Page = 0;
    end2ScrollY = -1000.0;
    prevEnd2Idx = -1;
    end2BurnIdx = -1;
    end2Embers = [];
    endOutStart = -1.0;
    if (end2Audio) {
      end2Audio.volume = 0.24;
      end2Audio.currentTime = 0;
      end2Audio.play().catch(() => {});
    }
  }

  function startStop() {
    if ((mode === "l1" || mode === "l1_enter") && l1Page === 3) {
      mode = "outro";
      segTime = 0;
      lyricScrollY = -1000.0;
      if (endingAudio) {
        endingAudio.volume = 1.0;
        endingAudio.currentTime = 0;
        endingAudio.play().catch(() => {});
      }
    } else if ((mode === "l2" || mode === "l2_blow") && l2Page === META.n_l2 - 1) {
      mode = "story_end";
      segTime = 0;
      end2ScrollY = -1000.0;
      prevEnd2Idx = -1;
      end2BurnIdx = -1;
      end2Embers = [];
      endOutStart = -1.0;
    }
  }

  function prevPage() {
    if ((mode === "l1" || mode === "l1_enter") && l1Page > 0) {
      l1Page--;
      segTime = 0;
      mode = l1Page > 0 ? "l1_enter" : "l1";
    } else if (mode === "l2") {
      if (l2Page > 0) {
        l2Page--;
        segTime = 0;
      } else {
        mode = "l1_enter";
        l1Page = 3;
        segTime = 0;
      }
    }
  }

  function nextPage() {
    if ((mode === "l1" || mode === "l1_enter") && l1Page < 3) {
      l1Page++;
      segTime = 0;
      mode = "l1_enter";
    } else if (mode === "l2" && l2Page < META.n_l2 - 1) {
      blowIdx = l2Page;
      l2Page++;
      mode = "l2_blow";
      segTime = 0;
    }
  }

  function getCellFromEvent(e) {
    const rect = canvas.getBoundingClientRect();
    const x = (e.clientX - rect.left) * (cols * cellW / rect.width);
    const y = (e.clientY - rect.top) * (rows * cellH / rect.height);
    return { r: Math.floor(y / cellH), c: Math.floor(x / cellW) };
  }

  canvas.addEventListener("mousemove", (e) => {
    const { r, c } = getCellFromEvent(e);
    let hover = false;
    if (mode === "start") {
      hover = (r >= 20 && r <= 24 && c >= 55 && c <= 80);
      startHover = hover;
    } else if (mode === "lm_enter" || mode === "lm_idle") {
      hover = true;
    } else if (mode === "l1" || mode === "l1_enter") {
      if (Math.abs(r - META.l1_btn_row) <= 1) {
        if (l1Page > 0 && c >= META.l1_prev[0] - 1 && c <= META.l1_prev[1]) hover = true;
        if (l1Page < 3 && c >= META.l1_next[0] && c <= META.l1_next[1] + 1) hover = true;
      }
      if (l1Page === 3 && Math.abs(r - META.l1_choice_row) <= 1) {
        if ((c >= META.l1_c1[0] - 1 && c <= META.l1_c1[1] + 1) ||
            (c >= META.l1_c2[0] - 1 && c <= META.l1_c2[1] + 1)) hover = true;
      }
    } else if (mode === "l2") {
      if (Math.abs(r - META.l2_row) <= 1) {
        if (c >= META.l2_prev[0] - 1 && c <= META.l2_prev[1]) hover = true;
        const nr = l2Page === META.n_l2 - 1 ? META.l2_end_next : META.l2_next;
        if (c >= nr[0] - 1 && c <= nr[1] + 1) hover = true;
      }
    }
    canvas.style.cursor = hover ? "pointer" : "default";
  });

  canvas.addEventListener("click", (e) => {
    if (paused) return;
    if (mode === "start") {
      const { r, c } = getCellFromEvent(e);
      if (r >= 20 && r <= 24 && c >= 55 && c <= 80) beginExperience();
      return;
    }
    if (mode === "lm_enter" || mode === "lm_idle") {
      pluckNextPetal();
      return;
    }
    const { r, c } = getCellFromEvent(e);
    if (mode === "l1" || mode === "l1_enter") {
      if (l1Page === 3 && Math.abs(r - META.l1_choice_row) <= 1) {
        if (c >= META.l1_c1[0] - 1 && c <= META.l1_c1[1] + 1) { startContinue(); return; }
        if (c >= META.l1_c2[0] - 1 && c <= META.l1_c2[1] + 1) { startStop(); return; }
      }
      if (Math.abs(r - META.l1_btn_row) <= 1) {
        if (c >= META.l1_prev[0] - 1 && c <= META.l1_prev[1]) prevPage();
        else if (l1Page < 3 && c >= META.l1_next[0] && c <= META.l1_next[1] + 1) nextPage();
      }
    } else if (mode === "l2") {
      if (Math.abs(r - META.l2_row) <= 1) {
        if (c >= META.l2_prev[0] - 1 && c <= META.l2_prev[1]) prevPage();
        else if (l2Page === META.n_l2 - 1 && c >= META.l2_end_next[0] - 1 && c <= META.l2_end_next[1] + 1) startStop();
        else if (l2Page < META.n_l2 - 1 && c >= META.l2_next[0] - 1 && c <= META.l2_next[1] + 1) nextPage();
      }
    }
  });

  btnPlay.onclick = () => {
    paused = !paused;
    btnPlay.textContent = paused ? "▶ Tiếp tục" : "⏸ Tạm dừng";
    if (endingAudio && (mode === "outro" || mode === "outro_loop")) {
      if (paused) endingAudio.pause();
      else endingAudio.play().catch(() => {});
    }
    if (end2Audio && (mode === "story_intro" || mode === "l2" || mode === "l2_blow" || mode === "story_end")) {
      if (paused) end2Audio.pause();
      else end2Audio.play().catch(() => {});
    }
    last = performance.now();
  };
  btnReplay.onclick = () => {
    mode = "intro";
    segTime = 0;
    lmPlucked = 0;
    fallingPetals = [];
    l1Page = 0;
    l2Page = 0;
    paused = false;
    btnPlay.textContent = "⏸ Tạm dừng";
    if (endingAudio) {
      endingAudio.pause();
      endingAudio.currentTime = 0;
    }
    if (end2Audio) {
      end2Audio.pause();
      end2Audio.currentTime = 0;
    }
    last = performance.now();
  };
  btnNext.onclick = () => {
    if (mode === "intro") {
      mode = "lm_enter"; segTime = 0; lmPlucked = 0; fallingPetals = [];
    } else if (mode === "lm_enter" || mode === "lm_idle" || mode === "lm_done") {
      mode = "heart_morph"; segTime = 0; fallingPetals = [];
    } else if (mode === "heart_morph") {
      const f = Math.floor(segTime * fps);
      if (f < META.n_heart) segTime = META.n_heart / fps;
      else { mode = "l1"; l1Page = 0; segTime = 0; }
    } else if (mode === "l1" || mode === "l1_enter") {
      nextPage();
    } else if (mode === "story_intro") {
      mode = "l2"; l2Page = 0; segTime = 0;
    } else if (mode === "l2") {
      nextPage();
    }
  };

  window.addEventListener("keydown", (e) => {
    if (mode === "start" || mode === "start_exit") {
      if (mode === "start" && (e.code === "Space" || e.key === "Enter")) {
        e.preventDefault();
        beginExperience();
      }
      return;
    }
    if (e.code === "Space") {
      e.preventDefault();
      if (!paused && (mode === "lm_enter" || mode === "lm_idle")) pluckNextPetal();
      else btnPlay.click();
    }
    else if (e.key === "r" || e.key === "R") btnReplay.click();
    else if (e.key === "Enter" || e.code === "ArrowRight") btnNext.click();
    else if (e.code === "ArrowLeft" || e.code === "Backspace") prevPage();
    else if (e.key === "1" && (mode === "l1" || mode === "l1_enter") && l1Page === 3) startContinue();
    else if (e.key === "2") startStop();
  });

  function tick(now) {
    const dt = Math.min(0.1, (now - last) / 1000);
    last = now;

    if (!paused) {
      segTime += dt;
      let redrawn = false;
      if (fallingPetals.length > 0) {
        for (const p of fallingPetals) p.age += dt;
        fallingPetals = fallingPetals.filter((p) => p.age <= 4.5);
      }

      if (mode === "start") {
        drawAsciiStartScreen(segTime, 0);
      } else if (mode === "start_exit") {
        const exitU = Math.min(1.0, segTime / 0.85);
        drawAsciiStartScreen(segTime + 2.0, exitU);
        if (segTime >= 0.85) {
          mode = "intro";
          segTime = 0;
          controlsEl.style.display = "";
          redrawn = showSegFrame("intro", 0);
        }
      } else if (mode === "intro") {
        const f = Math.floor(segTime * fps);
        if (f >= segs.intro.nFrames) {
          mode = "lm_enter";
          segTime = 0;
          lmPlucked = 0;
          fallingPetals = [];
          redrawn = showSegFrame("lm_enter", 0);
        } else {
          redrawn = showSegFrame("intro", f);
        }
      } else if (mode === "lm_enter") {
        const f = Math.floor(segTime * fps);
        if (f >= segs.lm_enter.nFrames) {
          mode = "lm_idle";
          segTime = 0;
          redrawn = showSegFrame("lm_idle", 0);
        } else {
          redrawn = showSegFrame("lm_enter", f);
        }
      } else if (mode === "lm_idle") {
        const N = META.n_lm_idle;
        const fi = Math.floor(segTime * fps) % N;
        redrawn = showSegFrame("lm_idle", lmPlucked * N + fi);
      } else if (mode === "lm_done") {
        const f = Math.floor(segTime * fps);
        if (f >= segs.lm_done.nFrames) {
          mode = "heart_morph";
          segTime = 0;
          fallingPetals = [];
          redrawn = showSegFrame("heart_morph", 0);
        } else {
          redrawn = showSegFrame("lm_done", f);
        }
      } else if (mode === "heart_morph") {
        const f = Math.floor(segTime * fps);
        if (f >= segs.heart_morph.nFrames) {
          mode = "l1";
          l1Page = 0;
          segTime = 0;
          redrawn = showSegFrame("l1_loop", 0);
        } else {
          redrawn = showSegFrame("heart_morph", f);
        }
      } else if (mode === "l1_enter") {
        const fLocal = Math.floor(segTime * fps);
        if (fLocal >= META.n_l1_enter) {
          mode = "l1";
          segTime = 0;
          redrawn = showSegFrame("l1_loop", l1Page * META.n_l1_loop);
        } else {
          redrawn = showSegFrame("l1_enter", (l1Page - 1) * META.n_l1_enter + fLocal);
        }
      } else if (mode === "l1") {
        const N = META.n_l1_loop;
        const period = Math.max(1, (N - 1) * 2);
        const m = Math.floor(segTime * fps) % period;
        const fi = m < N ? m : (period - m);
        redrawn = showSegFrame("l1_loop", l1Page * N + fi);
      } else if (mode === "story_intro") {
        const f = Math.floor(segTime * fps);
        if (f >= segs.story_intro.nFrames) {
          mode = "l2";
          l2Page = 0;
          segTime = 0;
          redrawn = showSegFrame("l2_loop", 0);
        } else {
          redrawn = showSegFrame("story_intro", f);
        }
      } else if (mode === "l2_blow") {
        const fLocal = Math.floor(segTime * fps);
        if (fLocal >= META.n_blow) {
          mode = "l2";
          segTime = 0;
          redrawn = showSegFrame("l2_loop", l2Page * META.n_l2_loop);
        } else {
          redrawn = showSegFrame("l2_blow", blowIdx * META.n_blow + fLocal);
        }
      } else if (mode === "l2") {
        const N = META.n_l2_loop;
        const period = Math.max(1, (N - 1) * 2);
        const m = Math.floor(segTime * fps) % period;
        const fi = m < N ? m : (period - m);
        redrawn = showSegFrame("l2_loop", l2Page * N + fi);
      } else if (mode === "story_end") {
        if (end2Audio) {
          end2Audio.volume = 0.24 + 0.76 * smoothstepJS(0.0, 1.5, segTime);
        }
        const dur = (end2Audio && isFinite(end2Audio.duration) && end2Audio.duration > 1)
          ? end2Audio.duration
          : 340.0;
        const songT = (end2Audio && end2Audio.readyState >= 1) ? end2Audio.currentTime : segTime;
        const songProg = Math.max(0, Math.min(1, songT / dur));
        const ended = Boolean(end2Audio && end2Audio.ended);

        if (!ended && songProg < 0.985 && segTime < 1.4) {
          const f = Math.min(segs.story_melt_enter.nFrames - 1, Math.floor(segTime * fps));
          redrawn = showSegFrame("story_melt_enter", f);
        } else if (!ended && songProg < 0.985) {
          endOutStart = -1.0;
          const mStage = Math.min(META.n_melt_stages - 1, Math.floor(songProg * META.n_melt_stages));
          const N = META.n_melt_loop;
          const period = Math.max(1, (N - 1) * 2);
          const m = Math.floor(segTime * fps) % period;
          const fi = m < N ? m : (period - m);
          redrawn = showSegFrame("story_melt", mStage * N + fi);
        } else {
          if (endOutStart < 0) endOutStart = segTime;
          const f = Math.min(segs.story_end.nFrames - 1, Math.floor((segTime - endOutStart) * fps));
          redrawn = showSegFrame("story_end", f);
        }

        if (segTime >= 1.4) {
          if (!redrawn) redrawFull();
          drawEnd2Lyrics(segTime, ended ? 1.0 : songProg);
        }
      } else if (mode === "outro") {
        const f = Math.floor(segTime * fps);
        if (f >= segs.outro.nFrames) {
          mode = "outro_loop";
          segTime = 0;
          redrawn = showSegFrame("outro_loop", 0);
        } else {
          redrawn = showSegFrame("outro", f);
        }
      } else if (mode === "outro_loop") {
        const songEnded = endingAudio && (
          endingAudio.ended ||
          (isFinite(endingAudio.duration) && endingAudio.duration > 1 && endingAudio.currentTime >= endingAudio.duration - 0.15)
        );
        if (songEnded) {
          mode = "outro_off";
          segTime = 0;
          redrawn = showSegFrame("outro_off", 0);
        } else {
          const N = segs.outro_loop.nFrames;
          const period = Math.max(1, (N - 1) * 2);
          const m = Math.floor(segTime * fps) % period;
          const fi = m < N ? m : (period - m);
          redrawn = showSegFrame("outro_loop", fi);
          if (!redrawn) redrawFull();
          drawOutroCredits(segTime);
        }
      } else if (mode === "outro_off") {
        const f = Math.min(segs.outro_off.nFrames - 1, Math.floor(segTime * fps));
        redrawn = showSegFrame("outro_off", f);
      }

      if (fallingPetals.length > 0) {
        if (!redrawn) redrawFull();
        drawFallingPetals();
      }
    }

    requestAnimationFrame(tick);
  }

  showSegFrame("intro", 0);
  requestAnimationFrame(tick);
})();
</script>
</body>
</html>
"""


def main():
    import json
    segs_b64, meta = bake_all_segments(EXPORT_FPS)
    html = (
        HTML_TEMPLATE
        .replace("__SEGS_JSON__", json.dumps(segs_b64))
        .replace("__META_JSON__", json.dumps(meta))
    )
    OUT_HTML.write_text(html, encoding="utf-8")
    print(f"Exported: {OUT_HTML} ({OUT_HTML.stat().st_size / (1024 * 1024):.2f} MB)")


if __name__ == "__main__":
    main()
