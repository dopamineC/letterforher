"""
Cinematic ASCII Eye Animation from Scratch (Python, NumPy, Tkinter - No Images)

A real-time procedurally generated ASCII animation:
1. Awakening: Eyelid slowly opens with procedural skin & lash detail
2. Gaze & Blink: Realistic eye movement, natural blinks, and pupil dilation
3. Pupil Dive: Exponential camera zoom through the iris into the pupil
4. Starfield Warp: 3D procedural starfield streaming past
5. Heart Nebula: Volumetric glowing cosmic heart nebula with bloom

Controls:
  R     - Restart animation
  Space - Pause / Resume
  H     - Toggle minimal HUD
  Esc/Q - Quit
"""

from __future__ import annotations

import math
import time
import tkinter as tk
from dataclasses import dataclass
import numpy as np


# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

GRID_COLS = 136
GRID_ROWS = 46
FONT_FAMILY = "Consolas"
FONT_SIZE = 12
TARGET_FPS = 36
SUPERSAMPLE = 2  # 2x2 subpixel sampling per character cell

# Ordered from darkest to brightest visual density
ASCII_RAMP = np.array(
    list(" .'`^\",:;Il!i><~+_-?][}{1)(|/tfjrxnuvczXYUJCLQ0OZmwqpdbkhao*#MW&8%B@$")
)
RAMP_LEN = len(ASCII_RAMP)

# Timeline durations (seconds)
T_OPEN_START = 0.6
T_OPEN_END = 2.6
T_GAZE_END = 9.8
T_ZOOM_END = 15.8
T_WARP_END = 19.6
T_TOTAL = 28.0


# ---------------------------------------------------------------------------
# Math & Procedural Noise Helpers (Vectorized NumPy)
# ---------------------------------------------------------------------------

def clamp(x: np.ndarray | float, lo: float = 0.0, hi: float = 1.0):
    return np.clip(x, lo, hi)


