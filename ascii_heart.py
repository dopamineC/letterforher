"""
Standalone Cinematic 3D Multilingual ASCII Heart Scene
Choreography:
  1. Languages appear one by one across the starry sky — starting slow
     ("I love you" first), then accelerating faster and faster until all
     languages are visible.
  2. All languages converge together into a single glowing point at the center.
  3. From that convergence flash, the 3D raymarched heart blooms with its
     rose-pink outer halo and lub-dub heartbeat.

Controls:
  Space / P - Pause / Resume
  R         - Replay animation from start
  H         - Toggle HUD
  Esc / Q   - Quit
"""

from __future__ import annotations

import math
import os
import time
import tkinter as tk
import numpy as np

from ascii_bouquet import (
    ASCII_RAMP,
    FONT_FAMILY,
    FONT_SIZE,
    GRID_COLS,
    GRID_ROWS,
    RAMP_LEN,
    SUPERSAMPLE,
    TARGET_FPS,
    clamp,
    fast_bloom,
)


def smoothstep(edge0: float, edge1: float, x: float) -> float:
    t = max(0.0, min(1.0, (x - edge0) / (edge1 - edge0 + 1e-8)))
    return t * t * (3.0 - 2.0 * t)


def ease_out_cubic(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return 1.0 - (1.0 - t) ** 3


def ease_in_out_cubic(t: float) -> float:
    t = max(0.0, min(1.0, t))
    if t < 0.5:
        return 4.0 * t * t * t
    return 1.0 - ((-2.0 * t + 2.0) ** 3) / 2.0


def rgb_to_ascii(rgb_ss: np.ndarray, cols: int, rows: int, ss: int) -> tuple[np.ndarray, np.ndarray]:
    if ss > 1:
        rgb = rgb_ss.reshape(rows, ss, cols, ss, 3).mean(axis=(1, 3))
    else:
        rgb = rgb_ss

    lum = 0.2126 * rgb[..., 0] + 0.7152 * rgb[..., 1] + 0.0722 * rgb[..., 2]
    lum_gamma = np.power(clamp(lum, 0.0, 1.0), 0.84)
    char_idx = np.clip((lum_gamma * (RAMP_LEN - 1)).astype(np.int32), 0, RAMP_LEN - 1)
    chars = ASCII_RAMP[char_idx]
    rgb_q = (np.clip(rgb * 255.0, 0, 255).astype(np.uint8) >> 3) << 3
    return chars, rgb_q


def overlay_text(
    chars: np.ndarray,
    rgb_q: np.ndarray,
    row: int,
    col_start: int,
    text: str,
    color: tuple[int, int, int],
    alpha: float,
):
    rows, cols = chars.shape
    if not (0 <= row < rows) or alpha <= 0.03:
        return
    a = min(1.0, max(0.0, alpha))
    for i, ch in enumerate(text):
        c = col_start + i
        if 0 <= c < cols and ch != " ":
            chars[row, c] = ch
            rgb_q[row, c, 0] = min(255, int(color[0] * a))
            rgb_q[row, c, 1] = min(255, int(color[1] * a))
            rgb_q[row, c, 2] = min(255, int(color[2] * a))


ALL_PHRASES = [
    "I love you",
    "Anh yêu em",
    "Je t'aime",
    "Te amo",
    "사랑해",
    "Ich liebe dich",
    "愛してる",
    "Ti amo",
    "我爱你",
    "Eu te amo",
    "Mahal kita",
    "Ik hou van jou",
    "Seni seviyorum",
    "Te iubesc",
    "Szeretlek",
    "Volim te",
    "Jeg elsker deg",
    "Nakupenda",
    "T'estimo",
    "Σ'αγαπώ",
    "Aku cinta kamu",
    "Aloha au",
    "Ngiyakuthanda",
    "Kuv hlub koj",
    "Я тебя люблю",
    "أحبك",
    "Kocham cię",
    "Miluji tě",
    "Jag älskar dig",
    "Minä rakastan sinua",
    "Ma armastan sind",
    "Rwy'n dy garu di",
    "Tá grá agam duit",
    "Ke a go rata",
    "Bong srolanh oun",
    "Ég elska þig",
    "Ek het jou lief",
    "Jeg elsker dig",
    "Я тебе кохаю",
    "Te quiero",
    "אני אוהב אותך",
    "Mi amas vin",
    "Amo-te",
    "Alofa atu",
    "Chit pa de",
    "Khos hak chao",
    "Saya cinta padamu",
    "Aroha ahau ki a koe",
    "S'agapo",
    "Forever",
]

# Timeline constants (seconds)
T_REVEAL_START = 0.40
T_SECOND_START = 1.35     # Solo spotlight for "I love you" before others begin
T_REVEAL_END = 8.60       # All 50 languages visible by 8.60s (slow start -> rapid finish)
T_CONVERGE_START = 9.25   # Brief hold, then all fly into center
T_CONVERGE_END = 10.70    # All arrive at center
T_HEART_BLOOM = 10.45     # 3D heart blooms out of the convergence flash


def _taubin_heart_f(x: np.ndarray, y: np.ndarray, z: np.ndarray) -> np.ndarray:
    """Taubin 3D heart implicit surface: f <= 0 is inside. (y = up, z = depth)."""
    a = x * x + 2.25 * z * z + y * y - 1.0
    y3 = y * y * y
    return (a * a * a) - (x * x) * y3 - 0.1125 * (z * z) * y3


def _taubin_heart_grad(x: np.ndarray, y: np.ndarray, z: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Exact analytical gradient of Taubin 3D heart for smooth normals."""
    a = x * x + 2.25 * z * z + y * y - 1.0
    a2 = a * a
    y2 = y * y
    y3 = y2 * y
    df_dx = 6.0 * a2 * x - 2.0 * x * y3
    df_dy = 6.0 * a2 * y - 3.0 * (x * x) * y2 - 0.3375 * (z * z) * y2
    df_dz = 13.5 * a2 * z - 0.225 * z * y3
    return df_dx, df_dy, df_dz


class HeartSceneRenderer:
    """Accelerating multilingual reveal -> converge to center -> 3D Heart."""

    def __init__(self, cols: int = GRID_COLS, rows: int = GRID_ROWS, ss: int = SUPERSAMPLE):
        self.cols = cols
        self.rows = rows
        self.ss = ss
        self.w = cols * ss
        self.h = rows * ss

        char_aspect = 0.52
        self.aspect = (self.cols * char_aspect) / self.rows

        yy, xx = np.mgrid[0:self.h, 0:self.w].astype(np.float32)
        self.u = ((xx + 0.5) / self.w * 2.0 - 1.0) * self.aspect
        self.v = -((yy + 0.5) / self.h * 2.0 - 1.0)
        r2 = (self.u / self.aspect) ** 2 + self.v ** 2
        self.vignette = np.clip(1.0 - 0.34 * r2, 0.25, 1.0).astype(np.float32)

        # Camera ray directions (perspective)
        self.cam_dist = 3.15
        self.focal = 2.05
        dx = self.u / self.focal
        dy = self.v / self.focal
        dz = np.full_like(dx, -1.0)
        inv_len = 1.0 / np.sqrt(dx * dx + dy * dy + dz * dz)
        self.rd_x = dx * inv_len
        self.rd_y = dy * inv_len
        self.rd_z = dz * inv_len

        # Background twinkling stars
        rng = np.random.default_rng(2026)
        n_stars = 110
        self.star_u = rng.uniform(-self.aspect * 0.96, self.aspect * 0.96, n_stars)
        self.star_v = rng.uniform(-0.95, 0.95, n_stars)
        self.star_phase = rng.uniform(0.0, 2.0 * math.pi, n_stars)
        self.star_speed = rng.uniform(1.2, 3.0, n_stars)
        self.star_px = np.clip((((self.star_u / self.aspect) + 1.0) * 0.5 * self.w).astype(np.int32), 0, self.w - 1)
        self.star_py = np.clip(((-self.star_v + 1.0) * 0.5 * self.h).astype(np.int32), 0, self.h - 1)

        self.center_row = self.rows // 2
        self.center_col = self.cols // 2
        self._init_phrase_slots(rng)

    def _init_phrase_slots(self, rng: np.random.Generator):
        """Place all 50 languages cleanly inside TV screen bounds without overlap."""
        n = len(ALL_PHRASES)
        slots = []
        occupied = []

        p0 = ALL_PHRASES[0]
        c0_start = self.center_col - len(p0) // 2
        occupied.append((self.center_row, c0_start - 4, c0_start + len(p0) + 4))
        slots.append((float(self.center_row), float(self.center_col), p0, T_REVEAL_START, (255, 240, 248)))

        cand_rows = [4, 7, 10, 13, 16, 19, 22, 25, 28, 31, 34, 37, 40]
        cand_points = []
        for idx_r, rr in enumerate(cand_rows):
            offset = 18 if (idx_r % 2 == 0) else 26
            for cc in range(offset, self.cols - 16, 18):
                cand_points.append((rr, cc))
        rng.shuffle(cand_points)

        for i in range(1, n):
            label = ALL_PHRASES[i]
            half_w = len(label) // 2 + 2

            chosen_rc = None
            for rr, cc in cand_points:
                c_left = cc - half_w
                c_right = cc + half_w
                if c_left < 8 or c_right >= self.cols - 9:
                    continue
                if all(abs(orow - rr) > 1 or c_right < oc0 or c_left > oc1 for orow, oc0, oc1 in occupied):
                    chosen_rc = (rr, cc)
                    occupied.append((rr, c_left, c_right))
                    break

            if chosen_rc is None:
                for rr in range(4, self.rows - 4, 2):
                    for cc in range(16, self.cols - 16, 6):
                        c_left, c_right = cc - half_w, cc + half_w
                        if c_left < 8 or c_right >= self.cols - 9:
                            continue
                        if all(orow != rr or c_right < oc0 or c_left > oc1 for orow, oc0, oc1 in occupied):
                            chosen_rc = (rr, cc)
                            occupied.append((rr, c_left, c_right))
                            break
                    if chosen_rc is not None:
                        break

            rr, cc = chosen_rc
            u = (i - 1) / max(1, n - 2)
            t_app = T_SECOND_START + (T_REVEAL_END - T_SECOND_START) * (1.0 - (1.0 - u) ** 3.2)

            tint = rng.choice(3)
            if tint == 0:
                col = (242, 178, 212)
            elif tint == 1:
                col = (205, 198, 245)
            else:
                col = (255, 200, 224)
            slots.append((float(rr), float(cc), label, t_app, col))

        self.phrase_slots = slots

    def _heartbeat_pulse(self, t: float) -> float:
        """Realistic double-peak lub-dub heartbeat in [0, 1]."""
        cycle = (t * 0.85) % 1.0
        lub = math.exp(-((cycle - 0.10) / 0.055) ** 2)
        dub = 0.72 * math.exp(-((cycle - 0.26) / 0.060) ** 2)
        return max(lub, dub)

    def _draw_bg_stars(self, buf: np.ndarray, t: float, intensity: float = 0.45):
        if intensity <= 0.01:
            return
        tw = np.maximum(0.0, 0.45 + 0.55 * np.sin(t * self.star_speed + self.star_phase))
        br = (tw ** 1.6) * intensity
        buf[self.star_py, self.star_px, 0] += br * 0.72
        buf[self.star_py, self.star_px, 1] += br * 0.80
        buf[self.star_py, self.star_px, 2] += br * 1.00

    def _render_3d_heart(
        self,
        local_t: float,
        pulse: float,
    ) -> np.ndarray:
        """Raymarch cinematic 3D Taubin heart + 3D tilted orbital heart ring with proper depth occlusion."""
        buf = np.zeros((self.h, self.w, 3), dtype=np.float32)

        flash_env = smoothstep(T_CONVERGE_END - 0.55, T_CONVERGE_END, local_t) * (
            1.0 - smoothstep(T_CONVERGE_END, T_CONVERGE_END + 0.90, local_t)
        )
        if flash_env > 0.01:
            r_center = np.sqrt(self.u * self.u + self.v * self.v)
            flash_glow = np.exp(-((r_center / (0.28 + 0.35 * flash_env)) ** 1.6)) * flash_env * 0.85
            buf[..., 0] += flash_glow * 1.00
            buf[..., 1] += flash_glow * 0.44
            buf[..., 2] += flash_glow * 0.74

        intro_scale = ease_out_cubic(min(1.0, max(0.0, (local_t - T_HEART_BLOOM) / 1.35)))
        if intro_scale <= 0.02:
            return buf

        t_heart = local_t - T_HEART_BLOOM
        yaw = t_heart * 1.15
        pitch = 0.14 * math.cos(t_heart * 0.65) - 0.04
        scale = (0.86 + 0.065 * pulse) * intro_scale

        cy, sy = math.cos(yaw), math.sin(yaw)
        cp, sp = math.cos(pitch), math.sin(pitch)

        ro_x0, ro_y0, ro_z0 = 0.0, -0.05, self.cam_dist
        ro_x1 = ro_x0 * cy - ro_z0 * sy
        ro_y1 = ro_y0
        ro_z1 = ro_x0 * sy + ro_z0 * cy

        ro_lx = ro_x1 / scale
        ro_ly = (ro_y1 * cp + ro_z1 * sp) / scale
        ro_lz = (-ro_y1 * sp + ro_z1 * cp) / scale

        rd_x1 = self.rd_x * cy - self.rd_z * sy
        rd_y1 = self.rd_y
        rd_z1 = self.rd_x * sy + self.rd_z * cy

        rd_lx = rd_x1 / scale
        rd_ly = (rd_y1 * cp + rd_z1 * sp) / scale
        rd_lz = (-rd_y1 * sp + rd_z1 * cp) / scale

        rd_len = np.sqrt(rd_lx * rd_lx + rd_ly * rd_ly + rd_lz * rd_lz)
        rd_lx /= rd_len
        rd_ly /= rd_len
        rd_lz /= rd_len

        R_bound = 1.42
        b = ro_lx * rd_lx + ro_ly * rd_ly + ro_lz * rd_lz
        c = ro_lx * ro_lx + ro_ly * ro_ly + ro_lz * ro_lz - R_bound * R_bound
        disc = b * b - c

        closest_d2 = np.maximum(0.0, (ro_lx * ro_lx + ro_ly * ro_ly + ro_lz * ro_lz) - b * b)
        closest_d = np.sqrt(closest_d2)
        halo_fade = smoothstep(T_HEART_BLOOM + 0.10, T_HEART_BLOOM + 1.15, local_t)
        halo = np.exp(-((np.maximum(0.0, closest_d - 0.85) / 0.50) ** 1.45)) * halo_fade * (0.42 + 0.25 * pulse)
        buf[..., 0] += halo * 1.00
        buf[..., 1] += halo * 0.28
        buf[..., 2] += halo * 0.62

        # Track heart hit depth for 3D orbital ring occlusion
        heart_depth = np.full((self.h, self.w), 1e9, dtype=np.float32)

        mask = disc > 0.0
        if np.any(mask):
            sqrt_disc = np.sqrt(disc[mask])
            t_near = np.maximum(0.01, -b[mask] - sqrt_disc)
            t_far = -b[mask] + sqrt_disc

            dx_m, dy_m, dz_m = rd_lx[mask], rd_ly[mask], rd_lz[mask]
            n_steps = 26
            frac = np.linspace(0.0, 1.0, n_steps, dtype=np.float32)[None, :]
            ts = t_near[:, None] + (t_far - t_near)[:, None] * frac
            px = ro_lx + dx_m[:, None] * ts
            py = ro_ly + dy_m[:, None] * ts
            pz = ro_lz + dz_m[:, None] * ts

            vals = _taubin_heart_f(px, py, pz)
            inside = vals <= 0.0
            any_hit = np.any(inside, axis=1)
            if np.any(any_hit):
                first_idx = np.argmax(inside[any_hit], axis=1)
                dx_h, dy_h, dz_h = dx_m[any_hit], dy_m[any_hit], dz_m[any_hit]
                ts_h = ts[any_hit]

                row_ar = np.arange(len(first_idx))
                t_hi = ts_h[row_ar, first_idx]
                t_lo = ts_h[row_ar, np.maximum(0, first_idx - 1)]

                for _ in range(5):
                    t_mid = 0.5 * (t_lo + t_hi)
                    hit_mid = _taubin_heart_f(ro_lx + dx_h * t_mid, ro_ly + dy_h * t_mid, ro_lz + dz_h * t_mid) <= 0.0
                    t_hi = np.where(hit_mid, t_mid, t_hi)
                    t_lo = np.where(hit_mid, t_lo, t_mid)

                t_hit = 0.5 * (t_lo + t_hi)
                hx, hy, hz = ro_lx + dx_h * t_hit, ro_ly + dy_h * t_hit, ro_lz + dz_h * t_hit
                gx, gy, gz = _taubin_heart_grad(hx, hy, hz)
                gn = np.sqrt(gx * gx + gy * gy + gz * gz) + 1e-6
                nx, ny, nz = gx / gn, gy / gn, gz / gn
                vx, vy, vz = -dx_h, -dy_h, -dz_h

                ndotv = np.maximum(0.0, nx * vx + ny * vy + nz * vz)
                # Camera-relative key light so both front & back stay bright during full 360° spin
                kl_x = vx * 0.85 - 0.35 * vz
                kl_y = vy * 0.85 + 0.45
                kl_z = vz * 0.85 + 0.35 * vx
                kln = np.sqrt(kl_x * kl_x + kl_y * kl_y + kl_z * kl_z) + 1e-6
                diff1 = np.maximum(0.0, (nx * kl_x + ny * kl_y + nz * kl_z) / kln)
                diff2 = np.maximum(0.0, ndotv)

                hvx, hvy, hvz = kl_x / kln + vx, kl_y / kln + vy, kl_z / kln + vz
                hvn = np.sqrt(hvx * hvx + hvy * hvy + hvz * hvz) + 1e-6
                spec = np.maximum(0.0, (nx * hvx + ny * hvy + nz * hvz) / hvn) ** 22.0
                fresnel = np.maximum(0.0, 1.0 - ndotv) ** 2.3

                col_r = 0.56 + 0.48 * diff1 + 0.22 * diff2 + 0.65 * spec + 0.92 * fresnel + 0.20 * pulse * (0.4 + 0.6 * fresnel)
                col_g = 0.14 + 0.22 * diff1 + 0.12 * diff2 + 0.52 * spec + 0.34 * fresnel + 0.07 * pulse
                col_b = 0.32 + 0.34 * diff1 + 0.20 * diff2 + 0.60 * spec + 0.66 * fresnel + 0.14 * pulse

                hit_ys, hit_xs = np.where(mask)
                hit_ys, hit_xs = hit_ys[any_hit], hit_xs[any_hit]
                buf[hit_ys, hit_xs, 0] = col_r
                buf[hit_ys, hit_xs, 1] = col_g
                buf[hit_ys, hit_xs, 2] = col_b
                heart_depth[hit_ys, hit_xs] = t_hit * scale

        # 3D Tilted Orbital Ring ("vòng trái tim 3D") wrapping in front & behind the heart
        ring_alpha = smoothstep(T_HEART_BLOOM + 0.25, T_HEART_BLOOM + 1.25, local_t)
        if ring_alpha > 0.02:
            n_ring = 220
            ang = np.linspace(0.0, 2.0 * math.pi, n_ring, endpoint=False, dtype=np.float32) + t_heart * 0.85
            r_maj = 1.38 * intro_scale * (1.0 + 0.03 * pulse)
            rx_0 = r_maj * np.cos(ang)
            ry_0 = np.zeros_like(ang)
            rz_0 = r_maj * np.sin(ang)

            # Tilt ring diagonally in 3D (roll 26 deg, pitch 20 deg)
            roll, rp = 0.46, 0.34
            cr, sr = math.cos(roll), math.sin(roll)
            cp_r, sp_r = math.cos(rp), math.sin(rp)

            rx1 = rx_0 * cr - ry_0 * sr
            ry1 = rx_0 * sr + ry_0 * cr
            rz1 = rz_0

            rx2 = rx1
            ry2 = ry1 * cp_r - rz1 * sp_r - 0.05
            rz2 = ry1 * sp_r + rz1 * cp_r

            # Project 3D ring points to screen (u, v) and depth
            z_cam = self.cam_dist - rz2
            u_proj = (rx2 * self.focal) / np.maximum(0.5, z_cam)
            v_proj = (ry2 * self.focal) / np.maximum(0.5, z_cam)
            px_r = np.rint(((u_proj / self.aspect) + 1.0) * 0.5 * self.w).astype(np.int32)
            py_r = np.rint(((-v_proj) + 1.0) * 0.5 * self.h).astype(np.int32)

            # Travelling bright light pulses along the ring
            spark = 0.65 + 0.35 * np.sin(ang * 3.0 - t_heart * 4.5)
            for idx_p in range(n_ring):
                cx_p, cy_p = int(px_r[idx_p]), int(py_r[idx_p])
                if not (2 <= cx_p < self.w - 2 and 2 <= cy_p < self.h - 2):
                    continue
                d_pt = float(z_cam[idx_p])
                # Occlude cleanly behind the 3D heart where d_pt > heart_depth
                if d_pt > float(heart_depth[cy_p, cx_p]) + 0.08:
                    continue
                br = float(spark[idx_p]) * ring_alpha * 1.45
                # Draw soft 3x3 glowing bead in supersampled buffer
                for dy_b in (-1, 0, 1):
                    for dx_b in (-1, 0, 1):
                        w_b = 1.0 if (dx_b == 0 and dy_b == 0) else 0.45
                        buf[cy_p + dy_b, cx_p + dx_b, 0] += br * w_b * 0.95
                        buf[cy_p + dy_b, cx_p + dx_b, 1] += br * w_b * 0.68
                        buf[cy_p + dy_b, cx_p + dx_b, 2] += br * w_b * 0.92

        return buf

    def _render_languages(
        self,
        chars: np.ndarray,
        rgb_q: np.ndarray,
        local_t: float,
        instant_hero: bool = False,
        fade_out: float = 1.0,
    ):
        """Render all 50 languages: slow-to-fast reveal, then all fly into the center."""
        if local_t >= T_CONVERGE_END + 0.05 or fade_out <= 0.02:
            return

        conv_raw = max(0.0, min(1.0, (local_t - T_CONVERGE_START) / (T_CONVERGE_END - T_CONVERGE_START)))
        conv_p = ease_in_out_cubic(conv_raw)
        fade_at_center = (1.0 - smoothstep(0.80, 1.0, conv_raw)) * fade_out

        for idx_slot, (r0, c0_center, label, t_app, col) in enumerate(self.phrase_slots):
            if idx_slot == 0 and instant_hero:
                fade_in = 1.0
            else:
                if local_t < t_app:
                    continue
                fade_in = smoothstep(t_app, t_app + 0.22, local_t)

            alpha = fade_in * fade_at_center
            if alpha <= 0.03:
                continue

            pop = 0.0 if (idx_slot == 0 and instant_hero) else math.exp(-((local_t - t_app) / 0.22) ** 2) * 0.25
            cur_r = int(round(r0 + (self.center_row - r0) * conv_p))
            cur_c_center = c0_center + (self.center_col - c0_center) * conv_p
            cur_c0 = int(round(cur_c_center - len(label) * 0.5))

            r_col = min(255, int(col[0] * (1.0 + pop + 0.2 * conv_p)))
            g_col = min(255, int(col[1] * (1.0 + pop + 0.1 * conv_p)))
            b_col = min(255, int(col[2] * (1.0 + pop + 0.15 * conv_p)))
            overlay_text(chars, rgb_q, cur_r, cur_c0, label, (r_col, g_col, b_col), alpha)

    def render_ss_rgb(self, local_t: float, fade_out: float = 1.0) -> np.ndarray:
        """Render supersampled RGB buffer (stars + convergence flash + 3D heart + bright halo)."""
        pulse = self._heartbeat_pulse(local_t)
        buf = self._render_3d_heart(local_t, pulse) * fade_out

        star_buf = np.zeros_like(buf)
        self._draw_bg_stars(star_buf, local_t, intensity=0.52 * fade_out)
        heart_lum = buf[..., 0] + buf[..., 1] + buf[..., 2]
        return buf + star_buf * (heart_lum < 0.08)[..., None]

    def render_frame(
        self,
        local_t: float,
        instant_hero: bool = False,
        fade_out: float = 1.0,
    ) -> tuple[np.ndarray, np.ndarray]:
        buf = self.render_ss_rgb(local_t, fade_out=fade_out)
        buf = fast_bloom(buf, threshold=0.52, intensity=0.38) * self.vignette[..., None]
        chars, rgb_q = rgb_to_ascii(clamp(buf, 0.0, 1.0), self.cols, self.rows, self.ss)
        self._render_languages(chars, rgb_q, local_t, instant_hero=instant_hero, fade_out=fade_out)
        return chars, rgb_q


class HeartApp:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Multilingual ASCII Heart ♥")
        self.root.configure(bg="#050508")
        self.root.resizable(False, False)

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

        self._init_fast_blitter()
        self.renderer = HeartSceneRenderer()
        self.paused = False
        self.elapsed = 0.0
        self.last_tick = time.perf_counter()
        self.fps_ema = float(TARGET_FPS)

        self.root.bind("<Escape>", lambda e: self.root.destroy())
        self.root.bind("<q>", lambda e: self.root.destroy())
        self.root.bind("<Q>", lambda e: self.root.destroy())
        self.root.bind("<r>", lambda e: self.restart())
        self.root.bind("<R>", lambda e: self.restart())
        self.root.bind("<space>", lambda e: self.toggle_pause())
        self.root.bind("<p>", lambda e: self.toggle_pause())
        self.root.bind("<P>", lambda e: self.toggle_pause())
        self.root.bind("<h>", lambda e: self.toggle_hud())
        self.root.bind("<H>", lambda e: self.toggle_hud())

        self.root.after(10, self.loop)

    def _init_fast_blitter(self):
        from PIL import Image, ImageDraw, ImageFont, ImageTk

        font = None
        for fp in (
            r"C:\Windows\Fonts\consolab.ttf",
            r"C:\Windows\Fonts\consola.ttf",
            r"C:\Windows\Fonts\lucon.ttf",
        ):
            if os.path.exists(fp):
                try:
                    font = ImageFont.truetype(fp, FONT_SIZE)
                    break
                except OSError:
                    pass
        if font is None:
            font = ImageFont.load_default()

        cw, ch = self.cell_w, self.cell_h
        atlas = np.zeros((256, ch, cw, 1), dtype=np.uint16)
        for code in range(33, 127):
            im = Image.new("L", (cw, ch), 0)
            ImageDraw.Draw(im).text((0, 0), chr(code), fill=255, font=font)
            arr = np.array(im, dtype=np.uint16)
            atlas[code, ..., 0] = arr + (arr >> 7)

        self._pil_Image = Image
        self._pil_Draw = ImageDraw
        self._pil_font = font
        self._atlas = atlas
        self._extra_glyphs: dict[str, np.ndarray] = {}
        self._bg_u16 = np.array([5, 5, 8], dtype=np.uint16)
        self._img_w = GRID_COLS * cw
        self._img_h = GRID_ROWS * ch
        self._photo = ImageTk.PhotoImage(Image.new("RGB", (self._img_w, self._img_h), (5, 5, 8)))
        self.canvas.create_image(0, 0, anchor="nw", image=self._photo)

    def _blit_fast(self, chars: np.ndarray, rgb_q: np.ndarray):
        codes_raw = chars.view(np.uint32)
        codes = np.where(codes_raw < 256, codes_raw, 32)
        masks = self._atlas[codes]

        if np.any(codes_raw >= 256):
            masks = masks.copy()
            uy, ux = np.where(codes_raw >= 256)
            for r, c in zip(uy.tolist(), ux.tolist()):
                ch_s = str(chars[r, c])
                g = self._extra_glyphs.get(ch_s)
                if g is None:
                    im = self._pil_Image.new("L", (self.cell_w, self.cell_h), 0)
                    self._pil_Draw.Draw(im).text((0, 0), ch_s, fill=255, font=self._pil_font)
                    arr = np.array(im, dtype=np.uint16)
                    g = (arr + (arr >> 7))[..., None]
                    self._extra_glyphs[ch_s] = g
                masks[r, c] = g

        cols_u16 = rgb_q.astype(np.uint16)[:, :, None, None, :]
        blended = ((cols_u16 * masks + self._bg_u16 * (256 - masks)) >> 8).astype(np.uint8)
        frame = blended.transpose(0, 2, 1, 3, 4).reshape(self._img_h, self._img_w, 3)
        self._photo.paste(self._pil_Image.fromarray(frame))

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
        dt = min(0.1, max(0.0, now - self.last_tick))
        self.last_tick = now

        if not self.paused:
            self.elapsed += dt

        chars, rgb_q = self.renderer.render_frame(self.elapsed)
        self._blit_fast(chars, rgb_q)

        if self.show_hud:
            if dt > 0:
                self.fps_ema = 0.9 * self.fps_ema + 0.1 * (1.0 / dt)
            state = "PAUSED" if self.paused else "PLAY"
            self.hud_var.set(
                f"Multilingual Heart ♥  |  {state}  t={self.elapsed:4.1f}s  |  "
                f"Space: Pause  R: Replay  H: HUD  Esc: Quit  |  {self.fps_ema:4.1f} FPS"
            )

        frame_ms = int(1000 / TARGET_FPS)
        self.root.after(max(1, frame_ms - int((time.perf_counter() - now) * 1000)), self.loop)

    def run(self):
        self.root.mainloop()


if __name__ == "__main__":
    HeartApp().run()
