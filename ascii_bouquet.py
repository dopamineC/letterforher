"""
Cinematic 360° Rotating 3D ASCII Bouquet (Python, NumPy, Tkinter - No Images)

Built on the same procedural ASCII + Bloom + Tkinter Delta-Rendering engine as ascii_eye.py.
Uses vectorized 3D parametric geometry, rotated surface normals, Phong + rim lighting,
and a Z-buffer in NumPy for smooth real-time 360-degree rotation.

Controls:
  Space       - Pause / Resume auto-rotation
  Left / Right - Rotate manually (or nudge angle)
  Up / Down   - Adjust camera tilt
  R           - Reset angle & tilt
  H           - Toggle minimal HUD
  Esc / Q     - Quit
"""

from __future__ import annotations

import math
import time
import tkinter as tk
import numpy as np


# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

GRID_COLS = 136
GRID_ROWS = 46
FONT_FAMILY = "Consolas"
FONT_SIZE = 12
TARGET_FPS = 36
SUPERSAMPLE = 2

ASCII_RAMP = np.array(
    list(" .'`^\",:;Il!i><~+_-?][}{1)(|/tfjrxnuvczXYUJCLQ0OZmwqpdbkhao*#MW&8%B@$")
)
RAMP_LEN = len(ASCII_RAMP)


# ---------------------------------------------------------------------------
# Helpers & Post-Processing
# ---------------------------------------------------------------------------

def clamp(x: np.ndarray | float, lo: float = 0.0, hi: float = 1.0):
    return np.clip(x, lo, hi)


def fast_bloom(rgb: np.ndarray, threshold: float = 0.56, intensity: float = 0.45) -> np.ndarray:
    """Separable box-blur bloom pass on bright pixels."""
    lum = 0.2126 * rgb[..., 0] + 0.7152 * rgb[..., 1] + 0.0722 * rgb[..., 2]
    mask = clamp((lum - threshold) / (1.0 - threshold + 1e-6), 0.0, 1.0)
    bright = rgb * mask[..., None]

    def blur_axis(arr: np.ndarray, axis: int, radius: int) -> np.ndarray:
        acc = np.zeros_like(arr)
        for k in range(-radius, radius + 1):
            acc += np.roll(arr, k, axis=axis)
        return acc / (2 * radius + 1)

    glow = blur_axis(bright, axis=1, radius=3)
    glow = blur_axis(glow, axis=0, radius=2)
    return clamp(rgb + glow * intensity, 0.0, 1.0)


def _rotation_matrix_from_dir(direction: np.ndarray) -> np.ndarray:
    """Build a 3x3 orthonormal basis whose local +Y axis aligns with `direction`."""
    up = direction / (np.linalg.norm(direction) + 1e-8)
    ref = np.array([0.0, 0.0, 1.0], dtype=np.float32)
    if abs(float(up[2])) > 0.92:
        ref = np.array([1.0, 0.0, 0.0], dtype=np.float32)
    right = np.cross(ref, up)
    right /= np.linalg.norm(right) + 1e-8
    fwd = np.cross(up, right)
    return np.stack([right, up, fwd], axis=1)  # columns are local X, Y, Z


# ---------------------------------------------------------------------------
# Procedural 3D Bouquet Geometry Builder
# ---------------------------------------------------------------------------

