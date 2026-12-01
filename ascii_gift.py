"""
Cinematic ASCII Gift Experience (Intro -> 360° Bouquet -> Opening Envelope -> Letter)
Built on Python, NumPy, and Tkinter (No external images).

Edit the GIFT_CONFIG section below to customize the intro title and your personal letter!

Controls:
  Space         - Pause / Resume
  Enter / Right - Skip to next act
  R             - Replay from the beginning
  H             - Toggle minimal HUD
  Esc / Q       - Quit
"""

from __future__ import annotations

import math
import time
import tkinter as tk
import numpy as np

from ascii_eye import AnimState, ProceduralRenderer
from ascii_heart import HeartSceneRenderer
from ascii_bouquet import (
    ASCII_RAMP,
    BouquetRenderer,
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


# ===========================================================================
# CUSTOMIZE YOUR GIFT MESSAGE HERE (Chỉnh sửa lời chúc & bức thư tại đây)
# ===========================================================================

INTRO_SUBTITLE = "Một món quà nhỏ dành riêng cho bạn..."

LETTER_HEADER = "Bạn nhỏ ơi,"
LETTER_LINES = [
    "",
    "Tớ biết cậu đã cố gắng rất nhiều, đã một mình vượt qua không ít chuyện.",
    "Tớ cũng biết cậu có những tâm sự riêng, những điều đôi khi chẳng",
    "dễ dàng gì để chia sẻ với người khác.",
    "",
    "Có thể tớ chẳng thể hiểu hết những gì cậu đang nghĩ hay những chuyện",
    "cậu đã trải qua. Nhưng cậu ơi, tớ chỉ muốn nói với cậu rằng: cậu đã",
    "làm tốt lắm rồi, cậu giỏi lắm.",
    "",
    "Vậy nên, bạn nhỏ của tớ hãy cười nhiều lên nha.",
]
LETTER_LINES_P2 = [
    "Tớ mong cậu sẽ luôn có những ngày thật bình yên, có thể thoải mái làm",
    "những điều mình thích và tận hưởng những niềm vui nhỏ bé trong cuộc sống.",
    "Mong rằng những điều cậu đang cố gắng và mong muốn sẽ dần trở thành",
    "hiện thực, những muộn phiền cũng sẽ vơi đi để cậu có thể nhẹ lòng hơn.",
    "Tớ mong cậu sẽ luôn gặp được những điều tốt đẹp, được yêu thương và",
    "trân trọng thật nhiều.",
    "",
    "Hmmm, có một điều mà đôi khi tớ vẫn nghĩ đến, đó là cậu đã luôn dành",
    "thời gian lắng nghe những muộn phiền của tớ. Tớ không biết mình đã",
    "thể hiện sự trân trọng ấy đủ nhiều chưa, nhưng tớ thực sự quý cậu và",
    "biết ơn vì đã có cậu trong khoảng thời gian vừa qua.",
]
LETTER_LINES_P3 = [
    "Tớ biết ơn những sự quan tâm ấy nhiều lắm á. Đôi khi tớ chỉ mong cậu",
    "cũng sẽ nhận được những điều dịu dàng như cách cậu đã dành cho những",
    "người xung quanh. Mong rằng khi mệt mỏi, cậu cũng sẽ có một người",
    "sẵn sàng lắng nghe, để cậu không phải giữ mọi chuyện trong lòng một mình.",
    "",
    "Và cuối cùng, tớ muốn cảm ơn cậu vì đã ghé thăm thế giới của tớ,",
    "dù cho nó không có được sắc màu cho lắm hihi.",
    "",
    "Yêu.",
]
LETTER_LINES_P4 = [
    "Nếu cậu đã đọc đến đây rồi thì tớ mong cậu sẽ giữ lại những lời chúc",
    "vừa rồi nhé. Còn những dòng tiếp theo tớ sẽ nói những câu chuyện khác,",
    "một vài điều tớ muốn chia sẻ với cậu nhưng tớ vẫn chẳng biết bắt đầu",
    "từ đâu. Tớ xin lỗi vì đã mượn món quà này để gửi những tâm sự ấy",
    "đến cậu nha.",
    "",
    "Cậu không nhất thiết phải đọc tiếp đâu. Nếu hôm nay cậu chưa muốn đọc",
    "thì tớ sẽ gửi lại mail cho cậu sau nhé. ( ◜‿◝ )♡",
]
LETTER2_PAGES = [
    [
        "Gửi em,",
        "",
        "Anh đã tự ti về bản thân mình rất nhiều. Anh không thích ngoại hình của mình,",
        "cũng chẳng cảm thấy tính cách mình có điều gì đáng yêu. Đôi khi anh còn nghĩ rằng,",
        "nếu là một người khác, có lẽ anh cũng chẳng muốn ở bên một người như mình.",
        "Anh cứ mãi nhìn vào những điều mình chưa tốt, những thiếu sót mà bản thân vẫn",
        "chưa thể chấp nhận được.",
    ],
    [
        "Có lẽ những điều ấy, cùng với những chuyện đã qua, vẫn âm thầm ảnh hưởng đến",
        "cách anh yêu một người. Những bất an, lo âu và cả sự ghen tuông trong anh vẫn",
        "còn đó. Đôi khi chúng khiến anh trở nên đa nghi, nhạy cảm với những thay đổi",
        "nhỏ, và có lúc anh lại chọn cách lạnh nhạt với chính người mà mình luôn yêu thương.",
        "",
        "Về chuyện Liên Quân hôm trước, anh nghĩ mình vẫn nên nói rõ lý do đằng sau",
        "quyết định ấy, thay vì cứ để em phải tự hỏi tại sao anh lại làm như vậy.",
    ],
    [
        "Phải thú thật thì anh là một người khá ích kỷ. Mỗi khi vào lịch sử đấu và thấy",
        "em chơi cùng những người khác, anh lại cảm thấy khó chịu. Anh biết em cũng có",
        "những người bạn và những niềm vui riêng của mình, nhưng anh vẫn không thể tránh",
        "khỏi những cảm giác buồn bã và ghen tuông trong lòng. Có những lúc anh còn ngại",
        "vào game, vì sợ mình lại vô thức vào xem profile của em, rồi tự suy diễn và",
        "khiến bản thân buồn.",
    ],
    [
        "Anh không muốn những cảm xúc ấy tiếp tục ảnh hưởng đến cách anh đối xử với em.",
        "Anh sợ rằng nếu cứ để bản thân bị cuốn vào những suy nghĩ đó, anh sẽ lại chọn",
        "cách im lặng, lạnh nhạt thay vì thành thật nói ra những gì mình đang cảm thấy.",
        "Vì vậy, anh mới quyết định unfriend, như một cách để bản thân tạm thời bước ra",
        "khỏi những điều khiến mình bất an.",
        "",
        "Anh biết em có quyền chơi cùng bất kỳ ai em muốn, và anh không muốn em phải",
        "cảm thấy mình cần thay đổi những điều đó chỉ vì sự bất an của anh. Anh chỉ đang",
        "cố tìm cách để bản thân không tiếp tục bị cuốn vào những suy nghĩ tiêu cực ấy.",
    ],
    [
        "Anh nhớ trong bức thư trước đây, em từng nói rằng em đã phải gồng mình để làm",
        "những điều vốn không phải là chính mình. Anh không muốn em phải như vậy đâu,",
        "em Ry ơi.",
        "",
        "Những gì em muốn làm, hãy cứ làm. Còn những điều em không muốn, em cũng không",
        "cần phải cố gắng chỉ để làm hài lòng anh. Anh muốn em được là chính mình, được",
        "thoải mái với những lựa chọn của bản thân.",
    ],
    [
        "Và có một điều anh cũng buồn lắm. Anh vẫn luôn muốn dành cho em một vị trí đặc",
        "biệt trong cuộc sống của mình, muốn được chủ động rủ em làm những điều nhỏ nhặt,",
        "muốn quan tâm em theo cách mà anh vẫn thường nghĩ đến. Anh nhớ em từng nói rằng",
        "em không thích làm sự lựa chọn, và anh cũng chưa bao giờ muốn em phải cảm thấy",
        "như vậy. Chỉ là đôi khi anh chẳng biết phải thể hiện sự ưu tiên ấy như thế nào",
        "để em cảm thấy thoải mái. Giờ đây anh cũng chẳng còn đủ tự tin hay can đảm để", 
        "chủ động như trước nữa",
    ],
    [
        "Cảm ơn em vì đã dành thời gian đọc những dòng này nhen.",
        "",
        "Chúc em ngủ ngon",
    ],
]
LETTER_SIGNATURE = ""


# ===========================================================================
# Timeline (seconds)
# ===========================================================================

T_INTRO_END = 18.5
T_LOVES_END = 27.8
T_HEART_END = 46.8
T_BOUQUET_END = 57.8
T_ENVELOPE_END = 62.8
# After T_ENVELOPE_END, Act V (Letter) stays open until user replays or quits.


# ---------------------------------------------------------------------------
# Procedural Helpers
# ---------------------------------------------------------------------------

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
    """Downsample supersampled RGB buffer and convert to (chars, quantized_rgb)."""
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
    alpha: float = 1.0,
):
    """Draw crisp Unicode text directly onto the ASCII grid."""
    if alpha <= 0.02 or row < 0 or row >= chars.shape[0]:
        return
    r_c = int(color[0] * alpha)
    g_c = int(color[1] * alpha)
    b_c = int(color[2] * alpha)
    cols = chars.shape[1]
    for i, ch in enumerate(text):
        c = col_start + i
        if 0 <= c < cols and ch != " ":
            chars[row, c] = ch
            rgb_q[row, c] = (r_c, g_c, b_c)


# ---------------------------------------------------------------------------
# Act Renderers
# ---------------------------------------------------------------------------

