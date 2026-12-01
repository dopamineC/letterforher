"""Loves me, loves me not - pixel art in pygame.
Controls: Click / Space = pluck a petal, R = restart, Esc = quit
"""

import math
import random
import sys
import pygame

W, H = 180, 240  # internal pixel-art resolution
N_PETALS = 12
CX, CY = 90, 108  # flower center
STEM_BOTTOM = (90, 208)

LOVES_COLOR = (255, 143, 192)  # #ff8fc0
NOT_COLOR = (169, 188, 255)    # #a9bcff
IDLE_COLOR = (192, 224, 36)

BAYER = [
    [0, 8, 2, 10],
    [12, 4, 14, 6],
    [3, 11, 1, 9],
    [15, 7, 13, 5],
]


def lerp(a: tuple[int, int, int], b: tuple[int, int, int], t: float) -> tuple[int, int, int]:
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def make_background() -> pygame.Surface:
    bg = pygame.Surface((W, H))
    top, bottom = (8, 12, 58), (110, 70, 150)
    bands = 7
    for y in range(H):
        t = min(1.0, y / (H * 0.8))
        v = t * bands
        i = int(v)
        frac = v - i
        for x in range(W):
            k = i + (1 if frac > BAYER[y % 4][x % 4] / 16.0 else 0)
            bg.set_at((x, y), lerp(top, bottom, min(k, bands) / bands))

    # Distant blue-indigo hills & closer green hills
    for x in range(W):
        y1 = int(172 + 9 * math.sin(x * 0.035) + 5 * math.sin(x * 0.09 + 1))
        pygame.draw.line(bg, (28, 38, 110), (x, y1), (x, H))
        y2 = int(190 + 4 * math.sin(x * 0.06 + 2))
        pygame.draw.line(bg, (20, 70, 50), (x, y2), (x, H))

    # Foreground grass ground
    pygame.draw.rect(bg, (30, 90, 40), (0, 200, W, H - 200))
    return bg


def draw_petal(
    surf: pygame.Surface,
    cx: float,
    cy: float,
    angle: float,
    length: float = 38.0,
    width: float = 11.0,
    light_bias: float = 1.0,
    bend: float = 0.0,
):
    """Draw a soft, gently curved pixel-art daisy petal with pastel shading."""
    ca, sa = math.cos(angle), math.sin(angle)
    px, py = -sa, ca  # perpendicular

    def build_poly(scale_w: float, scale_l: float, ox: float = 0.0, oy: float = 0.0) -> list[tuple[int, int]]:
        left_pts = []
        right_pts = []
        steps = 10
        for s in range(steps + 1):
            u = s / steps
            r = 5.0 + (length * scale_l - 5.0) * u
            # Gentle S/arc curve along the petal for a soft, organic look
            curve = bend * (u ** 1.6)
            w = width * scale_w * (math.sin(u * math.pi) ** 0.62) * (0.42 + 0.58 * math.sqrt(u))
            bx = cx + ca * r + px * curve + ox
            by = cy + sa * r + py * curve + oy
            left_pts.append((int(round(bx + px * w * 0.5)), int(round(by + py * w * 0.5))))
            right_pts.append((int(round(bx - px * w * 0.5)), int(round(by - py * w * 0.5))))
        return left_pts + right_pts[::-1]

    # Soft twilight-pastel palette (less harsh contrast)
    shade_col = lerp((194, 196, 228), (226, 224, 244), light_bias)
    outer_col = lerp((232, 234, 250), (254, 252, 255), light_bias)
    base_col = lerp((238, 222, 234), (255, 240, 230), light_bias)
    vein_col = lerp((214, 214, 236), (242, 234, 242), light_bias)

    # 1. Soft translucent-feeling rim under petal
    pygame.draw.polygon(surf, shade_col, build_poly(1.03, 1.01, ox=0.3, oy=0.9))
    # 2. Main rounded pearl-white petal body
    pygame.draw.polygon(surf, outer_col, build_poly(1.0, 1.0))
    # 3. Warm cream-blush inner glow
    pygame.draw.polygon(surf, base_col, build_poly(0.66, 0.56))
    # 4. Curved center vein line
    vein_pts = []
    for s in range(1, 7):
        u = (s / 6.0) * 0.68
        r = 5.0 + (length - 5.0) * u
        curve = bend * (u ** 1.6)
        vein_pts.append((int(round(cx + ca * r + px * curve)), int(round(cy + sa * r + py * curve))))
    pygame.draw.lines(surf, vein_col, False, vein_pts, 1)