def smoothstep(edge0: float, edge1: float, x: np.ndarray | float):
    t = clamp((x - edge0) / (edge1 - edge0 + 1e-8), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def ease_in_out_cubic(t: float) -> float:
    t = max(0.0, min(1.0, t))
    if t < 0.5:
        return 4.0 * t * t * t
    return 1.0 - ((-2.0 * t + 2.0) ** 3) / 2.0


def value_noise_2d(x: np.ndarray, y: np.ndarray, seed: int = 0) -> np.ndarray:
    """Fast vectorized 2D value noise using trigonometric hash."""
    ix = np.floor(x)
    iy = np.floor(y)
    fx = x - ix
    fy = y - iy

    ux = fx * fx * (3.0 - 2.0 * fx)
    uy = fy * fy * (3.0 - 2.0 * fy)

    def h(gx, gy):
        n = np.sin(gx * 127.1 + gy * 311.7 + seed * 74.7) * 43758.5453123
        return n - np.floor(n)

    a = h(ix, iy)
    b = h(ix + 1.0, iy)
    c = h(ix, iy + 1.0)
    d = h(ix + 1.0, iy + 1.0)

    return a + (b - a) * ux + (c - a) * uy + (a - b - c + d) * ux * uy


def fbm(x: np.ndarray, y: np.ndarray, octaves: int = 3, seed: int = 0) -> np.ndarray:
    """Fractal Brownian Motion in 2D."""
    total = np.zeros_like(x, dtype=np.float32)
    amp = 0.5
    freq = 1.0
    for i in range(octaves):
        total += amp * value_noise_2d(x * freq, y * freq, seed=seed + i * 19)
        freq *= 2.03
        amp *= 0.5
    return total


def fast_bloom(rgb: np.ndarray, threshold: float = 0.55, intensity: float = 0.55) -> np.ndarray:
    """Separable box-blur bloom pass on bright pixels."""
    lum = 0.2126 * rgb[..., 0] + 0.7152 * rgb[..., 1] + 0.0722 * rgb[..., 2]
    mask = clamp((lum - threshold) / (1.0 - threshold + 1e-6), 0.0, 1.0)
    bright = rgb * mask[..., None]

    # 2-pass separable blur (horizontal then vertical)
    def blur_axis(arr: np.ndarray, axis: int, radius: int = 3) -> np.ndarray:
        acc = np.zeros_like(arr)
        count = 2 * radius + 1
        for k in range(-radius, radius + 1):
            acc += np.roll(arr, k, axis=axis)
        return acc / count

    glow = blur_axis(bright, axis=1, radius=4)
    glow = blur_axis(glow, axis=0, radius=3)
    glow = blur_axis(glow, axis=1, radius=2)
    return clamp(rgb + glow * intensity, 0.0, 1.0)


# ---------------------------------------------------------------------------
# Animation Timeline State
# ---------------------------------------------------------------------------

@dataclass
class AnimState:
    t: float
    openness: float
    gaze_x: float
    gaze_y: float
    pupil_radius: float
    zoom: float
    warp_alpha: float
    nebula_alpha: float
    phase_name: str


def compute_anim_state(t: float) -> AnimState:
    """Compute all animation parameters for elapsed time t (seconds)."""
    t = t % T_TOTAL

    # 1. Eyelid openness (awakening + natural blinks)
    if t < T_OPEN_START:
        openness = 0.02
    elif t < T_OPEN_END:
        p = (t - T_OPEN_START) / (T_OPEN_END - T_OPEN_START)
        openness = 0.02 + 0.98 * ease_in_out_cubic(p)
    else:
        openness = 1.0

    # Natural blinks during gaze phase
    for blink_t in (4.4, 7.6):
        dt = t - blink_t
        if 0.0 <= dt < 0.34:
            if dt < 0.12:
                openness *= 1.0 - 0.96 * ease_in_out_cubic(dt / 0.12)
            else:
                openness *= 0.04 + 0.96 * ease_in_out_cubic((dt - 0.12) / 0.22)

    # 2. Gaze trajectory (smooth keyframes)
    gaze_x, gaze_y = 0.0, 0.0
    if T_OPEN_START <= t < T_GAZE_END:
        # Keyframes: (time, gx, gy)
        keys = [
            (0.6, 0.0, 0.0),
            (2.8, 0.0, 0.0),
            (3.7, -0.22, 0.07),
            (5.1, -0.20, 0.06),
            (6.0, 0.24, -0.05),
            (7.3, 0.22, -0.04),
            (8.2, -0.08, -0.10),
            (9.1, 0.0, 0.0),
            (9.8, 0.0, 0.0),
        ]
        for i in range(len(keys) - 1):
            t0, x0, y0 = keys[i]
            t1, x1, y1 = keys[i + 1]
            if t0 <= t < t1:
                u = ease_in_out_cubic((t - t0) / (t1 - t0))
                gaze_x = x0 + (x1 - x0) * u
                gaze_y = y0 + (y1 - y0) * u
                break
        # Subtle micro-saccade life
        gaze_x += 0.008 * math.sin(t * 3.7)
        gaze_y += 0.006 * math.cos(t * 2.9)

    # 3. Pupil dilation
    pupil_radius = 0.145 + 0.015 * math.sin(t * 1.6)
    if t > T_GAZE_END:
        # Dilate slightly as we prepare to enter
        p = min(1.0, (t - T_GAZE_END) / 3.0)
        pupil_radius += 0.045 * ease_in_out_cubic(p)

    # 4. Camera Zoom into Pupil
    zoom = 1.0
    if t >= T_GAZE_END:
        p = min(1.0, (t - T_GAZE_END) / (T_ZOOM_END - T_GAZE_END))
        # Exponential zoom: 1.0 -> ~38.0
        zoom = math.exp(3.65 * ease_in_out_cubic(p))

    # 5. Starfield warp & Heart Nebula crossfades
    warp_alpha = 0.0
    if t >= 13.4:
        fade_in = float(smoothstep(13.4, 15.6, t))
        fade_out = 1.0 - float(smoothstep(20.5, 23.0, t))
        warp_alpha = fade_in * fade_out

    nebula_alpha = 0.0
    if t >= 17.6:
        fade_in = float(smoothstep(17.6, 20.5, t))
        fade_out = 1.0 - float(smoothstep(T_TOTAL - 1.8, T_TOTAL, t))
        nebula_alpha = fade_in * fade_out

    # Fade eye back in gently at the very end for seamless loop
    if t >= T_TOTAL - 1.6:
        loop_p = (t - (T_TOTAL - 1.6)) / 1.6
        zoom = 1.0
        openness = 0.02

    if t < T_OPEN_END:
        phase = "I. Awakening"
    elif t < T_GAZE_END:
        phase = "II. Gaze & Blink"
    elif t < T_ZOOM_END:
        phase = "III. Pupil Dive"
    elif t < T_WARP_END:
        phase = "IV. Starfield Warp"
    else:
        phase = "V. Heart Nebula"

    return AnimState(
        t=t,
        openness=openness,
        gaze_x=gaze_x,
        gaze_y=gaze_y,
        pupil_radius=pupil_radius,
        zoom=zoom,
        warp_alpha=warp_alpha,
        nebula_alpha=nebula_alpha,
        phase_name=phase,
    )


# ---------------------------------------------------------------------------
# Procedural Scene Renderers
# ---------------------------------------------------------------------------

class ProceduralRenderer:
    def __init__(self, cols: int, rows: int, ss: int = 2):
        self.cols = cols
        self.rows = rows
        self.ss = ss
        self.h = rows * ss
        self.w = cols * ss

        # Aspect-corrected normalized coordinates: y in [-1, 1], x scaled by aspect
        # Typical monospace char width/height ratio is ~0.5
        char_aspect = 0.52
        aspect = (cols * char_aspect) / rows

        yy, xx = np.mgrid[0:self.h, 0:self.w].astype(np.float32)
        self.u = ((xx + 0.5) / self.w * 2.0 - 1.0) * aspect
        self.v = -((yy + 0.5) / self.h * 2.0 - 1.0)  # +v is up

        # Precompute static procedural textures for speed
        self.skin_noise = fbm(self.u * 7.5, self.v * 7.5, octaves=3, seed=11)
        self.iris_noise_fine = fbm(self.u * 14.0, self.v * 14.0, octaves=2, seed=23)
        self.vignette = clamp(1.0 - 0.28 * (self.u ** 2 * 0.45 + self.v ** 2), 0.25, 1.0)

        # Pre-generate 3D starfield particles (x, y, z, color_tint)
        rng = np.random.default_rng(42)
        num_stars = 260
        self.star_x = rng.uniform(-1.6, 1.6, num_stars).astype(np.float32)
        self.star_y = rng.uniform(-1.2, 1.2, num_stars).astype(np.float32)
        self.star_z = rng.uniform(0.05, 1.0, num_stars).astype(np.float32)
        self.star_hue = rng.uniform(0.0, 1.0, num_stars).astype(np.float32)

    def render_eye(self, st: AnimState) -> np.ndarray:
        """Render the procedural human eye (skin, lids, lashes, sclera, iris, pupil, glint)."""
        # Apply camera zoom centered on the pupil
        x = self.u / st.zoom + st.gaze_x * (1.0 - 1.0 / st.zoom)
        y = self.v / st.zoom + st.gaze_y * (1.0 - 1.0 / st.zoom)

        # Eye aperture (almond shape)
        eye_half_w = 0.92
        x_norm = clamp(x / eye_half_w, -1.0, 1.0)
        arch = np.maximum(0.0, 1.0 - x_norm ** 2) ** 0.72

        # Upper lid opens high, lower lid dips slightly
        upper_lid = (0.42 * st.openness - 0.02) * arch - 0.015
        lower_lid = (-0.30 * st.openness - 0.02) * arch - 0.015

        # Inside eye opening mask (soft edge)
        lid_dist_top = upper_lid - y
        lid_dist_bot = y - lower_lid
        eye_mask = smoothstep(-0.012 / st.zoom, 0.018 / st.zoom, np.minimum(lid_dist_top, lid_dist_bot))
        eye_mask *= (np.abs(x) < eye_half_w * 1.05)

        # --- 1. Skin & Eyelid Crease ---
        skin_base = np.zeros((self.h, self.w, 3), dtype=np.float32)
        # Warm skin tone with subtle shading around eye socket
        socket_shade = clamp(1.0 - 0.35 * np.exp(-((x * 0.9) ** 2 + (y * 1.4) ** 2) * 1.8), 0.55, 1.0)
        skin_tex = 0.88 + 0.24 * self.skin_noise
        skin_base[..., 0] = 0.58 * socket_shade * skin_tex
        skin_base[..., 1] = 0.40 * socket_shade * skin_tex
        skin_base[..., 2] = 0.34 * socket_shade * skin_tex

        # Upper eyelid crease line
        crease_y = upper_lid + 0.11 * arch + 0.04
        crease = np.exp(-((y - crease_y) * 28.0) ** 2) * (np.abs(x) < eye_half_w * 0.95)
        skin_base *= (1.0 - 0.35 * crease[..., None])

        # --- 2. Eyelashes ---
        # Procedural lashes fanning out from upper lid margin
        lash_zone = (y > upper_lid - 0.01) & (y < upper_lid + 0.20 * arch + 0.03) & (np.abs(x) < eye_half_w * 0.92)
        lash_angle = x * 24.0 + np.sin(x * 7.0) * 1.2 - (y - upper_lid) * 14.0 * np.sign(x + 1e-4)
        lash_strands = np.maximum(0.0, np.sin(lash_angle * 2.2)) ** 6
        lash_fade = clamp(1.0 - (y - upper_lid) / (0.19 * arch + 0.04), 0.0, 1.0)
        lash_alpha = lash_zone * lash_strands * lash_fade * 0.85 * (0.25 + 0.75 * st.openness)

        # --- 3. Eyeball Coordinates (shifted by gaze) ---
        ex = x - st.gaze_x
        ey = y - st.gaze_y
        r = np.sqrt(ex ** 2 + ey ** 2)
        theta = np.arctan2(ey, ex)

        # Spherical eyeball shading
        sphere_z = np.sqrt(np.maximum(0.0, 1.0 - np.minimum(1.0, (r / 0.88) ** 2)))
        sclera_light = 0.55 + 0.45 * sphere_z

        # Sclera color + subtle blood vessels
        sclera = np.zeros((self.h, self.w, 3), dtype=np.float32)
        sclera[..., 0] = 0.86 * sclera_light
        sclera[..., 1] = 0.84 * sclera_light
        sclera[..., 2] = 0.85 * sclera_light

        # Subtle pink tint near eye corners
        corner_pink = smoothstep(0.42, 0.88, np.abs(x))
        sclera[..., 0] += 0.10 * corner_pink
        sclera[..., 1] -= 0.08 * corner_pink
        sclera[..., 2] -= 0.08 * corner_pink

        # Procedural veins in sclera (outer regions)
        vein_wave = np.sin(theta * 9.0 + np.sin(r * 16.0) * 1.4) * np.sin(theta * 17.0 - r * 12.0)
        vein_mask = (np.abs(vein_wave) > 0.78) * smoothstep(0.44, 0.72, r) * (1.0 - smoothstep(0.75, 0.92, r))
        sclera[..., 0] = sclera[..., 0] * (1.0 - 0.35 * vein_mask) + 0.75 * 0.35 * vein_mask
        sclera[..., 1] *= (1.0 - 0.45 * vein_mask)
        sclera[..., 2] *= (1.0 - 0.45 * vein_mask)

        # --- 4. Iris ---
        iris_r = 0.39
        iris_mask = 1.0 - smoothstep(iris_r - 0.012, iris_r + 0.012, r)

        # Radial fibers (multiple frequencies for organic look)
        radial_1 = np.sin(theta * 36.0 + np.sin(r * 18.0 + theta * 5.0) * 1.5)
        radial_2 = np.cos(theta * 74.0 - r * 22.0)
        radial_3 = np.sin(theta * 19.0 + r * 8.0)
        fibers = 0.5 + 0.25 * radial_1 + 0.15 * radial_2 + 0.10 * radial_3
        fibers = clamp(fibers, 0.0, 1.0)

        # Collarette ring & limbal ring
        r_norm = clamp(r / iris_r, 0.0, 1.0)
        collarette = np.exp(-((r_norm - 0.48) * 9.0) ** 2)
        limbal = smoothstep(0.80, 0.98, r_norm)

        # Rich cyan-sapphire + inner golden-amber iris palette
        iris = np.zeros((self.h, self.w, 3), dtype=np.float32)
        inner_gold = np.exp(-((r_norm - 0.38) * 6.0) ** 2)

        iris[..., 0] = 0.08 + 0.18 * fibers + 0.45 * inner_gold + 0.12 * collarette
        iris[..., 1] = 0.34 + 0.42 * fibers + 0.28 * inner_gold + 0.18 * collarette
        iris[..., 2] = 0.56 + 0.38 * fibers - 0.15 * inner_gold + 0.10 * collarette

        # Darken limbal ring
        iris *= (1.0 - 0.75 * limbal[..., None])

        # --- 5. Pupil ---
        pupil_edge = 0.012
        pupil_mask = 1.0 - smoothstep(st.pupil_radius - pupil_edge, st.pupil_radius + pupil_edge, r)

        # Combine sclera -> iris -> pupil
        eyeball = sclera * (1.0 - iris_mask[..., None]) + iris * iris_mask[..., None]
        eyeball *= (1.0 - pupil_mask[..., None])

        # --- 6. Upper Eyelid Shadow on Eyeball ---
        shadow_dist = clamp((upper_lid - y) / 0.16, 0.0, 1.0)
        eyeball *= (0.38 + 0.62 * shadow_dist[..., None])

        # --- 7. Corneal Specular Highlight (fixed light source, independent of gaze) ---
        glint1 = np.exp(-(((x - 0.17) * 8.5) ** 2 + ((y - 0.15) * 10.5) ** 2))
        glint2 = 0.55 * np.exp(-(((x + 0.13) * 16.0) ** 2 + ((y + 0.11) * 16.0) ** 2))
        # Fade glint as we dive deep into the pupil
        glint_fade = clamp(1.0 - (st.zoom - 1.8) / 3.5, 0.0, 1.0)
        eyeball += (glint1 + glint2)[..., None] * glint_fade * 0.95

        # Composite eyeball inside eye opening, then apply eyelashes on top
        frame = skin_base * (1.0 - eye_mask[..., None]) + eyeball * eye_mask[..., None]
        frame *= (1.0 - lash_alpha[..., None])

        # Fade outer eye frame to black as we zoom into the pupil void
        if st.zoom > 4.0:
            void_fade = clamp(1.0 - (st.zoom - 4.0) / 14.0, 0.0, 1.0)
            frame *= void_fade

        return clamp(frame, 0.0, 1.0)

    def render_starfield(self, st: AnimState) -> np.ndarray:
        """Render 3D streaming starfield inside the pupil."""
        frame = np.zeros((self.h, self.w, 3), dtype=np.float32)
        if st.warp_alpha <= 0.005:
            return frame

        speed = 0.42
        z = (self.star_z - st.t * speed) % 1.0
        z = np.maximum(z, 0.03)

        # Project 3D stars onto 2D plane
        px = self.star_x / z * 0.55
        py = self.star_y / z * 0.55

        # Previous position for subtle warp streak
        z_prev = np.minimum(1.0, z + 0.045)
        px_prev = self.star_x / z_prev * 0.55
        py_prev = self.star_y / z_prev * 0.55

        # Map normalized coords to pixel indices
        char_aspect = 0.52
        aspect = (self.cols * char_aspect) / self.rows

        # Draw 4 samples along each star's streak
        for frac in (0.0, 0.33, 0.66, 1.0):
            sx = px * (1.0 - frac) + px_prev * frac
            sy = py * (1.0 - frac) + py_prev * frac

            ix = ((sx / aspect + 1.0) * 0.5 * self.w).astype(np.int32)
            iy = ((-sy + 1.0) * 0.5 * self.h).astype(np.int32)

            valid = (ix >= 0) & (ix < self.w) & (iy >= 0) & (iy < self.h)
            ix = ix[valid]
            iy = iy[valid]
            brightness = (1.0 - z[valid]) * (1.0 - 0.55 * frac) * st.warp_alpha
            hue = self.star_hue[valid]

            # Star tint: cool cyan-white to warm gold-white
            r_col = brightness * (0.75 + 0.25 * hue)
            g_col = brightness * (0.85 + 0.10 * (1.0 - hue))
            b_col = brightness * (1.0 - 0.25 * hue)

            np.maximum.at(frame[..., 0], (iy, ix), r_col)
            np.maximum.at(frame[..., 1], (iy, ix), g_col)
            np.maximum.at(frame[..., 2], (iy, ix), b_col)

        return clamp(frame, 0.0, 1.0)

    def render_heart_nebula(self, st: AnimState) -> np.ndarray:
        """Render a volumetric glowing cosmic heart nebula using an exact 2D Heart SDF."""
        frame = np.zeros((self.h, self.w, 3), dtype=np.float32)
        if st.nebula_alpha <= 0.005:
            return frame

        # Gentle heartbeat pulse (double-beat rhythm)
        beat = math.pow(max(0.0, math.sin(st.t * 3.1)), 6) * 0.055 + math.pow(
            max(0.0, math.sin(st.t * 3.1 - 0.55)), 8
        ) * 0.035
        scale = 1.08 + beat

        # Map screen coords to Heart SDF space (y=0 bottom tip, y=1 top cleft)
        px = np.abs(self.u) / scale
        py = (self.v + 0.62) / scale

        # Exact 2D Heart SDF (Inigo Quilez)
        # Upper lobes: p.y + p.x > 1.0
        upper_mask = (py + px) > 1.0
        d_upper = np.sqrt((px - 0.25) ** 2 + (py - 0.75) ** 2) - (math.sqrt(2.0) / 4.0)

        # Lower tip & sides: p.y + p.x <= 1.0
        d1 = (px ** 2) + ((py - 1.0) ** 2)
        m = 0.5 * np.maximum(px + py, 0.0)
        d2 = (px - m) ** 2 + (py - m) ** 2
        d_lower = np.sqrt(np.minimum(d1, d2)) * np.sign(px - py)

        d = np.where(upper_mask, d_upper, d_lower)

        # Organic nebula turbulence & swirling filaments
        turb = fbm(self.u * 3.4 + st.t * 0.09, self.v * 3.4 - st.t * 0.06, octaves=3, seed=77)
        swirl = 0.5 + 0.5 * np.sin(self.u * 5.0 + turb * 4.5 + st.t * 0.5) * np.cos(
            self.v * 5.0 - turb * 3.5
        )

        # Crisp glowing rim + soft interior fill + outer cosmic halo
        rim = np.exp(-np.abs(d) * 26.0)
        inner_fill = smoothstep(0.015, -0.22, d) * (0.48 + 0.52 * swirl)
        outer_halo = np.exp(-np.maximum(0.0, d) * 4.8) * (0.35 + 0.65 * turb)

        # Twinkling stardust near the heart
        sparkle_grid = value_noise_2d(self.u * 28.0, self.v * 28.0 + st.t * 0.25, seed=99)
        sparkles = (sparkle_grid > 0.93) * np.exp(-np.abs(d) * 3.5) * (
            0.5 + 0.5 * np.sin(st.t * 5.0 + self.u * 19.0 + self.v * 23.0)
        )

        # Palette: hot rose-white rim, rich magenta-crimson core, violet-cyan outer nebula
        frame[..., 0] = 1.00 * rim + 0.88 * inner_fill + 0.52 * outer_halo + 0.95 * sparkles
        frame[..., 1] = 0.42 * rim + 0.16 * inner_fill + 0.16 * outer_halo + 0.80 * sparkles
        frame[..., 2] = 0.72 * rim + 0.46 * inner_fill + 0.78 * outer_halo + 1.00 * sparkles

        # Soft warm core glow at the heart's center
        center_glow = np.exp(-((self.u * 2.6) ** 2 + ((self.v + 0.02) * 2.6) ** 2))
        frame[..., 0] += 0.25 * center_glow
        frame[..., 1] += 0.12 * center_glow
        frame[..., 2] += 0.22 * center_glow

        return clamp(frame * st.nebula_alpha, 0.0, 1.0)

    def render_frame(self, st: AnimState) -> tuple[np.ndarray, np.ndarray]:
        """Render full frame, downsample supersampling, and return (chars, hex_colors)."""
        eye_rgb = self.render_eye(st)
        star_rgb = self.render_starfield(st)
        nebula_rgb = self.render_heart_nebula(st)

        # Additive blend of cosmos layers over eye
        rgb = clamp(eye_rgb + star_rgb + nebula_rgb, 0.0, 1.0)

        # Cinematic bloom & vignette
        rgb = fast_bloom(rgb, threshold=0.52, intensity=0.55)
        rgb *= self.vignette[..., None]

        # Downsample 2x2 supersampled buffer -> (rows, cols, 3)
        if self.ss > 1:
            rgb = rgb.reshape(self.rows, self.ss, self.cols, self.ss, 3).mean(axis=(1, 3))

        # Luminance -> ASCII character index
        lum = 0.2126 * rgb[..., 0] + 0.7152 * rgb[..., 1] + 0.0722 * rgb[..., 2]
        # Gamma boost slightly so midtones have rich ASCII texture
        lum_gamma = np.power(clamp(lum, 0.0, 1.0), 0.82)
        char_idx = np.clip((lum_gamma * (RAMP_LEN - 1)).astype(np.int32), 0, RAMP_LEN - 1)
        chars = ASCII_RAMP[char_idx]

        # Quantize RGB to multiples of 8 (0..248) for fast delta comparison & color caching
        rgb_q = (np.clip(rgb * 255.0, 0, 255).astype(np.uint8) >> 3) << 3
        return chars, rgb_q


# ---------------------------------------------------------------------------
# Tkinter Delta-Rendering Window
# ---------------------------------------------------------------------------

class AsciiEyeApp:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Cinematic ASCII Eye — Procedural Python Animation")
        self.root.configure(bg="#050508")
        self.root.resizable(False, False)

        self.font = (FONT_FAMILY, FONT_SIZE, "bold")
        self.cell_w = max(7, int(FONT_SIZE * 0.62))
        self.cell_h = max(13, int(FONT_SIZE * 1.18))

        canvas_w = GRID_COLS * self.cell_w
        canvas_h = GRID_ROWS * self.cell_h

        self.canvas = tk.Canvas(
            self.root,
            width=canvas_w,
            height=canvas_h,
            bg="#050508",
            highlightthickness=0,
        )
        self.canvas.pack()

        self.show_hud = True
        self.hud_var = tk.StringVar(value="")
        self.hud_label = tk.Label(
            self.root,
            textvariable=self.hud_var,
            bg="#050508",
            fg="#6f7890",
            font=(FONT_FAMILY, 9),
            anchor="w",
            padx=8,
            pady=3,
        )
        self.hud_label.pack(fill="x")

        # Pre-allocate canvas text items & previous-state cache for delta rendering
        self.items: list[list[int]] = []
        self.prev_chars = np.full((GRID_ROWS, GRID_COLS), "", dtype="<U1")
        self.prev_colors = np.full((GRID_ROWS, GRID_COLS, 3), -1, dtype=np.int16)
        self.hex_cache: dict[tuple[int, int, int], str] = {}

        for r in range(GRID_ROWS):
            row_items = []
            y = r * self.cell_h + self.cell_h // 2
            for c in range(GRID_COLS):
                x = c * self.cell_w + self.cell_w // 2
                item_id = self.canvas.create_text(
                    x, y, text=" ", fill="#050508", font=self.font
                )
                row_items.append(item_id)
            self.items.append(row_items)

        self.renderer = ProceduralRenderer(GRID_COLS, GRID_ROWS, ss=SUPERSAMPLE)

        self.paused = False
        self.elapsed = 0.0
        self.last_tick = time.perf_counter()
        self.fps_ema = float(TARGET_FPS)

        # Key bindings
        self.root.bind("<Escape>", lambda e: self.root.destroy())
        self.root.bind("<q>", lambda e: self.root.destroy())
        self.root.bind("<Q>", lambda e: self.root.destroy())
        self.root.bind("<r>", lambda e: self.restart())
        self.root.bind("<R>", lambda e: self.restart())
        self.root.bind("<space>", lambda e: self.toggle_pause())
        self.root.bind("<h>", lambda e: self.toggle_hud())
        self.root.bind("<H>", lambda e: self.toggle_hud())

        self.root.after(10, self.loop)

    def _get_hex(self, r: int, g: int, b: int) -> str:
        key = (r, g, b)
        val = self.hex_cache.get(key)
        if val is None:
            val = f"#{r:02x}{g:02x}{b:02x}"
            self.hex_cache[key] = val
        return val

    def restart(self):
        self.elapsed = 0.0
        self.paused = False
        self.last_tick = time.perf_counter()

    def toggle_pause(self):
        self.paused = not self.paused
        self.last_tick = time.perf_counter()

    def toggle_hud(self):
        self.show_hud = not self.show_hud
        if self.show_hud:
            self.hud_label.pack(fill="x")
        else:
            self.hud_label.pack_forget()

    def loop(self):
        now = time.perf_counter()
        dt = now - self.last_tick
        self.last_tick = now

        if not self.paused:
            self.elapsed += min(dt, 0.1)

        st = compute_anim_state(self.elapsed)
        chars, rgb_q = self.renderer.render_frame(st)

        # Delta update: only touch canvas cells whose character or quantized color changed
        diff_char = chars != self.prev_chars
        diff_col = np.any(rgb_q != self.prev_colors, axis=2)
        changed = diff_char | diff_col

        ys, xs = np.where(changed)
        itemconfig = self.canvas.itemconfig
        items = self.items
        get_hex = self._get_hex

        for r, c in zip(ys.tolist(), xs.tolist()):
            ch = str(chars[r, c])
            if ch == " ":
                itemconfig(items[r][c], text=" ")
            else:
                rgb = rgb_q[r, c]
                itemconfig(
                    items[r][c],
                    text=ch,
                    fill=get_hex(int(rgb[0]), int(rgb[1]), int(rgb[2])),
                )

        self.prev_chars[:] = chars
        self.prev_colors[:] = rgb_q

        if dt > 0:
            inst_fps = 1.0 / dt
            self.fps_ema = 0.9 * self.fps_ema + 0.1 * inst_fps

        if self.show_hud:
            state_tag = "PAUSED" if self.paused else f"{self.fps_ema:4.1f} FPS"
            self.hud_var.set(
                f" {st.phase_name:<20} | t={st.t:5.2f}s / {T_TOTAL:.0f}s | {state_tag}"
                f"   [R: Restart | Space: Pause | H: Hide HUD | Esc: Quit]"
            )

        frame_ms = int((time.perf_counter() - now) * 1000)
        delay = max(1, int(1000 / TARGET_FPS) - frame_ms)
        self.root.after(delay, self.loop)

    def run(self):
        self.root.mainloop()


if __name__ == "__main__":
    AsciiEyeApp().run()