class BouquetModel:
    """Generates a 3D point-cloud + normals + material colors for a lush bouquet."""

    def __init__(self):
        self.pts_list: list[np.ndarray] = []
        self.nrm_list: list[np.ndarray] = []
        self.col_list: list[np.ndarray] = []
        self.spec_list: list[np.ndarray] = []
        self.order_list: list[np.ndarray] = []

        self._build_bouquet()

        self.pos = np.concatenate(self.pts_list, axis=0).astype(np.float32)
        self.nrm = np.concatenate(self.nrm_list, axis=0).astype(np.float32)
        self.col = np.concatenate(self.col_list, axis=0).astype(np.float32)
        self.spec = np.concatenate(self.spec_list, axis=0).astype(np.float32)
        self.order = np.concatenate(self.order_list, axis=0).astype(np.float32)

    def _add_part(
        self,
        pts: np.ndarray,
        nrm: np.ndarray,
        col: np.ndarray,
        spec: float = 0.25,
        order: np.ndarray | tuple[float, float] = (0.0, 1.0),
    ):
        # Normalize normals
        norms = np.linalg.norm(nrm, axis=1, keepdims=True) + 1e-8
        self.pts_list.append(pts.astype(np.float32))
        self.nrm_list.append((nrm / norms).astype(np.float32))
        self.col_list.append(col.astype(np.float32))
        self.spec_list.append(np.full(len(pts), spec, dtype=np.float32))
        if isinstance(order, tuple):
            o0, o1 = order
            # Default spatial growth from bottom-to-top within [o0, o1]
            y_vals = pts[:, 1]
            y_min, y_max = float(y_vals.min()), float(y_vals.max())
            frac = (y_vals - y_min) / (y_max - y_min + 1e-6)
            ord_arr = o0 + (o1 - o0) * frac
        else:
            ord_arr = order
        self.order_list.append(ord_arr.astype(np.float32))

    def _add_rose(
        self,
        center: np.ndarray,
        direction: np.ndarray,
        scale: float,
        inner_rgb: tuple[float, float, float],
        outer_rgb: tuple[float, float, float],
        bloom_range: tuple[float, float] = (0.40, 0.65),
    ):
        """Parametric multi-layered cupped rose with ruffled spiral petals."""
        rot = _rotation_matrix_from_dir(direction)
        u = np.linspace(0.05, 1.0, 48)
        v = np.linspace(0.0, 2.0 * math.pi * 4.5, 140)
        uu, vv = np.meshgrid(u, v)
        uu = uu.ravel()
        vv = vv.ravel()

        # Spiral petal cup — richer ruffling with two wave harmonics
        petal_wave = 0.18 * np.sin(vv * 5.0 + uu * 2.5) + 0.06 * np.sin(vv * 8.0 + uu * 1.5)
        r = scale * (0.10 + 0.90 * (uu ** 0.85)) * (1.0 + 0.20 * np.sin(vv * 3.0))
        cup_y = scale * (0.58 * (uu ** 1.45) - 0.18 + petal_wave * (uu ** 1.2))
        # Curl at outer rim + inner bud tightness
        r += scale * 0.09 * np.sin(uu * math.pi) * np.cos(vv * 5.0)
        r -= scale * 0.04 * (1.0 - uu) ** 2  # tighter inner bud

        lx = r * np.cos(vv)
        lz = r * np.sin(vv)
        ly = cup_y

        local_pts = np.stack([lx, ly, lz], axis=1)
        # Approximate outward + upward normal for petal shading
        local_nrm = np.stack(
            [np.cos(vv) * (0.45 + 0.4 * uu), np.full_like(uu, 0.78), np.sin(vv) * (0.45 + 0.4 * uu)],
            axis=1,
        )

        pts = center + local_pts @ rot.T
        nrm = local_nrm @ rot.T

        t = clamp(uu, 0.0, 1.0)[:, None]
        c_in = np.array(inner_rgb, dtype=np.float32)
        c_out = np.array(outer_rgb, dtype=np.float32)
        col = c_in * (1.0 - t) + c_out * t
        # Brighter petal edges
        col += 0.10 * (t ** 2)
        # Subtle blue-vein shimmer across petals
        vein = (0.5 + 0.5 * np.sin(vv * 12.0 + uu * 3.0))
        col[:, 2] = np.clip(col[:, 2] + 0.09 * vein, 0.0, 1.0)
        # Unfurl smoothly from inner bud (uu=0) to outer petals (uu=1)
        o0, o1 = bloom_range
        ord_arr = (o0 + (o1 - o0) * clamp(uu, 0.0, 1.0)).astype(np.float32)
        self._add_part(pts, nrm, clamp(col, 0.0, 1.0), spec=0.38, order=ord_arr)

    def _add_daisy(
        self,
        center: np.ndarray,
        direction: np.ndarray,
        scale: float,
        num_petals: int,
        petal_rgb: tuple[float, float, float],
        core_rgb: tuple[float, float, float],
        bloom_range: tuple[float, float] = (0.64, 0.84),
    ):
        """Radiating flower (sunflower / daisy) with textured dome center."""
        rot = _rotation_matrix_from_dir(direction)

        # 1. Center seed dome (Fibonacci spiral)
        n_core = 380
        idx = np.arange(n_core, dtype=np.float32)
        ga = math.pi * (3.0 - math.sqrt(5.0))
        rc = scale * 0.34 * np.sqrt((idx + 0.5) / n_core)
        th = idx * ga
        yc = scale * 0.14 * (1.0 - (rc / (scale * 0.36)) ** 2)
        c_pts = np.stack([rc * np.cos(th), yc, rc * np.sin(th)], axis=1)
        c_nrm = np.stack([rc * np.cos(th), np.full(n_core, scale * 0.35), rc * np.sin(th)], axis=1)
        c_col = np.tile(np.array(core_rgb, dtype=np.float32), (n_core, 1))
        c_col *= (0.75 + 0.25 * np.sin(idx * 1.7))[:, None]
        o0, o1 = bloom_range
        ord_core = np.full(n_core, o0, dtype=np.float32)
        self._add_part(center + c_pts @ rot.T, c_nrm @ rot.T, c_col, spec=0.15, order=ord_core)

        # 2. Radiating petals (2 staggered rings)
        for ring, (p_len, p_tilt, r_off) in enumerate([(1.0, 0.18, 0.0), (0.86, 0.32, math.pi / num_petals)]):
            t_u = np.linspace(0.28, 1.0, 22)
            t_v = np.linspace(0.0, 2.0 * math.pi, num_petals * 12, endpoint=False)
            uu, vv = np.meshgrid(t_u, t_v)
            uu = uu.ravel()
            vv = vv.ravel()

            petal_shape = np.abs(np.cos((vv + r_off) * (num_petals * 0.5))) ** 0.55
            keep = petal_shape > 0.22
            uu = uu[keep]
            vv = vv[keep]
            ps = petal_shape[keep]

            rad = scale * (0.26 + 0.82 * p_len * uu * (0.65 + 0.35 * ps))
            py = scale * (p_tilt * (uu - 0.25) - 0.10 * (uu ** 2))
            lx = rad * np.cos(vv)
            lz = rad * np.sin(vv)

            l_pts = np.stack([lx, py, lz], axis=1)
            l_nrm = np.stack([0.2 * np.cos(vv), np.ones_like(uu), 0.2 * np.sin(vv)], axis=1)
            col = np.tile(np.array(petal_rgb, dtype=np.float32), (len(uu), 1))
            col *= (0.78 + 0.25 * uu)[:, None]
            if ring == 1:
                col *= 0.92
            o0, o1 = bloom_range
            ord_petals = (o0 + (o1 - o0) * clamp((uu - 0.25) / 0.75, 0.0, 1.0)).astype(np.float32)
            self._add_part(center + l_pts @ rot.T, l_nrm @ rot.T, clamp(col, 0.0, 1.0), spec=0.25,
                           order=ord_petals)

    def _add_tulip(
        self,
        center: np.ndarray,
        direction: np.ndarray,
        scale: float,
        base_rgb: tuple[float, float, float],
        tip_rgb: tuple[float, float, float],
        bloom_range: tuple[float, float] = (0.72, 0.90),
    ):
        """Cupped 6-petal tulip/lily bloom with tip curl."""
        rot = _rotation_matrix_from_dir(direction)
        u = np.linspace(0.0, 1.0, 32)
        v = np.linspace(0.0, 2.0 * math.pi, 120, endpoint=False)
        uu, vv = np.meshgrid(u, v)
        uu = uu.ravel()
        vv = vv.ravel()

        lobe = 0.14 * np.cos(vv * 6.0)
        # Wider lobe flare at high u for tip curl — guard against negative base
        flare_base = np.maximum(0.0, (uu - 0.78) / 0.22)
        flare = 0.09 * (flare_base ** 1.5) * np.abs(np.cos(vv * 6.0)) * (uu > 0.78).astype(np.float32)
        r = scale * (0.12 + 0.52 * np.sin(uu * math.pi * 0.72) + lobe * uu + flare)
        ly = scale * (0.95 * (uu ** 1.15) - 0.15)
        lx = r * np.cos(vv)
        lz = r * np.sin(vv)

        l_pts = np.stack([lx, ly, lz], axis=1)
        l_nrm = np.stack([np.cos(vv) * 0.65, np.full_like(uu, 0.55), np.sin(vv) * 0.65], axis=1)

        t = clamp(uu, 0.0, 1.0)[:, None]
        col = np.array(base_rgb, dtype=np.float32) * (1.0 - t) + np.array(tip_rgb, dtype=np.float32) * t
        o0, o1 = bloom_range
        ord_arr = (o0 + (o1 - o0) * clamp(uu, 0.0, 1.0)).astype(np.float32)
        self._add_part(center + l_pts @ rot.T, l_nrm @ rot.T, clamp(col, 0.0, 1.0), spec=0.42, order=ord_arr)

    def _add_babys_breath(self, center: np.ndarray, radius: float = 0.045, bloom_order: float = 0.84):
        """Delicate white-blue glowing blossom cluster with size variation."""
        rng = np.random.default_rng(int(abs(center[0] * 1000 + center[2] * 777)) + 5)
        n = 56
        phi = rng.uniform(0, 2 * math.pi, n)
        costh = rng.uniform(-1, 1, n)
        sinth = np.sqrt(1 - costh ** 2)
        # Varied radii for more organic feel
        size_var = rng.uniform(0.3, 1.0, n) ** 0.5
        rad = radius * size_var
        pts = center + np.stack([rad * sinth * np.cos(phi), rad * costh, rad * sinth * np.sin(phi)], axis=1)
        nrm = pts - center
        # Slight icy-blue tint variation
        brightness = rng.uniform(0.86, 1.0, n).astype(np.float32)
        col = np.zeros((n, 3), dtype=np.float32)
        col[:, 0] = brightness * 0.90
        col[:, 1] = brightness * 0.94
        col[:, 2] = np.minimum(1.0, brightness * 1.00 + 0.04)  # slight ice-blue
        ord_arr = np.full(n, bloom_order, dtype=np.float32)
        self._add_part(pts, nrm, col, spec=0.55, order=ord_arr)

    def _add_stem(self, top: np.ndarray, bottom: np.ndarray, radius: float = 0.022):
        """Cylindrical curved green stem."""
        t = np.linspace(0.0, 1.0, 28)
        ang = np.linspace(0.0, 2.0 * math.pi, 10, endpoint=False)
        tt, aa = np.meshgrid(t, ang)
        tt = tt.ravel()
        aa = aa.ravel()

        mid = 0.5 * (top + bottom)
        mid[0] *= 0.65
        mid[2] *= 0.65
        # Quadratic Bezier curve
        p = ((1 - tt)[:, None] ** 2) * top + (2 * (1 - tt) * tt)[:, None] * mid + (tt[:, None] ** 2) * bottom
        nx = np.cos(aa)
        nz = np.sin(aa)
        p[:, 0] += radius * nx
        p[:, 2] += radius * nz
        nrm = np.stack([nx, np.zeros_like(nx), nz], axis=1)
        col = np.tile(np.array([0.16, 0.52, 0.24], dtype=np.float32), (len(tt), 1))
        self._add_part(p, nrm, col, spec=0.2)

    def _add_leaf(self, base: np.ndarray, direction: np.ndarray, length: float, width: float, bloom_range: tuple[float, float] = (0.28, 0.44)):
        """Arched 3D botanical leaf with midrib vein detail and teal-emerald tint."""
        rot = _rotation_matrix_from_dir(direction)
        u = np.linspace(0.0, 1.0, 26)
        v = np.linspace(-1.0, 1.0, 16)
        uu, vv = np.meshgrid(u, v)
        uu = uu.ravel()
        vv = vv.ravel()

        profile = np.sin(uu * math.pi) ** 0.75
        lx = vv * width * profile
        ly = uu * length - 0.12 * length * (uu ** 2)
        lz = 0.14 * length * np.sin(uu * math.pi) - 0.04 * width * (vv ** 2)

        l_pts = np.stack([lx, ly, lz], axis=1)
        l_nrm = np.stack([vv * 0.25, np.full_like(uu, 0.35), np.ones_like(uu)], axis=1)
        col = np.zeros((len(uu), 3), dtype=np.float32)
        col[:, 0] = 0.10 + 0.09 * uu
        col[:, 1] = 0.50 + 0.22 * uu - 0.07 * np.exp(-((vv * 4.0) ** 2))
        col[:, 2] = 0.16 + 0.10 * uu  # teal-emerald blue tint
        # Midrib darkening along central vein
        midrib_mask = np.abs(vv) < 0.12
        col[midrib_mask, 0] *= 0.78
        col[midrib_mask, 1] *= 0.82
        col[midrib_mask, 2] *= 0.80
        o0, o1 = bloom_range
        ord_arr = (o0 + (o1 - o0) * clamp(uu, 0.0, 1.0)).astype(np.float32)
        self._add_part(base + l_pts @ rot.T, l_nrm @ rot.T, clamp(col, 0.0, 1.0), spec=0.22, order=ord_arr)

    def _add_wrap_and_ribbon(self):
        """Stylish conical bouquet wrap with gold trim & 3D satin ribbon bow."""
        # 1. Conical paper wrap (y from -0.82 up to +0.20, pinched at waist y=-0.38)
        u = np.linspace(0.0, 1.0, 52)
        v = np.linspace(0.0, 2.0 * math.pi, 96, endpoint=False)
        uu, vv = np.meshgrid(u, v)
        uu = uu.ravel()
        vv = vv.ravel()

        y = -0.82 + 1.02 * uu
        # Hourglass waist around uu=0.43 (y=-0.38)
        waist_dist = uu - 0.43
        r_base = 0.11 + 0.56 * np.maximum(0.0, waist_dist) ** 1.05 + 0.28 * np.maximum(0.0, -waist_dist) ** 1.15
        # Subtle paper pleats
        pleat = 0.022 * np.sin(vv * 9.0) * (0.3 + 0.7 * np.abs(waist_dist))
        # Asymmetric stylish collar dip in front
        collar_mask = uu > 0.78
        y = np.where(collar_mask, y - 0.08 * np.cos(vv) * ((uu - 0.78) / 0.22), y)
        r = r_base + pleat

        pts = np.stack([r * np.cos(vv), y, r * np.sin(vv)], axis=1)
        nrm = np.stack([np.cos(vv), np.full_like(uu, -0.25), np.sin(vv)], axis=1)

        # Elegant pearl-ivory pleated wrap with deep sapphire-blue & silver rim
        top_edge = uu > 0.962
        col = np.zeros((len(uu), 3), dtype=np.float32)
        pleat_shade = 0.08 * np.sin(vv * 9.0)
        col[:, 0] = 0.80 - pleat_shade
        col[:, 1] = 0.86 - pleat_shade
        col[:, 2] = 0.94 - pleat_shade
        col[top_edge] = np.array([0.16, 0.56, 0.98], dtype=np.float32)
        self._add_part(pts, nrm, clamp(col, 0.0, 1.0), spec=0.24, order=(0.04, 0.36))

        # 2. Satin Ribbon Band at waist (y = -0.38) - Royal Sapphire Blue
        ru = np.linspace(-0.045, 0.045, 10)
        rv = np.linspace(0.0, 2.0 * math.pi, 72, endpoint=False)
        ruu, rvv = np.meshgrid(ru, rv)
        ruu = ruu.ravel()
        rvv = rvv.ravel()
        rr = 0.132
        r_pts = np.stack([rr * np.cos(rvv), -0.38 + ruu, rr * np.sin(rvv)], axis=1)
        r_nrm = np.stack([np.cos(rvv), np.zeros_like(rvv), np.sin(rvv)], axis=1)
        r_col = np.tile(np.array([0.08, 0.38, 0.92], dtype=np.float32), (len(ruu), 1))
        self._add_part(r_pts, r_nrm, r_col, spec=0.72, order=(0.18, 0.28))

        # 3. Ribbon Bow Loops + Tails on front (+Z side)
        t_bow = np.linspace(0.0, 2.0 * math.pi, 90)
        w_bow = np.linspace(-0.028, 0.028, 8)
        tb, wb = np.meshgrid(t_bow, w_bow)
        tb = tb.ravel()
        wb = wb.ravel()
        bx = 0.22 * np.sin(tb)
        by = -0.37 + 0.09 * np.sin(2.0 * tb) + wb
        bz = 0.15 + 0.06 * np.abs(np.sin(tb))
        b_pts = np.stack([bx, by, bz], axis=1)
        b_nrm = np.stack([0.2 * np.sin(tb), wb * 4.0, np.ones_like(tb)], axis=1)
        b_col = np.tile(np.array([0.14, 0.50, 0.98], dtype=np.float32), (len(tb), 1))
        self._add_part(b_pts, b_nrm, b_col, spec=0.75, order=(0.24, 0.36))

        # Two trailing ribbon tails
        for side in (-1.0, 1.0):
            ts = np.linspace(0.0, 1.0, 24)
            ws = np.linspace(-0.022, 0.022, 6)
            tts, wws = np.meshgrid(ts, ws)
            tts = tts.ravel()
            wws = wws.ravel()
            tx = side * (0.04 + 0.11 * tts) + wws
            ty = -0.39 - 0.30 * tts
            tz = 0.16 + 0.05 * np.sin(tts * math.pi)
            t_pts = np.stack([tx, ty, tz], axis=1)
            t_nrm = np.stack([np.full_like(tts, side * 0.2), np.zeros_like(tts), np.ones_like(tts)], axis=1)
            t_col = np.tile(np.array([0.08, 0.36, 0.88], dtype=np.float32), (len(tts), 1))
            self._add_part(t_pts, t_nrm, t_col, spec=0.70, order=(0.26, 0.38))

    def _build_bouquet(self):
        # 1. Centerpiece Deep Sapphire -> Electric Sky-Blue Rose (unfurls from inner bud)
        self._add_rose(
            center=np.array([0.0, 0.45, 0.0]),
            direction=np.array([0.0, 1.0, 0.05]),
            scale=0.26,
            inner_rgb=(0.04, 0.14, 0.56),
            outer_rgb=(0.24, 0.72, 1.00),
            bloom_range=(0.36, 0.58),
        )

        # 2. Surrounding Ocean-Blue & Ice-Blue Roses (4 blooms, staggered unfurl)
        self._add_rose(
            center=np.array([-0.27, 0.31, 0.15]),
            direction=np.array([-0.42, 0.85, 0.30]),
            scale=0.21,
            inner_rgb=(0.06, 0.26, 0.70),
            outer_rgb=(0.48, 0.84, 1.00),
            bloom_range=(0.45, 0.68),
        )
        self._add_rose(
            center=np.array([0.26, 0.32, -0.15]),
            direction=np.array([0.40, 0.86, -0.28]),
            scale=0.21,
            inner_rgb=(0.05, 0.22, 0.64),
            outer_rgb=(0.34, 0.78, 1.00),
            bloom_range=(0.48, 0.71),
        )
        self._add_rose(
            center=np.array([-0.16, 0.29, -0.26]),
            direction=np.array([-0.28, 0.84, -0.45]),
            scale=0.18,
            inner_rgb=(0.08, 0.30, 0.74),
            outer_rgb=(0.56, 0.88, 1.00),
            bloom_range=(0.55, 0.77),
        )
        self._add_rose(
            center=np.array([0.17, 0.29, 0.25]),
            direction=np.array([0.30, 0.84, 0.44]),
            scale=0.18,
            inner_rgb=(0.04, 0.20, 0.62),
            outer_rgb=(0.42, 0.82, 1.00),
            bloom_range=(0.58, 0.80),
        )

        # 3. Ice-Blue & Pearl-White Daisies with Champagne-Gold Centers (unfurl radially)
        self._add_daisy(
            center=np.array([0.31, 0.24, 0.04]),
            direction=np.array([0.52, 0.82, 0.10]),
            scale=0.19,
            num_petals=14,
            petal_rgb=(0.52, 0.86, 1.00),
            core_rgb=(0.98, 0.82, 0.38),
            bloom_range=(0.64, 0.85),
        )
        self._add_daisy(
            center=np.array([-0.31, 0.24, -0.04]),
            direction=np.array([-0.52, 0.82, -0.10]),
            scale=0.19,
            num_petals=14,
            petal_rgb=(0.88, 0.96, 1.00),
            core_rgb=(0.98, 0.80, 0.34),
            bloom_range=(0.67, 0.88),
        )

        # 4. Frosted Azure & Pearl Tulips (grow from base to tip)
        self._add_tulip(
            center=np.array([-0.03, 0.26, 0.31]),
            direction=np.array([-0.05, 0.80, 0.58]),
            scale=0.19,
            base_rgb=(0.12, 0.42, 0.88),
            tip_rgb=(0.82, 0.95, 1.00),
            bloom_range=(0.73, 0.92),
        )
        self._add_tulip(
            center=np.array([0.04, 0.26, -0.31]),
            direction=np.array([0.06, 0.80, -0.58]),
            scale=0.19,
            base_rgb=(0.16, 0.48, 0.92),
            tip_rgb=(0.86, 0.96, 1.00),
            bloom_range=(0.76, 0.94),
        )

        # 5. Silver-Frost Baby's Breath tucked neatly inside the bouquet gaps (bloom last)
        for i, pos in enumerate((
            [0.14, 0.31, 0.14],
            [-0.14, 0.31, 0.13],
            [0.14, 0.30, -0.14],
            [-0.14, 0.31, -0.13],
            [0.02, 0.32, 0.19],
            [-0.02, 0.32, -0.19],
        )):
            self._add_babys_breath(np.array(pos, dtype=np.float32), radius=0.042,
                                   bloom_order=0.86 + i * 0.02)

        # 6. Eucalyptus / Deep Teal-Emerald Leaves — grow outward around the collar
        for i in range(8):
            ang = i * (2.0 * math.pi / 8.0) + 0.2
            base = np.array([0.22 * math.cos(ang), 0.13, 0.22 * math.sin(ang)], dtype=np.float32)
            dir_v = np.array([0.74 * math.cos(ang), 0.44, 0.74 * math.sin(ang)], dtype=np.float32)
            o0 = 0.26 + i * 0.015
            self._add_leaf(base, dir_v, length=0.28, width=0.095, bloom_range=(o0, o0 + 0.14))

        # 7. Stems inside/below wrap
        for i in range(7):
            ang = i * (2.0 * math.pi / 7.0)
            top = np.array([0.16 * math.cos(ang), 0.24, 0.16 * math.sin(ang)], dtype=np.float32)
            bot = np.array([0.04 * math.cos(ang), -0.84, 0.04 * math.sin(ang)], dtype=np.float32)
            self._add_stem(top, bot, radius=0.018)

        # 8. Conical Wrap & Satin Bow
        self._add_wrap_and_ribbon()