def draw_leaf(
    surf: pygame.Surface,
    bx: float,
    by: float,
    angle: float,
    length: float = 28.0,
    width: float = 10.0,
    droop: float = 3.5,
):
    """Draw an arched pixel-art botanical leaf with highlight and midrib vein."""
    ca, sa = math.cos(angle), math.sin(angle)
    px, py = -sa, ca
    steps = 9

    def build_leaf_poly(scale_w: float, ox: float = 0.0, oy: float = 0.0) -> list[tuple[int, int]]:
        top_pts = []
        bot_pts = []
        for s in range(steps + 1):
            u = s / steps
            r = length * u
            arch_y = droop * (u ** 1.7)
            w = width * scale_w * (math.sin(u * math.pi) ** 0.72)
            mx = bx + ca * r + ox
            my = by + sa * r + arch_y + oy
            top_pts.append((int(round(mx + px * w * 0.5)), int(round(my + py * w * 0.5))))
            bot_pts.append((int(round(mx - px * w * 0.5)), int(round(my - py * w * 0.5))))
        return top_pts + bot_pts[::-1]

    # Underside shadow, rich green body, sunlit upper half, and midrib vein
    pygame.draw.polygon(surf, (24, 92, 42), build_leaf_poly(1.04, ox=0.5, oy=1.2))
    pygame.draw.polygon(surf, (44, 148, 68), build_leaf_poly(1.0))
    pygame.draw.polygon(surf, (82, 188, 86), build_leaf_poly(0.55, oy=-0.6))

    vein_pts = []
    for s in range(steps):
        u = s / steps
        vein_pts.append((
            int(round(bx + ca * length * u)),
            int(round(by + sa * length * u + droop * (u ** 1.7))),
        ))
    pygame.draw.lines(surf, (30, 114, 50), False, vein_pts, 1)


