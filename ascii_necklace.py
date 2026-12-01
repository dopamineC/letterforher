"""
3D ASCII Art: Curved Necklace Chain with a Sculpted 3D Heart Pendant
constructed from multilingual "I love you" phrases.
"""

from __future__ import annotations

import math
from pathlib import Path
import numpy as np

PHRASES = [
    "I love you",
    "Anh yêu em",
    "Je t'aime",
    "Te amo",
    "Ich liebe dich",
    "Ti amo",
    "愛してる",
    "사랑해",
    "我爱你",
    "Я тебя люблю",
    "Seni seviyorum",
    "Eu te amo",
]


def build_necklace_heart(cols: int = 104, rows: int = 50) -> str:
    grid = [[" " for _ in range(cols)] for _ in range(rows)]
    cx = cols // 2

    # 1. Curved 3D Necklace Chain (catenary sweeping from top corners to center bail at row 14)
    chain_links = "o0O*o0O~"
    for r in range(0, 14):
        t = r / 13.0
        half_span = 42.0 * ((1.0 - t) ** 0.72)
        for sgn in (-1.0, 1.0):
            c_f = cx + sgn * half_span
            c = int(round(c_f))
            if 1 <= c < cols - 1:
                ch = chain_links[(r + (0 if sgn < 0 else 2)) % len(chain_links)]
                grid[r][c] = ch
                c_next = c + (1 if sgn > 0 else -1)
                if 0 <= c_next < cols and r < 12:
                    grid[r][c_next] = "." if (r % 2 == 0) else ":"

    # 2. Ornate Bail / Clasp connecting chain smoothly to the heart cleft (rows 13..15)
    bail = [
        (13, cx - 2, "`.o.`"),
        (14, cx - 2, "( @ )"),
        (15, cx - 1, "\\|/"),
    ]
    for br, bc0, btxt in bail:
        for i, ch in enumerate(btxt):
            if 0 <= bc0 + i < cols:
                grid[br][bc0 + i] = ch

    # 3. Sculpted 3D Heart Pendant (rows 15..48) with tilted 3D perspective (yaw=14 deg)
    stream = " · ".join(PHRASES) + " · "
    slen = len(stream)
    cursor = 0

    cy_h = 30.5
    h_half = 15.0
    rx = 32.0
    yaw = math.radians(14.0)
    cyw, syw = math.cos(yaw), math.sin(yaw)

    # Light direction from upper-left-front for 3D sculpted shading
    lx, ly, lz = -0.48, 0.52, 0.70

    zbuf = np.full((rows, cols), -1e9, dtype=np.float32)

    def _vis_w(ch: str) -> int:
        return 2 if ord(ch) >= 0x2E80 else 1

    for r in range(15, 48):
        yh = (cy_h - r) / h_half + 0.24
        xs = np.linspace(-1.12, 1.12, 260, dtype=np.float32)
        dy = yh - 0.72 * np.sqrt(np.abs(xs))
        inside = (xs * xs + dy * dy) <= 0.94
        if not np.any(inside):
            continue

        padded = np.concatenate(([False], inside, [False]))
        starts = np.where(~padded[:-1] & padded[1:])[0]
        ends = np.where(padded[:-1] & ~padded[1:])[0] - 1

        for s_i, e_i in zip(starts, ends):
            x_run = xs[s_i : e_i + 1]
            if len(x_run) < 2:
                continue
            dy_run = yh - 0.72 * np.sqrt(np.abs(x_run))
            d2_run = np.clip((x_run * x_run + dy_run * dy_run) / 0.94, 0.0, 1.0)
            dome = np.sqrt(np.maximum(0.02, 1.0 - d2_run))

            X3 = x_run * rx
            Z3 = dome * 11.0

            nx = -x_run * 1.15
            ny = -dy_run * 1.15
            nz = dome * 1.25
            nn = np.sqrt(nx * nx + ny * ny + nz * nz) + 1e-6
            nx /= nn
            ny /= nn
            nz /= nn

            # Center the rotated cleft under cx
            sx = X3 * cyw + Z3 * syw + cx - 2.2 * syw
            sz = -X3 * syw + Z3 * cyw
            nx_r = nx * cyw + nz * syw
            nz_r = -nx * syw + nz * cyw

            x_edge = float(x_run[-1]) * rx
            z_edge_max = float(dome[-1]) * 11.0
            bevel_zs = np.linspace(-z_edge_max * 0.85, z_edge_max, 12, dtype=np.float32)
            bx = x_edge * cyw + bevel_zs * syw + cx - 2.2 * syw
            bz = -x_edge * syw + bevel_zs * cyw

            cols_front = np.rint(sx).astype(np.int32)
            row_chars: dict[int, tuple[float, str]] = {}

            # 3D bevel wall characters
            bevel_ramp = ".:;+=*#%@"
            for k_b, (b_col_f, b_z) in enumerate(zip(bx, bz)):
                bc = int(round(float(b_col_f)))
                if 1 <= bc < cols - 1 and b_z > zbuf[r, bc]:
                    b_shade = 0.22 + 0.55 * (k_b / max(1, len(bz) - 1))
                    b_ch = bevel_ramp[min(len(bevel_ramp) - 1, int(b_shade * (len(bevel_ramp) - 1)))]
                    row_chars[bc] = (float(b_z), b_ch)

            # Multilingual phrases along the front sculpted surface (tracking CJK 2-col width!)
            max_front_c = int(cols_front[-1]) if len(cols_front) else 0
            next_free_c = -999
            phrase_offset = cursor
            for k in range(len(cols_front)):
                cf = int(cols_front[k])
                if cf < next_free_c or not (1 <= cf < cols - 1):
                    continue
                ndotl = float(nx_r[k] * lx + ny[k] * ly + nz_r[k] * lz)
                edge_dist = float(d2_run[k])
                depth_val = float(sz[k])

                if edge_dist > 0.90:
                    rim_ch = "#" if ndotl > 0.25 else ("*" if ndotl > -0.1 else ":")
                    if depth_val > row_chars.get(cf, (-1e9, " "))[0]:
                        row_chars[cf] = (depth_val, rim_ch)
                    next_free_c = cf + 1
                else:
                    ch = stream[phrase_offset % slen]
                    vw = _vis_w(ch)
                    if vw == 2 and cf + 1 > max_front_c:
                        ch = "·"
                        vw = 1
                    else:
                        phrase_offset += 1
                    if ch == " " and ndotl < -0.15:
                        ch = "·"
                    if depth_val >= row_chars.get(cf, (-1e9, " "))[0]:
                        row_chars[cf] = (depth_val, ch)
                        if vw == 2:
                            row_chars[cf + 1] = (depth_val, "")
                    next_free_c = cf + vw

            cursor = (phrase_offset + 5) % slen

            for cf, (dz, ch) in row_chars.items():
                if dz > zbuf[r, cf]:
                    zbuf[r, cf] = dz
                    grid[r][cf] = ch

    return "\n".join("".join(row).rstrip() for row in grid)


def main():
    art = build_necklace_heart()
    out_path = Path(__file__).resolve().parent / "necklace_heart.txt"
    out_path.write_text(art + "\n", encoding="utf-8")
    print(art)


if __name__ == "__main__":
    main()