# ---------------------------------------------------------------------------
# 3D Z-Buffer ASCII Renderer
# ---------------------------------------------------------------------------

class BouquetRenderer:
    def __init__(self, cols: int, rows: int, ss: int = 2):
        self.cols = cols
        self.rows = rows
        self.ss = ss
        self.h = rows * ss
        self.w = cols * ss

        self.model = BouquetModel()
        char_aspect = 0.52
        self.aspect = (cols * char_aspect) / rows

        # Normalized vignette & subtle cosmic background
        yy, xx = np.mgrid[0:self.h, 0:self.w].astype(np.float32)
        u = ((xx + 0.5) / self.w * 2.0 - 1.0) * self.aspect
        v = -((yy + 0.5) / self.h * 2.0 - 1.0)
        self.vignette = clamp(1.0 - 0.24 * (u ** 2 * 0.4 + v ** 2), 0.35, 1.0)

        # Pre-generate subtle ambient floating sparkles
        rng = np.random.default_rng(108)
        n_sp = 42
        self.sp_r = rng.uniform(0.55, 1.05, n_sp).astype(np.float32)
        self.sp_ang = rng.uniform(0, 2 * math.pi, n_sp).astype(np.float32)
        self.sp_y = rng.uniform(-0.85, 0.85, n_sp).astype(np.float32)
        self.sp_phase = rng.uniform(0, 2 * math.pi, n_sp).astype(np.float32)

        # Normalized light directions
        l1 = np.array([0.55, 0.72, 0.65], dtype=np.float32)
        self.light_dir = l1 / np.linalg.norm(l1)
        l2 = np.array([-0.65, 0.20, -0.55], dtype=np.float32)
        self.fill_dir = l2 / np.linalg.norm(l2)

    def render_ss_rgb(
        self,
        yaw: float,
        tilt: float,
        t: float,
        scale: float = 1.0,
        build: float = 1.0,
    ) -> np.ndarray:
        """Render the 3D bouquet into the supersampled RGB buffer (before bloom/vignette)."""
        cy, sy = math.cos(yaw), math.sin(yaw)
        ct, st = math.cos(tilt), math.sin(tilt)

        # Rotate around Y (360° spin), then tilt around X
        ry = np.array([[cy, 0.0, sy], [0.0, 1.0, 0.0], [-sy, 0.0, cy]], dtype=np.float32)
        rx = np.array([[1.0, 0.0, 0.0], [0.0, ct, -st], [0.0, st, ct]], dtype=np.float32)
        rot = rx @ ry

        if build < 0.999:
            b_mask = self.model.order <= build
            pos = self.model.pos[b_mask]
            nrm = self.model.nrm[b_mask]
            col_base = self.model.col[b_mask]
            spec_base = self.model.spec[b_mask]
            ord_sub = self.model.order[b_mask]
            # Luminous cyan-white shimmer at the growing frontier — wider for softer glow
            frontier = np.clip(1.0 - (build - ord_sub) / 0.18, 0.0, 1.0)
        else:
            pos = self.model.pos
            nrm = self.model.nrm
            col_base = self.model.col
            spec_base = self.model.spec
            frontier = None

        p = pos @ rot.T
        n = nrm @ rot.T

        # Perspective projection
        cam_dist = 2.55
        z_cam = cam_dist - p[:, 2]
        inv_z = 1.0 / np.maximum(z_cam, 0.3)

        # Scale to screen space (bouquet centered vertically with clean top margin)
        fov = 2.02 * scale
        sx = (p[:, 0] * inv_z * fov) / self.aspect
        sy_scr = ((p[:, 1] + 0.14) * inv_z * fov)

        px = ((sx + 1.0) * 0.5 * self.w).astype(np.int32)
        py = ((-sy_scr + 1.0) * 0.5 * self.h).astype(np.int32)

        # Lighting (ambient + diffuse + warm fill + specular + Fresnel rim)
        ndotl = np.maximum(0.0, np.sum(n * self.light_dir, axis=1))
        ndotfill = np.maximum(0.0, np.sum(n * self.fill_dir, axis=1))
        view_dir = np.array([0.0, 0.0, 1.0], dtype=np.float32)
        half_v = self.light_dir + view_dir
        half_v /= np.linalg.norm(half_v)
        spec = (np.maximum(0.0, np.sum(n * half_v, axis=1)) ** 18) * spec_base
        rim = (np.maximum(0.0, 1.0 - np.abs(n[:, 2])) ** 2.6) * 0.30

        lit = col_base * (0.28 + 0.72 * ndotl + 0.22 * ndotfill)[:, None]
        lit += spec[:, None] * np.array([0.92, 0.98, 1.00], dtype=np.float32)
        lit += rim[:, None] * np.array([0.45, 0.78, 1.00], dtype=np.float32)
        if frontier is not None:
            lit += frontier[:, None] * np.array([0.45, 0.85, 1.00], dtype=np.float32)
        lit = clamp(lit, 0.0, 1.0)

        # Z-buffer rasterization (2x2 splat to eliminate subpixel gaps)
        depth_buf = np.full((self.h, self.w), 1e9, dtype=np.float32)
        rgb_buf = np.zeros((self.h, self.w, 3), dtype=np.float32)

        valid = (px >= 0) & (px < self.w - 1) & (py >= 0) & (py < self.h - 1)
        px = px[valid]
        py = py[valid]
        zc = z_cam[valid]
        lit_v = lit[valid]

        # Sort back-to-front so closer points overwrite farther ones cleanly
        order = np.argsort(-zc)
        px = px[order]
        py = py[order]
        zc = zc[order]
        lit_v = lit_v[order]

        for dx, dy in ((0, 0), (1, 0), (0, 1)):
            rgb_buf[py + dy, px + dx] = lit_v
            depth_buf[py + dy, px + dx] = zc

        return rgb_buf

    def render_frame(
        self,
        yaw: float,
        tilt: float,
        t: float,
        scale: float = 1.0,
        build: float = 1.0,
    ) -> tuple[np.ndarray, np.ndarray]:
        rgb_buf = self.render_ss_rgb(yaw, tilt, t, scale=scale, build=build)
        # Bloom & Vignette
        rgb_buf = fast_bloom(rgb_buf, threshold=0.58, intensity=0.42)
        rgb_buf *= self.vignette[..., None]

        # Downsample 2x2 supersampling -> (rows, cols, 3)
        if self.ss > 1:
            rgb_buf = rgb_buf.reshape(self.rows, self.ss, self.cols, self.ss, 3).mean(axis=(1, 3))

        lum = 0.2126 * rgb_buf[..., 0] + 0.7152 * rgb_buf[..., 1] + 0.0722 * rgb_buf[..., 2]
        lum_gamma = np.power(clamp(lum, 0.0, 1.0), 0.84)
        char_idx = np.clip((lum_gamma * (RAMP_LEN - 1)).astype(np.int32), 0, RAMP_LEN - 1)
        chars = ASCII_RAMP[char_idx]

        rgb_q = (np.clip(rgb_buf * 255.0, 0, 255).astype(np.uint8) >> 3) << 3
        return chars, rgb_q