def main():
    pygame.init()
    info = pygame.display.Info()
    start_scale = max(1, int(min(info.current_w * 0.8 // W, info.current_h * 0.8 // H)))
    screen = pygame.display.set_mode((W * start_scale, H * start_scale), pygame.RESIZABLE)
    pygame.display.set_caption("Loves me, loves me not")

    buf = pygame.Surface((W, H))
    clock = pygame.time.Clock()
    font = pygame.font.SysFont("consolas,couriernew,monospace", 16, bold=True)
    small_font = pygame.font.SysFont("consolas,couriernew,monospace", 9, bold=True)

    random.seed(4)
    bg = make_background()
    stars = [
        (random.randint(2, W - 2), random.randint(2, 120), random.random() * 6.28)
        for _ in range(45)
    ]
    grass = [
        (
            random.randint(0, W - 1),
            random.randint(196, 234),
            random.randint(3, 9),
            random.choice([(60, 150, 60), (40, 120, 50), (90, 180, 70)]),
        )
        for _ in range(85)
    ]

    # Flower state
    petals_alive: list[bool] = []
    petal_bends: list[float] = []
    petal_lens: list[float] = []
    falling_petals: list[dict] = []
    plucked_count = 0
    loves_first = True
    sway_t = 0.0
    pluck_recoil = 0.0

    def reset_flower():
        nonlocal petals_alive, petal_bends, petal_lens, falling_petals, plucked_count, loves_first, pluck_recoil
        petals_alive = [True] * N_PETALS
        petal_bends = [random.uniform(-2.6, 2.6) for _ in range(N_PETALS)]
        petal_lens = [random.uniform(36.5, 39.5) for _ in range(N_PETALS)]
        falling_petals = []
        plucked_count = 0
        pluck_recoil = 0.0
        loves_first = random.choice([True, True, False])

    def pluck_petal():
        nonlocal plucked_count, pluck_recoil
        alive_indices = [i for i, alive in enumerate(petals_alive) if alive]
        if not alive_indices:
            return
        idx = random.choice(alive_indices)
        petals_alive[idx] = False
        plucked_count += 1
        sway_x = math.sin(sway_t * 1.8) * 3.0 + pluck_recoil
        head_x = CX + sway_x
        head_y = CY + abs(sway_x) * 0.25
        ang = (idx / N_PETALS) * (2.0 * math.pi) - math.pi / 2.0 + sway_x * 0.015
        # Soft recoil on the flower head toward the pluck direction
        pluck_recoil += math.cos(ang) * 2.2
        # Spawn at the EXACT base, angle & length of the petal so detachment has zero jump!
        falling_petals.append(
            {
                "x": head_x,
                "y": head_y,
                "vx": math.cos(ang) * 14.0,
                "vy": math.sin(ang) * 10.0 - 4.0,
                "ang": ang,
                "base_ang": ang,
                "len": petal_lens[idx],
                "bend": petal_bends[idx],
                "age": 0.0,
                "phase": random.uniform(0.0, 6.28),
                "drift": random.uniform(-0.8, 0.8),
            }
        )

    reset_flower()

    running = True
    while running:
        dt = min(clock.tick(60) / 1000.0, 0.05)
        sway_t += dt

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                elif event.key == pygame.K_r:
                    reset_flower()
                elif event.key == pygame.K_SPACE:
                    pluck_petal()
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                pluck_petal()

        # Update gentle recoil & feather-soft falling petals
        pluck_recoil *= max(0.0, 1.0 - 5.5 * dt)
        for fp in falling_petals:
            fp["age"] += dt
            # Gentle initial slip-out, then soft feather-like terminal fall + sinusoidal glide
            fp["vx"] *= max(0.0, 1.0 - 3.2 * dt)
            fp["vy"] = min(22.0, fp["vy"] + 26.0 * dt)
            glide_x = math.sin(fp["age"] * 2.6 + fp["phase"]) * 16.0 * min(1.0, fp["age"] * 2.0)
            fp["x"] += (fp["vx"] + glide_x) * dt
            fp["y"] += fp["vy"] * dt
            # Soft rocking tilt instead of fast spinning
            target_ang = fp["base_ang"] + fp["drift"] * min(1.0, fp["age"] * 1.4) + 0.28 * math.sin(fp["age"] * 2.6 + fp["phase"])
            fp["ang"] += (target_ang - fp["ang"]) * min(1.0, 4.0 * dt)
        falling_petals = [fp for fp in falling_petals if fp["y"] < H + 35]

        # Draw background & twinkling stars
        buf.blit(bg, (0, 0))
        for sx, sy, sph in stars:
            tw = 0.45 + 0.55 * math.sin(sway_t * 2.6 + sph)
            c_val = int(145 + 110 * tw)
            buf.set_at((sx, sy), (c_val, c_val, min(255, c_val + 25)))

        # Grass tufts
        for gx, gy, gh, gcol in grass:
            bend = int(round(math.sin(sway_t * 2.0 + gx * 0.1) * 1.2))
            pygame.draw.line(buf, gcol, (gx, gy), (gx + bend, gy - gh))

        # Flower sway + gentle pluck recoil
        sway_x = math.sin(sway_t * 1.8) * 3.0 + pluck_recoil
        head_x = CX + sway_x
        head_y = CY + abs(sway_x) * 0.25

        # Curved green stem
        stem_pts = []
        for i in range(13):
            u = i / 12.0
            sx = STEM_BOTTOM[0] * (1.0 - u) + head_x * u + math.sin(u * math.pi) * sway_x * 0.35
            sy = STEM_BOTTOM[1] * (1.0 - u) + head_y * u
            stem_pts.append((int(round(sx)), int(round(sy))))
        pygame.draw.lines(buf, (42, 138, 62), False, stem_pts, 3)
        pygame.draw.lines(buf, (76, 182, 86), False, [(x - 1, y) for x, y in stem_pts], 1)

        # Arched leaves on stem (swaying subtly)
        lx_mid, ly_mid = stem_pts[7]
        draw_leaf(buf, lx_mid, ly_mid, angle=-math.pi * 0.80 + sway_x * 0.02, length=28.0, width=10.5, droop=4.0)
        lx_low, ly_low = stem_pts[4]
        draw_leaf(buf, lx_low, ly_low, angle=-math.pi * 0.18 + sway_x * 0.02, length=26.0, width=9.5, droop=3.5)

        # Remaining petals (draw back/lower ones first, bright upper ones on top)
        petal_order = sorted(
            [(i, (i / N_PETALS) * (2.0 * math.pi) - math.pi / 2.0 + sway_x * 0.015)
             for i, alive in enumerate(petals_alive) if alive],
            key=lambda item: -math.sin(item[1]),
        )
        for i, ang in petal_order:
            light_bias = 0.5 + 0.5 * (-math.sin(ang) * 0.7 - math.cos(ang) * 0.3)
            # Subtle natural curve + breeze flutter on each petal
            bend = petal_bends[i] + math.sin(sway_t * 2.2 + i * 0.6) * 0.9
            draw_petal(
                buf, head_x, head_y, ang,
                length=petal_lens[i], width=11.0,
                light_bias=max(0.0, min(1.0, light_bias)),
                bend=bend,
            )

        # Falling petals (seamless size & gentle rocking)
        for fp in falling_petals:
            t_shrink = max(0.76, 1.0 - fp["age"] * 0.05)
            draw_petal(
                buf, fp["x"], fp["y"], fp["ang"],
                length=fp["len"] * t_shrink, width=10.5 * t_shrink,
                light_bias=0.78,
                bend=fp["bend"] + math.sin(fp["age"] * 3.0 + fp["phase"]) * 1.8,
            )

        # Flower seed center
        pygame.draw.circle(buf, (218, 154, 24), (int(round(head_x)), int(round(head_y))), 11)
        pygame.draw.circle(buf, (248, 198, 48), (int(round(head_x - 1)), int(round(head_y - 1))), 9)
        for dx, dy in [(-3, -3), (2, -4), (-4, 2), (3, 3), (0, 0)]:
            buf.set_at((int(round(head_x + dx)), int(round(head_y + dy))), (196, 128, 16))

        # Status text
        if plucked_count == 0:
            msg = "Click / Space..."
            msg_col = IDLE_COLOR
        else:
            is_loves = ((plucked_count % 2 == 1) == loves_first)
            if plucked_count == N_PETALS:
                msg = "Loves me!" if is_loves else "Loves me not..."
            else:
                msg = "Loves me" if is_loves else "Loves me not"
            msg_col = LOVES_COLOR if is_loves else NOT_COLOR

        shadow_surf = font.render(msg, False, (12, 10, 28))
        text_surf = font.render(msg, False, msg_col)
        tx = (W - text_surf.get_width()) // 2
        ty = 26
        buf.blit(shadow_surf, (tx + 1, ty + 1))
        buf.blit(text_surf, (tx, ty))

        if plucked_count == N_PETALS:
            hint = small_font.render("[R] Play again", False, (205, 200, 230))
            buf.blit(hint, ((W - hint.get_width()) // 2, 48))

        # Scale crisp pixel-art buffer into resizable window
        win_w, win_h = screen.get_size()
        scale = min(win_w / W, win_h / H)
        draw_w, draw_h = max(1, int(W * scale)), max(1, int(H * scale))
        scaled = pygame.transform.scale(buf, (draw_w, draw_h))
        screen.fill((8, 10, 26))
        screen.blit(scaled, ((win_w - draw_w) // 2, (win_h - draw_h) // 2))
        pygame.display.flip()

    pygame.quit()
    sys.exit(0)


if __name__ == "__main__":
    main()