class GiftStageRenderer:
    def __init__(self, interactive: bool = False):
        self.interactive = interactive
        self.cols = GRID_COLS
        self.rows = GRID_ROWS
        self.ss = SUPERSAMPLE
        self.h = self.rows * self.ss
        self.w = self.cols * self.ss

        self.eye = ProceduralRenderer(self.cols, self.rows, ss=self.ss)
        self.heart_scene = HeartSceneRenderer(self.cols, self.rows, ss=self.ss)
        self.bouquet = BouquetRenderer(self.cols, self.rows, ss=self.ss)

        char_aspect = 0.52
        self.aspect = (self.cols * char_aspect) / self.rows
        yy, xx = np.mgrid[0:self.h, 0:self.w].astype(np.float32)
        self.u = ((xx + 0.5) / self.w * 2.0 - 1.0) * self.aspect
        self.v = -((yy + 0.5) / self.h * 2.0 - 1.0)
        self.vignette = clamp(1.0 - 0.24 * (self.u ** 2 * 0.4 + self.v ** 2), 0.35, 1.0)

        # Ambient stars for Intro, Envelope, and Letter backgrounds
        rng = np.random.default_rng(2026)
        n_stars = 90
        self.star_r = rng.integers(0, self.h, n_stars)
        self.star_c = rng.integers(0, self.w, n_stars)
        self.star_phase = rng.uniform(0, 2 * math.pi, n_stars)
        self.star_speed = rng.uniform(1.8, 4.5, n_stars)

        # Vortex stardust particles for Act I opening
        n_vortex = 220
        self.vx_r0 = rng.uniform(0.35, 1.55, n_vortex).astype(np.float32)
        self.vx_ang0 = rng.uniform(0.0, 2.0 * math.pi, n_vortex).astype(np.float32)
        self.vx_hue = rng.uniform(0.0, 1.0, n_vortex).astype(np.float32)

        # Precompute Bouquet -> Letter ASCII character morph table (100% deterministic)
        self._init_char_morph(rng)
        self._init_tv_bezel_cache()

        # Precompute Loves Me daisy params (11 petals -> starts & ends on "Loves me!")
        self.lm_n = 11
        self.lm_order = rng.permutation(self.lm_n).tolist()
        self.lm_bends = rng.uniform(-0.030, 0.030, self.lm_n).astype(np.float32)
        self.lm_lens = rng.uniform(0.45, 0.49, self.lm_n).astype(np.float32)
        self.lm_phases = rng.uniform(0.0, 6.28, self.lm_n).astype(np.float32)
        self.lm_drifts = rng.uniform(-0.65, 0.65, self.lm_n).astype(np.float32)
        # Layered cinematic twilight hills + meadow ground + grass blades
        y_hill1 = -0.44 + 0.06 * np.sin(self.u * 2.6) + 0.03 * np.sin(self.u * 6.2 + 1.0)
        y_hill2 = -0.60 + 0.045 * np.sin(self.u * 4.0 + 2.0)
        self.lm_hill1 = self.v <= y_hill1
        self.lm_hill2 = self.v <= y_hill2
        self.lm_ground = self.v <= -0.72
        # Soft radial contrast halo behind the flower head so petals pop against the twilight sky
        self.lm_flower_halo = 1.0 - 0.58 * np.exp(-((self.u / 0.62) ** 2 + ((self.v - 0.02) / 0.58) ** 2))
        n_grass = 75
        self.lm_grass_u = rng.uniform(-1.45, 1.45, n_grass).astype(np.float32)
        self.lm_grass_v = rng.uniform(-0.96, -0.64, n_grass).astype(np.float32)
        self.lm_grass_h = rng.uniform(0.04, 0.11, n_grass).astype(np.float32)
        self.lm_grass_phase = rng.uniform(0.0, 6.28, n_grass).astype(np.float32)
        # Subtle 4x4 Bayer dithering matrix for smooth twilight sky bands (just like Loves Me pixel art)
        bayer4 = np.array(
            [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]],
            dtype=np.float32,
        ) / 16.0 - 0.5
        self.lm_bayer = np.tile(bayer4, (self.h // 4 + 1, self.w // 4 + 1))[: self.h, : self.w]
        self.lm_plucked_times: list[float] = []
        self.lm_done_time: float | None = None

        # Precompute Multilingual Heart ("I love you" in many languages + "Anh yêu em" center)
        self._init_multilingual_heart(rng)

    def reset_loves_me(self):
        self.lm_plucked_times.clear()
        self.lm_done_time = None

    def pluck_petal(self, now_t: float) -> bool:
        """Pluck the next petal interactively; returns True if a petal was plucked."""
        if len(self.lm_plucked_times) >= self.lm_n:
            return False
        self.lm_plucked_times.append(now_t)
        if len(self.lm_plucked_times) == self.lm_n:
            self.lm_done_time = now_t
        return True

    def _draw_bg_stars(self, buf: np.ndarray, t: float, intensity: float = 0.7):
        tw = (0.25 + 0.75 * np.maximum(0.0, np.sin(t * self.star_speed + self.star_phase))) * intensity
        buf[self.star_r, self.star_c, 0] = np.maximum(buf[self.star_r, self.star_c, 0], tw * 0.95)
        buf[self.star_r, self.star_c, 1] = np.maximum(buf[self.star_r, self.star_c, 1], tw * 0.85)
        buf[self.star_r, self.star_c, 2] = np.maximum(buf[self.star_r, self.star_c, 2], tw * 1.00)

    def _init_char_morph(self, rng: np.random.Generator):
        """Precompute exact character-to-character morph from 3D Heart -> Letter."""
        # Gentle ambient rose/warm embers for Act V (Letter)
        n_embers = 120
        self.ember_r = rng.uniform(0.32, 0.95, n_embers).astype(np.float32)
        self.ember_a = rng.uniform(0.0, 2.0 * math.pi, n_embers).astype(np.float32)
        self.ember_phase = rng.uniform(0.0, 2.0 * math.pi, n_embers).astype(np.float32)
        self.ember_col = np.tile(np.array([1.00, 0.45, 0.72], dtype=np.float32), (n_embers, 1))

        # 1. Capture exact Blue Bouquet ASCII chars at handoff moment (t = T_BOUQUET_END)
        local_bq = T_BOUQUET_END - T_HEART_END
        yaw_bq = 0.45 * math.sin(max(0.0, local_bq - 6.8) * 0.85)
        bq_buf = self.bouquet.render_ss_rgb(yaw=yaw_bq, tilt=0.22, t=local_bq, scale=0.88, build=1.0)
        star_b = np.zeros_like(bq_buf)
        self._draw_bg_stars(star_b, T_BOUQUET_END, intensity=0.45)
        bq_lum = bq_buf[..., 0] + bq_buf[..., 1] + bq_buf[..., 2]
        bq_buf = bq_buf + star_b * (bq_lum < 0.08)[..., None]
        bq_buf = fast_bloom(bq_buf, threshold=0.52, intensity=0.38) * self.vignette[..., None]
        heart_chars, heart_rgb = rgb_to_ascii(clamp(bq_buf, 0.0, 1.0), self.cols, self.rows, self.ss)
        sr, sc = np.where(heart_chars != " ")
        n_src = len(sr)
        src_ch = heart_chars[sr, sc]
        src_col = heart_rgb[sr, sc].astype(np.float32)

        # 2. Capture exact target letter ASCII chars
        tmp_ch = np.full((self.rows, self.cols), " ", dtype="<U1")
        tmp_rgb = np.zeros((self.rows, self.cols, 3), dtype=np.uint8)
        self._draw_letter_overlay(tmp_ch, tmp_rgb, pulse_t=0.0)
        dr, dc = np.where(tmp_ch != " ")
        n_dst = len(dr)
        dst_ch = tmp_ch[dr, dc]
        dst_col = tmp_rgb[dr, dc].astype(np.float32)

        # 3. Pair ALL 3D Heart chars with target letter chars for a seamless morph
        n_morph = max(n_src, n_dst)
        src_idx = rng.permutation(n_src)[np.arange(n_morph) % n_src]
        dst_idx = rng.permutation(n_dst)[np.arange(n_morph) % n_dst]

        self.m_sr = sr[src_idx].astype(np.float32)
        self.m_sc = sc[src_idx].astype(np.float32)
        self.m_sch = src_ch[src_idx]
        self.m_scol = src_col[src_idx]

        self.m_dr = dr[dst_idx].astype(np.float32)
        self.m_dc = dc[dst_idx].astype(np.float32)
        self.m_dch = dst_ch[dst_idx]
        self.m_dcol = dst_col[dst_idx]

        # Stagger outward from center-top -> outer edges so the heart unravels into the letter
        row_norm = (self.m_sr - self.m_sr.min()) / (self.m_sr.max() - self.m_sr.min() + 1e-6)
        self.m_delay = (0.20 * row_norm + rng.uniform(0.0, 0.14, n_morph)).astype(np.float32)
        self.m_arc_r = rng.uniform(-5.5, 5.5, n_morph).astype(np.float32)
        self.m_arc_c = rng.uniform(-11.0, 11.0, n_morph).astype(np.float32)
        self.m_shimmer = np.array(list("·*+:░"))
        self.m_shimmer_idx = rng.integers(0, len(self.m_shimmer), n_morph)

    def _init_multilingual_heart(self, rng: np.random.Generator):
        """Pack whole complete 'I love you' phrases into a heart shape (zero chopped words)."""
        phrases = [
            "Je t'aime", "Te amo", "Ti amo", "Ich liebe dich", "Eu te amo",
            "Ik hou van jou", "Aku cinta kamu", "Mahal kita", "Seni seviyorum",
            "Te iubesc", "Szeretlek", "Volim te", "Jeg elsker deg", "Nakupenda",
            "T'estimo", "Te quiero", "Amo-te", "S'agapo", "Wo ai ni",
            "Saranghae", "Aishiteru", "Phom rak khun", "Kuv hlub koj",
            "Aloha au", "Ma armastan sind", "Ngiyakuthanda",
        ]

        center_txt = "♥  I love you  ♥"
        center_row = 22
        center_c0 = (self.cols - len(center_txt)) // 2
        center_c1 = center_c0 + len(center_txt)

        # Heart centered on screen: cx=67.5 (cols-1)/2, cy=22.5 (rows-1)/2
        # rx/ry tuned for cell aspect ratio (cell_h/cell_w ≈ 2.0):
        #   rx_cell=30 → half-span 30 cols → full width ≈ 90 cols (at widest in math space)
        #   ry_cell=17 → half-span 17 rows → compensates for cells being 2× taller than wide
        # Result: visually correct heart shape (two bumps on top, V-tip at bottom)
        cx_cell = (self.cols - 1) * 0.5   # 67.5
        cy_row  = (self.rows - 1) * 0.5   # 22.5
        rx_cell = 30.0
        ry_cell = 17.0

        def in_heart_cell(rr: int, cc: int) -> float:
            hx = (cc - cx_cell) / rx_cell
            hy = -(rr - cy_row) / ry_cell
            return (hx * hx + hy * hy - 1.0) ** 3 - (hx * hx) * (hy ** 3)

        # Collect phrase placements: (row, col_start, text, depth_from_rim, rgb)
        placements = []
        p_idx = 0
        for r in range(2, self.rows - 6):
            # Find contiguous horizontal segments inside the heart (excluding center box)
            segs = []
            c = 0
            while c < self.cols:
                inside = in_heart_cell(r, c) <= 0.0
                in_center_box = (center_row - 1 <= r <= center_row + 1) and (center_c0 - 3 <= c <= center_c1 + 2)
                if inside and not in_center_box:
                    c_start = c
                    while c < self.cols and in_heart_cell(r, c) <= 0.0 and not (
                        (center_row - 1 <= r <= center_row + 1) and (center_c0 - 3 <= c <= center_c1 + 2)
                    ):
                        c += 1
                    segs.append((c_start, c))  # [c_start, c_end)
                else:
                    c += 1

            for s0, s1 in segs:
                row_items = []
                cur = s0 + 1
                while cur < s1 - 1:
                    avail = (s1 - 1) - cur
                    if avail < 6:
                        break
                    chosen = None
                    for attempt in range(len(phrases)):
                        cand = phrases[(p_idx + attempt) % len(phrases)]
                        if len(cand) <= avail:
                            chosen = cand
                            p_idx = (p_idx + attempt + 1) % len(phrases)
                            break
                    if chosen is None:
                        break
                    row_items.append(chosen)
                    cur += len(chosen) + 3

                if not row_items:
                    if s1 - s0 >= 1:
                        mc = (s0 + s1 - 1) // 2
                        val_m = in_heart_cell(r, mc)
                        depth = 1.0 - max(0.0, min(1.0, 1.0 + val_m * 1.4))
                        placements.append((r, mc, "♥", depth, (255, 95, 148)))
                    continue

                span_w = (s1 - 1) - (s0 + 1)
                words_len = sum(len(w) for w in row_items)
                n_gaps = len(row_items) - 1
                total_gap = span_w - words_len

                if n_gaps == 0:
                    x_pos = s0 + 1 + max(0, int(round((span_w - words_len) * 0.5)))
                    w = row_items[0]
                    val_mid = in_heart_cell(r, int(round(x_pos + len(w) * 0.5)))
                    edge_t = max(0.0, min(1.0, 1.0 + val_mid * 1.4))
                    placements.append((
                        r, x_pos, w, 1.0 - edge_t,
                        (int(225 + 30 * edge_t), int(130 - 45 * edge_t), int(175 - 30 * edge_t)),
                    ))
                else:
                    x_pos = s0 + 1
                    base_gap = total_gap // n_gaps
                    rem_gap = total_gap % n_gaps
                    for wi, w in enumerate(row_items):
                        val_mid = in_heart_cell(r, int(round(x_pos + len(w) * 0.5)))
                        edge_t = max(0.0, min(1.0, 1.0 + val_mid * 1.4))
                        depth = 1.0 - edge_t
                        placements.append((
                            r, x_pos, w, depth,
                            (int(225 + 30 * edge_t), int(130 - 45 * edge_t), int(175 - 30 * edge_t)),
                        ))
                        if wi < n_gaps:
                            g = base_gap + (1 if wi < rem_gap else 0)
                            if g >= 3:
                                hc = x_pos + len(w) + g // 2
                                placements.append((r, hc, "♥", depth, (255, 90, 145)))
                            x_pos += len(w) + g

        # Precompute interior heart coords so background stars/halo stay cleanly outside
        bg_r, bg_c = [], []
        for r in range(2, self.rows - 6):
            for c in range(self.cols):
                if in_heart_cell(r, c) <= 0.0:
                    bg_r.append(r)
                    bg_c.append(c)
        self.heart_bg_r = np.array(bg_r, dtype=np.int32)
        self.heart_bg_c = np.array(bg_c, dtype=np.int32)

        # Precompute glowing outer halo around the heart in normalized (u, v) space
        u_scale = (rx_cell / (self.cols * 0.5)) * self.aspect
        v_scale = ry_cell / (self.rows * 0.5)
        v_shift = -((cy_row + 0.5) / self.rows * 2.0 - 1.0)
        hx_ss = self.u / u_scale
        hy_ss = (self.v - v_shift) / v_scale
        sdf_ss = (hx_ss * hx_ss + hy_ss * hy_ss - 1.0) ** 3 - (hx_ss * hx_ss) * (hy_ss ** 3)
        # Glow softly right outside the heart boundary (sdf_ss >= 0), fading out smoothly
        self.heart_outer_halo = np.exp(-((np.maximum(0.0, sdf_ss) / 0.24) ** 1.35)) * (sdf_ss > -0.02) * 0.22

        placements.sort(key=lambda item: (round(item[3], 2), item[0], item[1]))
        self.heart_phrases = placements
        self.heart_center_txt = center_txt
        self.heart_center_row = center_row
        self.heart_center_c0 = center_c0

    def _draw_letter_overlay(
        self,
        chars: np.ndarray,
        rgb_q: np.ndarray,
        pulse_t: float = 0.0,
        page: int = 0,
        alpha: float = 1.0,
    ):
        """Draw clean, warm, centered floating letter text (supports 4 pages)."""
        if alpha <= 0.03:
            return
        pages = [
            ([LETTER_HEADER] if LETTER_HEADER else []) + LETTER_LINES + ([LETTER_SIGNATURE] if LETTER_SIGNATURE else []),
            LETTER_LINES_P2,
            LETTER_LINES_P3,
            LETTER_LINES_P4,
        ] + LETTER2_PAGES
        raw_lines = pages[max(0, min(len(pages) - 1, page))]
        if not raw_lines:
            return
        step = 2 if len(raw_lines) <= 14 else 1
        total_h = (len(raw_lines) - 1) * step + 1
        r_start = max(2, (self.rows - total_h) // 2)
        max_len = max((len(ln) for ln in raw_lines), default=0)
        block_c0 = max(2, (self.cols - max_len) // 2)
        for idx, text in enumerate(raw_lines):
            if not text:
                continue
            row = r_start + idx * step
            if not (0 <= row < self.rows):
                continue
            if (page == 0 or page == 4) and idx == 0:
                color = (255, 195, 222)
            else:
                color = (246, 242, 238)
            for c in range(max(0, block_c0 - 2), min(self.cols, block_c0 + len(text) + 2)):
                chars[row, c] = " "
            overlay_text(chars, rgb_q, row, block_c0, text, color, alpha)

    def _draw_daisy_petal_ss(
        self,
        buf: np.ndarray,
        cx: float,
        cy: float,
        angle: float,
        length: float,
        width: float,
        light_bias: float,
        bend: float,
        alpha: float = 1.0,
    ):
        """Draw a soft curved, shaded daisy petal in normalized (u, v) space."""
        ca, sa = math.cos(angle), math.sin(angle)
        du = self.u - cx
        dv = self.v - cy
        lx = ca * du + sa * dv
        # Quick bounding-box cull for speed
        ly_raw = -sa * du + ca * dv
        if not np.any((lx >= 0.03) & (lx <= length + 0.02) & (np.abs(ly_raw) <= width)):
            return
        u_p = np.clip((lx - 0.04) / max(length - 0.04, 1e-4), 0.0, 1.0)
        ly = ly_raw - bend * (u_p ** 1.6)
        half_w = 0.5 * width * (np.maximum(0.0, np.sin(u_p * math.pi)) ** 0.62) * (0.42 + 0.58 * np.sqrt(u_p))

        # Subtle dark rim around each petal so overlapping petals stay crisp & separated in ASCII
        in_rim = (lx >= 0.03) & (lx <= length + 0.015) & (np.abs(ly) <= half_w + 0.014)
        if np.any(in_rim):
            buf[in_rim] *= 0.25

        in_petal = (lx >= 0.04) & (lx <= length) & (np.abs(ly) <= half_w)
        if not np.any(in_petal):
            return

        # Soft cream-pink base -> luminous pearl-white tip (high contrast on dark night sky)
        t_p = u_p[in_petal][:, None]
        base_rgb = np.array([1.00, 0.88, 0.93], dtype=np.float32) * (0.82 + 0.18 * light_bias)
        tip_rgb = np.array([1.00, 1.00, 1.00], dtype=np.float32) * (0.86 + 0.14 * light_bias)
        col = base_rgb * (1.0 - t_p) + tip_rgb * t_p
        edge = np.clip(1.0 - (np.abs(ly[in_petal]) / (half_w[in_petal] + 1e-5)) ** 3.2, 0.48, 1.0)[:, None]
        col *= edge
        buf[in_petal] = buf[in_petal] * (1.0 - alpha) + col * alpha

    def _init_tv_bezel_cache(self):
        """Precompute the 3D shaded TV bezel mask & chars at tv_scale=1.56 for Acts II-V."""
        tv_scale = 1.56
        tu = self.u / tv_scale
        tv = self.v / tv_scale
        sd_scr = self._sd_round_box(tu + 0.02, tv, 0.91, 0.60, 0.06)
        dummy_scr = np.zeros((self.h, self.w, 3), dtype=np.float32)
        bezel_buf = self._compose_tv_frame(dummy_scr, tv_scale=tv_scale, power_on=True, t=0.0, crt_phase=1.0)
        bezel_buf = fast_bloom(bezel_buf, threshold=0.55, intensity=0.35) * self.vignette[..., None]
        b_chars, b_rgb = rgb_to_ascii(clamp(bezel_buf, 0.0, 1.0), self.cols, self.rows, self.ss)
        if self.ss > 1:
            mask_cell = (sd_scr > 0.0).reshape(self.rows, self.ss, self.cols, self.ss).all(axis=(1, 3))
        else:
            mask_cell = sd_scr > 0.0
        self._tv_bezel_mask = mask_cell
        self._tv_bezel_chars = b_chars[mask_cell]
        self._tv_bezel_rgb = b_rgb[mask_cell]

    def _apply_tv_bezel_overlay(self, chars: np.ndarray, rgb_q: np.ndarray):
        """Frame any scene inside the 3D shaded CRT TV bezel."""
        chars[self._tv_bezel_mask] = self._tv_bezel_chars
        rgb_q[self._tv_bezel_mask] = self._tv_bezel_rgb

    @staticmethod
    def _sd_round_box(px: np.ndarray, py: np.ndarray, bx: float, by: float, r: float) -> np.ndarray:
        qx = np.abs(px) - bx + r
        qy = np.abs(py) - by + r
        return np.sqrt(np.maximum(qx, 0.0) ** 2 + np.maximum(qy, 0.0) ** 2) + np.minimum(np.maximum(qx, qy), 0.0) - r

    @staticmethod
    def _sd_capsule(
        px: np.ndarray, py: np.ndarray,
        ax: float, ay: float, bx: float, by: float, r: float,
    ) -> np.ndarray:
        """Signed distance to a 2D capsule (for smooth shaded limbs/torso)."""
        pax, pay = px - ax, py - ay
        bax, bay = bx - ax, by - ay
        h = np.clip((pax * bax + pay * bay) / (bax * bax + bay * bay + 1e-6), 0.0, 1.0)
        return np.sqrt((pax - bax * h) ** 2 + (pay - bay * h) ** 2) - r

    def _draw_candle_ss(
        self,
        buf: np.ndarray,
        cx: float,
        cy: float,
        scale: float,
        t: float,
        lit: float,
        lean: float = 0.0,
        unlit_vis: float = 0.0,
        melt: float = 0.0,
    ):
        """Render a large, detailed 3D SDF-shaded candle: tiered brass saucer, wax drips, melted pool, multi-layer flame & sparks."""
        px = (self.u - cx) / scale
        py = (self.v - cy) / scale
        vis_wax = max(unlit_vis, lit)
        melt_c = max(0.0, min(1.0, melt))
        dy_m = -0.175 * melt_c
        top_y = 0.078 + dy_m

        # 1. Delicate warm radial candlelight aura (kept subtle so flame, wick & wax silhouette stay crisp)
        if lit > 0.01:
            flame_y = 0.24 + dy_m
            dx_f = px - lean * 0.08
            dy_f = (py - flame_y) * 1.05
            r_glow = np.sqrt(dx_f * dx_f + dy_f * dy_f)
            flick = 0.93 + 0.07 * math.sin(t * 7.3) + 0.04 * math.sin(t * 13.1)
            aura = np.exp(-((r_glow / 0.78) ** 1.55)) * 0.15 * lit * flick
            aura *= 1.0 - 0.65 * (0.5 + 0.5 * np.tanh((py - (0.68 + dy_m)) / 0.26))
            core_halo = np.exp(-((r_glow / 0.15) ** 1.85)) * 0.20 * lit * flick
            buf[..., 0] += aura * 1.00 + core_halo * 1.00
            buf[..., 1] += aura * 0.46 + core_halo * 0.66
            buf[..., 2] += aura * 0.12 + core_halo * 0.20

        # 2. Detailed Brass Candlestick Saucer: Dish, Inner Rim, Pedestal Collar & Curved Side Handle
        if vis_wax > 0.01:
            sd_dish = self._sd_round_box(px, py + 0.158, 0.29, 0.020, 0.010)
            sd_rim = self._sd_round_box(px, py + 0.136, 0.21, 0.012, 0.006)
            sd_foot = self._sd_round_box(px, py + 0.180, 0.18, 0.012, 0.006)
            d_hdl = np.abs(np.sqrt(((px - 0.31) * 1.05) ** 2 + ((py + 0.145) * 1.45) ** 2) - 0.048) - 0.011
            sd_saucer = np.minimum(np.minimum(sd_dish, sd_rim), np.minimum(sd_foot, d_hdl))
            in_saucer = sd_saucer <= 0.0
            if np.any(in_saucer):
                spec = np.exp(-(((px[in_saucer] + 0.09) / 0.07) ** 2)) * 0.42
                sh = np.clip(0.52 - px[in_saucer] * 1.15 + (py[in_saucer] + 0.16) * 5.0 + spec, 0.20, 1.15)
                b_lum = 0.22 * vis_wax + 0.68 * lit
                buf[in_saucer, 0] = np.clip(b_lum * 0.96 * sh, 0.0, 1.0)
                buf[in_saucer, 1] = np.clip(b_lum * 0.66 * sh, 0.0, 1.0)
                buf[in_saucer, 2] = np.clip(b_lum * 0.22 * sh, 0.0, 1.0)

            # 3. Sculpted 3D Wax Pillar (shrinks from top_y=0.078 down to -0.097 as candle melts) + 4 Drips
            wax_half_h = max(0.016, (top_y + 0.134) * 0.5)
            wax_cy = -0.134 + wax_half_h
            sd_body = self._sd_round_box(px, py - wax_cy, 0.136, wax_half_h, min(0.020, wax_half_h * 0.8))
            drip_bot = lambda y_end: max(-0.125, y_end + dy_m * 0.35)
            drip1 = self._sd_capsule(px, py, -0.098, top_y - 0.010, -0.102, drip_bot(-0.052), 0.017)
            drip2 = self._sd_capsule(px, py, -0.024, top_y - 0.008, -0.022, drip_bot(-0.018), 0.014)
            drip3 = self._sd_capsule(px, py, 0.046, top_y - 0.008, 0.050, drip_bot(-0.074), 0.016)
            drip4 = self._sd_capsule(px, py, 0.108, top_y - 0.010, 0.110, drip_bot(-0.022), 0.015)
            sd_drips = np.minimum(np.minimum(drip1, drip2), np.minimum(drip3, drip4))
            sd_wax = np.minimum(sd_body, sd_drips)
            in_wax = sd_wax <= 0.0
            if np.any(in_wax):
                cyl = np.sqrt(np.maximum(0.0, 1.0 - (px[in_wax] / 0.148) ** 2))
                top_warm = np.exp(-((np.maximum(0.0, top_y - py[in_wax]) / 0.095) ** 1.35)) * lit
                drip_hi = np.clip(1.0 + sd_drips[in_wax] / 0.016, 0.0, 1.0) * 0.28
                rim_l = np.clip(0.54 - px[in_wax] * 2.4, 0.18, 1.05)
                amb = 0.24 * vis_wax
                buf[in_wax, 0] = np.clip(amb * cyl * rim_l + 0.85 * top_warm + drip_hi * vis_wax, 0.0, 1.0)
                buf[in_wax, 1] = np.clip(amb * 0.88 * cyl * rim_l + 0.50 * top_warm + drip_hi * 0.82 * vis_wax, 0.0, 1.0)
                buf[in_wax, 2] = np.clip(amb * 0.78 * cyl * rim_l + 0.16 * top_warm + drip_hi * 0.56 * vis_wax, 0.0, 1.0)

            # Elliptical Melted Wax Pool & Bright Rim Lip on top of pillar
            r_pool = np.sqrt((px / 0.118) ** 2 + ((py - (top_y - 0.006)) / 0.016) ** 2)
            in_pool = r_pool <= 1.0
            if np.any(in_pool) and lit > 0.05:
                pool_sh = np.clip(0.75 + 0.35 * (1.0 - r_pool[in_pool]), 0.0, 1.1)
                buf[in_pool, 0] = np.clip(0.98 * lit * pool_sh, 0.0, 1.0)
                buf[in_pool, 1] = np.clip(0.64 * lit * pool_sh, 0.0, 1.0)
                buf[in_pool, 2] = np.clip(0.22 * lit * pool_sh, 0.0, 1.0)

            # 4. Crisp Curved Wick (dark contrast stem + glowing ember tip)
            wick_curve = 0.007 * np.sin((py - top_y) * 42.0)
            in_wick = (np.abs(px - wick_curve) <= 0.010) & (py >= top_y - 0.010) & (py <= top_y + 0.054)
            buf[in_wick] = np.array([0.08, 0.05, 0.04], dtype=np.float32) * vis_wax
            if lit > 0.1:
                tip_ember = np.sqrt((px - 0.004) ** 2 + (py - (top_y + 0.050)) ** 2) < 0.013
                buf[tip_ember] = np.array([1.0, 0.42, 0.08], dtype=np.float32) * lit

        # 5. Crisp Multi-Layer Dancing Teardrop Flame + Rising Micro-Sparks
        if lit > 0.02:
            fy = (py - (0.12 + dy_m)) / (0.30 * lit)
            in_fy = (fy >= 0.0) & (fy <= 1.0)
            if np.any(in_fy):
                fy_pos = np.maximum(0.0, fy)
                sway = (
                    0.018 * math.sin(t * 5.8)
                    + 0.010 * math.sin(t * 11.7)
                    + lean * 0.17
                ) * (fy_pos ** 1.35)
                half_w = 0.070 * np.sqrt(fy_pos) * (np.maximum(0.0, 1.0 - fy) ** 0.56) * 1.55 * lit
                dx_rel = np.abs(px - sway) / (half_w + 1e-5)
                in_fl = in_fy & (dx_rel <= 1.0)
                if np.any(in_fl):
                    f_y = fy[in_fl]
                    d_r = dx_rel[in_fl]
                    core = np.exp(-((d_r / 0.36) ** 2 + ((f_y - 0.32) / 0.24) ** 2))
                    inner_gold = np.exp(-((d_r / 0.68) ** 2 + ((f_y - 0.44) / 0.36) ** 2))
                    blue_base = np.exp(-((f_y / 0.14) ** 2)) * (1.0 - d_r * 0.42)
                    buf[in_fl, 0] = np.clip(0.95 * inner_gold + 0.78 * (1.0 - inner_gold) * (1.0 - 0.75 * blue_base) + 0.18 * core, 0.0, 1.0)
                    buf[in_fl, 1] = np.clip(0.30 + 0.58 * inner_gold + 0.28 * core + 0.22 * blue_base, 0.0, 1.0)
                    buf[in_fl, 2] = np.clip(0.04 + 0.88 * core + 0.72 * blue_base, 0.0, 1.0)

            for s_idx in range(3):
                age = (t * 0.75 + s_idx * 0.34) % 1.0
                sx = lean * 0.14 + 0.04 * math.sin(age * 7.5 + s_idx * 2.1)
                sy = 0.48 + dy_m + 0.26 * age
                sd_sp = np.sqrt((px - sx) ** 2 + (py - sy) ** 2)
                sp_br = np.exp(-((sd_sp / 0.012) ** 2)) * (1.0 - age) * 0.45 * lit
                buf[..., 0] += sp_br * 1.00
                buf[..., 1] += sp_br * 0.65
                buf[..., 2] += sp_br * 0.18

    def render_story_candle(
        self,
        story_t: float,
        page: int = 0,
        prev_page: int = 0,
        blow_t: float = 10.0,
    ) -> tuple[np.ndarray, np.ndarray, str]:
        """Sequence: Zoom out & turn off TV -> fade to dark -> lone flame spark descends & lights large candle -> Letter 2."""
        buf = np.zeros((self.h, self.w, 3), dtype=np.float32)

        # Phase A (0.0s -> 3.0s): Zoom out from TV -> click off TV -> fade everything to darkness
        # Phase B (3.0s -> 4.3s): Lone glowing flame spark drifts down in darkness & reveals candle silhouette
        # Phase C (4.3s -> 6.8s): Spark touches wick, candle ignites in a warm flare & settles large at bottom
        # Phase D (6.8s+):        Letter 2 displays cleanly above the large detailed candle; pages blow like embers!

        if story_t < 6.8:
            if story_t < 3.0:
                # Zoom out TV -> click off -> fade room smoothly to black
                z_out = ease_in_out_cubic(smoothstep(0.0, 1.8, story_t))
                tv_scale = 1.56 - (1.56 - 0.56) * z_out
                tv_cx = 0.28 * z_out
                tv_cy = 0.16 * z_out
                power_on = story_t < 1.75
                crt_phase = 1.0 if story_t < 1.75 else 0.0
                scr_rgb = np.zeros((self.h, self.w, 3), dtype=np.float32)
                if power_on:
                    star_fade = 1.0 - smoothstep(1.3, 1.75, story_t)
                    self._draw_bg_stars(scr_rgb, story_t, intensity=0.55 * star_fade)
                buf = self._compose_tv_frame(
                    scr_rgb, tv_scale=tv_scale, power_on=power_on, t=story_t,
                    crt_phase=crt_phase, tv_cx=tv_cx, tv_cy=tv_cy,
                )
                if z_out > 0.05:
                    tv_glow = 0.55 * (1.0 - smoothstep(1.65, 2.0, story_t))
                    cam_z = 1.0 + 1.8 * (1.0 - z_out)
                    cam_x = 0.25 * (1.0 - z_out)
                    cam_y = 0.55 * (1.0 - z_out)
                    self._draw_room_person(buf, cam_z, cam_x, cam_y, 2.75, tv_glow)
                dark_fade = 1.0 - smoothstep(1.9, 2.95, story_t)
                buf *= dark_fade
            else:
                # Darkness -> lone golden flame spark drifts down (3.0s -> 4.35s) -> ignites candle (4.35s -> 6.8s)
                c_scale = 1.06
                c_cy = -0.82
                wick_y = c_cy + c_scale * 0.132  # exact wick tip v-coord (~ -0.68)

                # Unlit candle slowly becomes faintly visible as the falling spark illuminates it
                unlit_vis = smoothstep(3.15, 4.35, story_t)
                candle_lit = smoothstep(4.30, 5.20, story_t)
                self._draw_candle_ss(buf, cx=0.0, cy=c_cy, scale=c_scale, t=story_t, lit=candle_lit, unlit_vis=unlit_vis)

                # Descending lone flame/ember spark before & at ignition (3.0s -> 4.6s)
                if story_t <= 4.65:
                    fall_p = ease_in_out_cubic(smoothstep(3.05, 4.35, story_t))
                    sx = 0.08 * math.sin((1.0 - fall_p) * 3.5) * (1.0 - fall_p)
                    sy = 0.55 * (1.0 - fall_p) + wick_y * fall_p
                    sp_d = np.sqrt((self.u - sx) ** 2 + (self.v - sy) ** 2)
                    # Gentle flame spark halo + warm ignition flare at touch
                    flare = 1.0 + 1.4 * math.exp(-((story_t - 4.35) / 0.22) ** 2)
                    sp_fade = 1.0 - smoothstep(4.35, 4.65, story_t)
                    sp_glow = np.exp(-((sp_d / (0.045 * flare)) ** 1.5)) * smoothstep(3.0, 3.35, story_t) * sp_fade * flare
                    buf[..., 0] += sp_glow * 1.00
                    buf[..., 1] += sp_glow * 0.68
                    buf[..., 2] += sp_glow * 0.22

            buf = fast_bloom(buf, threshold=0.50, intensity=0.45) * self.vignette[..., None]
            chars, rgb_q = rgb_to_ascii(clamp(buf, 0.0, 1.0), self.cols, self.rows, self.ss)
            return chars, rgb_q, "V. Thắp nến"

        # --- Phase D (6.8s+): Letter 2 hovering above the large, detailed Candle ---
        wind_env = math.sin(math.pi * min(1.0, max(0.0, blow_t / 0.95))) if blow_t < 0.95 else 0.0
        lean = 0.85 * wind_env

        self._draw_candle_ss(buf, cx=0.0, cy=-0.82, scale=1.06, t=story_t, lit=1.0, lean=lean, unlit_vis=1.0)
        buf = fast_bloom(buf, threshold=0.50, intensity=0.44) * self.vignette[..., None]
        chars, rgb_q = rgb_to_ascii(clamp(buf, 0.0, 1.0), self.cols, self.rows, self.ss)

        # Fade Letter 2 in smoothly as candle finishes lighting (6.8s -> 7.8s)
        letter_intro_a = smoothstep(6.8, 7.8, story_t)

        def layout_l2_page(p_idx: int) -> list[tuple[int, int, str, tuple[int, int, int]]]:
            lines = LETTER2_PAGES[max(0, min(len(LETTER2_PAGES) - 1, p_idx))]
            step = 2 if len(lines) <= 9 else 1
            total_h = (len(lines) - 1) * step + 1
            # Letter sits cleanly in rows 10..21 above buttons (row 24), leaving 5+ rows above the flame!
            r_start = max(4, 22 - total_h)
            max_len = max((len(ln) for ln in lines), default=0)
            block_c0 = max(4, (self.cols - max_len) // 2)
            placed = []
            for idx, txt in enumerate(lines):
                if not txt:
                    continue
                rr = r_start + idx * step
                col = (255, 205, 165) if (p_idx == 0 and idx == 0) else (255, 238, 208)
                placed.append((rr, block_c0, txt, col))
            return placed

        if blow_t < 1.05 and prev_page != page:
            u_blow = max(0.0, min(1.0, blow_t / 1.05))
            old_placed = layout_l2_page(prev_page)
            ember_glyphs = "*·+':░"
            for rr, bc0, txt, col in old_placed:
                for ci, ch in enumerate(txt):
                    if ch == " ":
                        continue
                    c_orig = bc0 + ci
                    h_seed = ((rr * 31 + c_orig * 17) % 100) / 100.0
                    local_u = max(0.0, min(1.0, (u_blow - 0.18 * h_seed) / 0.82))
                    if local_u <= 0.0:
                        overlay_text(chars, rgb_q, rr, c_orig, ch, col, 1.0)
                        continue
                    fade_e = 1.0 - smoothstep(0.35, 1.0, local_u)
                    if fade_e <= 0.04:
                        continue
                    dc = int(round((14.0 + 22.0 * h_seed) * (local_u ** 1.45)))
                    dr = int(round(-(3.0 + 7.0 * h_seed) * local_u + 1.5 * math.sin(local_u * 6.0 + h_seed * 6.28)))
                    nr, nc = rr + dr, c_orig + dc
                    if 0 <= nr < self.rows and 0 <= nc < self.cols:
                        cur_ch = ch if local_u < 0.30 else ember_glyphs[(rr + ci) % len(ember_glyphs)]
                        ec = (
                            255,
                            int(col[1] * (1.0 - 0.55 * local_u)),
                            int(col[2] * (1.0 - 0.85 * local_u)),
                        )
                        chars[nr, nc] = cur_ch
                        rgb_q[nr, nc, 0] = min(255, int(ec[0] * fade_e))
                        rgb_q[nr, nc, 1] = min(255, int(ec[1] * fade_e))
                        rgb_q[nr, nc, 2] = min(255, int(ec[2] * fade_e))

        in_alpha = letter_intro_a * (smoothstep(0.55, 1.30, blow_t) if blow_t < 2.0 else 1.0)
        if in_alpha > 0.03:
            for rr, bc0, txt, col in layout_l2_page(page):
                for cc in range(max(0, bc0 - 1), min(self.cols, bc0 + len(txt) + 1)):
                    chars[rr, cc] = " "
                overlay_text(chars, rgb_q, rr, bc0, txt, col, in_alpha)

        # Clean flame-synced navigation buttons with generous breathing room above the candle (row 24)
        l2_total = len(LETTER2_PAGES)
        btn_row = 24
        flick = 0.88 + 0.12 * math.sin(story_t * 7.3)
        prev_txt = "Trang trước"
        mid_txt = f"   · {page + 1}/{l2_total} ·   "
        is_last = (page == l2_total - 1)
        next_txt = "Kết thúc" if is_last else "Trang sau"
        total_w = len(prev_txt) + len(mid_txt) + len(next_txt)
        c0 = (self.cols - total_w) // 2
        c_mid = c0 + len(prev_txt)
        c_next = c_mid + len(mid_txt)

        self.letter_btn_row = btn_row
        self.letter_choice_row = btn_row
        self.letter_prev_range = (c0, c0 + len(prev_txt))
        self.letter_choice1_range = (-1, -1)
        if is_last:
            self.letter_next_range = (-1, -1)
            self.letter_choice2_range = (c_next, c_next + len(next_txt))
        else:
            self.letter_next_range = (c_next, c_next + len(next_txt))
            self.letter_choice2_range = (-1, -1)

        if letter_intro_a > 0.05:
            # Draw flame-themed buttons directly on the continuous glow (no dark cut across the aura)
            amber_btn = (255, int(195 * flick + 20), int(105 * flick + 18))
            gold_mid = (255, int(232 * flick + 15), int(175 * flick + 15))
            warm_end = (255, int(218 * flick + 20), int(145 * flick + 20))
            # Draw flame-themed buttons directly on the continuous glow; only keep 1-char spaces inside labels clean
            for seg_c0, seg_txt, seg_col, seg_a in (
                (c0, prev_txt, amber_btn, letter_intro_a),
                (c_mid + 3, mid_txt.strip(), gold_mid, 0.92 * letter_intro_a),
                (c_next, next_txt, warm_end if is_last else amber_btn, letter_intro_a),
            ):
                overlay_text(chars, rgb_q, btn_row, seg_c0, seg_txt, seg_col, seg_a)
                for i_s, ch_s in enumerate(seg_txt):
                    if ch_s == " " and 0 <= seg_c0 + i_s < self.cols:
                        chars[btn_row, seg_c0 + i_s] = " "

        return chars, rgb_q, "VI. Thư bên ánh nến"

    def _blow_away_last_page(self, chars: np.ndarray, rgb_q: np.ndarray, u_blow: float) -> None:
        """Animate the last page of LETTER2_PAGES blowing away like glowing embers."""
        lines = LETTER2_PAGES[-1]
        step = 2 if len(lines) <= 9 else 1
        total_h = (len(lines) - 1) * step + 1
        r_start = max(4, 22 - total_h)
        max_len = max((len(ln) for ln in lines), default=0)
        block_c0 = max(4, (self.cols - max_len) // 2)
        ember_glyphs = "*·+':░"
        for idx, txt in enumerate(lines):
            if not txt:
                continue
            rr = r_start + idx * step
            for ci, ch in enumerate(txt):
                if ch == " ":
                    continue
                c_orig = block_c0 + ci
                h_seed = ((rr * 31 + c_orig * 17) % 100) / 100.0
                local_u = max(0.0, min(1.0, (u_blow - 0.18 * h_seed) / 0.82))
                if local_u <= 0.0:
                    overlay_text(chars, rgb_q, rr, c_orig, ch, (255, 238, 208), 1.0)
                    continue
                fade_e = 1.0 - smoothstep(0.35, 1.0, local_u)
                if fade_e <= 0.04:
                    continue
                dc = int(round((14.0 + 22.0 * h_seed) * (local_u ** 1.45)))
                dr = int(round(-(3.0 + 7.0 * h_seed) * local_u + 1.5 * math.sin(local_u * 6.0 + h_seed * 6.28)))
                nr, nc = rr + dr, c_orig + dc
                if 0 <= nr < self.rows and 0 <= nc < self.cols:
                    chars[nr, nc] = ch if local_u < 0.30 else ember_glyphs[(rr + ci) % len(ember_glyphs)]
                    rgb_q[nr, nc, 0] = min(255, int(255 * fade_e))
                    rgb_q[nr, nc, 1] = min(255, int(238 * (1.0 - 0.55 * local_u) * fade_e))
                    rgb_q[nr, nc, 2] = min(255, int(208 * (1.0 - 0.85 * local_u) * fade_e))

    def render_story_ending(
        self,
        end_t: float,
        cx: float = 0.0,
        cy: float = -0.82,
        scale: float = 1.06,
        melt: float = 0.0,
        blow_page: bool = True,
    ) -> tuple[np.ndarray, np.ndarray, str]:
        """Minimal ending: optionally blow away last page, then wind blows out the candle flame into darkness."""
        buf = np.zeros((self.h, self.w, 3), dtype=np.float32)

        # 0.0s -> 1.25s: Gust of wind leans the flame sideways and blows it out at ~1.15s
        wind_p = smoothstep(0.15, 1.15, end_t)
        lean = 1.15 * wind_p
        lit = 1.0 - smoothstep(0.75, 1.20, end_t)
        unlit_vis = 1.0 - smoothstep(2.0, 3.4, end_t)

        if unlit_vis > 0.01 or lit > 0.01:
            self._draw_candle_ss(
                buf, cx=cx, cy=cy, scale=scale, t=end_t,
                lit=lit, lean=lean, unlit_vis=unlit_vis, melt=melt,
            )

        dy_m = -0.175 * max(0.0, min(1.0, melt))
        # 1.05s -> 2.25s: Tiny glowing red ember at the wick tip fading out after blow-out
        if 1.00 <= end_t <= 2.35:
            ember_a = smoothstep(1.00, 1.18, end_t) * (1.0 - smoothstep(1.45, 2.30, end_t))
            if ember_a > 0.01:
                wick_x = cx
                wick_y = cy + scale * (0.132 + dy_m)
                ed = np.sqrt((self.u - wick_x) ** 2 + (self.v - wick_y) ** 2)
                eg = np.exp(-((ed / 0.022) ** 2)) * ember_a
                buf[..., 0] += eg * 1.00
                buf[..., 1] += eg * 0.30
                buf[..., 2] += eg * 0.06

        # 1.15s -> 3.3s: Delicate curling wisp of smoke rising from the extinguished wick
        if 1.15 <= end_t <= 3.40:
            smoke_env = smoothstep(1.15, 1.55, end_t) * (1.0 - smoothstep(2.35, 3.35, end_t))
            if smoke_env > 0.01:
                wick_y = cy + scale * (0.135 + dy_m)
                rise = max(0.0, end_t - 1.15)
                sy_rel = self.v - wick_y
                max_h = min(0.72, 0.38 * rise)
                in_sy = (sy_rel >= 0.0) & (sy_rel <= max_h)
                if np.any(in_sy):
                    u_s = np.clip(sy_rel / max(max_h, 1e-4), 0.0, 1.0)
                    sx_curve = cx + 0.06 * u_s + 0.032 * np.sin(u_s * 9.0 - end_t * 3.2)
                    sw = 0.016 + 0.038 * u_s
                    sm = np.exp(-(((self.u - sx_curve) / sw) ** 2)) * np.sin(u_s * math.pi) * smoke_env * 0.32
                    sm *= in_sy
                    buf[..., 0] += sm * 0.72
                    buf[..., 1] += sm * 0.76
                    buf[..., 2] += sm * 0.85

        buf = fast_bloom(buf, threshold=0.52, intensity=0.40) * self.vignette[..., None]
        chars, rgb_q = rgb_to_ascii(clamp(buf, 0.0, 1.0), self.cols, self.rows, self.ss)

        if blow_page and end_t < 1.05:
            self._blow_away_last_page(chars, rgb_q, max(0.0, min(1.0, end_t / 1.05)))

        return chars, rgb_q, "VI. Tắt nến"

    def render_story_melt_enter(self, enter_t: float) -> tuple[np.ndarray, np.ndarray, str]:
        """Transition from letter bottom candle to right side (cx=0.50, cy=-0.18) while Page 7 blows away like embers."""
        buf = np.zeros((self.h, self.w, 3), dtype=np.float32)
        p = smoothstep(0.0, 1.35, enter_t)
        cx = 0.50 * p
        cy = -0.82 + (-0.18 - (-0.82)) * p
        scale = 1.06 + (1.05 - 1.06) * p
        self._draw_candle_ss(
            buf, cx=cx, cy=cy, scale=scale, t=enter_t,
            lit=1.0, lean=0.0, unlit_vis=1.0, melt=0.0,
        )
        buf = fast_bloom(buf, threshold=0.52, intensity=0.40) * self.vignette[..., None]
        chars, rgb_q = rgb_to_ascii(clamp(buf, 0.0, 1.0), self.cols, self.rows, self.ss)
        if enter_t < 1.05:
            self._blow_away_last_page(chars, rgb_q, max(0.0, min(1.0, enter_t / 1.05)))
        return chars, rgb_q, "VI. Ngọn nến"

    def render_story_melt(self, melt_t: float, melt: float = 0.0, lit: float = 1.0) -> tuple[np.ndarray, np.ndarray, str]:
        """Render burning candle on the right (cx=0.50, cy=-0.18, scale=1.05) at melt progress [0..1] for post-letter lyrics."""
        buf = np.zeros((self.h, self.w, 3), dtype=np.float32)
        self._draw_candle_ss(
            buf, cx=0.50, cy=-0.18, scale=1.05, t=melt_t,
            lit=lit, lean=0.0, unlit_vis=1.0, melt=melt,
        )
        buf = fast_bloom(buf, threshold=0.52, intensity=0.40) * self.vignette[..., None]
        chars, rgb_q = rgb_to_ascii(clamp(buf, 0.0, 1.0), self.cols, self.rows, self.ss)
        return chars, rgb_q, "VI. Ngọn nến"

    def _draw_room_person(
        self,
        buf: np.ndarray,
        cam_zoom: float,
        cam_cx: float,
        cam_cy: float,
        t: float,
        tv_glow: float,
    ):
        """Render larger foreground armchair + person sitting IN FRONT of the TV (over-the-shoulder)."""
        wx = (self.u / cam_zoom) + cam_cx
        wy = (self.v / cam_zoom) + cam_cy

        # Foreground armchair & person in front of smaller background TV
        cx_chair = -0.34
        # Taller, cozy armchair backrest (top around wy = -0.14) so person sits deeply inside it
        sd_back = self._sd_round_box(wx - cx_chair, wy + 0.54, 0.34, 0.40, 0.09)
        sd_arm_l = self._sd_round_box(wx - (cx_chair - 0.33), wy + 0.68, 0.10, 0.28, 0.05)
        sd_arm_r = self._sd_round_box(wx - (cx_chair + 0.33), wy + 0.68, 0.10, 0.28, 0.05)
        sd_chair = np.minimum(sd_back, np.minimum(sd_arm_l, sd_arm_r))

        # 0.0s -> 1.9s: Person lowers deeply down into the armchair (head drops from +0.22 -> -0.14)
        # 1.9s -> 2.75s: Raises right arm with remote toward the smaller TV on upper-right
        sit_p = ease_in_out_cubic(smoothstep(0.25, 1.90, t))
        arm_p = ease_in_out_cubic(smoothstep(1.90, 2.75, t)) * (1.0 - 0.35 * smoothstep(3.4, 4.4, t))

        hip_x = cx_chair
        hip_y = -0.22 - 0.36 * sit_p   # -0.22 (standing) -> -0.58 (deeply seated)
        sh_x = hip_x
        sh_y = hip_y + 0.34 - 0.06 * sit_p  # +0.12 -> -0.30 (tucked below chair top -0.14!)
        head_x = sh_x + 0.02
        head_y = sh_y + 0.19                # +0.31 -> -0.11 (resting nicely at chair headrest!)

        hand_x = sh_x + 0.22 + 0.18 * arm_p
        hand_y = sh_y - 0.10 + 0.26 * arm_p

        sd_head = np.sqrt((wx - head_x) ** 2 + (wy - head_y) ** 2) - 0.135
        sd_torso = self._sd_capsule(wx, wy, hip_x, hip_y, sh_x, sh_y, 0.175)
        sd_sh_l = self._sd_capsule(wx, wy, sh_x - 0.18, sh_y - 0.04, sh_x + 0.18, sh_y - 0.04, 0.088)
        sd_arm_p = self._sd_capsule(wx, wy, sh_x + 0.15, sh_y - 0.04, hand_x, hand_y, 0.054)
        sd_person = np.minimum(np.minimum(sd_head, sd_torso), np.minimum(sd_sh_l, sd_arm_p))

        # 1. Shade person FIRST (head, shoulders & raised arm peek above the armchair backrest)
        in_person = sd_person <= 0.0
        if np.any(in_person):
            rim = np.exp(-np.abs(sd_person[in_person]) / 0.040)
            buf[in_person, 0] = 0.05 + 0.18 * rim + 0.28 * tv_glow * rim
            buf[in_person, 1] = 0.05 + 0.16 * rim + 0.48 * tv_glow * rim
            buf[in_person, 2] = 0.08 + 0.24 * rim + 0.68 * tv_glow * rim

        # 2. Shade armchair BACKREST & ARMRESTS ON TOP of person's lower back (camera is behind the chair!)
        in_chair = sd_chair <= 0.0
        if np.any(in_chair):
            # 3D rounded cushion shading on the back of the armchair + subtle stitched top/side bevel
            bevel = np.clip(-sd_chair[in_chair] / 0.10, 0.0, 1.0)
            rim = np.exp(-np.abs(sd_chair[in_chair]) / 0.032)
            cush = 0.16 + 0.18 * bevel + 0.14 * rim
            buf[in_chair, 0] = cush * 0.95 + 0.16 * tv_glow * rim
            buf[in_chair, 1] = cush * 0.72 + 0.26 * tv_glow * rim
            buf[in_chair, 2] = cush * 1.15 + 0.38 * tv_glow * rim

        # Remote control click flash & beam pulse toward TV (2.65s -> 3.25s)
        if 2.65 <= t <= 3.30:
            pulse_env = math.exp(-((t - 2.80) / 0.14) ** 2)
            rx0, ry0 = hand_x + 0.04, hand_y + 0.03
            tip_d = np.sqrt((wx - rx0) ** 2 + (wy - ry0) ** 2)
            tip_glow = np.exp(-((tip_d / 0.05) ** 2)) * pulse_env
            buf[..., 0] += tip_glow * 0.45
            buf[..., 1] += tip_glow * 0.95
            buf[..., 2] += tip_glow * 1.00

            travel = max(0.0, min(1.0, (t - 2.72) / 0.28))
            if 0.0 < travel < 1.0:
                bx = rx0 + (0.28 - rx0) * travel
                by = ry0 + (0.14 - ry0) * travel
                bd = np.sqrt((wx - bx) ** 2 + (wy - by) ** 2)
                bg = np.exp(-((bd / 0.045) ** 2)) * 0.90
                buf[..., 0] += bg * 0.4
                buf[..., 1] += bg * 0.9
                buf[..., 2] += bg * 1.0

    def _compose_tv_frame(
        self,
        scr_rgb: np.ndarray | None,
        tv_scale: float,
        power_on: bool,
        t: float,
        crt_phase: float = 1.0,
        tv_cx: float = 0.0,
        tv_cy: float = 0.0,
        base_buf: np.ndarray | None = None,
    ) -> np.ndarray:
        """Wrap any scene's RGB buffer inside the 3D SDF-shaded CRT TV bezel."""
        tu = (self.u - tv_cx) / tv_scale
        tv = (self.v - tv_cy + (0.02 if tv_scale < 1.2 else 0.0) / tv_scale) / tv_scale

        # Sleek 3D CRT body & wide inner screen (at tv_scale=1.56, rows 2..43 & cols 4..129 stay clear)
        sd_body = self._sd_round_box(tu, tv, 1.02, 0.66, 0.08)
        su = tu + 0.02
        sv = tv
        sd_scr = self._sd_round_box(su, sv, 0.91, 0.60, 0.06)

        buf = base_buf.copy() if base_buf is not None else np.zeros((self.h, self.w, 3), dtype=np.float32)

        # 1. Room background & table (only draw if no external room base_buf was provided)
        room_mask = sd_body > 0.0
        if base_buf is None and np.any(room_mask):
            wall_g = np.clip(0.05 + 0.05 * (1.0 - np.abs(tv)), 0.02, 0.10)
            buf[room_mask, 0] = wall_g[room_mask] * 0.70
            buf[room_mask, 1] = wall_g[room_mask] * 0.75
            buf[room_mask, 2] = wall_g[room_mask] * 1.05

            in_table = room_mask & (tv < -0.67)
            if np.any(in_table):
                sh = 1.0 - 0.75 * np.exp(-((tu / 0.85) ** 2 + ((tv + 0.67) / 0.12) ** 2))
                buf[in_table, 0] = 0.08 * sh[in_table]
                buf[in_table, 1] = 0.07 * sh[in_table]
                buf[in_table, 2] = 0.10 * sh[in_table]

        if np.any(room_mask):
            in_stand = room_mask & (tv >= -0.73) & (tv <= -0.65) & (np.abs(tu) <= 0.40)
            buf[in_stand] = np.array([0.22, 0.24, 0.30], dtype=np.float32)

            if np.any(tv > 0.65):
                for side in (-1.0, 1.0):
                    ax = tu * side
                    ay = tv - 0.65
                    proj = np.clip((ax * 0.72 + ay * 0.70), 0.0, 0.40)
                    dist_ant = np.sqrt((ax - proj * 0.72) ** 2 + (ay - proj * 0.70) ** 2)
                    buf[room_mask & (tv > 0.65) & (dist_ant < 0.014)] = np.array([0.45, 0.48, 0.58], dtype=np.float32)
                    tip_d = np.sqrt((ax - 0.29) ** 2 + (ay - 0.29) ** 2)
                    buf[room_mask & (tip_d < 0.024)] = np.array([0.65, 0.70, 0.82], dtype=np.float32)

        # 2. 3D Shaded TV Bezel (sd_body <= 0 & sd_scr > 0)
        in_bezel = (sd_body <= 0.0) & (sd_scr > 0.0)
        if np.any(in_bezel):
            bevel_t = np.clip(-sd_body / 0.06, 0.0, 1.0)
            light = np.clip(0.36 + 0.30 * (-tu * 0.45 + tv * 0.65) + 0.16 * bevel_t, 0.15, 0.85)
            buf[in_bezel, 0] = light[in_bezel] * 0.36
            buf[in_bezel, 1] = light[in_bezel] * 0.38
            buf[in_bezel, 2] = light[in_bezel] * 0.48

            # Inner recessed lip + subtle phosphor spill
            inner_rim = in_bezel & (sd_scr < 0.035)
            rim_spill = np.exp(-(sd_scr[inner_rim] / 0.020)) * (0.20 if power_on else 0.03)
            buf[inner_rim, 0] = buf[inner_rim, 0] * 0.55 + rim_spill * 0.45
            buf[inner_rim, 1] = buf[inner_rim, 1] * 0.55 + rim_spill * 0.72
            buf[inner_rim, 2] = buf[inner_rim, 2] * 0.55 + rim_spill * 1.00

            # Right-edge mini rotary knobs & power LED
            for ky in (0.28, 0.12):
                kd = np.sqrt((tu - 0.945) ** 2 + (tv - ky) ** 2)
                on_knob = in_bezel & (kd < 0.036)
                if np.any(on_knob):
                    k_shade = np.clip(0.55 + 0.45 * (-(tu - 0.945) * 12.0 + (tv - ky) * 12.0), 0.25, 1.0)
                    buf[on_knob, 0] = 0.55 * k_shade[on_knob]
                    buf[on_knob, 1] = 0.58 * k_shade[on_knob]
                    buf[on_knob, 2] = 0.68 * k_shade[on_knob]

            led_d = np.sqrt((tu - 0.945) ** 2 + (tv + 0.40) ** 2)
            led_glow = np.exp(-((led_d / 0.032) ** 2))
            if power_on:
                buf[in_bezel, 0] += led_glow[in_bezel] * 0.25
                buf[in_bezel, 1] += led_glow[in_bezel] * 1.00
                buf[in_bezel, 2] += led_glow[in_bezel] * 0.70
            else:
                buf[in_bezel, 0] += led_glow[in_bezel] * 0.75
                buf[in_bezel, 1] += led_glow[in_bezel] * 0.10
                buf[in_bezel, 2] += led_glow[in_bezel] * 0.15

        # 3. Curved CRT Screen (sd_scr <= 0)
        in_scr = sd_scr <= 0.0
        if np.any(in_scr):
            if scr_rgb is None or crt_phase <= 0.0:
                glare = np.exp(-(((su * 0.65 - sv * 0.85 + 0.25) / 0.28) ** 2)) * 0.07
                buf[in_scr, 0] = 0.02 + glare[in_scr] * 0.7
                buf[in_scr, 1] = 0.03 + glare[in_scr] * 0.8
                buf[in_scr, 2] = 0.05 + glare[in_scr]
            elif crt_phase < 1.0:
                # CRT Power-On horizontal electron beam -> expanding phosphor glow
                if crt_phase < 0.45:
                    bp = ease_in_out_cubic(crt_phase / 0.45)
                    beam = np.exp(-((sv / 0.026) ** 2)) * (np.abs(su) <= 0.90 * bp) * 1.15
                    buf[in_scr, 0] = beam[in_scr] * 0.92
                    buf[in_scr, 1] = beam[in_scr] * 0.96
                    buf[in_scr, 2] = beam[in_scr] * 1.00
                else:
                    exp_p = ease_out_cubic((crt_phase - 0.45) / 0.55)
                    glow = np.exp(-((sv / (0.04 + 0.55 * exp_p)) ** 2)) * (1.0 - 0.65 * exp_p)
                    buf[in_scr, 0] = glow[in_scr] * 0.45
                    buf[in_scr, 1] = glow[in_scr] * 0.72
                    buf[in_scr, 2] = glow[in_scr] * 0.95
            else:
                # Program content inside CRT glass with subtle scanlines & curved vignette
                scan = 0.95 + 0.05 * np.sin(sv * 155.0)
                crt_vig = np.clip(1.0 - 0.16 * ((su / 0.91) ** 2 + (sv / 0.60) ** 2), 0.65, 1.0)
                buf[in_scr] = scr_rgb[in_scr] * (scan * crt_vig)[in_scr, None]

        return buf

    def render_start(self, t: float, exit_u: float = 0.0) -> tuple[np.ndarray, np.ndarray, str]:
        """Cinematic 3D SDF-shaded ASCII START button with beveled metallic rim, light sweep, and bloom."""
        buf = np.zeros((self.h, self.w, 3), dtype=np.float32)
        loop_p = 2.0 * math.pi * (t / 2.4)
        fade = 1.0 - smoothstep(0.30, 1.0, exit_u)
        surge = 1.0 + 0.95 * math.sin(min(1.0, exit_u * 2.2) * math.pi) if exit_u > 0.0 else 1.0

        # 1. Soft atmospheric backdrop + subtle drifting stardust motes
        r_bg = np.sqrt((self.u * 0.62) ** 2 + self.v ** 2)
        halo = np.exp(-((r_bg / 0.52) ** 2)) * (0.14 + 0.03 * math.sin(loop_p)) * fade * surge
        buf[..., 0] += halo * 0.95
        buf[..., 1] += halo * 0.62
        buf[..., 2] += halo * 0.55

        for idx in range(28):
            su = ((idx * 0.413) % 2.4) - 1.2 + 0.05 * math.sin(loop_p + idx)
            sv = (((idx * 0.297 + t * 0.14) % 2.0) - 1.0)
            if abs(su) < 0.58 and abs(sv) < 0.20:
                continue
            d2 = (self.u - su) ** 2 + (self.v - sv) ** 2
            tw = (0.35 + 0.65 * (0.5 + 0.5 * math.sin(loop_p + idx * 1.7))) * fade
            mote = np.exp(-(d2 / 0.00055)) * tw * 0.55
            if idx % 3 == 0:
                buf[..., 0] += mote * 1.00
                buf[..., 1] += mote * 0.78
                buf[..., 2] += mote * 0.58
            else:
                buf[..., 0] += mote * 0.68
                buf[..., 1] += mote * 0.80
                buf[..., 2] += mote * 1.00

        # 2. 3D SDF Double-Beveled Pill Button (outer capsule + recessed inner glass)
        sd_out = self._sd_round_box(self.u, self.v, 0.54, 0.155, 0.085)
        sd_in = self._sd_round_box(self.u, self.v, 0.495, 0.118, 0.062)

        # Soft outer bloom aura
        out_aura = (sd_out > 0.0)
        if np.any(out_aura):
            ag = np.exp(-(sd_out[out_aura] / 0.075)) * (0.34 + 0.08 * math.sin(loop_p)) * fade * surge
            buf[out_aura, 0] += ag * 1.00
            buf[out_aura, 1] += ag * 0.68
            buf[out_aura, 2] += ag * 0.50

        # Specular light sweep gliding smoothly across the button every 2.4s
        sweep_x = -0.95 + 1.90 * ((t / 2.4) % 1.0)
        sweep = np.exp(-(((self.u - sweep_x) * 0.85 - self.v * 0.45) / 0.11) ** 2)

        # Beveled metallic/rose-gold rim (-0.025 <= sd_out <= 0 and sd_in > 0)
        on_rim = (sd_out <= 0.0) & (sd_in > 0.0)
        if np.any(on_rim):
            # 3D bevel curvature & top-left directional lighting
            rim_w = 0.042
            b_u = np.clip(-sd_out[on_rim] / rim_w, 0.0, 1.0)
            bevel_z = np.sin(b_u * math.pi)
            dir_l = np.clip(0.55 + 0.45 * (-self.u[on_rim] * 0.7 + self.v[on_rim] * 1.8), 0.15, 1.0)
            lum = (0.30 + 0.48 * bevel_z * dir_l + 0.55 * sweep[on_rim]) * fade * surge
            buf[on_rim, 0] = np.clip(lum * 1.00, 0.0, 1.0)
            buf[on_rim, 1] = np.clip(lum * 0.80, 0.0, 1.0)
            buf[on_rim, 2] = np.clip(lum * 0.64, 0.0, 1.0)

        # Inner frosted dark-glass panel
        in_glass = sd_in <= 0.0
        if np.any(in_glass):
            scan = 0.90 + 0.10 * np.sin(self.v[in_glass] * 175.0)
            center_glow = np.exp(-((self.u[in_glass] / 0.38) ** 2 + (self.v[in_glass] / 0.11) ** 2))
            g_lum = (0.08 + 0.16 * center_glow + 0.22 * sweep[in_glass]) * scan * fade * surge
            buf[in_glass, 0] = np.clip(g_lum * 0.95, 0.0, 1.0)
            buf[in_glass, 1] = np.clip(g_lum * 0.72, 0.0, 1.0)
            buf[in_glass, 2] = np.clip(g_lum * 0.62, 0.0, 1.0)

        # Cardinal filigree accent ticks around the button
        for tx, ty in ((-0.60, 0.0), (0.60, 0.0), (0.0, 0.21), (0.0, -0.21)):
            td = np.sqrt(((self.u - tx) * 0.75) ** 2 + (self.v - ty) ** 2)
            tg = np.exp(-((td / 0.022) ** 2)) * (0.50 + 0.30 * math.sin(loop_p)) * fade * surge
            buf[..., 0] += tg * 1.00
            buf[..., 1] += tg * 0.78
            buf[..., 2] += tg * 0.58

        # 3D SDF Play Triangle inside left of button (u in [-0.23, -0.12])
        tri_u = self.u - (-0.23)
        in_tri = (tri_u >= 0.0) & (tri_u <= 0.11) & (np.abs(self.v) <= 0.062 * (1.0 - tri_u / 0.11))
        if np.any(in_tri):
            t_shade = (0.72 + 0.28 * (1.0 - tri_u[in_tri] / 0.11) + 0.25 * sweep[in_tri]) * fade * surge
            buf[in_tri, 0] = np.clip(t_shade * 1.00, 0.0, 1.0)
            buf[in_tri, 1] = np.clip(t_shade * 0.88, 0.0, 1.0)
            buf[in_tri, 2] = np.clip(t_shade * 0.74, 0.0, 1.0)

        buf = fast_bloom(buf, threshold=0.45, intensity=0.46) * self.vignette[..., None]
        chars, rgb_q = rgb_to_ascii(clamp(buf, 0.0, 1.0), self.cols, self.rows, self.ss)

        # Crisp S T A R T label beside the 3D Play triangle
        label_r = 22
        label_c = 66
        label_txt = "S T A R T"
        if exit_u <= 0.0:
            pulse_a = 0.84 + 0.16 * math.sin(loop_p)
            overlay_text(chars, rgb_q, label_r, label_c, label_txt, (255, 240, 222), pulse_a)
        else:
            ember_glyphs = "*·+':░"
            for ci, ch in enumerate(label_txt):
                if ch == " ":
                    continue
                c_orig = label_c + ci
                h_seed = ((label_r * 31 + c_orig * 17) % 100) / 100.0
                loc_u = max(0.0, min(1.0, (exit_u - 0.15 * h_seed) / 0.85))
                fe = 1.0 - smoothstep(0.30, 1.0, loc_u)
                if fe <= 0.04:
                    continue
                nr = label_r - int(round((4.0 + 7.0 * h_seed) * loc_u))
                nc = c_orig + int(round(3.0 * math.sin(loc_u * 6.0 + h_seed * 6.28)))
                if 0 <= nr < self.rows and 0 <= nc < self.cols:
                    chars[nr, nc] = ch if loc_u < 0.28 else ember_glyphs[(label_r + ci) % len(ember_glyphs)]
                    rgb_q[nr, nc, 0] = min(255, int(255 * fe))
                    rgb_q[nr, nc, 1] = min(255, int(230 * (1.0 - 0.55 * loc_u) * fe))
                    rgb_q[nr, nc, 2] = min(255, int(195 * (1.0 - 0.85 * loc_u) * fe))

        return chars, rgb_q, "0. Start"

    def render_intro(self, t: float) -> tuple[np.ndarray, np.ndarray, str]:
        """Act I: Person sits IN FRONT of TV -> clicks remote to turn TV on -> then zooms into TV."""
        # 0.0s -> 2.8s: Focus on person sitting in armchair, smaller TV in background (0.56x, upper-right)
        # 2.8s -> 4.1s: Remote clicks TV ON -> CRT flash -> Eye appears
        # 4.2s -> 6.8s: AFTER TV turns on, camera pushes forward into the TV (1.56x)
        push_p = ease_in_out_cubic(smoothstep(4.2, 6.8, t))
        tv_scale = 0.56 + (1.56 - 0.56) * push_p
        tv_cx = 0.28 * (1.0 - push_p)
        tv_cy = 0.16 * (1.0 - push_p)

        power_on = t >= 2.80
        if t < 2.80:
            crt_phase = 0.0
        elif t < 3.90:
            crt_phase = (t - 2.80) / 1.10
        else:
            crt_phase = 1.0

        # Eye scene starts right as TV turns on (t_eye = t - 3.9)
        t_eye = max(0.0, t - 3.9)
        if t_eye < 0.3:
            openness = 0.02
        elif t_eye < 2.4:
            openness = 0.02 + 0.98 * ease_in_out_cubic((t_eye - 0.3) / 2.1)
        else:
            openness = 1.0

        for blink_t in (4.0, 7.0):
            dt_blink = t_eye - blink_t
            if 0.0 <= dt_blink < 0.34:
                if dt_blink < 0.12:
                    openness *= 1.0 - 0.96 * ease_in_out_cubic(dt_blink / 0.12)
                else:
                    openness *= 0.04 + 0.96 * ease_in_out_cubic((dt_blink - 0.12) / 0.22)

        gaze_x, gaze_y = 0.0, 0.0
        if 0.3 <= t_eye < 8.4:
            keys = [
                (0.3, 0.0, 0.0),
                (2.4, 0.0, 0.0),
                (3.3, -0.22, 0.07),
                (4.6, -0.20, 0.06),
                (5.5, 0.24, -0.05),
                (6.6, 0.22, -0.04),
                (7.5, -0.08, -0.10),
                (8.2, 0.0, 0.0),
                (8.4, 0.0, 0.0),
            ]
            for i in range(len(keys) - 1):
                tk0, x0, y0 = keys[i]
                tk1, x1, y1 = keys[i + 1]
                if tk0 <= t_eye < tk1:
                    u = ease_in_out_cubic((t_eye - tk0) / (tk1 - tk0))
                    gaze_x = x0 + (x1 - x0) * u
                    gaze_y = y0 + (y1 - y0) * u
                    break
            gaze_x += 0.008 * math.sin(t_eye * 3.7)
            gaze_y += 0.006 * math.cos(t_eye * 2.9)

        base_eye_zoom = 0.68 * (tv_scale / 1.56)
        zoom = base_eye_zoom
        if t_eye >= 8.3:
            p = min(1.0, (t_eye - 8.3) / 4.2)
            zp = p * p * p * (p * (p * 6.0 - 15.0) + 10.0)
            zoom = base_eye_zoom * math.exp(3.95 * zp)

        warp_alpha = smoothstep(9.6, 11.2, t_eye) * (1.0 - smoothstep(12.4, 13.8, t_eye))

        eye_state = AnimState(
            t=t_eye,
            openness=openness,
            gaze_x=gaze_x,
            gaze_y=gaze_y,
            pupil_radius=0.148 + 0.012 * math.sin(t_eye * 1.6) + 0.048 * smoothstep(8.3, 11.6, t_eye),
            zoom=zoom,
            warp_alpha=warp_alpha,
            nebula_alpha=0.0,
            phase_name="I. Ánh mắt thức giấc",
        )
        eye_rgb = self.eye.render_eye(eye_state)
        star_rgb = self.eye.render_starfield(eye_state)
        eye_alpha = 1.0 - smoothstep(11.4, 12.5, t_eye)
        scr_rgb = clamp(eye_rgb * eye_alpha + star_rgb, 0.0, 1.0)

        buf = self._compose_tv_frame(
            scr_rgb, tv_scale=tv_scale, power_on=power_on, t=t, crt_phase=crt_phase,
            tv_cx=tv_cx, tv_cy=tv_cy,
        )
        # Draw foreground person + armchair IN FRONT OF the TV until camera pushes past them
        if push_p < 0.99:
            tv_glow = smoothstep(2.8, 3.6, t)
            cam_zoom = 1.0 + 1.8 * push_p
            cam_cx = 0.25 * push_p
            cam_cy = 0.55 * push_p
            self._draw_room_person(buf, cam_zoom, cam_cx, cam_cy, t, tv_glow)
        buf = fast_bloom(buf, threshold=0.55, intensity=0.42) * self.vignette[..., None]
        chars, rgb_q = rgb_to_ascii(clamp(buf, 0.0, 1.0), self.cols, self.rows, self.ss)
        return chars, rgb_q, "I. Bật TV & Ánh mắt"

    def render_loves_me(self, t: float, lm_clock: float | None = None) -> tuple[np.ndarray, np.ndarray, str]:
        """Act II: High-contrast Loves me, loves me not daisy -> lands on 'Loves me!' -> bouquet."""
        local_t = lm_clock if (self.interactive and lm_clock is not None) else (t - T_INTRO_END)
        dur = T_LOVES_END - T_INTRO_END
        appear = smoothstep(0.0, 0.85, local_t)

        if self.interactive:
            done_dt = (local_t - self.lm_done_time) if self.lm_done_time is not None else -1.0
            # Meadow & flower darken slowly (0.8s -> 3.8s)
            fade_out = 1.0 - smoothstep(0.8, 3.8, done_dt) if done_dt >= 0.0 else 1.0
        else:
            done_dt = -1.0
            fade_out = 1.0 - smoothstep(dur - 1.0, dur, local_t)

        scene_alpha = appear * fade_out

        # Cinematic twilight sky gradient with smooth Bayer dithering + rolling hills + meadow grass
        buf = np.zeros((self.h, self.w, 3), dtype=np.float32)
        sky_t = np.clip((0.85 - self.v) / 1.7 + self.lm_bayer * 0.08, 0.0, 1.0)
        buf[..., 0] = (0.02 + 0.14 * sky_t) * scene_alpha
        buf[..., 1] = (0.03 + 0.08 * sky_t) * scene_alpha
        buf[..., 2] = (0.12 + 0.20 * sky_t) * scene_alpha
        buf[self.lm_hill1] = np.array([0.05, 0.08, 0.24], dtype=np.float32) * scene_alpha
        buf[self.lm_hill2] = np.array([0.04, 0.15, 0.12], dtype=np.float32) * scene_alpha
        buf[self.lm_ground] = np.array([0.05, 0.18, 0.11], dtype=np.float32) * scene_alpha
        # Soft radial contrast dimming behind the flower so petals stand out cleanly
        buf *= self.lm_flower_halo[..., None]

        # Swaying meadow grass blades
        for gu, gv, gh, gph in zip(self.lm_grass_u, self.lm_grass_v, self.lm_grass_h, self.lm_grass_phase):
            bend_g = 0.014 * math.sin(local_t * 2.0 + float(gph))
            in_g = (self.v >= gv) & (self.v <= gv + gh) & (np.abs(self.u - (gu + bend_g * np.clip((self.v - gv) / gh, 0.0, 1.0))) < 0.008)
            buf[in_g] = np.array([0.16, 0.52, 0.24], dtype=np.float32) * scene_alpha

        self._draw_bg_stars(buf, local_t, intensity=0.68 * scene_alpha)

        # Pluck timestamps (either interactive user clicks or deterministic auto schedule)
        if self.interactive:
            pluck_times = self.lm_plucked_times
        else:
            pluck_start, pluck_step = 0.85, 0.65
            cnt = max(0, min(self.lm_n, int((local_t - pluck_start) / pluck_step) + (1 if local_t >= pluck_start else 0)))
            pluck_times = [pluck_start + k * pluck_step for k in range(cnt)]

        plucked_count = len(pluck_times)

        # Gentle sway + recoil from the most recent pluck
        sway_x = 0.025 * math.sin(local_t * 1.8)
        if plucked_count > 0:
            last_dt = local_t - pluck_times[-1]
            if 0.0 <= last_dt < 0.45:
                last_idx = self.lm_order[plucked_count - 1]
                last_ang = (last_idx / self.lm_n) * (2.0 * math.pi) - math.pi / 2.0
                sway_x += math.cos(last_ang) * 0.025 * math.exp(-last_dt * 6.0)

        head_x = sway_x
        head_y = 0.02 + abs(sway_x) * 0.12

        # Curved green stem & arched leaves (clear bright emerald contrast)
        stem_x = head_x * np.clip((self.v + 0.68) / (head_y + 0.68), 0.0, 1.0)
        in_stem = (self.v >= -0.68) & (self.v <= head_y) & (np.abs(self.u - stem_x) < 0.018)
        buf[in_stem] = np.array([0.22, 0.72, 0.34], dtype=np.float32) * scene_alpha

        for lx0, ly0, dir_s in ((-0.01, -0.34, -1.0), (0.01, -0.46, 1.0)):
            du_l = (self.u - lx0) * dir_s
            in_l = (du_l >= 0.0) & (du_l <= 0.24)
            if np.any(in_l):
                u_l = np.clip(du_l / 0.24, 0.0, 1.0)
                arch_v = ly0 + 0.06 * u_l - 0.07 * (u_l ** 1.8)
                w_l = 0.052 * (np.maximum(0.0, np.sin(u_l * math.pi)) ** 0.72)
                m_l = in_l & (np.abs(self.v - arch_v) <= w_l)
                buf[m_l] = np.array([0.26, 0.78, 0.38], dtype=np.float32) * scene_alpha

        # Draw remaining attached petals (spaced cleanly)
        plucked_set = set(self.lm_order[:plucked_count])
        petal_angles = []
        for i in range(self.lm_n):
            if i not in plucked_set:
                ang = (i / self.lm_n) * (2.0 * math.pi) - math.pi / 2.0 + sway_x * 0.35
                petal_angles.append((i, ang))
        petal_angles.sort(key=lambda item: -math.sin(item[1]))
        for i, ang in petal_angles:
            lb = 0.5 + 0.5 * (-math.sin(ang) * 0.7 - math.cos(ang) * 0.3)
            bend = float(self.lm_bends[i]) + 0.010 * math.sin(local_t * 2.2 + i * 0.6)
            self._draw_daisy_petal_ss(
                buf, head_x, head_y, ang, float(self.lm_lens[i]), 0.135,
                max(0.0, min(1.0, lb)), bend, alpha=scene_alpha,
            )

        # Draw detached falling petals (feather-soft glide)
        for p_k, p_t in enumerate(pluck_times):
            idx = self.lm_order[p_k]
            age = local_t - p_t
            if age < 0.0 or age > 4.5:
                continue
            base_ang = (idx / self.lm_n) * (2.0 * math.pi) - math.pi / 2.0
            px = head_x + math.cos(base_ang) * 0.06 * min(1.0, age * 2.5) + 0.12 * math.sin(age * 2.6 + float(self.lm_phases[idx])) * min(1.0, age * 1.5)
            py = head_y + math.sin(base_ang) * 0.04 * min(1.0, age * 2.5) - 0.18 * age
            if py < -0.95:
                continue
            ang_f = base_ang + float(self.lm_drifts[idx]) * min(1.0, age * 1.4) + 0.25 * math.sin(age * 2.6 + float(self.lm_phases[idx]))
            shrink = max(0.76, 1.0 - age * 0.05)
            fade_p = scene_alpha * (1.0 - smoothstep(3.4, 4.5, age))
            self._draw_daisy_petal_ss(
                buf, px, py, ang_f, float(self.lm_lens[idx]) * shrink, 0.125 * shrink,
                0.82, float(self.lm_bends[idx]) + 0.018 * math.sin(age * 3.0 + float(self.lm_phases[idx])),
                alpha=fade_p,
            )

        # Golden seed center (larger & richer contrast)
        r_c = np.sqrt((self.u - head_x) ** 2 + (self.v - head_y) ** 2)
        in_c = r_c <= 0.112
        c_shade = np.clip(1.0 - 0.45 * (r_c / 0.112) ** 2, 0.42, 1.0)
        buf[in_c, 0] = (1.00 * c_shade[in_c]) * scene_alpha
        buf[in_c, 1] = (0.78 * c_shade[in_c]) * scene_alpha
        buf[in_c, 2] = (0.18 * c_shade[in_c]) * scene_alpha

        buf = fast_bloom(buf, threshold=0.55, intensity=0.40) * self.vignette[..., None]
        chars, rgb_q = rgb_to_ascii(clamp(buf, 0.0, 1.0), self.cols, self.rows, self.ss)

        # Crisp status text ("Click / Space to pluck" / "Loves me" / "Loves me not" / "Loves me!")
        if plucked_count == 0:
            msg, m_col = "Click or Space to pluck...", (192, 224, 36)
        elif plucked_count == self.lm_n:
            msg, m_col = "Loves me!", (255, 143, 192)
        elif plucked_count % 2 == 1:
            msg, m_col = "Loves me", (255, 143, 192)
        else:
            msg, m_col = "Loves me not", (169, 188, 255)

        if done_dt >= 0.0:
            # Keep exact "Loves me!" text and glide slowly & smoothly from row 4 -> center_row (23)
            raw_fly = max(0.0, min(1.0, (done_dt - 1.0) / 3.2))
            fly_p = 0.5 - 0.5 * math.cos(math.pi * raw_fly)  # gentle sine ease-in-out
            row_f = 4.0 + (self.heart_scene.center_row - 4.0) * fly_p
            cur_row = int(round(row_f))

            if done_dt < 4.45:
                txt = "Loves me!"
                col_x = (self.cols - len(txt)) // 2
                # Subtle 1-row motion trail while gliding down
                if 0.05 < raw_fly < 0.95 and cur_row > 4:
                    overlay_text(chars, rgb_q, cur_row - 1, col_x, txt, (255, 143, 192), appear * 0.20)
                for c in range(max(0, col_x - 2), min(self.cols, col_x + len(txt) + 2)):
                    chars[cur_row, c] = " "
                overlay_text(chars, rgb_q, cur_row, col_x, txt, (255, 143, 192), appear)
            else:
                target = "I love you"
                glyphs = "*#@%&?!+=~/:xkzmwv73"
                tick = int(done_dt / 0.08)
                col_x = (self.cols - len(target)) // 2
                for c in range(max(0, col_x - 3), min(self.cols, col_x + len(target) + 3)):
                    chars[cur_row, c] = " "
                for i, tch in enumerate(target):
                    t_lock = 4.85 + i * 0.13
                    c = col_x + i
                    if not (0 <= c < self.cols):
                        continue
                    if done_dt >= t_lock:
                        if tch == " ":
                            continue
                        flash = math.exp(-((done_dt - t_lock) / 0.16) ** 2)
                        chars[cur_row, c] = tch
                        rgb_q[cur_row, c, 0] = 255
                        rgb_q[cur_row, c, 1] = min(255, int(240 + 15 * flash))
                        rgb_q[cur_row, c, 2] = min(255, int(248 + 7 * flash))
                    else:
                        g_idx = (tick * 7 + i * 13) % len(glyphs)
                        chars[cur_row, c] = glyphs[g_idx]
                        rgb_q[cur_row, c, 0] = 235
                        rgb_q[cur_row, c, 1] = 145
                        rgb_q[cur_row, c, 2] = 205
        elif scene_alpha > 0.05:
            col_x = (self.cols - len(msg)) // 2
            for c in range(max(0, col_x - 2), min(self.cols, col_x + len(msg) + 2)):
                chars[4, c] = " "
            overlay_text(chars, rgb_q, 4, col_x, msg, m_col, scene_alpha)

        self._apply_tv_bezel_overlay(chars, rgb_q)
        return chars, rgb_q, "II. Yêu hay không yêu"

    def render_heart(self, t: float) -> tuple[np.ndarray, np.ndarray, str]:
        """Act III: 50 languages slow->fast -> converge to center -> 3D Heart."""
        local_t = t - T_LOVES_END
        buf = self.heart_scene.render_ss_rgb(local_t, fade_out=1.0)
        buf = fast_bloom(buf, threshold=0.52, intensity=0.38) * self.vignette[..., None]
        chars, rgb_q = rgb_to_ascii(clamp(buf, 0.0, 1.0), self.cols, self.rows, self.ss)

        # "I love you" starts already visible from Act II's "Loves me!" handoff
        self.heart_scene._render_languages(chars, rgb_q, local_t, instant_hero=True, fade_out=1.0)

        return chars, rgb_q, "III. Trái tim"

    def _draw_butterfly_ss(
        self,
        buf: np.ndarray,
        cx: float,
        cy: float,
        scale: float,
        flap_t: float,
        tilt_ang: float = 0.0,
        alpha: float = 1.0,
    ):
        """Draw a true 3D perspective-projected, majestic flapping iridescent butterfly in supersampled (u, v) space."""
        if alpha <= 0.02 or scale <= 0.02:
            return

        # Lazy-build dense 3D butterfly wing & body point-cloud once (cached on self)
        if not hasattr(self, "_bfly_pts"):
            rng_b = np.random.default_rng(77)
            pts_wx, pts_wy, pts_r, pts_g, pts_b, pts_is_wing = [], [], [], [], [], []

            # Sample classic wide-winged Butterfly curve (theta=0 is +Y up; x=r*sin, y=r*cos)
            n_th = 480
            n_rad = 22
            ths = np.linspace(0.0, 2.0 * math.pi, n_th, endpoint=False, dtype=np.float32)
            r_curve = np.exp(np.cos(ths)) - 2.0 * np.cos(4.0 * ths) - np.sin(ths / 12.0) ** 5
            r_curve = np.maximum(0.0, r_curve) / 3.6
            cx_curve = r_curve * np.sin(ths)
            cy_curve = r_curve * np.cos(ths)

            for rad_f in np.linspace(0.10, 1.0, n_rad, dtype=np.float32):
                wx = cx_curve * rad_f * 0.62
                wy = cy_curve * rad_f * 0.46
                # Iridescent Morpho-cyan & rose-magenta coloring with dark velvet veins & rim spots
                ang = np.arctan2(wy, np.abs(wx) + 1e-4)
                vein = 0.48 + 0.52 * (0.5 + 0.5 * np.cos(ang * 10.0)) ** 0.6
                is_rim = rad_f > 0.86
                is_spot = (rad_f > 0.87) & (rad_f < 0.96) & (np.sin(ang * 14.0) > 0.65)
                # Inner body-side rose-violet -> mid electric cyan-blue -> dark velvet border
                t_r = np.clip(rad_f, 0.0, 1.0)
                rc = np.where(is_spot, 1.0, np.where(is_rim, 0.14, (0.95 * (1.0 - t_r) + 0.22 * t_r) * vein))
                gc = np.where(is_spot, 0.98, np.where(is_rim, 0.18, (0.35 * (1.0 - t_r) + 0.88 * t_r) * vein))
                bc = np.where(is_spot, 1.0, np.where(is_rim, 0.32, (0.78 * (1.0 - t_r) + 1.00 * t_r) * vein))

                pts_wx.append(wx)
                pts_wy.append(wy)
                pts_r.append(rc)
                pts_g.append(gc)
                pts_b.append(bc)
                pts_is_wing.append(np.ones_like(wx, dtype=bool))

            # Slender 3D thorax/abdomen + head + 2 curved antennae
            by = np.linspace(-0.20, 0.16, 48, dtype=np.float32)
            for dx in (-0.010, 0.0, 0.010):
                pts_wx.append(np.full_like(by, dx))
                pts_wy.append(by)
                pts_r.append(np.full_like(by, 0.82 if dx == 0.0 else 0.55))
                pts_g.append(np.full_like(by, 0.78 if dx == 0.0 else 0.50))
                pts_b.append(np.full_like(by, 0.95 if dx == 0.0 else 0.75))
                pts_is_wing.append(np.zeros_like(by, dtype=bool))

            for sgn in (-1.0, 1.0):
                au = np.linspace(0.0, 1.0, 20, dtype=np.float32)
                ax = sgn * (0.015 + 0.065 * (au ** 1.4))
                ay = 0.15 + 0.13 * au
                pts_wx.append(ax)
                pts_wy.append(ay)
                pts_r.append(np.full_like(au, 0.78))
                pts_g.append(np.full_like(au, 0.92))
                pts_b.append(np.full_like(au, 1.00))
                pts_is_wing.append(np.zeros_like(au, dtype=bool))

            self._bfly_pts = (
                np.concatenate(pts_wx).astype(np.float32),
                np.concatenate(pts_wy).astype(np.float32),
                np.concatenate(pts_r).astype(np.float32),
                np.concatenate(pts_g).astype(np.float32),
                np.concatenate(pts_b).astype(np.float32),
                np.concatenate(pts_is_wing),
            )

        wx, wy, pr, pg, pb, is_wing = self._bfly_pts

        # Graceful, majestic 3D wingbeat around central thorax hinge
        flap_ang = 0.78 * math.sin(flap_t * 6.2)
        cf, sf = math.cos(flap_ang), math.sin(flap_ang)
        sgn_w = np.where(wx >= 0.0, 1.0, -1.0)
        abs_wx = np.abs(wx)

        x3 = np.where(is_wing, sgn_w * abs_wx * cf, wx)
        y3 = wy
        z3 = np.where(is_wing, abs_wx * sf, 0.0)

        # 3D flight banking (tilt_ang around Z + gentle forward pitch 0.42 rad so 3D depth pops!)
        ct, st = math.cos(tilt_ang), math.sin(tilt_ang)
        x_t = x3 * ct - y3 * st
        y_t = x3 * st + y3 * ct
        z_t = z3

        pitch = 0.44 + 0.12 * math.sin(flap_t * 2.1)
        cp, sp = math.cos(pitch), math.sin(pitch)
        y_p = y_t * cp - z_t * sp
        z_p = y_t * sp + z_t * cp

        # Perspective projection
        cam_d = 2.4
        inv_z = cam_d / np.maximum(0.6, cam_d - z_p * scale)
        u_proj = cx + x_t * scale * inv_z
        v_proj = cy + y_p * scale * inv_z

        # Dynamic 3D wing sheen based on flap angle
        sheen = 0.72 + 0.45 * max(0.0, math.cos(flap_ang - 0.35))
        px = np.rint(((u_proj / self.aspect) + 1.0) * 0.5 * self.w).astype(np.int32)
        py = np.rint(((-v_proj) + 1.0) * 0.5 * self.h).astype(np.int32)

        valid = (px >= 1) & (px < self.w - 1) & (py >= 1) & (py < self.h - 1)
        if not np.any(valid):
            return

        # Sort back-to-front by z_p so nearer wing cleanly occludes farther wing
        order = np.argsort(z_p[valid])
        px_v = px[valid][order]
        py_v = py[valid][order]
        rc_v = np.clip(pr[valid][order] * sheen, 0.0, 1.0) * alpha
        gc_v = np.clip(pg[valid][order] * sheen, 0.0, 1.0) * alpha
        bc_v = np.clip(pb[valid][order] * sheen, 0.0, 1.0) * alpha

        # Splat 2x2 supersampled pixels for silky continuous wings
        for dy_s in (0, 1):
            for dx_s in (0, 1):
                buf[py_v + dy_s, px_v + dx_s, 0] = np.maximum(buf[py_v + dy_s, px_v + dx_s, 0], rc_v)
                buf[py_v + dy_s, px_v + dx_s, 1] = np.maximum(buf[py_v + dy_s, px_v + dx_s, 1], gc_v)
                buf[py_v + dy_s, px_v + dx_s, 2] = np.maximum(buf[py_v + dy_s, px_v + dx_s, 2], bc_v)

    def _init_flower_garden(self, rng: np.random.Generator):
        """Precompute a lush, multi-layered colorful flower garden across rolling hills."""
        # Palette: Rose Pink, Coral Peach, Golden Sunburst, Lavender Violet, Sky Cyan, Pearl Cream
        palettes = [
            ((1.00, 0.36, 0.66), (1.00, 0.72, 0.86)),
            ((1.00, 0.52, 0.36), (1.00, 0.82, 0.65)),
            ((1.00, 0.78, 0.24), (1.00, 0.94, 0.62)),
            ((0.72, 0.46, 1.00), (0.88, 0.76, 1.00)),
            ((0.32, 0.84, 1.00), (0.76, 0.96, 1.00)),
            ((0.98, 0.88, 0.94), (1.00, 0.98, 1.00)),
        ]
        # 20 flowers across 3 depth layers (back -> mid -> front)
        xs = np.linspace(-1.18, 1.18, 20) + rng.uniform(-0.04, 0.04, 20)
        flowers = []
        for idx, fx in enumerate(xs):
            layer = idx % 3  # 0=back, 1=mid, 2=front
            base_y = -0.32 - 0.14 * layer + float(rng.uniform(-0.04, 0.04))
            head_y = base_y + 0.30 + 0.14 * layer + float(rng.uniform(-0.03, 0.05))
            rad = 0.095 + 0.032 * layer + float(rng.uniform(-0.01, 0.015))
            n_pet = int(rng.choice([6, 7, 8]))
            c_base, c_tip = palettes[int((idx + rng.integers(0, 2)) % len(palettes))]
            # Stagger bloom timing from center outward as the butterfly flies across (2.0s -> 6.5s)
            t_bloom = 2.0 + 4.3 * (abs(float(fx)) / 1.25) + float(rng.uniform(0.0, 0.55))
            phase = float(rng.uniform(0.0, 2.0 * math.pi))
            flowers.append((layer, float(fx), base_y, head_y, rad, n_pet, c_base, c_tip, t_bloom, phase))

        flowers.sort(key=lambda f: f[0])  # draw back-to-front
        self.garden_flowers = flowers

        # Lush swaying grass blades
        n_grass = 46
        self.gd_grass_u = rng.uniform(-self.aspect * 0.96, self.aspect * 0.96, n_grass)
        self.gd_grass_v = rng.uniform(-0.96, -0.36, n_grass)
        self.gd_grass_h = rng.uniform(0.14, 0.34, n_grass)
        self.gd_grass_ph = rng.uniform(0.0, 2.0 * math.pi, n_grass)

        # Rolling hills & twilight sky masks
        h1_top = -0.26 + 0.10 * np.sin(self.u * 2.1 + 0.6)
        h2_top = -0.44 + 0.08 * np.cos(self.u * 2.6 - 0.4)
        self.gd_hill1 = self.v <= h1_top
        self.gd_hill2 = self.v <= h2_top
        self.gd_ground = self.v <= -0.60

        # Floating golden/cyan fireflies
        n_ff = 26
        self.gd_ff_u = rng.uniform(-self.aspect * 0.9, self.aspect * 0.9, n_ff)
        self.gd_ff_v = rng.uniform(-0.55, 0.55, n_ff)
        self.gd_ff_ph = rng.uniform(0.0, 2.0 * math.pi, n_ff)

    def _render_garden_ss(self, local_t: float, t: float) -> np.ndarray:
        """Render the cinematic twilight colorful flower garden in supersampled (u, v) space."""
        buf = np.zeros((self.h, self.w, 3), dtype=np.float32)
        bg_alpha = smoothstep(1.6, 3.2, local_t)
        if bg_alpha > 0.01:
            sky_t = np.clip((0.85 - self.v) / 1.7, 0.0, 1.0)
            buf[..., 0] = (0.02 + 0.14 * sky_t) * bg_alpha
            buf[..., 1] = (0.03 + 0.09 * sky_t) * bg_alpha
            buf[..., 2] = (0.10 + 0.22 * sky_t) * bg_alpha
            buf[self.gd_hill1] = np.array([0.04, 0.10, 0.16], dtype=np.float32) * bg_alpha
            buf[self.gd_hill2] = np.array([0.04, 0.16, 0.11], dtype=np.float32) * bg_alpha
            buf[self.gd_ground] = np.array([0.05, 0.20, 0.11], dtype=np.float32) * bg_alpha

            for gu, gv, gh, gph in zip(self.gd_grass_u, self.gd_grass_v, self.gd_grass_h, self.gd_grass_ph):
                bend_g = 0.016 * math.sin(local_t * 2.1 + float(gph))
                in_g = (self.v >= gv) & (self.v <= gv + gh) & (
                    np.abs(self.u - (gu + bend_g * np.clip((self.v - gv) / gh, 0.0, 1.0))) < 0.008
                )
                buf[in_g] = np.array([0.16, 0.56, 0.26], dtype=np.float32) * bg_alpha

        self._draw_bg_stars(buf, t, intensity=0.52)

        # Render each colorful flower blooming in the butterfly's wake
        for layer, fx, base_y, head_y, rad, n_pet, c_base, c_tip, t_bloom, phase in self.garden_flowers:
            grow = ease_out_cubic(smoothstep(t_bloom - 0.5, t_bloom + 0.45, local_t))
            bloom = ease_out_cubic(smoothstep(t_bloom, t_bloom + 1.05, local_t))
            if grow <= 0.02:
                continue

            sway = 0.022 * math.sin(local_t * 1.9 + phase) * grow
            cur_hy = base_y + (head_y - base_y) * grow
            cur_hx = fx + sway

            # Curved emerald stem
            st_u = fx + sway * np.clip((self.v - base_y) / max(0.05, cur_hy - base_y), 0.0, 1.0)
            in_stem = (self.v >= base_y) & (self.v <= cur_hy) & (np.abs(self.u - st_u) <= 0.011)
            buf[in_stem] = np.array([0.20, 0.68, 0.32], dtype=np.float32) * grow

            if bloom <= 0.02:
                continue

            cur_rad = rad * (0.25 + 0.75 * bloom)
            du = self.u - cur_hx
            dv = self.v - cur_hy
            r_fl = np.sqrt(du * du + dv * dv)
            in_box = r_fl <= cur_rad * 1.15
            if not np.any(in_box):
                continue

            ang = np.arctan2(dv[in_box], du[in_box]) + phase * 0.4 + sway * 0.8
            pet_wave = 0.56 + 0.44 * np.cos(ang * n_pet)
            pet_r = cur_rad * (0.42 + 0.58 * (np.maximum(0.0, pet_wave) ** 0.65))
            rr_sub = r_fl[in_box]
            in_pet = (rr_sub <= pet_r) & (rr_sub >= cur_rad * 0.22)
            if np.any(in_pet):
                t_rad = np.clip((rr_sub[in_pet] - cur_rad * 0.22) / (cur_rad * 0.85), 0.0, 1.0)
                shade = (0.68 + 0.32 * (1.0 - t_rad * 0.35)) * bloom
                ys_b, xs_b = np.where(in_box)
                ys_p, xs_p = ys_b[in_pet], xs_b[in_pet]
                buf[ys_p, xs_p, 0] = np.clip((c_base[0] * (1.0 - t_rad) + c_tip[0] * t_rad) * shade, 0.0, 1.0)
                buf[ys_p, xs_p, 1] = np.clip((c_base[1] * (1.0 - t_rad) + c_tip[1] * t_rad) * shade, 0.0, 1.0)
                buf[ys_p, xs_p, 2] = np.clip((c_base[2] * (1.0 - t_rad) + c_tip[2] * t_rad) * shade, 0.0, 1.0)

            # Warm glowing golden seed center
            in_ctr = r_fl <= cur_rad * 0.26
            if np.any(in_ctr):
                c_sh = np.clip(1.0 - 0.35 * (r_fl[in_ctr] / (cur_rad * 0.26)) ** 2, 0.5, 1.0) * bloom
                buf[in_ctr, 0] = 1.00 * c_sh
                buf[in_ctr, 1] = 0.80 * c_sh
                buf[in_ctr, 2] = 0.22 * c_sh

        # Gentle floating fireflies / pollen above the blooming garden
        if local_t >= 3.0:
            ff_a = smoothstep(3.0, 5.0, local_t)
            for fu0, fv0, fph in zip(self.gd_ff_u, self.gd_ff_v, self.gd_ff_ph):
                fx_f = fu0 + 0.08 * math.sin(local_t * 1.1 + float(fph))
                fy_f = fv0 + 0.06 * math.cos(local_t * 0.9 + float(fph) * 1.3)
                d_f = np.sqrt((self.u - fx_f) ** 2 + (self.v - fy_f) ** 2)
                tw_f = 0.45 + 0.55 * math.sin(local_t * 3.4 + float(fph))
                glow_f = np.exp(-((d_f / 0.015) ** 2)) * ff_a * tw_f * 0.85
                buf[..., 0] += glow_f * 1.00
                buf[..., 1] += glow_f * 0.86
                buf[..., 2] += glow_f * 0.45

        return buf

    def render_butterfly_bouquet(self, t: float) -> tuple[np.ndarray, np.ndarray, str]:
        """Act III.5: 3D Heart unfurls into a cinematic 3D Butterfly, flies across the sky, and blooms the Blue Bouquet."""
        local_t = t - T_HEART_END
        buf = np.zeros((self.h, self.w, 3), dtype=np.float32)
        self._draw_bg_stars(buf, t, intensity=0.45)

        # 0.0s -> 1.6s: 3D Heart fades in a rose-cyan transformation flash at center
        if local_t < 1.65:
            h_fade = 1.0 - smoothstep(0.15, 1.45, local_t)
            if h_fade > 0.02:
                h_buf = self.heart_scene.render_ss_rgb(T_HEART_END - T_LOVES_END + local_t, fade_out=h_fade)
                buf = np.maximum(buf, h_buf)
            flash = math.exp(-(((local_t - 0.75) / 0.36) ** 2)) * 1.15
            if flash > 0.02:
                r_c = np.sqrt(self.u ** 2 + self.v ** 2)
                fg = np.exp(-((r_c / 0.32) ** 1.5)) * flash
                buf[..., 0] += fg * 0.85
                buf[..., 1] += fg * 0.72
                buf[..., 2] += fg * 1.00

        # 2.2s -> 6.8s: Blue Bouquet grows out of the butterfly's stardust, then sways in full bloom (6.8s -> 11.0s)
        if local_t >= 2.15:
            build = smoothstep(2.2, 6.8, local_t)
            yaw = 0.45 * math.sin(max(0.0, local_t - 6.8) * 0.85) if local_t > 6.8 else 0.35 * (1.0 - build)
            bq_buf = self.bouquet.render_ss_rgb(yaw=yaw, tilt=0.22, t=local_t, scale=0.88, build=build)
            bq_lum = bq_buf[..., 0] + bq_buf[..., 1] + bq_buf[..., 2]
            buf = np.where((bq_lum > 0.04)[..., None], bq_buf, buf)

        # 0.55s -> 7.6s: 3D Butterfly emerges at center, glides in a graceful ascending arc, and flutters off
        if 0.55 <= local_t <= 7.8:
            b_in = smoothstep(0.55, 1.25, local_t)
            b_out = 1.0 - smoothstep(6.2, 7.6, local_t)
            b_alpha = b_in * b_out
            if local_t < 1.8:
                bx, by, tilt_b, sc_b = 0.0, 0.0, 0.0, 0.35 + 0.65 * ease_out_cubic((local_t - 0.55) / 1.25)
            else:
                ft = local_t - 1.8
                bx = 0.58 * math.sin(ft * 1.15)
                by = 0.28 * math.sin(ft * 0.90) + 0.10 * ft
                tilt_b = -0.35 * math.cos(ft * 1.15)
                sc_b = max(0.55, 1.0 - smoothstep(4.2, 6.0, ft) * 0.45)

            # Shimmering stardust trail behind the flying butterfly
            for k in range(14):
                lag = k * 0.14
                if local_t - lag < 1.5:
                    continue
                ft_k = (local_t - lag) - 1.8
                if ft_k < 0.0:
                    continue
                sx = 0.58 * math.sin(ft_k * 1.15) + 0.04 * math.sin(k * 2.3 + local_t * 3.0)
                sy = 0.28 * math.sin(ft_k * 0.90) + 0.10 * ft_k - 0.05 * lag
                d_sp = np.sqrt((self.u - sx) ** 2 + (self.v - sy) ** 2)
                sp_br = np.exp(-((d_sp / 0.016) ** 2)) * (1.0 - k / 14.0) * 0.75 * b_out
                buf[..., 0] += sp_br * 0.55
                buf[..., 1] += sp_br * 0.88
                buf[..., 2] += sp_br * 1.00

            self._draw_butterfly_ss(buf, bx, by, scale=sc_b * 0.95, flap_t=local_t, tilt_ang=tilt_b, alpha=b_alpha)

        buf = fast_bloom(buf, threshold=0.52, intensity=0.38) * self.vignette[..., None]
        chars, rgb_q = rgb_to_ascii(clamp(buf, 0.0, 1.0), self.cols, self.rows, self.ss)
        return chars, rgb_q, "IV. Bướm & Bó hoa xanh"

    def render_envelope(self, t: float) -> tuple[np.ndarray, np.ndarray, str]:
        """Act IV: Blue Bouquet ASCII characters detach, swirl, and morph directly into the letter."""
        local_t = t - T_BOUQUET_END
        dur = T_ENVELOPE_END - T_BOUQUET_END
        raw_p = max(0.0, min(1.0, local_t / dur))

        # Background stars fading in cleanly
        buf = np.zeros((self.h, self.w, 3), dtype=np.float32)
        self._draw_bg_stars(buf, t, intensity=0.55 * smoothstep(0.05, 0.75, raw_p))
        buf = fast_bloom(buf, threshold=0.55, intensity=0.35) * self.vignette[..., None]
        chars, rgb_q = rgb_to_ascii(clamp(buf, 0.0, 1.0), self.cols, self.rows, self.ss)

        # Per-character staggered progress (0.0 -> 1.0)
        span = 0.66
        u_i = np.clip((raw_p - self.m_delay) / span, 0.0, 1.0)
        p_i = u_i * u_i * (3.0 - 2.0 * u_i)  # smoothstep per character

        arc = np.sin(math.pi * p_i)
        rr = np.rint(self.m_sr * (1.0 - p_i) + self.m_dr * p_i + self.m_arc_r * arc).astype(np.int32)
        cc = np.rint(self.m_sc * (1.0 - p_i) + self.m_dc * p_i + self.m_arc_c * arc).astype(np.int32)
        cols_rgb = (self.m_scol * (1.0 - p_i)[:, None] + self.m_dcol * p_i[:, None]).astype(np.uint8)

        # Character morph: 3D heart symbol -> shimmer glyph -> final letter character
        ch_arr = np.where(
            p_i < 0.42,
            self.m_sch,
            np.where(p_i < 0.72, self.m_shimmer[self.m_shimmer_idx], self.m_dch),
        )

        valid = (rr >= 0) & (rr < self.rows) & (cc >= 0) & (cc < self.cols)
        rr_v = rr[valid]
        cc_v = cc[valid]
        ch_v = ch_arr[valid]
        col_v = cols_rgb[valid]
        # Draw settled characters last so final letter text is never overwritten by flying glyphs
        order = np.argsort(p_i[valid])
        chars[rr_v[order], cc_v[order]] = ch_v[order]
        rgb_q[rr_v[order], cc_v[order]] = col_v[order]

        return chars, rgb_q, "IV. Tim hóa thành thư"

    def render_letter(self, t: float, page: int = 0, page_t: float = 10.0) -> tuple[np.ndarray, np.ndarray, str]:
        """Act V: Clean floating Vietnamese letter over starry sky & drifting rose embers (manual page turn)."""
        buf = np.zeros((self.h, self.w, 3), dtype=np.float32)
        self._draw_bg_stars(buf, t, intensity=0.55)

        # Gentle floating rose-pink embers around the text
        eu = self.ember_r * 1.15 * np.cos(self.ember_a + t * 0.14)
        ev = self.ember_r * 0.82 * np.sin(self.ember_a + t * 0.11)
        px = (((eu / self.aspect) + 1.0) * 0.5 * self.w).astype(np.int32)
        py = (((-ev) + 1.0) * 0.5 * self.h).astype(np.int32)
        valid = (px >= 0) & (px < self.w - 1) & (py >= 0) & (py < self.h - 1)
        tw = (0.28 + 0.24 * np.sin(t * 2.5 + self.ember_phase[valid]))[:, None]
        buf[py[valid], px[valid]] = np.maximum(buf[py[valid], px[valid]], self.ember_col[valid] * tw)

        buf = fast_bloom(buf, threshold=0.55, intensity=0.35) * self.vignette[..., None]
        chars, rgb_q = rgb_to_ascii(clamp(buf, 0.0, 1.0), self.cols, self.rows, self.ss)

        max_page = 3 + len(LETTER2_PAGES)
        page = max(0, min(max_page, page))
        alpha = smoothstep(0.0, 0.85, page_t) if page > 0 else 1.0
        self._draw_letter_overlay(chars, rgb_q, pulse_t=page_t, page=page, alpha=alpha)

        btn_row = self.rows - 5
        choice_row = self.rows - 12
        self.letter_btn_row = btn_row
        self.letter_choice_row = choice_row
        self.letter_choice1_range = (-1, -1)
        self.letter_choice2_range = (-1, -1)

        if page == 3:
            # Distinct 3-row rounded choice cards above bottom pagination
            c1_top = "╭─────────────────╮"
            c1_mid = "│  ♥ 1. Đọc tiếp  │"
            c1_bot = "╰─────────────────╯"
            c2_top = "╭─────────────────╮"
            c2_mid = "│   2. Dừng lại   │"
            c2_bot = "╰─────────────────╯"
            c_gap = "      "
            c_total = len(c1_mid) + len(c_gap) + len(c2_mid)
            cc0 = (self.cols - c_total) // 2
            cc2 = cc0 + len(c1_mid) + len(c_gap)
            self.letter_choice1_range = (cc0, cc0 + len(c1_mid))
            self.letter_choice2_range = (cc2, cc2 + len(c2_mid))
            for rr in (choice_row - 1, choice_row, choice_row + 1):
                for c in range(max(0, cc0 - 2), min(self.cols, cc0 + c_total + 2)):
                    chars[rr, c] = " "
            c1_col = (255, 175, 215)
            c2_col = (170, 208, 255)
            overlay_text(chars, rgb_q, choice_row - 1, cc0, c1_top, c1_col, 0.90)
            overlay_text(chars, rgb_q, choice_row,     cc0, c1_mid, (255, 225, 240), 1.0)
            overlay_text(chars, rgb_q, choice_row + 1, cc0, c1_bot, c1_col, 0.90)
            overlay_text(chars, rgb_q, choice_row - 1, cc2, c2_top, c2_col, 0.85)
            overlay_text(chars, rgb_q, choice_row,     cc2, c2_mid, (205, 228, 255), 0.95)
            overlay_text(chars, rgb_q, choice_row + 1, cc2, c2_bot, c2_col, 0.85)

            # Bottom nav row: "[ < Trang trước ]   (4/4)   [ Trang sau > ]"
            prev_txt = "[ < Trang trước ]"
            mid_txt = "   (4/4)   "
            next_txt = "[ Trang sau > ]"
            total_w = len(prev_txt) + len(mid_txt) + len(next_txt)
            c0 = (self.cols - total_w) // 2
            c_mid = c0 + len(prev_txt)
            c_next = c_mid + len(mid_txt)
            self.letter_prev_range = (c0, c0 + len(prev_txt))
            self.letter_next_range = (-1, -1)
            for c in range(max(0, c0 - 2), min(self.cols, c0 + total_w + 2)):
                chars[btn_row, c] = " "
            overlay_text(chars, rgb_q, btn_row, c0, prev_txt, (255, 200, 228), 1.0)
            overlay_text(chars, rgb_q, btn_row, c_mid, mid_txt, (190, 175, 205), 0.85)
            overlay_text(chars, rgb_q, btn_row, c_next, next_txt, (85, 80, 98), 0.55)
        elif page >= 4:
            # Letter 2 pages (1/6 .. 6/6)
            l2_idx = page - 4
            l2_total = len(LETTER2_PAGES)
            prev_txt = "[ < Trang trước ]"
            mid_txt = f"   ({l2_idx + 1}/{l2_total})   "
            is_last = page == max_page
            next_txt = "[ Kết thúc > ]" if is_last else "[ Trang sau > ]"
            total_w = len(prev_txt) + len(mid_txt) + len(next_txt)
            c0 = (self.cols - total_w) // 2
            c_mid = c0 + len(prev_txt)
            c_next = c_mid + len(mid_txt)
            self.letter_prev_range = (c0, c0 + len(prev_txt))
            if is_last:
                self.letter_next_range = (-1, -1)
                self.letter_choice_row = btn_row
                self.letter_choice2_range = (c_next, c_next + len(next_txt))
            else:
                self.letter_next_range = (c_next, c_next + len(next_txt))

            for c in range(max(0, c0 - 2), min(self.cols, c0 + total_w + 2)):
                chars[btn_row, c] = " "
            overlay_text(chars, rgb_q, btn_row, c0, prev_txt, (255, 200, 228), 1.0)
            overlay_text(chars, rgb_q, btn_row, c_mid, mid_txt, (190, 175, 205), 0.85)
            overlay_text(chars, rgb_q, btn_row, c_next, next_txt, (195, 220, 255) if is_last else (255, 200, 228), 1.0)
        else:
            # Pages 1-3: "[ < Trang trước ]   (X/4)   [ Trang sau > ]"
            prev_txt = "[ < Trang trước ]"
            mid_txt = f"   ({page + 1}/4)   "
            next_txt = "[ Trang sau > ]"
            total_w = len(prev_txt) + len(mid_txt) + len(next_txt)
            c0 = (self.cols - total_w) // 2
            c_mid = c0 + len(prev_txt)
            c_next = c_mid + len(mid_txt)
            self.letter_prev_range = (c0, c0 + len(prev_txt))
            self.letter_next_range = (c_next, c_next + len(next_txt))

            for c in range(max(0, c0 - 2), min(self.cols, c0 + total_w + 2)):
                chars[btn_row, c] = " "
            prev_col = (255, 200, 228) if page > 0 else (85, 80, 98)
            overlay_text(chars, rgb_q, btn_row, c0, prev_txt, prev_col, 1.0 if page > 0 else 0.55)
            overlay_text(chars, rgb_q, btn_row, c_mid, mid_txt, (190, 175, 205), 0.85)
            overlay_text(chars, rgb_q, btn_row, c_next, next_txt, (255, 200, 228), 1.0)

        return chars, rgb_q, "V. Lá thư"

    def _draw_tv_cat_ss(self, buf: np.ndarray, tv_scale: float, tv_cx: float, tv_cy: float, t: float):
        """Draw a detailed, cinematic 3D SDF-shaded sleeping cat lounging on top of the TV."""
        tu = (self.u - tv_cx) / tv_scale
        tv = (self.v - tv_cy + (0.02 if tv_scale < 1.2 else 0.0) / tv_scale) / tv_scale

        if not np.any((tv >= 0.36) & (tv <= 1.22) & (tu >= -0.68) & (tu <= 0.72)):
            return

        breath = 1.0 + 0.032 * math.sin(t * 2.0)

        # 1. Long relaxed torso stretching right along the top of the TV (tv ~ 0.66)
        sd_body = self._sd_capsule(tu, tv, -0.10, 0.785 * breath, 0.30, 0.795 * breath, 0.118 * breath)
        # 2. Sculpted round head resting on the left
        d_head = np.sqrt(((tu + 0.275) / 0.165) ** 2 + ((tv - 0.805) / 0.128) ** 2)
        sd_head = (d_head - 1.0) * 0.130
        # 3. Pointed triangular ears with crisp silhouette
        ear_l = (np.abs(tu + 0.382) <= np.maximum(0.0, 0.060 * (1.0 - (tv - 0.90) / 0.125))) & (tv >= 0.90) & (tv <= 1.025)
        ear_r = (np.abs(tu + 0.175) <= np.maximum(0.0, 0.060 * (1.0 - (tv - 0.90) / 0.125))) & (tv >= 0.90) & (tv <= 1.025)
        # 4. Left front paw tucked right beside the left cheek
        d_paw_l = np.sqrt(((tu + 0.475) / 0.082) ** 2 + ((tv - 0.705) / 0.056) ** 2)
        # 5. Right front leg & paw dangling straight down over the TV bezel
        sd_leg_r = self._sd_capsule(tu, tv, -0.115, 0.73, -0.095, 0.465, 0.048)
        d_paw_r = np.sqrt(((tu + 0.095) / 0.058) ** 2 + ((tv - 0.455) / 0.044) ** 2)
        # 6. Tucked hind haunch & back paw on the right
        d_hind = np.sqrt(((tu - 0.285) / 0.128) ** 2 + ((tv - 0.765) / 0.098) ** 2)
        d_paw_back = np.sqrt(((tu - 0.255) / 0.088) ** 2 + ((tv - 0.688) / 0.046) ** 2)
        # 7. Graceful tail hanging down over the right side of the TV with gentle sway
        tail_u = np.clip((tu - 0.39) / 0.24, 0.0, 1.0)
        tail_curve_y = 0.78 - 0.31 * (tail_u ** 1.45) + 0.015 * np.sin(t * 1.6 + tail_u * 2.5)
        tail_sway_x = 0.016 * np.sin(t * 1.6) * (tail_u ** 1.2)
        in_tail = (tu >= 0.39) & (tu <= 0.63 + tail_sway_x) & (np.abs(tv - tail_curve_y) <= 0.040 * (1.0 - 0.18 * tail_u))

        in_cat = (
            (sd_body <= 0.0)
            | (sd_head <= 0.0)
            | ear_l
            | ear_r
            | (d_paw_l <= 1.0)
            | (sd_leg_r <= 0.0)
            | (d_paw_r <= 1.0)
            | (d_hind <= 1.0)
            | (d_paw_back <= 1.0)
            | in_tail
        )

        # Subtle dark silhouette halo where dangling leg/tail cross the TV bezel so limbs stay 3D & crisp
        near_drop = (
            ((sd_leg_r > 0.0) & (sd_leg_r < 0.022))
            | ((d_paw_r > 1.0) & (d_paw_r < 1.32))
            | ((tu >= 0.38) & (tu <= 0.65) & (np.abs(tv - tail_curve_y) > 0.040) & (np.abs(tv - tail_curve_y) < 0.060))
        ) & (tv < 0.68)
        if np.any(near_drop):
            buf[near_drop] *= 0.22

        if np.any(in_cat):
            # Cozy ginger-orange tabby fur + moonlight rim on top + warm TV screen bounce underneath
            rim_top = np.clip((tv - 0.80) / 0.24, 0.0, 1.0) ** 1.35
            tv_bounce = np.exp(-((np.maximum(0.0, tv - 0.56) / 0.18) ** 2)) * 0.20
            sh = np.clip(0.48 + 0.36 * (tv - 0.64) * 2.4 - 0.10 * tu, 0.28, 0.84)
            stripe = 1.0 - 0.25 * (0.5 + 0.5 * np.sin((tu + 0.10) * 32.0)) * ((sd_body <= 0.0) | in_tail)
            r_col = np.clip(1.02 * sh * stripe + 0.16 * rim_top + 0.12 * tv_bounce, 0.0, 0.96)
            g_col = np.clip(0.56 * sh * stripe + 0.14 * rim_top + 0.14 * tv_bounce, 0.0, 0.80)
            b_col = np.clip(0.20 * sh * stripe + 0.22 * rim_top + 0.18 * tv_bounce, 0.0, 0.62)
            buf[in_cat, 0] = r_col[in_cat]
            buf[in_cat, 1] = g_col[in_cat]
            buf[in_cat, 2] = b_col[in_cat]

            # Cream-white muzzle & paw tips (classic cute orange tabby markings)
            muzzle_cream = np.sqrt(((tu + 0.275) / 0.085) ** 2 + ((tv - 0.750) / 0.045) ** 2) <= 1.0
            paw_cream = (d_paw_l <= 0.68) | (d_paw_r <= 0.78) | (d_paw_back <= 0.65)
            buf[muzzle_cream | paw_cream] = np.array([0.92, 0.82, 0.70], dtype=np.float32)

            # Soft pink inner ears
            in_ear_in = (
                (np.abs(tu + 0.382) <= np.maximum(0.0, 0.028 * (1.0 - (tv - 0.91) / 0.08)))
                | (np.abs(tu + 0.175) <= np.maximum(0.0, 0.028 * (1.0 - (tv - 0.91) / 0.08)))
            ) & (tv >= 0.91) & (tv <= 0.99)
            buf[in_ear_in] = np.array([0.88, 0.50, 0.58], dtype=np.float32)

            # Ambient-occlusion creases separating head, left paw, hind leg & back paw
            crease_neck = (np.abs(sd_head) < 0.016) & (tu > -0.22) & (tv < 0.84)
            crease_paw_l = (np.abs(d_paw_l - 0.94) < 0.14) & (tu > -0.46)
            crease_hind = (np.abs(d_hind - 0.92) < 0.13) & (tu < 0.32) & (tv > 0.73)
            crease_paw_b = (np.abs(d_paw_back - 0.92) < 0.14) & (tv > 0.67)
            buf[crease_neck | crease_paw_l | crease_hind | crease_paw_b] = np.array([0.14, 0.13, 0.18], dtype=np.float32)

            # Tiny toe creases on left paw & dangling right paw
            toe_l = ((np.abs(tu + 0.495) < 0.008) | (np.abs(tu + 0.460) < 0.008)) & (tv >= 0.66) & (tv <= 0.70)
            toe_r = ((np.abs(tu + 0.112) < 0.007) | (np.abs(tu + 0.078) < 0.007)) & (tv >= 0.42) & (tv <= 0.455)
            buf[toe_l | toe_r] = np.array([0.18, 0.16, 0.20], dtype=np.float32)

            # Sleepy half-closed dark eyes
            eye_l = (np.abs(tu + 0.340) < 0.034) & (np.abs(tv - 0.795) < 0.017)
            eye_r = (np.abs(tu + 0.210) < 0.034) & (np.abs(tv - 0.805) < 0.017)
            buf[eye_l | eye_r] = np.array([0.06, 0.05, 0.08], dtype=np.float32)

            # Cute 'w' mouth between the eyes
            w_l = (tu >= -0.308) & (tu <= -0.275) & (np.abs(tv - (0.762 + 0.016 * ((tu + 0.292) / 0.016) ** 2)) < 0.010)
            w_r = (tu >= -0.275) & (tu <= -0.242) & (np.abs(tv - (0.762 + 0.016 * ((tu + 0.258) / 0.016) ** 2)) < 0.010)
            buf[w_l | w_r] = np.array([0.10, 0.08, 0.12], dtype=np.float32)

    def _draw_lily_vase_ss(self, buf: np.ndarray, cx: float, base_v: float, t: float, alpha: float, scale: float = 1.0):
        """Draw a detailed, cinematic 3D SDF-shaded Lily flower vase (can be scaled to sit inside TV beside lyrics)."""
        if alpha <= 0.02 or scale <= 0.02:
            return
        dx = (self.u - cx) / scale
        dy = (self.v - base_v) / scale
        if not np.any((np.abs(dx) <= 0.36) & (dy >= -0.04) & (dy <= 1.25)):
            return

        # 1. Sculpted 3D Frosted Glass / Ceramic Vase (dy in [0.0, 0.46])
        in_v = (dy >= 0.0) & (dy <= 0.46)
        if np.any(in_v):
            vy = np.clip(dy / 0.46, 0.0, 1.0)
            # Classic amphora/vase profile: flat base -> bulbous belly -> slender neck -> flared lip
            vase_r = (
                0.095
                + 0.072 * np.sin(vy * math.pi * 0.92)
                - 0.032 * np.exp(-(((vy - 0.78) / 0.14) ** 2))
                + 0.042 * np.maximum(0.0, (vy - 0.84) / 0.16) ** 1.4
            )
            in_vase = in_v & (np.abs(dx) <= vase_r)
            if np.any(in_vase):
                nx = dx[in_vase] / np.maximum(0.02, vase_r[in_vase])
                nz = np.sqrt(np.maximum(0.0, 1.0 - nx * nx))
                # Soft celadon-pearl glass + warm TV bounce on left + crisp specular highlight
                spec = np.exp(-(((nx + 0.42) / 0.16) ** 2)) * 0.58
                tv_bounce = np.maximum(0.0, -nx) * 0.28
                rim = (1.0 - nz) ** 2.0 * 0.30
                lum = (0.28 + 0.34 * nz + spec + rim) * alpha
                # Subtle water line inside lower half of vase
                water = np.where(vy[in_vase] < 0.55, 0.85, 1.0)
                buf[in_vase, 0] = np.clip((lum * 0.72 + tv_bounce * 0.85) * water, 0.0, 1.0)
                buf[in_vase, 1] = np.clip((lum * 0.86 + tv_bounce * 0.65) * water, 0.0, 1.0)
                buf[in_vase, 2] = np.clip((lum * 0.95 + tv_bounce * 0.95) * water, 0.0, 1.0)

            # Bright vase lip rim highlight
            in_lip = (dy >= 0.435) & (dy <= 0.462) & (np.abs(dx) <= 0.118)
            if np.any(in_lip):
                buf[in_lip, 0] = np.clip(buf[in_lip, 0] + 0.25 * alpha, 0.0, 1.0)
                buf[in_lip, 1] = np.clip(buf[in_lip, 1] + 0.30 * alpha, 0.0, 1.0)
                buf[in_lip, 2] = np.clip(buf[in_lip, 2] + 0.35 * alpha, 0.0, 1.0)

        # 2. Arched Emerald Stems & Slender Pointed Lily Leaves (dy from 0.44 up to 1.02)
        stems = [
            (0.00, 0.44, -0.02, 0.86, 0.011),
            (-0.02, 0.44, -0.14, 0.74, 0.010),
            (0.02, 0.44, 0.14, 0.96, 0.010),
            (0.01, 0.44, 0.08, 1.08, 0.008),
        ]
        sway = 0.012 * math.sin(t * 1.4)
        for sx0, sy0, sx1, sy1, sr in stems:
            sd_st = self._sd_capsule(dx, dy, sx0, sy0, sx1 + sway, sy1, sr)
            in_st = sd_st <= 0.0
            if np.any(in_st):
                sh_s = np.clip(0.65 + 0.35 * (dy[in_st] - 0.44), 0.35, 1.0) * alpha
                buf[in_st, 0] = 0.16 * sh_s
                buf[in_st, 1] = 0.58 * sh_s
                buf[in_st, 2] = 0.28 * sh_s

        # Graceful drooping lily leaves
        leaves = [
            (-0.03, 0.50, -1.0, 0.22, 0.042),
            (0.03, 0.52, 1.0, 0.24, 0.042),
            (-0.02, 0.62, -1.0, 0.18, 0.035),
            (0.02, 0.68, 1.0, 0.19, 0.035),
        ]
        for lx0, ly0, dir_s, l_len, l_wid in leaves:
            du_l = (dx - lx0) * dir_s
            in_l = (du_l >= 0.0) & (du_l <= l_len)
            if np.any(in_l):
                ul = np.clip(du_l / l_len, 0.0, 1.0)
                arch_y = ly0 + 0.08 * ul - 0.11 * (ul ** 1.7) + sway * 0.4 * ul
                w_l = l_wid * (np.maximum(0.0, np.sin(ul * math.pi)) ** 0.72)
                m_l = in_l & (np.abs(dy - arch_y) <= w_l)
                if np.any(m_l):
                    sh_l = (0.55 + 0.45 * (1.0 - ul[m_l] * 0.4)) * alpha
                    buf[m_l, 0] = 0.18 * sh_l
                    buf[m_l, 1] = 0.66 * sh_l
                    buf[m_l, 2] = 0.34 * sh_l

        # 3. Three Detailed 6-Petal Star Lilies + Two Closed Lily Buds
        blooms = [
            (-0.02 + sway, 0.86, 0.145, 0.15, (1.00, 0.94, 0.98), (0.98, 0.48, 0.74)),
            (-0.14 + sway, 0.74, 0.115, -0.35, (1.00, 0.90, 0.96), (0.96, 0.42, 0.68)),
            (0.14 + sway, 0.96, 0.120, 0.55, (0.98, 0.95, 1.00), (0.94, 0.52, 0.80)),
        ]
        for bx, by, rad, rot0, c_tip, c_rib in blooms:
            du_b = dx - bx
            dv_b = dy - by
            r_b = np.sqrt(du_b * du_b + dv_b * dv_b)
            in_box = r_b <= rad * 1.15
            if not np.any(in_box):
                continue
            ang = np.arctan2(dv_b[in_box], du_b[in_box]) + rot0
            # Crisp 6-pointed star-lily silhouette
            wave6 = np.maximum(0.0, np.cos(ang * 3.0)) ** 2  # 6 sharp lobes
            pet_r = rad * (0.28 + 0.72 * (wave6 ** 0.55))
            rr_sub = r_b[in_box]
            in_pet = rr_sub <= pet_r
            if np.any(in_pet):
                t_r = np.clip(rr_sub[in_pet] / rad, 0.0, 1.0)
                rib_hi = (wave6[in_pet] ** 1.5) * (1.0 - t_r * 0.65)
                sh_p = (0.68 + 0.32 * (1.0 - t_r * 0.25)) * alpha
                ys_b, xs_b = np.where(in_box)
                ys_p, xs_p = ys_b[in_pet], xs_b[in_pet]
                buf[ys_p, xs_p, 0] = np.clip((c_rib[0] * rib_hi + c_tip[0] * (1.0 - rib_hi)) * sh_p, 0.0, 1.0)
                buf[ys_p, xs_p, 1] = np.clip((c_rib[1] * rib_hi + c_tip[1] * (1.0 - rib_hi)) * sh_p, 0.0, 1.0)
                buf[ys_p, xs_p, 2] = np.clip((c_rib[2] * rib_hi + c_tip[2] * (1.0 - rib_hi)) * sh_p, 0.0, 1.0)

            # Delicate golden pollen anthers around the lily throat
            for k_st in range(6):
                sa = k_st * (math.pi / 3.0) - rot0 + 0.25
                sx_a = bx + math.cos(sa) * rad * 0.34
                sy_a = by + math.sin(sa) * rad * 0.34
                d_a = np.sqrt((dx - sx_a) ** 2 + (dy - sy_a) ** 2)
                in_a = d_a <= 0.015
                if np.any(in_a):
                    buf[in_a, 0] = 1.00 * alpha
                    buf[in_a, 1] = 0.78 * alpha
                    buf[in_a, 2] = 0.22 * alpha

        # Slender lily bud at the top right
        sd_bud = self._sd_capsule(dx, dy, 0.08 + sway, 1.08, 0.11 + sway, 1.16, 0.022)
        in_bud = sd_bud <= 0.0
        if np.any(in_bud):
            buf[in_bud, 0] = 0.96 * alpha
            buf[in_bud, 1] = 0.78 * alpha
            buf[in_bud, 2] = 0.88 * alpha

    def render_outro(self, outro_t: float, draw_credits: bool = True) -> tuple[np.ndarray, np.ndarray, str]:
        """Act VI: Zoom back out from starfield into the eye, close eyelid, reveal sleeping cat & Lily vase beside TV."""
        # Zoom TV back out to 0.96x centered cleanly (6.0s -> 8.0s)
        zoom_p = ease_in_out_cubic(smoothstep(6.0, 8.0, outro_t))
        tv_scale = 1.56 - (1.56 - 0.96) * zoom_p
        tv_cx = 0.0
        tv_cy = -0.28 * zoom_p
        base_eye_zoom = 0.68 * (tv_scale / 1.56)

        # 0.0s -> 3.6s: Reverse zoom from deep pupil back to base_eye_zoom
        if outro_t < 3.6:
            p = 1.0 - max(0.0, min(1.0, outro_t / 3.6))
            zp = p * p * p * (p * (p * 6.0 - 15.0) + 10.0)
            zoom = base_eye_zoom * math.exp(3.95 * zp)
        else:
            zoom = base_eye_zoom

        warp_alpha = (1.0 - smoothstep(0.0, 2.2, outro_t)) * 0.75

        # Gentle blink at 3.8s, then slow peaceful eyelid close (4.5s -> 6.5s)
        openness = 1.0
        dt_blink = outro_t - 3.8
        if 0.0 <= dt_blink < 0.34:
            if dt_blink < 0.12:
                openness *= 1.0 - 0.92 * ease_in_out_cubic(dt_blink / 0.12)
            else:
                openness *= 0.08 + 0.92 * ease_in_out_cubic((dt_blink - 0.12) / 0.22)
        if outro_t >= 4.5:
            openness *= 1.0 - ease_in_out_cubic(min(1.0, (outro_t - 4.5) / 2.0))

        eye_state = AnimState(
            t=outro_t,
            openness=max(0.0, openness),
            gaze_x=0.006 * math.sin(outro_t * 2.1),
            gaze_y=0.004 * math.cos(outro_t * 1.7),
            pupil_radius=0.148 + 0.045 * (1.0 - smoothstep(0.0, 3.2, outro_t)),
            zoom=zoom,
            warp_alpha=warp_alpha,
            nebula_alpha=0.0,
            phase_name="VI. Khép mắt",
        )
        eye_rgb = self.eye.render_eye(eye_state)
        star_rgb = self.eye.render_starfield(eye_state)
        eye_alpha = smoothstep(0.6, 2.2, outro_t)
        eye_fade = 1.0 - smoothstep(6.8, 7.9, outro_t)
        scr_rgb = clamp(eye_rgb * eye_alpha + star_rgb * (0.35 + 0.65 * eye_fade), 0.0, 1.0)
        if eye_fade < 0.99:
            scr_rgb *= (0.18 + 0.82 * eye_fade)

        # Draw 3D Lily Vase inside the right half of the TV screen beside the lyrics (fades in 7.2s -> 8.2s)
        vase_a = smoothstep(7.2, 8.2, outro_t)
        if vase_a > 0.02:
            self._draw_lily_vase_ss(scr_rgb, cx=0.45, base_v=-0.74, t=outro_t, alpha=vase_a, scale=0.66)

        buf = self._compose_tv_frame(scr_rgb, tv_scale=tv_scale, power_on=True, t=outro_t, crt_phase=1.0, tv_cx=tv_cx, tv_cy=tv_cy)
        if zoom_p > 0.08:
            self._draw_tv_cat_ss(buf, tv_scale=tv_scale, tv_cx=tv_cx, tv_cy=tv_cy, t=outro_t)
        buf = fast_bloom(buf, threshold=0.68, intensity=0.28) * self.vignette[..., None]
        chars, rgb_q = rgb_to_ascii(clamp(buf, 0.0, 1.0), self.cols, self.rows, self.ss)

        # Floating "z z Z" above the sleeping cat once zoomed out
        if zoom_p > 0.65:
            cat_vis = smoothstep(0.65, 1.0, zoom_p)
            for zi, zch in enumerate(("z", "z", "Z")):
                age_z = (outro_t * 0.55 + zi * 0.33) % 1.0
                zr = int(round(7.5 - age_z * 4.5))
                zc = int(round(50.0 + zi * 2 + math.sin(age_z * 5.0 + zi) * 1.2))
                if 1 <= zr < self.rows and 0 <= zc < self.cols:
                    z_a = cat_vis * math.sin(math.pi * age_z) * 0.85
                    overlay_text(chars, rgb_q, zr, zc, zch, (205, 220, 255), z_a)

        # Looping End Credits scrolling inside the TV glass (starts at 8.2s, 16.0s seamless loop)
        if draw_credits and outro_t >= 8.2:
            credit_lines = [
                ("họ chỉ", (195, 210, 235)),
                ("nhìn thấy", (195, 210, 235)),
                ("em là", (195, 210, 235)),
                ("người con gái", (215, 225, 245)),
                ("cần trưởng thành", (215, 225, 245)),
                ("và mạnh mẽ", (215, 225, 245)),
                ("", (0, 0, 0)),
                ("", (0, 0, 0)),
                ("còn anh", (255, 225, 200)),
                ("chỉ muốn", (255, 225, 200)),
                ("em ngủ ngon giấc", (255, 235, 215)),
                ("", (0, 0, 0)),
                ("và làm", (255, 200, 225)),
                ("một đứa trẻ vui vẻ", (255, 200, 225)),
                ("chỉ suốt ngày", (255, 200, 225)),
                ("anh ơi mà thôi.", (255, 180, 215)),
            ]
            # TV screen bounds in grid coordinates at tv_scale=0.96, tv_cy=-0.28
            scr_r_top, scr_r_bot = 18, 41
            scr_c_left, scr_c_right = 30, 104
            scr_h = scr_r_bot - scr_r_top + 1
            loop_dur = 16.0
            total_scroll = scr_h + len(credit_lines) + 2
            prog = ((outro_t - 8.2) % loop_dur) / loop_dur
            base_r = (scr_r_bot + 1) - prog * total_scroll
            max_w = max((len(t) for t, _ in credit_lines), default=0)
            left_col = (scr_c_left + scr_c_right - max_w) // 2

            for idx, (txt, col) in enumerate(credit_lines):
                if not txt:
                    continue
                rr = int(round(base_r + idx))
                if not (scr_r_top <= rr <= scr_r_bot):
                    continue
                edge_fade = min(
                    smoothstep(float(scr_r_top - 1), float(scr_r_top + 3), float(rr)),
                    smoothstep(float(scr_r_bot + 1), float(scr_r_bot - 3), float(rr)),
                )
                if edge_fade <= 0.05:
                    continue
                for c in range(max(scr_c_left, left_col - 1), min(scr_c_right + 1, left_col + len(txt) + 1)):
                    chars[rr, c] = " "
                overlay_text(chars, rgb_q, rr, left_col, txt, col, edge_fade)

        return chars, rgb_q, "VI. Khép mắt"

    def render_outro_off(self, off_t: float) -> tuple[np.ndarray, np.ndarray, str]:
        """CRT TV power-off sequence when end1.mp3 finishes: collapse to center dot -> dark standby TV."""
        tv_scale = 0.96
        tv_cx = 0.0
        tv_cy = -0.28
        tu = (self.u - tv_cx) / tv_scale
        tv = (self.v - tv_cy + 0.02 / tv_scale) / tv_scale
        su = tu + 0.02
        sv = tv

        power_on = off_t < 0.70
        if off_t < 0.70:
            scr_rgb = np.zeros((self.h, self.w, 3), dtype=np.float32)
            if off_t < 0.35:
                u_v = ease_in_out_cubic(off_t / 0.35)
                half_h = 0.45 * (1.0 - u_v) + 0.024
                beam = np.exp(-((sv / half_h) ** 2)) * (np.abs(su) <= 0.90) * (0.55 + 0.65 * u_v)
            else:
                u_h = ease_in_out_cubic((off_t - 0.35) / 0.35)
                half_w = 0.90 * (1.0 - u_h) + 0.03
                beam = np.exp(-((sv / 0.022) ** 2)) * (np.abs(su) <= half_w) * 1.15 * (1.0 - 0.35 * u_h)
                beam += np.exp(-((su * su + sv * sv) / 0.0022)) * (1.0 - 0.3 * u_h) * 1.1
            scr_rgb[..., 0] = np.clip(beam * 0.92, 0.0, 1.0)
            scr_rgb[..., 1] = np.clip(beam * 0.96, 0.0, 1.0)
            scr_rgb[..., 2] = np.clip(beam * 1.00, 0.0, 1.0)
            crt_phase = 1.0
        else:
            scr_rgb = None
            crt_phase = 0.0

        buf = self._compose_tv_frame(
            scr_rgb, tv_scale=tv_scale, power_on=power_on, t=off_t,
            crt_phase=crt_phase, tv_cx=tv_cx, tv_cy=tv_cy,
        )
        if 0.70 <= off_t < 1.15:
            dot_fade = 1.0 - smoothstep(0.70, 1.15, off_t)
            dot = np.exp(-((su * su + sv * sv) / 0.0018)) * dot_fade * 0.75
            buf[..., 0] = np.clip(buf[..., 0] + dot * 0.92, 0.0, 1.0)
            buf[..., 1] = np.clip(buf[..., 1] + dot * 0.96, 0.0, 1.0)
            buf[..., 2] = np.clip(buf[..., 2] + dot * 1.00, 0.0, 1.0)

        self._draw_tv_cat_ss(buf, tv_scale=tv_scale, tv_cx=tv_cx, tv_cy=tv_cy, t=off_t)
        buf = fast_bloom(buf, threshold=0.68, intensity=0.25) * self.vignette[..., None]
        chars, rgb_q = rgb_to_ascii(clamp(buf, 0.0, 1.0), self.cols, self.rows, self.ss)
        return chars, rgb_q, "VI. Tắt TV"

    def render_frame(self, t: float, letter_page: int = 0, letter_page_t: float = 10.0) -> tuple[np.ndarray, np.ndarray, str]:
        if t < T_INTRO_END:
            return self.render_intro(t)
        if t < T_LOVES_END:
            ch, rgb, name = self.render_loves_me(t)
        elif t < T_HEART_END:
            ch, rgb, name = self.render_heart(t)
        elif t < T_BOUQUET_END:
            ch, rgb, name = self.render_butterfly_bouquet(t)
        elif t < T_ENVELOPE_END:
            ch, rgb, name = self.render_envelope(t)
        else:
            ch, rgb, name = self.render_letter(t, page=letter_page, page_t=letter_page_t)
        self._apply_tv_bezel_overlay(ch, rgb)
        return ch, rgb, name


# ---------------------------------------------------------------------------
# Tkinter Delta-Rendering Window
# ---------------------------------------------------------------------------

class AsciiGiftApp:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Cinematic ASCII Gift — For You ♥")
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

        self._use_fast_blit = self._init_fast_blitter()
        if not self._use_fast_blit:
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

        self.stage = GiftStageRenderer(interactive=True)
        self.paused = False
        self.elapsed = 0.0
        self.lm_clock = 0.0
        self.letter_page = 0
        self.letter_page_t = 10.0
        self.story_active = False
        self.story_t = 0.0
        self.story_page = 0
        self.story_prev_page = 0
        self.story_blow_t = 10.0
        self.story_ending_active = False
        self.story_end_t = 0.0
        self.outro_active = False
        self.outro_t = 0.0
        self.last_tick = time.perf_counter()
        self.fps_ema = float(TARGET_FPS)

        self.root.bind("<Escape>", lambda e: self.root.destroy())
        self.root.bind("<q>", lambda e: self.root.destroy())
        self.root.bind("<Q>", lambda e: self.root.destroy())
        self.root.bind("<r>", lambda e: self.restart())
        self.root.bind("<R>", lambda e: self.restart())
        self.root.bind("<space>", lambda e: self.on_space())
        self.root.bind("<p>", lambda e: self.toggle_pause())
        self.root.bind("<P>", lambda e: self.toggle_pause())
        self.root.bind("<h>", lambda e: self.toggle_hud())
        self.root.bind("<H>", lambda e: self.toggle_hud())
        self.root.bind("<Return>", lambda e: self.next_act())
        self.root.bind("<Right>", lambda e: self.next_act())
        self.root.bind("<Left>", lambda e: self.prev_act())
        self.root.bind("<BackSpace>", lambda e: self.prev_act())
        self.root.bind("<Key-1>", lambda e: self.choose_continue())
        self.root.bind("<Key-2>", lambda e: self.choose_stop())
        self.canvas.bind("<Button-1>", self.on_click)

        self.root.after(10, self.loop)

    def _init_fast_blitter(self) -> bool:
        """Use PIL + NumPy glyph-atlas blitting for 30+ FPS even when all 6,256 cells change."""
        try:
            import os
            from PIL import Image, ImageDraw, ImageFont, ImageTk
        except ImportError:
            return False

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
        # Pre-render ASCII + Latin-1 accented glyphs (33..126 and 160..255 so ê, ä, etc. render!)
        for code in list(range(33, 127)) + list(range(160, 256)):
            im = Image.new("L", (cw, ch), 0)
            ImageDraw.Draw(im).text((0, 0), chr(code), fill=255, font=font)
            # Scale 0..255 -> 0..256 for exact >> 8 fixed-point blending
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
        self._img_id = self.canvas.create_image(0, 0, anchor="nw", image=self._photo)
        return True

    def _blit_fast(self, chars: np.ndarray, rgb_q: np.ndarray):
        codes_raw = chars.view(np.uint32)
        codes = np.where(codes_raw < 256, codes_raw, 32)
        masks = self._atlas[codes]

        # Patch any rare Unicode glyphs (e.g. accented Vietnamese / ♥) on demand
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

    def _get_hex(self, r: int, g: int, b: int) -> str:
        key = (r, g, b)
        val = self.hex_cache.get(key)
        if val is None:
            val = f"#{r:02x}{g:02x}{b:02x}"
            self.hex_cache[key] = val
        return val

    def restart(self):
        self.elapsed = 0.0
        self.lm_clock = 0.0
        self.letter_page = 0
        self.letter_page_t = 10.0
        self.story_active = False
        self.story_t = 0.0
        self.story_page = 0
        self.story_prev_page = 0
        self.story_blow_t = 10.0
        self.story_ending_active = False
        self.story_end_t = 0.0
        self.outro_active = False
        self.outro_t = 0.0
        self.stage.reset_loves_me()
        self.paused = False
        self.last_tick = time.perf_counter()

    def toggle_pause(self):
        self.paused = not self.paused
        self.last_tick = time.perf_counter()

    def on_space(self):
        if T_INTRO_END <= self.elapsed < T_LOVES_END:
            self.stage.pluck_petal(self.lm_clock)
        else:
            self.toggle_pause()

    def choose_continue(self):
        """Choice 1 on Page 4: turn off TV -> walk to table -> light candle -> Letter 2."""
        if self.elapsed >= T_ENVELOPE_END and not self.outro_active and not self.story_active and self.letter_page == 3:
            self.story_active = True
            self.story_t = 0.0
            self.story_page = 0
            self.story_prev_page = 0
            self.story_blow_t = 10.0

    def choose_stop(self):
        """Choice 2 on Page 4 -> TV Eye closes; 'Kết thúc' at end of Letter 2 -> Candle 'Ngủ ngon nhé'."""
        if self.outro_active or self.story_ending_active or self.elapsed < T_ENVELOPE_END:
            return
        if self.story_active:
            if self.story_t >= 6.8 and self.story_page == len(LETTER2_PAGES) - 1:
                self.story_active = False
                self.story_ending_active = True
                self.story_end_t = 0.0
        elif self.letter_page == 3:
            self.outro_active = True
            self.outro_t = 0.0

    def on_click(self, event=None):
        """Act II: pluck petal. Letter 1/2: click page/choice buttons."""
        if self.paused:
            return
        if T_INTRO_END <= self.elapsed < T_LOVES_END:
            self.stage.pluck_petal(self.lm_clock)
        elif self.elapsed >= T_ENVELOPE_END and not self.outro_active and not self.story_ending_active and event is not None:
            if self.story_active and self.story_t < 6.8:
                return
            r = event.y // self.cell_h
            c = event.x // self.cell_w
            btn_r = getattr(self.stage, "letter_btn_row", self.stage.rows - 5)
            choice_r = getattr(self.stage, "letter_choice_row", self.stage.rows - 8)
            p_rng = getattr(self.stage, "letter_prev_range", (47, 64))
            n_rng = getattr(self.stage, "letter_next_range", (73, 88))
            c1_rng = getattr(self.stage, "letter_choice1_range", (-1, -1))
            c2_rng = getattr(self.stage, "letter_choice2_range", (-1, -1))
            if abs(r - choice_r) <= 1:
                if c1_rng[0] >= 0 and c1_rng[0] - 1 <= c <= c1_rng[1] + 1:
                    self.choose_continue()
                    return
                if c2_rng[0] >= 0 and c2_rng[0] - 1 <= c <= c2_rng[1] + 1:
                    self.choose_stop()
                    return
            if abs(r - btn_r) <= 1:
                if p_rng[0] - 1 <= c <= p_rng[1]:
                    self.prev_letter_page()
                elif n_rng[0] >= 0 and n_rng[0] <= c <= n_rng[1] + 1:
                    self.next_letter_page()

    def prev_letter_page(self):
        """Step backward between letter pages (with flame-blow morph in Letter 2)."""
        if self.outro_active:
            return
        if self.story_active:
            if self.story_t < 6.8:
                return
            if self.story_page > 0:
                self.story_prev_page = self.story_page
                self.story_page -= 1
                self.story_blow_t = 0.0
            else:
                self.story_active = False
                self.letter_page = 3
                self.letter_page_t = 10.0
            return
        if self.letter_page > 0:
            self.letter_page -= 1
            self.letter_page_t = 0.0 if self.letter_page > 0 else 10.0

    def next_letter_page(self):
        """Step forward between letter pages (with flame-blow morph in Letter 2)."""
        if self.outro_active:
            return
        if self.story_active:
            if self.story_t < 6.8:
                self.story_t = 6.8
            elif self.story_page < len(LETTER2_PAGES) - 1:
                self.story_prev_page = self.story_page
                self.story_page += 1
                self.story_blow_t = 0.0
            return
        if self.letter_page < 3:
            self.letter_page += 1
            self.letter_page_t = 0.0

    def prev_act(self):
        if self.elapsed >= T_ENVELOPE_END:
            self.prev_letter_page()

    def next_act(self):
        if self.elapsed < T_INTRO_END:
            self.elapsed = T_INTRO_END
        elif self.elapsed < T_LOVES_END:
            self.elapsed = T_LOVES_END
        elif self.elapsed < T_HEART_END:
            self.elapsed = T_HEART_END
        elif self.elapsed < T_ENVELOPE_END:
            self.elapsed = T_ENVELOPE_END
            self.letter_page = 0
            self.letter_page_t = 10.0
        else:
            self.next_letter_page()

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
        if not self.paused:
            if self.outro_active:
                self.outro_t += dt_clamped
            elif self.story_ending_active:
                self.story_end_t += dt_clamped
            elif self.story_active:
                self.story_t += dt_clamped
                if self.story_t >= 6.8:
                    self.story_blow_t += dt_clamped
            elif T_INTRO_END <= self.elapsed < T_LOVES_END:
                self.lm_clock += dt_clamped
                if self.stage.lm_done_time is not None and (self.lm_clock - self.stage.lm_done_time) >= 6.90:
                    # Transition seamlessly from "I love you" at center into Act III Multilingual Heart
                    self.elapsed = T_LOVES_END
            else:
                self.elapsed += dt_clamped
                if self.elapsed >= T_ENVELOPE_END:
                    self.letter_page_t += dt_clamped

        if self.outro_active:
            chars, rgb_q, phase_name = self.stage.render_outro(self.outro_t)
        elif self.story_ending_active:
            chars, rgb_q, phase_name = self.stage.render_story_ending(self.story_end_t)
        elif self.story_active:
            chars, rgb_q, phase_name = self.stage.render_story_candle(
                self.story_t,
                page=self.story_page,
                prev_page=self.story_prev_page,
                blow_t=self.story_blow_t,
            )
        elif T_INTRO_END <= self.elapsed < T_LOVES_END:
            chars, rgb_q, phase_name = self.stage.render_loves_me(self.elapsed, lm_clock=self.lm_clock)
        else:
            chars, rgb_q, phase_name = self.stage.render_frame(
                self.elapsed, letter_page=self.letter_page, letter_page_t=self.letter_page_t
            )

        if self._use_fast_blit:
            self._blit_fast(chars, rgb_q)
        else:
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

        if self.show_hud:
            state_tag = "PAUSED" if self.paused else f"{self.fps_ema:4.1f} FPS"
            self.hud_var.set(
                f" {phase_name:<16} | {state_tag}"
                f"   [Enter/Right: Next | Space: Pause | R: Replay | H: Hide HUD | Esc: Quit]"
            )

        frame_ms = int((time.perf_counter() - now) * 1000)
        delay = max(1, int(1000 / TARGET_FPS) - frame_ms)
        self.root.after(delay, self.loop)

    def run(self):
        self.root.mainloop()


if __name__ == "__main__":
    AsciiGiftApp().run()