# ---------------------------------------------------------------------------
# Tkinter Delta-Rendering Window
# ---------------------------------------------------------------------------

class AsciiBouquetApp:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("360° Cinematic ASCII Bouquet — Procedural 3D Python")
        self.root.configure(bg="#050508")
        self.root.resizable(False, False)

        self.font = (FONT_FAMILY, FONT_SIZE, "bold")
        self.cell_w = max(7, int(FONT_SIZE * 0.62))
        self.cell_h = max(13, int(FONT_SIZE * 1.18))

        self.canvas = tk.Canvas(
            self.root,
            width=GRID_COLS * self.cell_w,
            height=GRID_ROWS * self.cell_h,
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
            fg="#78829a",
            font=(FONT_FAMILY, 9),
            anchor="w",
            padx=8,
            pady=3,
        )
        self.hud_label.pack(fill="x")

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

        self.renderer = BouquetRenderer(GRID_COLS, GRID_ROWS, ss=SUPERSAMPLE)

        self.paused = False
        self.yaw = 0.0
        self.tilt = 0.30  # ~17 deg top-down viewing angle
        self.elapsed = 0.0
        self.last_tick = time.perf_counter()
        self.fps_ema = float(TARGET_FPS)

        self.root.bind("<Escape>", lambda e: self.root.destroy())
        self.root.bind("<q>", lambda e: self.root.destroy())
        self.root.bind("<Q>", lambda e: self.root.destroy())
        self.root.bind("<r>", lambda e: self.reset_view())
        self.root.bind("<R>", lambda e: self.reset_view())
        self.root.bind("<space>", lambda e: self.toggle_pause())
        self.root.bind("<h>", lambda e: self.toggle_hud())
        self.root.bind("<H>", lambda e: self.toggle_hud())
        self.root.bind("<Left>", lambda e: self.nudge_yaw(-0.15))
        self.root.bind("<Right>", lambda e: self.nudge_yaw(0.15))
        self.root.bind("<Up>", lambda e: self.nudge_tilt(0.06))
        self.root.bind("<Down>", lambda e: self.nudge_tilt(-0.06))

        self.root.after(10, self.loop)

    def _get_hex(self, r: int, g: int, b: int) -> str:
        key = (r, g, b)
        val = self.hex_cache.get(key)
        if val is None:
            val = f"#{r:02x}{g:02x}{b:02x}"
            self.hex_cache[key] = val
        return val

    def reset_view(self):
        self.yaw = 0.0
        self.tilt = 0.30
        self.elapsed = 0.0
        self.paused = False
        self.last_tick = time.perf_counter()

    def toggle_pause(self):
        self.paused = not self.paused
        self.last_tick = time.perf_counter()

    def nudge_yaw(self, delta: float):
        self.yaw = (self.yaw + delta) % (2.0 * math.pi)

    def nudge_tilt(self, delta: float):
        self.tilt = max(-0.45, min(0.85, self.tilt + delta))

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

        dt_clamped = min(dt, 0.1)
        self.elapsed += dt_clamped
        if not self.paused:
            # Smooth 360-degree rotation (~10 seconds per full turn)
            self.yaw = (self.yaw + dt_clamped * 0.62) % (2.0 * math.pi)

        u_b = min(1.0, self.elapsed / 4.2)
        build = u_b * u_b * (3.0 - 2.0 * u_b)
        chars, rgb_q = self.renderer.render_frame(self.yaw, self.tilt, self.elapsed, build=build)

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
            self.fps_ema = 0.9 * self.fps_ema + 0.1 * (1.0 / dt)

        deg = math.degrees(self.yaw) % 360.0
        if self.show_hud:
            state_tag = "PAUSED" if self.paused else f"{self.fps_ema:4.1f} FPS"
            self.hud_var.set(
                f" 360° Bouquet | Angle: {deg:5.1f}° | {state_tag}"
                f"   [Arrows: Orbit/Tilt | Space: Pause | R: Reset | H: HUD | Esc: Quit]"
            )

        frame_ms = int((time.perf_counter() - now) * 1000)
        delay = max(1, int(1000 / TARGET_FPS) - frame_ms)
        self.root.after(delay, self.loop)

    def run(self):
        self.root.mainloop()


if __name__ == "__main__":
    AsciiBouquetApp().run()

