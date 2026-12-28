import json
import math
import pathlib
import random
import urllib.request

USER = "subarnomondal"
CONTRIB_API = f"https://github-contributions-api.jogruber.de/v4/{USER}?y=last"

def fetch_contributions():
    req = urllib.request.Request(CONTRIB_API, headers={"User-Agent": f"{USER}-city-updater"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    total = int(data["total"]["lastYear"])
    days = sorted(data["contributions"], key=lambda d: d["date"])
    assert len(days) > 0, "Empty contributions list"
    active_days = sum(1 for d in days if int(d.get("count", 0)) > 0)
    return total, active_days, days

TOTAL_CONTRIBS, ACTIVE_DAYS, CONTRIB_DAYS = fetch_contributions()

W, H = 820, 420
CX, CY = 410, 224
TILE_X = 23.6
TILE_Y = 23.6
COS30 = math.cos(math.radians(30))
SIN30 = math.sin(math.radians(30))
UNIT_H = 8.4

GRID_N = 10  # 10x10 district (0..9)
MID = (GRID_N - 1) / 2.0  # 4.5
CYCLE = 12.0  # seconds — one-shot build sequence; stays online permanently (forwards)

def iso(x, y, z=0.0):
    dx = (x - MID) * TILE_X
    dy = (y - MID) * TILE_Y
    sx = CX + (dx - dy) * COS30
    sy = CY + (dx + dy) * SIN30 - z * UNIT_H
    return sx, sy

def poly(points):
    return " ".join(f"{px:.1f},{py:.1f}" for px, py in points)

def shade(hex_col, factor):
    hex_col = hex_col.lstrip("#")
    r, g, b = int(hex_col[0:2], 16), int(hex_col[2:4], 16), int(hex_col[4:6], 16)
    return f"#{max(0,min(255,int(r*factor))):02x}{max(0,min(255,int(g*factor))):02x}{max(0,min(255,int(b*factor))):02x}"

rng = random.Random(2027)

PAD = 1.02
BASE_LO = -PAD
BASE_HI = GRID_N - 1 + PAD
SLAB_T = 1.45

p_top = [iso(BASE_LO, BASE_LO, 0), iso(BASE_HI, BASE_LO, 0), iso(BASE_HI, BASE_HI, 0), iso(BASE_LO, BASE_HI, 0)]
p_left = [iso(BASE_LO, BASE_HI, 0), iso(BASE_HI, BASE_HI, 0), iso(BASE_HI, BASE_HI, -SLAB_T), iso(BASE_LO, BASE_HI, -SLAB_T)]
p_right = [iso(BASE_HI, BASE_LO, 0), iso(BASE_HI, BASE_HI, 0), iso(BASE_HI, BASE_HI, -SLAB_T), iso(BASE_HI, BASE_LO, -SLAB_T)]

# Subtle sub-slab mechanical/circuit energy ribs underneath the floating platform
rib_svg = []
for k in (1.5, 4.5, 7.5):
    l1, l2 = iso(k, BASE_HI, -0.45), iso(k, BASE_HI, -SLAB_T + 0.2)
    r1, r2 = iso(BASE_HI, k, -0.45), iso(BASE_HI, k, -SLAB_T + 0.2)
    rib_svg.append(f'      <line x1="{l1[0]:.1f}" y1="{l1[1]:.1f}" x2="{l2[0]:.1f}" y2="{l2[1]:.1f}" stroke="#38bdf8" stroke-width="0.9" stroke-opacity="0.35"/>')
    rib_svg.append(f'      <line x1="{r1[0]:.1f}" y1="{r1[1]:.1f}" x2="{r2[0]:.1f}" y2="{r2[1]:.1f}" stroke="#818cf8" stroke-width="0.9" stroke-opacity="0.35"/>')

# Soft hovering energy shadow below slab
shadow_pts = [iso(BASE_LO - 0.1, BASE_LO - 0.1, -3.4), iso(BASE_HI + 0.1, BASE_LO - 0.1, -3.4),
              iso(BASE_HI + 0.1, BASE_HI + 0.1, -3.4), iso(BASE_LO - 0.1, BASE_HI + 0.1, -3.4)]

# Verify platform fits cleanly inside card bounds
all_base_y = [p[1] for p in p_left + p_right + p_top]
all_base_x = [p[0] for p in p_left + p_right + p_top]
assert min(all_base_x) > 40 and max(all_base_x) < W - 40, f"Base X out of range: {min(all_base_x)}..{max(all_base_x)}"
assert max(all_base_y) < H - 30, f"Base Y too low: {max(all_base_y)}"

# Street grid lines etched on slab top (main boulevards at 2.5 and 6.5)
street_lines = []
for i in range(GRID_N + 1):
    c = i - 0.5
    is_ave = i in (3, 7)
    col = "#243b55" if is_ave else "#172230"
    sw = "1.25" if is_ave else "0.55"
    x1, y1 = iso(c, BASE_LO, 0); x2, y2 = iso(c, BASE_HI, 0)
    street_lines.append(f'      <line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{col}" stroke-width="{sw}"/>')
    x1, y1 = iso(BASE_LO, c, 0); x2, y2 = iso(BASE_HI, c, 0)
    street_lines.append(f'      <line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{col}" stroke-width="{sw}"/>')

# Glowing central civic blueprint ring at (4.5, 4.5) on ground level (shows nicely during foundation phase!)
bp_ring = [iso(4.5 - 1.6, 4.5 - 1.6, 0.02), iso(4.5 + 1.6, 4.5 - 1.6, 0.02),
           iso(4.5 + 1.6, 4.5 + 1.6, 0.02), iso(4.5 - 1.6, 4.5 + 1.6, 0.02)]

# Road network: 2 interior boulevards + visible outer perimeter ring road
road_svg = []
ROAD_HW = 0.145
ring_coords = [-0.62, 9.62]
boulevards = [2.5, 6.5]
all_roads = ring_coords + boulevards

for rc in all_roads:
    hw = 0.16 if rc in ring_coords else ROAD_HW
    # Road along x (fixed y = rc)
    rx0, rx1 = BASE_LO + 0.25 if rc in ring_coords else BASE_LO, BASE_HI - 0.25 if rc in ring_coords else BASE_HI
    rpoly_x = [iso(rx0, rc - hw, 0.005), iso(rx1, rc - hw, 0.005), iso(rx1, rc + hw, 0.005), iso(rx0, rc + hw, 0.005)]
    road_svg.append(f'      <polygon points="{poly(rpoly_x)}" fill="#070c13" stroke="#223347" stroke-width="0.6"/>')
    # Dashed lane divider
    d1, d2 = iso(rx0 + 0.1, rc, 0.008), iso(rx1 - 0.1, rc, 0.008)
    road_svg.append(f'      <line x1="{d1[0]:.1f}" y1="{d1[1]:.1f}" x2="{d2[0]:.1f}" y2="{d2[1]:.1f}" stroke="#475569" stroke-width="0.7" stroke-dasharray="4 4" stroke-opacity="0.75"/>')

    # Road along y (fixed x = rc)
    rpoly_y = [iso(rc - hw, rx0, 0.005), iso(rc + hw, rx0, 0.005), iso(rc + hw, rx1, 0.005), iso(rc - hw, rx1, 0.005)]
    road_svg.append(f'      <polygon points="{poly(rpoly_y)}" fill="#070c13" stroke="#223347" stroke-width="0.6"/>')
    d1, d2 = iso(rc, rx0 + 0.1, 0.008), iso(rc, rx1 - 0.1, 0.008)
    road_svg.append(f'      <line x1="{d1[0]:.1f}" y1="{d1[1]:.1f}" x2="{d2[0]:.1f}" y2="{d2[1]:.1f}" stroke="#475569" stroke-width="0.7" stroke-dasharray="4 4" stroke-opacity="0.75"/>')

# Clean intersection pads + zebra crosswalks on visible front ring roads & junctions
xwalk_svg = []
for ix in all_roads:
    for iy in all_roads:
        hw = 0.16 if (ix in ring_coords or iy in ring_coords) else ROAD_HW
        ip = [iso(ix - hw, iy - hw, 0.009), iso(ix + hw, iy - hw, 0.009),
              iso(ix + hw, iy + hw, 0.009), iso(ix - hw, iy + hw, 0.009)]
        xwalk_svg.append(f'      <polygon points="{poly(ip)}" fill="#0a1019"/>')
        # Add visible zebra crosswalk bars on outer front ring intersections
        if ix == 9.62 or iy == 9.62:
            for s in (-0.10, -0.035, 0.035, 0.10):
                if iy == 9.62 and ix in boulevards:
                    c1, c2 = iso(ix + s, iy - 0.14, 0.012), iso(ix + s, iy + 0.14, 0.012)
                    xwalk_svg.append(f'      <line x1="{c1[0]:.1f}" y1="{c1[1]:.1f}" x2="{c2[0]:.1f}" y2="{c2[1]:.1f}" stroke="#cbd5e1" stroke-width="0.95" stroke-opacity="0.72"/>')
                if ix == 9.62 and iy in boulevards:
                    c1, c2 = iso(ix - 0.14, iy + s, 0.012), iso(ix + 0.14, iy + s, 0.012)
                    xwalk_svg.append(f'      <line x1="{c1[0]:.1f}" y1="{c1[1]:.1f}" x2="{c2[0]:.1f}" y2="{c2[1]:.1f}" stroke="#cbd5e1" stroke-width="0.95" stroke-opacity="0.72"/>')

# Sidewalk promenade strips along front visible edges
sidewalk_svg = []
for sw_poly in [
    [iso(BASE_LO, 9.80, 0.01), iso(BASE_HI, 9.80, 0.01), iso(BASE_HI, BASE_HI, 0.01), iso(BASE_LO, BASE_HI, 0.01)],
    [iso(9.80, BASE_LO, 0.01), iso(BASE_HI, BASE_LO, 0.01), iso(BASE_HI, BASE_HI, 0.01), iso(9.80, BASE_HI, 0.01)],
]:
    sidewalk_svg.append(f'      <polygon points="{poly(sw_poly)}" fill="#1c2736" stroke="#2c3e55" stroke-width="0.4"/>')

# Animated ground traffic pulses + tiny shuttle capsules along boulevards AND front ring road!
avenues = [
    ("x", 2.5, "#38bdf8", "3.4s", "0s", False),
    ("x", 6.5, "#818cf8", "3.9s", "-0.8s", True),
    ("y", 2.5, "#38bdf8", "3.7s", "-1.2s", True),
    ("y", 6.5, "#34d399", "4.1s", "-0.5s", False),
    # Front visible ring road two-way traffic!
    ("x", 9.56, "#38bdf8", "4.4s", "-0.6s", False),
    ("x", 9.68, "#f43f5e", "4.8s", "-2.4s", True),
    ("y", 9.56, "#a5b4fc", "4.6s", "-1.4s", True),
    ("y", 9.68, "#34d399", "4.2s", "-3.0s", False),
]
traffic_svg = []
car_css = []
for idx, (axis, coord, col, dur, delay, rev) in enumerate(avenues):
    if axis == "x":
        a, b = iso(BASE_LO, coord, 0.03), iso(BASE_HI, coord, 0.03)
    else:
        a, b = iso(coord, BASE_LO, 0.03), iso(coord, BASE_HI, 0.03)
    if rev:
        a, b = b, a
    seg_len = math.hypot(b[0] - a[0], b[1] - a[1])
    d_attr = f"M{a[0]:.1f},{a[1]:.1f} L{b[0]:.1f},{b[1]:.1f}"
    dash = 28 if idx % 2 == 0 else 18
    traffic_svg.append(
        f'        <path class="car car-{idx}" d="{d_attr}" fill="none" stroke="{col}" stroke-width="1.8" '
        f'stroke-linecap="round" stroke-dasharray="{dash} {seg_len:.1f}" opacity="0.92" filter="url(#softGlow)"/>'
    )
    car_css.append(f"@keyframes carMove-{idx} {{ from {{ stroke-dashoffset: {seg_len + dash:.1f}; }} to {{ stroke-dashoffset: -{dash}; }} }}")
    car_css.append(f".car-{idx} {{ animation: carMove-{idx} {dur} linear {delay} infinite; }}")

# Architectural landmarks — 3 distinct hero silhouettes!
hero_specs = {
    (4, 4): (12.8, "#38bdf8", "hero_cursor"),    # CursorPilot — tallest slender crystalline cyber-spire
    (3, 5): (9.6,  "#818cf8", "hero_clio"),      # CLIO — stepped indigo monolith with holo-ring
    (6, 4): (7.8,  "#34d399", "hero_iron"),      # ironforge-gym — wide brutalist emerald pavilion
    # Supporting skyline towers (creates sweeping dramatic skyline!)
    (4, 3): (10.4, "#818cf8", "step"),
    (5, 3): (9.2,  "#38bdf8", "crown"),
    (3, 4): (8.4,  "#38bdf8", "antenna"),
    (5, 5): (8.9,  "#38bdf8", "step"),
    (4, 6): (8.0,  "#818cf8", "crown"),
    (5, 4): (11.0, "#38bdf8", "crown"),
    (3, 3): (7.4,  "#818cf8", "antenna"),
    (6, 5): (6.6,  "#34d399", "step"),
    (2, 4): (6.2,  "#818cf8", "crown"),
    (4, 7): (6.8,  "#34d399", "antenna"),
    (7, 4): (6.0,  "#38bdf8", "crown"),
    (6, 2): (5.8,  "#818cf8", "flat"),
    (2, 2): (5.6,  "#38bdf8", "step"),
    (5, 7): (5.9,  "#38bdf8", "flat"),
}
# Open boulevard/avenue pockets & corners for crisp urban silhouette
open_cells = {(2, 6), (6, 2), (0, 0), (0, 9), (9, 0), (9, 9), (1, 9), (9, 1), (0, 8), (8, 0), (8, 9), (9, 8)}
# Keep (6,2) open? Hero spec had (6,2), shift open to (1,6) and (7,1)
open_cells.discard((6, 2))
open_cells.update({(1, 6), (7, 1), (7, 7), (2, 8)})

# Collect valid buildable lots; map real recent daily contributions from downtown outward
non_hero_lots = []
hero_lots = []
for gx in range(GRID_N):
    for gy in range(GRID_N):
        if (gx, gy) in open_cells:
            continue
        dist = math.hypot(gx - 4.5, gy - 4.5)
        if dist > 5.3 and rng.random() < 0.42:
            continue
        if (gx, gy) in hero_specs:
            hero_lots.append((gx, gy, dist))
        else:
            non_hero_lots.append((gx, gy, dist))

# Closest to downtown = most recent day (so active streaks literally build up the city core)
non_hero_lots.sort(key=lambda item: (item[2], item[0], item[1]))
recent_rev = list(reversed(CONTRIB_DAYS))  # index 0 = most recent date

buildings = []
for gx, gy, dist in hero_lots:
    h, accent, kind = hero_specs[(gx, gy)]
    fp = 0.78 if kind == "hero_iron" else (0.72 if kind in ("hero_cursor", "hero_clio") else 0.68)
    buildings.append((gx, gy, h, accent, kind, fp, dist))

for slot_i, (gx, gy, dist) in enumerate(non_hero_lots):
    day = recent_rev[slot_i] if slot_i < len(recent_rev) else {"count": 0, "level": 0}
    lvl = max(0, min(4, int(day.get("level", 0))))
    base_h = max(0.75, 3.0 - dist * 0.42)
    if lvl == 0:
        h = round(base_h + rng.uniform(-0.2, 0.45), 2)
        accent, kind = "#64748b", "flat"
    elif lvl == 1:
        h = round(base_h + 1.15 + rng.uniform(0.0, 0.35), 2)
        accent, kind = "#38bdf8", "flat"
    elif lvl == 2:
        h = round(base_h + 2.15 + rng.uniform(0.0, 0.45), 2)
        accent, kind = "#818cf8", "step"
    elif lvl == 3:
        h = round(base_h + 3.15 + rng.uniform(0.0, 0.50), 2)
        accent, kind = "#34d399", "step"
    else:
        h = round(base_h + 4.10 + rng.uniform(0.0, 0.55), 2)
        accent, kind = "#38bdf8", "crown"
    h = min(6.9, max(0.7, h))
    fp = rng.uniform(0.56, 0.68)
    buildings.append((gx, gy, h, accent, kind, fp, dist))

# Depth sort strictly back-to-front
buildings.sort(key=lambda b: (b[0] + b[1], b[0]))

def prism(cx_g, cy_g, hw, z0, z1, top_c, left_c, right_c, edge_c, accent=None, draw_win=False, ribs=False):
    x0, x1 = cx_g - hw, cx_g + hw
    y0, y1 = cy_g - hw, cy_g + hw
    t0, t1, t2, t3 = iso(x0, y0, z1), iso(x1, y0, z1), iso(x1, y1, z1), iso(x0, y1, z1)
    b1, b2, b3 = iso(x1, y0, z0), iso(x1, y1, z0), iso(x0, y1, z0)
    parts = [
        f'          <polygon points="{poly([t3, t2, b2, b3])}" fill="{left_c}" stroke="{edge_c}" stroke-width="0.45" stroke-linejoin="round"/>',
        f'          <polygon points="{poly([t1, t2, b2, b1])}" fill="{right_c}" stroke="{edge_c}" stroke-width="0.45" stroke-linejoin="round"/>',
    ]
    if draw_win and (z1 - z0) >= 0.65:
        dz = z1 - z0
        floors = max(1, int(dz * 1.3))
        cols = 3 if hw >= 0.31 else 2
        is_muted = (accent == "#64748b")
        left_count = 0
        right_count = 0
        for fl in range(floors):
            if floors == 1:
                zf0 = z0 + dz * 0.28
                zf1 = min(z1 - 0.14, zf0 + max(0.28, dz * 0.42))
            else:
                zf0 = z0 + 0.22 + (fl / floors) * (dz - 0.42)
                zf1 = min(z1 - 0.12, zf0 + max(0.24, (dz - 0.42) / floors * 0.62))
            if zf1 <= zf0 + 0.08:
                continue
            for wc in range(cols):
                force_l = (left_count == 0 and fl == floors - 1 and wc == 0)
                if not force_l and rng.random() < (0.36 if is_muted else 0.34):
                    continue
                u0 = x0 + 0.09 + (wc / cols) * (2 * hw - 0.16)
                u1 = u0 + (2 * hw - 0.20) / cols * 0.66
                wp = [iso(u0, y1, zf1), iso(u1, y1, zf1), iso(u1, y1, zf0), iso(u0, y1, zf0)]
                wcls = f"win win-{rng.randint(0, 3)}" if rng.random() < 0.45 else "win-s"
                if is_muted:
                    wcol = rng.choice(["#fbbf24", "#fde68a", "#7dd3fc", "#a5b4fc"])
                    wop = rng.uniform(0.68, 0.96)
                else:
                    wcol = accent if (accent and rng.random() < 0.72) else "#7dd3fc"
                    wop = rng.uniform(0.62, 0.98)
                parts.append(f'          <polygon class="{wcls}" points="{poly(wp)}" fill="{wcol}" opacity="{wop:.2f}"/>')
                left_count += 1
            for wc in range(cols):
                force_r = (right_count == 0 and fl == floors - 1 and wc == cols - 1)
                if not force_r and rng.random() < (0.32 if is_muted else 0.30):
                    continue
                v0 = y0 + 0.09 + (wc / cols) * (2 * hw - 0.16)
                v1 = v0 + (2 * hw - 0.20) / cols * 0.66
                wp = [iso(x1, v0, zf1), iso(x1, v1, zf1), iso(x1, v1, zf0), iso(x1, v0, zf0)]
                wcls = f"win win-{rng.randint(0, 3)}" if rng.random() < 0.45 else "win-s"
                if is_muted:
                    wcol = rng.choice(["#fbbf24", "#fde68a", "#93c5fd", "#c7d2fe"])
                    wop = rng.uniform(0.72, 1.00)
                else:
                    wcol = accent if (accent and rng.random() < 0.72) else "#e0e7ff"
                    wop = rng.uniform(0.68, 1.00)
                parts.append(f'          <polygon class="{wcls}" points="{poly(wp)}" fill="{wcol}" opacity="{wop:.2f}"/>')
                right_count += 1
    if ribs and accent:
        # Vertical glowing architectural light ribs on hero corners
        p_mid_top, p_mid_bot = iso(x1, y1, z1), iso(x1, y1, z0)
        parts.append(f'          <line x1="{p_mid_top[0]:.1f}" y1="{p_mid_top[1]:.1f}" x2="{p_mid_bot[0]:.1f}" y2="{p_mid_bot[1]:.1f}" stroke="{accent}" stroke-width="1.15" stroke-opacity="0.82"/>')
    parts.append(f'          <polygon points="{poly([t0, t1, t2, t3])}" fill="{top_c}" stroke="{edge_c}" stroke-width="0.5" stroke-linejoin="round"/>')
    if accent and accent != "#64748b" and (z1 - z0) >= 1.8:
        parts.append(f'          <polyline points="{poly([t3, t2, t1])}" fill="none" stroke="{accent}" stroke-width="0.85" stroke-opacity="0.72"/>')
    elif draw_win:
        rim_col = accent if (accent and accent != "#64748b") else "#60a5fa"
        parts.append(f'          <polyline points="{poly([t3, t2, t1])}" fill="none" stroke="{rim_col}" stroke-width="0.7" stroke-opacity="0.48"/>')
    return parts

footprints_svg = []
bld_svg = []
bld_css = []
hero_anchors = {}

# Assign 5 radial construction rings for clean, dramatic center-outward build-from-scratch wave!
for idx, (gx, gy, h, accent, kind, fp, dist) in enumerate(buildings):
    hw = fp / 2.0
    top_c = "#1e2e40" if accent == "#38bdf8" else ("#252442" if accent == "#818cf8" else ("#16312a" if accent == "#34d399" else "#202b3a"))
    left_c = shade(top_c, 0.56)
    right_c = shade(top_c, 0.80)
    edge_c = "#080c12"

    # Blueprint footprint diamond on slab (glows right before extrusion!)
    fp_pts = [iso(gx - hw, gy - hw, 0.02), iso(gx + hw, gy - hw, 0.02),
              iso(gx + hw, gy + hw, 0.02), iso(gx - hw, gy + hw, 0.02)]
    bp_col = accent if accent != "#64748b" else "#38bdf8"
    footprints_svg.append(f'      <polygon class="bp" points="{poly(fp_pts)}" fill="{bp_col}" fill-opacity="0.10" stroke="{bp_col}" stroke-width="0.75" stroke-opacity="0.55"/>')

    # Exact base anchor for mathematically pure vertical isometric extrusion (scaleY around z=0!)
    bcx, bcy = iso(gx, gy, 0.0)
    ring = min(5, int(dist / 0.95))
    t_start = 14.0 + ring * 6.0       # 14%..44% (1.7s..5.3s — core rises first)
    t_over = t_start + 28.0           # 42%..72% (3.36s smooth rise)
    t_lock = t_start + 38.0           # 52%..82% (all 84 towers locked permanently before 85%!)
    assert t_lock <= 85.0, f"Tower lock too late: {t_lock}"

    bld_css.append(
        f"@keyframes rise-{idx} {{ "
        f"0%, {t_start:.1f}% {{ transform: scaleY(0); opacity: 0; animation-timing-function: cubic-bezier(0.22, 1, 0.36, 1); }} "
        f"{t_start + 3.0:.1f}% {{ opacity: 1; }} "
        f"{t_over:.1f}% {{ transform: scaleY(1.02); opacity: 1; animation-timing-function: ease-in-out; }} "
        f"{t_lock:.1f}%, 100% {{ transform: scaleY(1); opacity: 1; }} }}"
    )
    bld_css.append(f".b-{idx} {{ transform-origin: {bcx:.1f}px {bcy:.1f}px; animation: rise-{idx} {CYCLE}s linear forwards; }}")

    b_lines = [f'        <g class="b-{idx}">']
    b_lines.extend(prism(gx, gy, hw, 0.0, h, top_c, left_c, right_c, edge_c, accent, draw_win=True, ribs=kind.startswith("hero_")))

    top_z = h
    if kind == "hero_cursor":
        sh1, sh2 = 1.6, 1.3
        b_lines.extend(prism(gx, gy, hw * 0.68, h, h + sh1, shade(top_c, 1.24), shade(left_c, 1.16), shade(right_c, 1.16), edge_c, accent, ribs=True))
        g0, g1, g2 = iso(gx - hw * 0.68, gy + hw * 0.68, h + 0.8), iso(gx + hw * 0.68, gy + hw * 0.68, h + 0.8), iso(gx + hw * 0.68, gy - hw * 0.68, h + 0.8)
        b_lines.append(f'          <polyline points="{poly([g0, g1, g2])}" fill="none" stroke="#38bdf8" stroke-width="1.6" filter="url(#softGlow)"/>')
        b_lines.extend(prism(gx, gy, hw * 0.36, h + sh1, h + sh1 + sh2, shade(top_c, 1.38), shade(left_c, 1.25), shade(right_c, 1.25), edge_c, accent, ribs=True))
        top_z = h + sh1 + sh2
        a0, a1 = iso(gx, gy, top_z), iso(gx, gy, top_z + 3.0)
        b_lines.append(f'          <line x1="{a0[0]:.1f}" y1="{a0[1]:.1f}" x2="{a1[0]:.1f}" y2="{a1[1]:.1f}" stroke="#38bdf8" stroke-width="1.2"/>')
        b_lines.append(f'          <circle class="bcn bcn-0" cx="{a1[0]:.1f}" cy="{a1[1]:.1f}" r="2.5" fill="none" stroke="#38bdf8" stroke-width="1.3"/>')
        b_lines.append(f'          <circle cx="{a1[0]:.1f}" cy="{a1[1]:.1f}" r="2.3" fill="#38bdf8" filter="url(#softGlow)"/>')
        hero_anchors["CursorPilot"] = a1
        assert a1[1] > 42, f"CursorPilot spire too high: {a1[1]}"
    elif kind == "hero_clio":
        sh1, sh2 = 1.3, 0.9
        b_lines.extend(prism(gx, gy, hw * 0.72, h, h + sh1, shade(top_c, 1.22), shade(left_c, 1.16), shade(right_c, 1.16), edge_c, accent, ribs=True))
        b_lines.extend(prism(gx, gy, hw * 0.45, h + sh1, h + sh1 + sh2, shade(top_c, 1.34), shade(left_c, 1.25), shade(right_c, 1.25), edge_c, accent, ribs=True))
        g0, g1, g2 = iso(gx - hw, gy + hw, h * 0.72), iso(gx + hw, gy + hw, h * 0.72), iso(gx + hw, gy - hw, h * 0.72)
        b_lines.append(f'          <polyline points="{poly([g0, g1, g2])}" fill="none" stroke="#818cf8" stroke-width="1.4" filter="url(#softGlow)"/>')
        top_z = h + sh1 + sh2
        a0, a1 = iso(gx, gy, top_z), iso(gx, gy, top_z + 2.2)
        b_lines.append(f'          <line x1="{a0[0]:.1f}" y1="{a0[1]:.1f}" x2="{a1[0]:.1f}" y2="{a1[1]:.1f}" stroke="#818cf8" stroke-width="1.1"/>')
        b_lines.append(f'          <circle class="bcn bcn-1" cx="{a1[0]:.1f}" cy="{a1[1]:.1f}" r="2.3" fill="none" stroke="#818cf8" stroke-width="1.2"/>')
        b_lines.append(f'          <circle cx="{a1[0]:.1f}" cy="{a1[1]:.1f}" r="2.1" fill="#818cf8" filter="url(#softGlow)"/>')
        hero_anchors["CLIO"] = a1
    elif kind == "hero_iron":
        sh = 0.85
        b_lines.extend(prism(gx, gy, hw * 0.86, h, h + sh, shade(top_c, 1.28), shade(left_c, 1.18), shade(right_c, 1.18), edge_c, accent, ribs=True))
        g0, g1, g2 = iso(gx - hw * 0.86, gy + hw * 0.86, h + 0.42), iso(gx + hw * 0.86, gy + hw * 0.86, h + 0.42), iso(gx + hw * 0.86, gy - hw * 0.86, h + 0.42)
        b_lines.append(f'          <polyline points="{poly([g0, g1, g2])}" fill="none" stroke="#34d399" stroke-width="1.5" filter="url(#softGlow)"/>')
        top_z = h + sh
        a0, a1 = iso(gx, gy, top_z), iso(gx, gy, top_z + 2.1)
        b_lines.append(f'          <line x1="{a0[0]:.1f}" y1="{a0[1]:.1f}" x2="{a1[0]:.1f}" y2="{a1[1]:.1f}" stroke="#34d399" stroke-width="1.1"/>')
        b_lines.append(f'          <circle class="bcn bcn-2" cx="{a1[0]:.1f}" cy="{a1[1]:.1f}" r="2.3" fill="none" stroke="#34d399" stroke-width="1.2"/>')
        b_lines.append(f'          <circle cx="{a1[0]:.1f}" cy="{a1[1]:.1f}" r="2.1" fill="#34d399" filter="url(#softGlow)"/>')
        hero_anchors["ironforge-gym"] = a1
    elif kind == "step":
        sh = 1.05
        b_lines.extend(prism(gx, gy, hw * 0.62, h, h + sh, shade(top_c, 1.2), shade(left_c, 1.12), shade(right_c, 1.12), edge_c, accent))
        top_z = h + sh
    elif kind == "crown":
        sh = 0.68
        b_lines.extend(prism(gx, gy, hw * 0.82, h, h + sh, shade(top_c, 1.25), shade(left_c, 1.16), shade(right_c, 1.16), edge_c, accent))
        g0, g1, g2 = iso(gx - hw * 0.82, gy + hw * 0.82, h + 0.34), iso(gx + hw * 0.82, gy + hw * 0.82, h + 0.34), iso(gx + hw * 0.82, gy - hw * 0.82, h + 0.34)
        b_lines.append(f'          <polyline points="{poly([g0, g1, g2])}" fill="none" stroke="{accent}" stroke-width="1.15" stroke-opacity="0.88"/>')
        top_z = h + sh
    if kind == "antenna" or (kind in ("step", "crown") and h > 8.0):
        a0, a1 = iso(gx, gy, top_z), iso(gx, gy, top_z + 1.55)
        b_lines.append(f'          <line x1="{a0[0]:.1f}" y1="{a0[1]:.1f}" x2="{a1[0]:.1f}" y2="{a1[1]:.1f}" stroke="{accent}" stroke-width="0.9" stroke-opacity="0.75"/>')
        b_lines.append(f'          <circle class="bcn bcn-{idx % 4}" cx="{a1[0]:.1f}" cy="{a1[1]:.1f}" r="2.0" fill="none" stroke="{accent}" stroke-width="1.0"/>')
        b_lines.append(f'          <circle cx="{a1[0]:.1f}" cy="{a1[1]:.1f}" r="1.6" fill="{accent}" filter="url(#softGlow)"/>')

    b_lines.append('        </g>')
    bld_svg.append((gx + gy + 0.4, b_lines))

# Glowing elevated skybridges connecting neighboring core skyscrapers
skybridges = [
    ((4, 4), (5, 4), 5.8, "#38bdf8"),
    ((4, 4), (4, 3), 5.2, "#818cf8"),
    ((4, 4), (3, 4), 4.6, "#38bdf8"),
    ((5, 5), (6, 5), 4.1, "#34d399"),
]
bridge_svg = []
for (x1, y1), (x2, y2), bz, bcol in skybridges:
    p1, p2 = iso(x1, y1, bz), iso(x2, y2, bz)
    bridge_svg.append(
        f'        <line class="post-build" x1="{p1[0]:.1f}" y1="{p1[1]:.1f}" x2="{p2[0]:.1f}" y2="{p2[1]:.1f}" '
        f'stroke="{bcol}" stroke-width="2.1" stroke-opacity="0.82" stroke-linecap="round" filter="url(#softGlow)"/>'
    )

# Twinkling stars in night sky
stars_svg = []
for s in range(42):
    sx = rng.uniform(24, W - 24)
    sy = rng.uniform(26, 200)
    sr = rng.uniform(0.65, 1.45)
    sc = rng.choice(["#e6edf3", "#7dd3fc", "#c7d2fe", "#a7f3d0"])
    stars_svg.append(f'    <circle class="star star-{s % 4}" cx="{sx:.1f}" cy="{sy:.1f}" r="{sr:.2f}" fill="{sc}" opacity="{rng.uniform(0.22, 0.72):.2f}"/>')

# Front-sidewalk streetlamps casting soft pools onto the promenade
lamps_svg = []
for pos in (0.6, 2.1, 3.8, 5.4, 7.1, 8.7):
    # Front-left sidewalk (y = 9.91)
    lb, lt = iso(pos, 9.91, 0.01), iso(pos, 9.91, 0.88)
    lcol = "#7dd3fc" if pos in (2.1, 7.1) else "#fde68a"
    lamps_svg.append(f'        <ellipse cx="{lb[0]:.1f}" cy="{lb[1]:.1f}" rx="7.5" ry="3.8" fill="{lcol}" opacity="0.14"/>')
    lamps_svg.append(f'        <line x1="{lb[0]:.1f}" y1="{lb[1]:.1f}" x2="{lt[0]:.1f}" y2="{lt[1]:.1f}" stroke="#64748b" stroke-width="0.9"/>')
    lamps_svg.append(f'        <circle cx="{lt[0]:.1f}" cy="{lt[1]:.1f}" r="1.45" fill="{lcol}" filter="url(#softGlow)"/>')
    # Front-right sidewalk (x = 9.91)
    lb, lt = iso(9.91, pos, 0.01), iso(9.91, pos, 0.88)
    lcol = "#a5b4fc" if pos in (2.1, 7.1) else "#fde68a"
    lamps_svg.append(f'        <ellipse cx="{lb[0]:.1f}" cy="{lb[1]:.1f}" rx="7.5" ry="3.8" fill="{lcol}" opacity="0.14"/>')
    lamps_svg.append(f'        <line x1="{lb[0]:.1f}" y1="{lb[1]:.1f}" x2="{lt[0]:.1f}" y2="{lt[1]:.1f}" stroke="#64748b" stroke-width="0.9"/>')
    lamps_svg.append(f'        <circle cx="{lt[0]:.1f}" cy="{lt[1]:.1f}" r="1.45" fill="{lcol}" filter="url(#softGlow)"/>')

# Illuminated interior public plazas + front cyber-playground & pocket park!
plazas_svg = []
for (px, py, pcol) in [
    (7, 7, "#38bdf8"), (2, 8, "#a5b4fc"), (1, 9, "#38bdf8"),
    (0, 8, "#34d399"), (9, 1, "#fbbf24"), (8, 0, "#38bdf8"),
]:
    phw = 0.38
    pp = [iso(px - phw, py - phw, 0.008), iso(px + phw, py - phw, 0.008),
          iso(px + phw, py + phw, 0.008), iso(px - phw, py + phw, 0.008)]
    pcx, pcy = iso(px, py, 0.012)
    plazas_svg.append(f'      <polygon points="{poly(pp)}" fill="#162231" stroke="{pcol}" stroke-opacity="0.38" stroke-width="0.65"/>')
    plazas_svg.append(f'      <ellipse cx="{pcx:.1f}" cy="{pcy:.1f}" rx="6.5" ry="3.2" fill="{pcol}" opacity="0.16"/>')

# Stylized miniature glowing trees in corner pocket plazas
def iso_tree(tx, ty, crown_col="#10b981", hi_col="#6ee7b7"):
    b, t = iso(tx, ty, 0.01), iso(tx, ty, 0.44)
    c_top = iso(tx, ty, 0.62)
    return (
        f'      <ellipse cx="{b[0]:.1f}" cy="{b[1]:.1f}" rx="3.2" ry="1.6" fill="#030712" opacity="0.55"/>\n'
        f'      <line x1="{b[0]:.1f}" y1="{b[1]:.1f}" x2="{t[0]:.1f}" y2="{t[1]:.1f}" stroke="#785a46" stroke-width="1.2" stroke-linecap="round"/>\n'
        f'      <circle cx="{c_top[0]:.1f}" cy="{c_top[1]:.1f}" r="3.6" fill="{crown_col}" fill-opacity="0.92"/>\n'
        f'      <circle cx="{c_top[0] - 1.0:.1f}" cy="{c_top[1] - 1.0:.1f}" r="1.5" fill="{hi_col}" fill-opacity="0.72"/>'
    )

for (tx, ty) in [(0.25, 7.75), (1.25, 9.2), (7.75, 0.2), (9.2, 1.25)]:
    plazas_svg.append(iso_tree(tx, ty))

# (8, 9) — Glowing Mini Futsal / Sports Playground Turf Court
fhw = 0.42
fp_turf = [iso(8 - fhw, 9 - fhw, 0.01), iso(8 + fhw, 9 - fhw, 0.01),
           iso(8 + fhw, 9 + fhw, 0.01), iso(8 - fhw, 9 + fhw, 0.01)]
plazas_svg.append(f'      <polygon points="{poly(fp_turf)}" fill="#0c3b2c" stroke="#34d399" stroke-width="0.9" stroke-opacity="0.9"/>')
# Halfway line + center circle + twin miniature goal frames
hl1, hl2 = iso(8, 9 - fhw, 0.014), iso(8, 9 + fhw, 0.014)
fc = iso(8, 9, 0.014)
plazas_svg.append(f'      <line x1="{hl1[0]:.1f}" y1="{hl1[1]:.1f}" x2="{hl2[0]:.1f}" y2="{hl2[1]:.1f}" stroke="#a7f3d0" stroke-width="0.65" stroke-opacity="0.8"/>')
plazas_svg.append(f'      <ellipse cx="{fc[0]:.1f}" cy="{fc[1]:.1f}" rx="4.2" ry="2.1" fill="none" stroke="#a7f3d0" stroke-width="0.65" stroke-opacity="0.85"/>')
for gx_end in (8 - fhw, 8 + fhw):
    gl1, gl2 = iso(gx_end, 9 - 0.14, 0.015), iso(gx_end, 9 + 0.14, 0.015)
    gt1, gt2 = iso(gx_end, 9 - 0.14, 0.24), iso(gx_end, 9 + 0.14, 0.24)
    plazas_svg.append(f'      <polyline points="{poly([gl1, gt1, gt2, gl2])}" fill="none" stroke="#f8fafc" stroke-width="0.85" stroke-opacity="0.92"/>')
# Animated glowing ball passing across the futsal court
bp1, bp2 = iso(8 - 0.24, 9 + 0.06, 0.06), iso(8 + 0.24, 9 - 0.06, 0.06)
plazas_svg.append(f'      <circle class="pg-ball" cx="{fc[0]:.1f}" cy="{fc[1]:.1f}" r="1.45" fill="#fef08a" filter="url(#softGlow)"/>')

# (9, 8) — Glowing Mini Cyber Basketball Court + Hoop
bhw = 0.42
bp_court = [iso(9 - bhw, 8 - bhw, 0.01), iso(9 + bhw, 8 - bhw, 0.01),
            iso(9 + bhw, 8 + bhw, 0.01), iso(9 - bhw, 8 + bhw, 0.01)]
plazas_svg.append(f'      <polygon points="{poly(bp_court)}" fill="#142347" stroke="#38bdf8" stroke-width="0.9" stroke-opacity="0.9"/>')
bhl1, bhl2 = iso(9 - bhw, 8, 0.014), iso(9 + bhw, 8, 0.014)
bc = iso(9, 8, 0.014)
plazas_svg.append(f'      <line x1="{bhl1[0]:.1f}" y1="{bhl1[1]:.1f}" x2="{bhl2[0]:.1f}" y2="{bhl2[1]:.1f}" stroke="#fbbf24" stroke-width="0.65" stroke-opacity="0.85"/>')
plazas_svg.append(f'      <ellipse cx="{bc[0]:.1f}" cy="{bc[1]:.1f}" rx="4.0" ry="2.0" fill="none" stroke="#7dd3fc" stroke-width="0.65" stroke-opacity="0.85"/>')
# Miniature basketball hoop pole + glowing orange rim
hp_b, hp_t = iso(9, 8 - bhw, 0.01), iso(9, 8 - bhw, 0.56)
plazas_svg.append(f'      <line x1="{hp_b[0]:.1f}" y1="{hp_b[1]:.1f}" x2="{hp_t[0]:.1f}" y2="{hp_t[1]:.1f}" stroke="#94a3b8" stroke-width="0.9"/>')
plazas_svg.append(f'      <rect x="{hp_t[0] - 2.6:.1f}" y="{hp_t[1] - 2.2:.1f}" width="5.2" height="3.2" rx="0.5" fill="#e2e8f0" stroke="#38bdf8" stroke-width="0.4"/>')
plazas_svg.append(f'      <ellipse cx="{hp_t[0]:.1f}" cy="{hp_t[1] + 1.4:.1f}" rx="1.6" ry="0.7" fill="none" stroke="#fb923c" stroke-width="0.85"/>')

# (9, 9) — Green Pocket Park with Glowing Cyan Fountain & Twin Trees
ghw = 0.42
gp_park = [iso(9 - ghw, 9 - ghw, 0.01), iso(9 + ghw, 9 - ghw, 0.01),
           iso(9 + ghw, 9 + ghw, 0.01), iso(9 - ghw, 9 + ghw, 0.01)]
pc9 = iso(9, 9, 0.02)
plazas_svg.append(f'      <polygon points="{poly(gp_park)}" fill="#0e3326" stroke="#34d399" stroke-width="0.7" stroke-opacity="0.65"/>')
plazas_svg.append(f'      <ellipse cx="{pc9[0]:.1f}" cy="{pc9[1]:.1f}" rx="5.0" ry="2.5" fill="#0ea5e9" fill-opacity="0.35" stroke="#7dd3fc" stroke-width="0.8"/>')
plazas_svg.append(f'      <ellipse class="fnt-ring" cx="{pc9[0]:.1f}" cy="{pc9[1]:.1f}" rx="2.6" ry="1.3" fill="none" stroke="#e0f2fe" stroke-width="0.8"/>')
plazas_svg.append(iso_tree(8.72, 8.76))
plazas_svg.append(iso_tree(9.26, 9.22, "#059669", "#a7f3d0"))

pg_css = f"""
        .pg-ball {{ transform: translate(0px, 0px); animation: ballPass 2.8s ease-in-out infinite; }}
        .fnt-ring {{ transform-origin: {pc9[0]:.1f}px {pc9[1]:.1f}px; animation: fntPulse 2.2s ease-out infinite; }}
"""
pg_kf = f"""
      @keyframes ballPass {{
        0%, 100% {{ transform: translate({bp1[0] - fc[0]:.1f}px, {bp1[1] - fc[1]:.1f}px); }}
        50% {{ transform: translate({bp2[0] - fc[0]:.1f}px, {bp2[1] - fc[1]:.1f}px); }}
      }}
      @keyframes fntPulse {{
        0% {{ transform: scale(0.6); opacity: 0.95; }}
        100% {{ transform: scale(2.1); opacity: 0; }}
      }}
"""

# 18 outer promenade pedestrians + 20 interior city pedestrians (plazas & boulevards) = 38 total!
ped_specs = [
    # --- Front-left promenade (y = 9.88) ---
    (0.1, 9.88, 3.2, 9.88, "#38bdf8", 8.5, -1.2),
    (4.6, 9.88, 1.4, 9.88, "#e2e8f0", 9.8, -4.1),
    (3.3, 9.92, 6.2, 9.92, "#a5b4fc", 8.2, -2.5),
    (7.6, 9.88, 4.9, 9.88, "#fbbf24", 9.1, -6.0),
    (6.1, 9.91, 9.2, 9.91, "#6ee7b7", 8.8, -0.8),
    (9.4, 9.86, 6.8, 9.86, "#f472b6", 9.5, -5.2),
    (1.8, 9.92, 4.2, 9.92, "#cbd5e1", 7.8, -3.4),
    (5.2, 9.87, 8.4, 9.87, "#38bdf8", 10.2, -7.1),
    # --- Front-right promenade (x = 9.88) ---
    (9.88, 0.2, 9.88, 3.4, "#a5b4fc", 9.0, -1.8),
    (9.92, 4.5, 9.92, 1.1, "#38bdf8", 10.0, -5.4),
    (9.87, 3.2, 9.87, 6.3, "#6ee7b7", 8.6, -2.9),
    (9.91, 7.8, 9.91, 4.6, "#fbbf24", 9.3, -6.5),
    (9.88, 6.4, 9.88, 9.3, "#e2e8f0", 8.4, -0.4),
    (9.92, 9.1, 9.92, 6.0, "#f472b6", 9.7, -4.8),
    (9.86, 1.5, 9.86, 4.1, "#7dd3fc", 8.0, -3.2),
    (9.90, 5.0, 9.90, 8.2, "#cbd5e1", 9.6, -7.6),
    # --- Outer crosswalks ---
    (2.5, 9.32, 2.5, 9.90, "#f8fafc", 4.6, -1.1),
    (9.32, 6.5, 9.90, 6.5, "#38bdf8", 4.8, -2.3),
]

# Interior city pedestrians depth-sorted cleanly right between buildings!
inner_ped_specs = [
    # Front interior courtyards (8,9), (9,8), (9,9) — huge open foreground park!
    (7.7, 9.0, 8.3, 9.0, "#38bdf8", 4.8, -0.6),
    (8.2, 8.75, 7.8, 9.25, "#fbbf24", 5.2, -2.4),
    (8.75, 8.1, 9.25, 7.85, "#a5b4fc", 5.0, -1.7),
    (9.1, 7.7, 9.1, 8.3, "#f472b6", 4.6, -3.1),
    (8.66, 8.98, 8.66, 9.30, "#6ee7b7", 5.4, -0.9),
    (9.05, 8.66, 9.30, 8.92, "#f8fafc", 5.1, -2.8),
    # Left interior plazas (2,8), (1,9), (0,8)
    (1.75, 8.1, 2.25, 7.8, "#fbbf24", 5.3, -1.3),
    (2.2, 8.25, 1.8, 7.75, "#38bdf8", 4.9, -3.4),
    (0.75, 9.1, 1.3, 8.85, "#f472b6", 5.0, -2.0),
    (1.25, 8.8, 0.85, 9.25, "#6ee7b7", 4.7, -0.5),
    (0.0, 8.2, 0.35, 7.75, "#e2e8f0", 5.2, -1.9),
    # Right interior plazas (9,1), (8,0)
    (8.75, 1.2, 9.25, 0.85, "#fbbf24", 4.9, -1.1),
    (9.15, 0.75, 8.8, 1.25, "#38bdf8", 5.4, -2.7),
    (7.75, 0.0, 8.25, 0.3, "#a5b4fc", 5.1, -0.8),
    # Mid-front plaza (7,7)
    (6.8, 7.2, 7.25, 6.8, "#6ee7b7", 5.0, -1.6),
    (7.25, 7.2, 6.8, 6.85, "#f8fafc", 4.6, -3.0),
    # Interior boulevard sidewalks walking right between city blocks!
    (6.30, 7.0, 6.30, 9.15, "#38bdf8", 6.8, -1.5),
    (6.70, 9.10, 6.70, 7.0, "#f472b6", 7.2, -3.9),
    (7.05, 6.30, 9.15, 6.30, "#fbbf24", 6.9, -2.2),
    (9.10, 6.70, 7.05, 6.70, "#6ee7b7", 7.4, -4.6),
]

peds_svg = []
ped_css = []
inner_peds_depth = []

def add_ped(pi, x1, y1, x2, y2, coat, dur, delay, inner=False):
    p1, p2 = iso(x1, y1, 0.015), iso(x2, y2, 0.015)
    mx, my = (p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2
    markup = (
        f'        <g class="ped ped-{pi}">\n'
        f'          <g class="bob bob-{pi % 3}">\n'
        f'            <ellipse cx="0" cy="0.3" rx="1.9" ry="0.9" fill="#030712" opacity="0.6"/>\n'
        f'            <rect x="-1.2" y="-4.2" width="2.4" height="4.0" rx="0.9" fill="{coat}"/>\n'
        f'            <circle cx="0" cy="-5.4" r="1.25" fill="#f1f5f9"/>\n'
        f'          </g>\n'
        f'        </g>'
    )
    ped_css.append(
        f"@keyframes walk-{pi} {{ "
        f"0% {{ transform: translate({p1[0]:.1f}px, {p1[1]:.1f}px); }} "
        f"50% {{ transform: translate({p2[0]:.1f}px, {p2[1]:.1f}px); }} "
        f"100% {{ transform: translate({p1[0]:.1f}px, {p1[1]:.1f}px); }} }}"
    )
    ped_css.append(f".ped-{pi} {{ transform: translate({mx:.1f}px, {my:.1f}px); animation: walk-{pi} {dur * 2:.1f}s linear {delay}s infinite; }}")
    if inner:
        inner_peds_depth.append(((x1 + x2) / 2 + (y1 + y2) / 2, [f'        <g class="post-build">\n{markup}\n        </g>']))
    else:
        peds_svg.append(markup)

for pi, spec in enumerate(ped_specs):
    add_ped(pi, *spec, inner=False)
for j, spec in enumerate(inner_ped_specs):
    add_ped(len(ped_specs) + j, *spec, inner=True)

# Merge buildings + interior pedestrians strictly back-to-front!
scene_items = sorted(bld_svg + inner_peds_depth, key=lambda item: item[0])
scene_svg = [line for _, lines in scene_items for line in lines]

# Real visible miniature cars clamped strictly inside the front asphalt ring roads
ROAD_CARS = [
    (0.05, 9.56, 9.05, 9.56, "#38bdf8", 7.8, -1.4),
    (9.05, 9.68, 0.05, 9.68, "#f43f5e", 8.4, -3.6),
    (9.56, 9.05, 9.56, 0.05, "#a5b4fc", 8.0, -2.1),
    (9.68, 0.05, 9.68, 9.05, "#34d399", 8.6, -5.0),
]
road_cars_svg = []
rcar_css = []
for ri, (rx1, ry1, rx2, ry2, rcol, dur, delay) in enumerate(ROAD_CARS):
    p1, p2 = iso(rx1, ry1, 0.02), iso(rx2, ry2, 0.02)
    mx, my = (p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2
    ang = math.degrees(math.atan2(p2[1] - p1[1], p2[0] - p1[0]))
    road_cars_svg.append(
        f'        <g class="rcar rcar-{ri}">\n'
        f'          <g transform="rotate({ang:.1f})">\n'
        f'            <ellipse cx="0" cy="0.5" rx="6.8" ry="2.6" fill="#020617" opacity="0.65"/>\n'
        f'            <polygon points="-6,-1.6 4.5,-1.8 6.8,0 4.5,1.8 -6,1.6" fill="#334155" stroke="{rcol}" stroke-width="0.7"/>\n'
        f'            <rect x="-2.2" y="-1.1" width="4.2" height="2.2" rx="0.6" fill="{rcol}" opacity="0.9"/>\n'
        f'            <circle cx="6.4" cy="0" r="1.2" fill="#f8fafc" filter="url(#softGlow)"/>\n'
        f'            <circle cx="-5.8" cy="0" r="1.0" fill="#fb7185"/>\n'
        f'          </g>\n'
        f'        </g>'
    )
    rcar_css.append(
        f"@keyframes drive-{ri} {{ "
        f"0% {{ transform: translate({p1[0]:.1f}px, {p1[1]:.1f}px); }} "
        f"100% {{ transform: translate({p2[0]:.1f}px, {p2[1]:.1f}px); }} }}"
    )
    rcar_css.append(f".rcar-{ri} {{ transform: translate({mx:.1f}px, {my:.1f}px); animation: drive-{ri} {dur}s linear {delay}s infinite; }}")

# Futuristic BIG, high-contrast 3D flying cars — ALL kept strictly ABOVE terrain level (y <= 204!)
FLYING_CARS = [
    ("bg", 850, 112, -50, 138, 1.02, "#a5b4fc", "#818cf8", 9.6, -2.5),
    ("bg", -50, 104, 850, 74,  0.94, "#38bdf8", "#f43f5e", 8.4, -5.0),
    ("fg", -50, 182, 850, 128, 1.48, "#38bdf8", "#38bdf8", 7.8, -2.8),
    ("fg", 850, 152, -50, 196, 1.38, "#fb7185", "#f43f5e", 8.6, -4.1),
    ("fg", -50, 136, 850, 188, 1.24, "#34d399", "#34d399", 10.2, -6.2),
    ("fg", 850, 118, -50, 162, 1.18, "#fbbf24", "#fbbf24", 9.2, -1.3),
]
assert all(max(y1, y2) <= 204 for _, _, y1, _, y2, *_ in FLYING_CARS), "Flying car dipped below terrain!"

# Dedicated cantilevered rooftop landing pad off the main CursorPilot tower + hero landing car!
PAD_X, PAD_Y = 462, 84
LAND_CYCLE = 16.0  # seconds (approach -> descend -> dock/park -> lift-off -> depart)
LAND_CAR_Y = PAD_Y - 7.0  # rests snugly atop the H pad surface!
LAND_HOVER_Y = PAD_Y - 16.0  # clears CursorPilot callout line cleanly!

pad_svg = f"""      <g class="post-build">
        <!-- Angled steel support trusses anchored directly into CursorPilot upper tower -->
        <line x1="414" y1="88" x2="443" y2="{PAD_Y + 1}" stroke="#475569" stroke-width="2.6" stroke-linecap="round"/>
        <line x1="414" y1="88" x2="443" y2="{PAD_Y + 1}" stroke="#38bdf8" stroke-width="0.9" stroke-opacity="0.7"/>
        <line x1="413" y1="103" x2="450" y2="{PAD_Y + 5}" stroke="#334155" stroke-width="2.0" stroke-linecap="round"/>
        <line x1="415" y1="95" x2="442" y2="{PAD_Y + 3}" stroke="#1e293b" stroke-width="1.3"/>
        <!-- Soft guidance beam rising from H pad during approach/lift-off -->
        <polygon class="pad-beam" points="{PAD_X - 18},{PAD_Y} {PAD_X + 18},{PAD_Y} {PAD_X + 24},{PAD_Y - 34} {PAD_X - 24},{PAD_Y - 34}" fill="url(#beamCone)" opacity="0.28"/>
        <!-- 3D cantilevered metallic deck rim & top surface -->
        <ellipse cx="{PAD_X}" cy="{PAD_Y + 4}" rx="23" ry="8.5" fill="#132032" stroke="#38bdf8" stroke-opacity="0.65" stroke-width="0.9"/>
        <ellipse cx="{PAD_X}" cy="{PAD_Y}" rx="23" ry="8.5" fill="#0f172a" stroke="#38bdf8" stroke-width="1.15" filter="url(#softGlow)"/>
        <ellipse cx="{PAD_X}" cy="{PAD_Y}" rx="17" ry="6.0" fill="none" stroke="#7dd3fc" stroke-width="0.75" stroke-dasharray="4 3" stroke-opacity="0.78"/>
        <!-- Crisp glowing H landing mark -->
        <path d="M{PAD_X - 6},{PAD_Y - 3} L{PAD_X - 6},{PAD_Y + 3} M{PAD_X + 6},{PAD_Y - 3} L{PAD_X + 6},{PAD_Y + 3} M{PAD_X - 6},{PAD_Y} L{PAD_X + 6},{PAD_Y}" stroke="#e0f2fe" stroke-width="1.5" stroke-linecap="round" opacity="0.92"/>
        <!-- 4 pulsing perimeter landing strobes -->
        <circle class="pad-strobe" cx="{PAD_X - 21}" cy="{PAD_Y}" r="1.4" fill="#fbbf24" filter="url(#softGlow)"/>
        <circle class="pad-strobe" cx="{PAD_X + 21}" cy="{PAD_Y}" r="1.4" fill="#fbbf24" filter="url(#softGlow)"/>
        <circle class="pad-strobe" cx="{PAD_X}" cy="{PAD_Y - 7.5}" r="1.3" fill="#38bdf8" filter="url(#softGlow)"/>
        <circle class="pad-strobe" cx="{PAD_X}" cy="{PAD_Y + 7.5}" r="1.3" fill="#38bdf8" filter="url(#softGlow)"/>
      </g>"""

lander_svg = f"""      <g class="post-build">
        <g class="lander">
          <g transform="scale(-1.12, 1.12)">
            <!-- Luminous twin exhaust trails (fade out cleanly while docked) -->
            <rect class="lander-trail" x="-72" y="1.0" width="59" height="2.3" rx="1.15" fill="url(#tr-lander)"/>
            <rect class="lander-trail" x="-54" y="-1.8" width="42" height="1.4" rx="0.7" fill="url(#tr-lander)" opacity="0.82"/>
            <!-- Soft cyan downward VTOL hover thruster glow -->
            <ellipse class="lander-glow" cx="0" cy="7.2" rx="13.5" ry="2.6" fill="#38bdf8" opacity="0.45"/>
            <!-- Headlight cone -->
            <polygon class="lander-trail" points="15,1.2 44,-4.0 44,6.4" fill="url(#hlBeam-lander)" opacity="0.62"/>
            <!-- Sculpted bright metallic 3D chassis -->
            <polygon points="-14.5,1.2 -11.2,-2.5 3.2,-4.0 15,0.2 16.2,3.4 -13.4,4.5" fill="#1e293b" stroke="#38bdf8" stroke-width="0.95" stroke-linejoin="round"/>
            <polygon points="-12.2,-0.2 -9,-2.9 4.2,-4.4 14.8,0.2 6.2,1.6 -12.2,1.6" fill="#526f94"/>
            <line x1="-8.5" y1="-2.9" x2="3.8" y2="-4.2" stroke="#f8fafc" stroke-width="0.8" stroke-opacity="0.9"/>
            <polygon points="-11,1.6 7.5,1.4 10.5,3.3 -12.5,3.9" fill="#2b3d54" stroke="#38bdf8" stroke-opacity="0.6" stroke-width="0.5"/>
            <!-- Panoramic glowing canopy -->
            <polygon points="-6.2,-1.6 1,-4.2 7.8,-2.2 2.8,-0.4" fill="#38bdf8" fill-opacity="0.95"/>
            <line x1="-3.5" y1="-2.3" x2="4.0" y2="-3.1" stroke="#ffffff" stroke-width="0.7" stroke-opacity="0.95"/>
            <!-- Front headlight & twin rear thrusters -->
            <circle cx="15.4" cy="1.3" r="1.6" fill="#ffffff" filter="url(#softGlow)"/>
            <circle cx="-13.8" cy="2.1" r="1.9" fill="#38bdf8" filter="url(#softGlow)"/>
            <circle cx="-13.0" cy="-1.2" r="1.3" fill="#7dd3fc" opacity="0.95"/>
          </g>
        </g>
      </g>"""

lander_css = f"""
        .lander {{ transform: translate({PAD_X}px, {LAND_CAR_Y:.1f}px); animation: landSeq {LAND_CYCLE}s linear infinite; }}
        .lander-trail {{ animation: trailFade {LAND_CYCLE}s linear infinite; }}
        .lander-glow {{ animation: vtolGlow {LAND_CYCLE}s ease-in-out infinite; }}
        .pad-beam {{ animation: padBeam {LAND_CYCLE}s ease-in-out infinite; }}
        .pad-strobe {{ animation: strobeBlink 1.3s ease-in-out infinite; }}
"""
lander_kf = f"""
      @keyframes landSeq {{
        0% {{ transform: translate(860px, 78px); opacity: 0; animation-timing-function: cubic-bezier(0.22, 1, 0.36, 1); }}
        3% {{ opacity: 1; }}
        22% {{ transform: translate({PAD_X}px, {LAND_HOVER_Y:.1f}px); opacity: 1; animation-timing-function: ease-in-out; }}
        32%, 62% {{ transform: translate({PAD_X}px, {LAND_CAR_Y:.1f}px); opacity: 1; animation-timing-function: ease-in-out; }}
        72% {{ transform: translate({PAD_X}px, {LAND_HOVER_Y:.1f}px); opacity: 1; animation-timing-function: cubic-bezier(0.4, 0, 1, 1); }}
        93% {{ transform: translate(-60px, 82px); opacity: 1; }}
        96%, 100% {{ transform: translate(-60px, 82px); opacity: 0; }}
      }}
      @keyframes trailFade {{
        0%, 24% {{ opacity: 0.92; }}
        32%, 62% {{ opacity: 0; }}
        70%, 95% {{ opacity: 0.95; }}
        96%, 100% {{ opacity: 0; }}
      }}
      @keyframes vtolGlow {{
        0%, 21% {{ opacity: 0.35; }}
        26%, 32% {{ opacity: 0.85; }}
        47% {{ opacity: 0.25; }}
        62%, 72% {{ opacity: 0.88; }}
        80%, 100% {{ opacity: 0.35; }}
      }}
      @keyframes padBeam {{
        0%, 16% {{ opacity: 0.08; }}
        24%, 34% {{ opacity: 0.52; }}
        42%, 58% {{ opacity: 0.14; }}
        64%, 74% {{ opacity: 0.48; }}
        82%, 100% {{ opacity: 0.08; }}
      }}
      @keyframes strobeBlink {{
        0%, 100% {{ opacity: 0.35; }}
        50% {{ opacity: 1; }}
      }}
"""

bg_cars_svg = []
fg_cars_svg = []
fly_css = []

for i, (layer, x1, y1, x2, y2, sc, acc, tail, dur, delay) in enumerate(FLYING_CARS):
    going_right = (x2 >= x1)
    flip = "" if going_right else " scale(-1, 1)"
    slope_deg = math.degrees(math.atan2(abs(y2 - y1) * 0.55, abs(x2 - x1)))
    if not going_right:
        pitch = slope_deg if y2 < y1 else -slope_deg
    else:
        pitch = slope_deg if y2 > y1 else -slope_deg
    tx_def = f"rotate({pitch:.1f}){flip} scale({sc:.2f})"

    mid_x = x1 + (x2 - x1) * (0.28 + 0.12 * i)
    mid_y = y1 + (y2 - y1) * (0.28 + 0.12 * i)
    gid = f"tr-{i}"
    car_markup = f"""      <g class="fcar fcar-{i}">
        <g transform="{tx_def}">
          <!-- Bold luminous twin exhaust trails -->
          <rect x="-82" y="1.0" width="69" height="2.4" rx="1.2" fill="url(#{gid})"/>
          <rect x="-62" y="-1.9" width="50" height="1.5" rx="0.75" fill="url(#{gid})" opacity="0.82"/>
          <!-- Soft downward hover-repulsor glow -->
          <ellipse cx="0" cy="7.2" rx="14" ry="2.7" fill="{acc}" opacity="0.34"/>
          <!-- Volumetric headlight cone -->
          <polygon points="15,1.2 48,-4.5 48,7.0" fill="url(#hlBeam-{i})" opacity="0.68"/>
          <!-- Sculpted bright metallic 3D chassis & underbody -->
          <polygon points="-14.5,1.2 -11.2,-2.5 3.2,-4.0 15,0.2 16.2,3.4 -13.4,4.5" fill="#1e293b" stroke="{acc}" stroke-width="0.9" stroke-linejoin="round"/>
          <!-- Specular upper fuselage deck -->
          <polygon points="-12.2,-0.2 -9,-2.9 4.2,-4.4 14.8,0.2 6.2,1.6 -12.2,1.6" fill="#47607f"/>
          <!-- Bright roof ridge highlight -->
          <line x1="-8.5" y1="-2.9" x2="3.8" y2="-4.2" stroke="#e2e8f0" stroke-width="0.75" stroke-opacity="0.85"/>
          <!-- Aero side nacelle pod -->
          <polygon points="-11,1.6 7.5,1.4 10.5,3.3 -12.5,3.9" fill="#2b3d54" stroke="{acc}" stroke-opacity="0.55" stroke-width="0.5"/>
          <!-- Glowing wrap-around panoramic canopy -->
          <polygon points="-6.2,-1.6 1,-4.2 7.8,-2.2 2.8,-0.4" fill="{acc}" fill-opacity="0.95"/>
          <line x1="-3.5" y1="-2.3" x2="4.0" y2="-3.1" stroke="#f8fafc" stroke-width="0.7" stroke-opacity="0.9"/>
          <!-- Front headlight & twin glowing rear thrusters -->
          <circle cx="15.4" cy="1.3" r="1.65" fill="#ffffff" filter="url(#softGlow)"/>
          <circle cx="-13.8" cy="2.1" r="2.0" fill="{tail}" filter="url(#softGlow)"/>
          <circle cx="-13.0" cy="-1.2" r="1.35" fill="{tail}" opacity="0.95"/>
        </g>
      </g>"""

    if layer == "bg":
        bg_cars_svg.append(car_markup)
    else:
        fg_cars_svg.append(car_markup)

    fly_css.append(
        f"@keyframes fly-{i} {{ "
        f"0% {{ transform: translate({x1}px, {y1}px); }} "
        f"100% {{ transform: translate({x2}px, {y2}px); }} }}"
    )
    fly_css.append(f".fcar-{i} {{ transform: translate({mid_x:.1f}px, {mid_y:.1f}px); animation: fly-{i} {dur}s linear {delay}s infinite; }}")

# Build per-car SVG gradient defs for trails & headlights
car_defs = []
for i, (_, _, _, _, _, _, acc, tail, _, _) in enumerate(FLYING_CARS):
    car_defs.append(
        f'    <linearGradient id="tr-{i}" x1="100%" y1="0%" x2="0%" y2="0%">\n'
        f'      <stop offset="0%" stop-color="{tail}" stop-opacity="0.95"/>\n'
        f'      <stop offset="35%" stop-color="{tail}" stop-opacity="0.45"/>\n'
        f'      <stop offset="100%" stop-color="{tail}" stop-opacity="0"/>\n'
        f'    </linearGradient>\n'
        f'    <linearGradient id="hlBeam-{i}" x1="0%" y1="0%" x2="100%" y2="0%">\n'
        f'      <stop offset="0%" stop-color="#e6edf3" stop-opacity="0.55"/>\n'
        f'      <stop offset="100%" stop-color="{acc}" stop-opacity="0"/>\n'
        f'    </linearGradient>'
    )

# Callout coordinates computed directly from real hero_anchors
cp_x, cp_y = hero_anchors["CursorPilot"]
cl_x, cl_y = hero_anchors["CLIO"]
ir_x, ir_y = hero_anchors["ironforge-gym"]
print(f"Anchors: CursorPilot=({cp_x:.1f},{cp_y:.1f}) CLIO=({cl_x:.1f},{cl_y:.1f}) ironforge=({ir_x:.1f},{ir_y:.1f})")

callouts_svg = f"""        <g class="post-build">
          <polyline points="{cp_x + 4:.1f},{cp_y:.1f} 532,{cp_y:.1f}" fill="none" stroke="#38bdf8" stroke-width="0.95" stroke-opacity="0.72"/>
          <circle cx="532" cy="{cp_y:.1f}" r="2.2" fill="#38bdf8"/>
          <rect x="536" y="{cp_y - 12:.1f}" width="112" height="24" rx="6" fill="#0d1117" fill-opacity="0.90" stroke="#38bdf8" stroke-opacity="0.6" stroke-width="0.9"/>
          <circle cx="549" cy="{cp_y:.1f}" r="3" fill="#38bdf8"/>
          <text x="559" y="{cp_y + 4:.1f}" class="tag">CursorPilot</text>

          <polyline points="{cl_x - 4:.1f},{cl_y:.1f} 258,188 184,188" fill="none" stroke="#818cf8" stroke-width="0.95" stroke-opacity="0.72"/>
          <circle cx="184" cy="188" r="2.2" fill="#818cf8"/>
          <rect x="108" y="176" width="72" height="24" rx="6" fill="#0d1117" fill-opacity="0.90" stroke="#818cf8" stroke-opacity="0.6" stroke-width="0.9"/>
          <circle cx="122" cy="188" r="3" fill="#818cf8"/>
          <text x="132" y="192" class="tag">CLIO</text>

          <polyline points="{ir_x + 4:.1f},{ir_y:.1f} 540,188 614,188" fill="none" stroke="#34d399" stroke-width="0.95" stroke-opacity="0.72"/>
          <circle cx="614" cy="188" r="2.2" fill="#34d399"/>
          <rect x="618" y="176" width="124" height="24" rx="6" fill="#0d1117" fill-opacity="0.90" stroke="#34d399" stroke-opacity="0.6" stroke-width="0.9"/>
          <circle cx="631" cy="188" r="3" fill="#34d399"/>
          <text x="641" y="192" class="tag">ironforge-gym</text>
        </g>"""

svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="Hiyoku016 — Self-constructing 3D isometric city skyline">
  <defs>
    <radialGradient id="skyAura" cx="50%" cy="46%" r="54%">
      <stop offset="0%" stop-color="#38bdf8" stop-opacity="0.18"/>
      <stop offset="48%" stop-color="#818cf8" stop-opacity="0.09"/>
      <stop offset="100%" stop-color="#0d1117" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="bgGrad" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#070b12"/>
      <stop offset="65%" stop-color="#0d1117"/>
      <stop offset="100%" stop-color="#090e15"/>
    </linearGradient>
    <linearGradient id="slabTop" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#141e2b"/>
      <stop offset="100%" stop-color="#0d141d"/>
    </linearGradient>
    <linearGradient id="slabLeft" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#0a111b"/>
      <stop offset="100%" stop-color="#152438"/>
    </linearGradient>
    <linearGradient id="slabRight" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#18273e"/>
      <stop offset="100%" stop-color="#0e1624"/>
    </linearGradient>
    <linearGradient id="railGrad" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#38bdf8" stop-opacity="0"/>
      <stop offset="50%" stop-color="#38bdf8" stop-opacity="0.95"/>
      <stop offset="100%" stop-color="#818cf8" stop-opacity="0"/>
    </linearGradient>
    <linearGradient id="orbitGrad" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#38bdf8"/>
      <stop offset="50%" stop-color="#818cf8"/>
      <stop offset="100%" stop-color="#34d399"/>
    </linearGradient>
    <linearGradient id="beamCone" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#38bdf8" stop-opacity="0.34"/>
      <stop offset="100%" stop-color="#38bdf8" stop-opacity="0"/>
    </linearGradient>
    <linearGradient id="tr-lander" x1="100%" y1="0%" x2="0%" y2="0%">
      <stop offset="0%" stop-color="#38bdf8" stop-opacity="0.95"/>
      <stop offset="35%" stop-color="#7dd3fc" stop-opacity="0.5"/>
      <stop offset="100%" stop-color="#38bdf8" stop-opacity="0"/>
    </linearGradient>
    <linearGradient id="hlBeam-lander" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#ffffff" stop-opacity="0.62"/>
      <stop offset="100%" stop-color="#38bdf8" stop-opacity="0"/>
    </linearGradient>
{chr(10).join(car_defs)}
    <filter id="softGlow" x="-60%" y="-60%" width="220%" height="220%">
      <feGaussianBlur stdDeviation="2.1" result="b"/>
      <feMerge>
        <feMergeNode in="b"/>
        <feMergeNode in="SourceGraphic"/>
      </feMerge>
    </filter>
    <filter id="shadowBlur" x="-30%" y="-30%" width="160%" height="160%">
      <feGaussianBlur stdDeviation="11"/>
    </filter>
    <clipPath id="cardClip">
      <rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="12" ry="12"/>
    </clipPath>
    <style>
      .hud {{
        font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, "Liberation Mono", "Courier New", monospace;
        font-size: 10.5px;
        fill: #6e7681;
      }}
      .title {{
        font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, "Liberation Mono", "Courier New", monospace;
        font-size: 11.5px;
        fill: #e6edf3;
        font-weight: 600;
      }}
      .tag {{
        font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, "Liberation Mono", "Courier New", monospace;
        font-size: 11px;
        fill: #e6edf3;
        font-weight: 600;
      }}
      .sub {{ fill: #6e7681; font-weight: 400; }}
      .bcn {{ opacity: 0; transform-box: fill-box; transform-origin: center; }}
      .post-build {{ opacity: 1; }}
      .bp {{ opacity: 0.45; }}
      .ph {{ opacity: 0; }}
      .ph-4 {{ opacity: 1; }}

      @media (prefers-reduced-motion: no-preference) {{
        .city-float {{ animation: floatCity 6.8s ease-in-out infinite; }}
        .shadow-float {{ animation: floatShadow 6.8s ease-in-out infinite; transform-origin: 410px 358px; }}
        .rail-beam {{ animation: railSweep 4.6s linear infinite; }}
        .bp {{ animation: bpPulse {CYCLE}s ease-in-out forwards; }}
        .post-build {{ animation: postBuild {CYCLE}s ease-in-out forwards; }}
        .win-0 {{ animation: winBlink 3.6s ease-in-out infinite; }}
        .win-1 {{ animation: winBlink 5.0s ease-in-out -1.3s infinite; }}
        .win-2 {{ animation: winBlink 4.2s ease-in-out -2.4s infinite; }}
        .win-3 {{ animation: winBlink 5.8s ease-in-out -0.7s infinite; }}
        .bcn-0 {{ animation: beaconPulse 2.3s ease-out infinite; }}
        .bcn-1 {{ animation: beaconPulse 2.3s ease-out -0.58s infinite; }}
        .bcn-2 {{ animation: beaconPulse 2.3s ease-out -1.16s infinite; }}
        .bcn-3 {{ animation: beaconPulse 2.3s ease-out -1.74s infinite; }}
        .star-0 {{ animation: twinkle 3.6s ease-in-out infinite; }}
        .star-1 {{ animation: twinkle 4.7s ease-in-out -1.2s infinite; }}
        .star-2 {{ animation: twinkle 5.3s ease-in-out -2.4s infinite; }}
        .star-3 {{ animation: twinkle 4.0s ease-in-out -3.1s infinite; }}
        .live-dot {{ animation: dotPulse 1.8s ease-in-out infinite; }}
        .ph-1 {{ animation: phase1 {CYCLE}s linear forwards; }}
        .ph-2 {{ animation: phase2 {CYCLE}s linear forwards; }}
        .ph-3 {{ animation: phase3 {CYCLE}s linear forwards; }}
        .ph-4 {{ animation: phase4 {CYCLE}s linear forwards; }}
        .prog-bar {{ animation: progSweep {CYCLE}s linear forwards; transform-origin: 24px {H - 13}px; }}
        {chr(10).join("        " + line for line in car_css)}
        {chr(10).join("        " + line for line in rcar_css)}
        {chr(10).join("        " + line for line in fly_css)}
{lander_css}
        {chr(10).join("        " + line for line in ped_css)}
        .bob-0 {{ animation: walkBob 0.48s ease-in-out infinite; }}
        .bob-1 {{ animation: walkBob 0.56s ease-in-out -0.2s infinite; }}
        .bob-2 {{ animation: walkBob 0.52s ease-in-out -0.35s infinite; }}
{pg_css}
        {chr(10).join("        " + line for line in bld_css)}
      }}

      @keyframes floatCity {{
        0%, 100% {{ transform: translateY(0px); }}
        50% {{ transform: translateY(-4px); }}
      }}
      @keyframes floatShadow {{
        0%, 100% {{ transform: scale(1); opacity: 0.44; }}
        50% {{ transform: scale(0.96); opacity: 0.30; }}
      }}
      @keyframes railSweep {{
        from {{ transform: translateX(-260px); }}
        to {{ transform: translateX({W}px); }}
      }}
      @keyframes bpPulse {{
        0%, 14% {{ opacity: 0.95; }}
        76%, 100% {{ opacity: 0.16; }}
      }}
      @keyframes postBuild {{
        0%, 68% {{ opacity: 0; }}
        92%, 100% {{ opacity: 1; }}
      }}
      @keyframes phase1 {{
        0%, 13% {{ opacity: 1; }}
        16%, 100% {{ opacity: 0; }}
      }}
      @keyframes phase2 {{
        0%, 13% {{ opacity: 0; }}
        16%, 73% {{ opacity: 1; }}
        76%, 100% {{ opacity: 0; }}
      }}
      @keyframes phase3 {{
        0%, 73% {{ opacity: 0; }}
        76%, 93% {{ opacity: 1; }}
        96%, 100% {{ opacity: 0; }}
      }}
      @keyframes phase4 {{
        0%, 93% {{ opacity: 0; }}
        96%, 100% {{ opacity: 1; }}
      }}
      @keyframes progSweep {{
        0% {{ transform: scaleX(0); opacity: 0.9; }}
        96%, 100% {{ transform: scaleX(1); opacity: 0.85; }}
      }}
      @keyframes winBlink {{
        0%, 100% {{ opacity: 0.56; }}
        45%, 65% {{ opacity: 1; }}
      }}
      @keyframes beaconPulse {{
        0% {{ transform: scale(1); opacity: 0.9; }}
        100% {{ transform: scale(4.2); opacity: 0; }}
      }}
      @keyframes twinkle {{
        0%, 100% {{ opacity: 0.2; }}
        50% {{ opacity: 0.9; }}
      }}
      @keyframes orbitTrace {{
        from {{ stroke-dashoffset: 165; }}
        to {{ stroke-dashoffset: -835; }}
      }}
      @keyframes dotPulse {{
        0%, 100% {{ opacity: 1; }}
        50% {{ opacity: 0.35; }}
      }}
      @keyframes walkBob {{
        0%, 100% {{ transform: translateY(0px); }}
        50% {{ transform: translateY(-1.2px); }}
      }}
{lander_kf}
{pg_kf}
    </style>
  </defs>

  <g clip-path="url(#cardClip)">
    <!-- Night sky backdrop -->
    <rect x="0" y="0" width="{W}" height="{H}" fill="url(#bgGrad)"/>
    <rect x="0" y="0" width="{W}" height="{H}" fill="url(#skyAura)"/>

    <!-- Top rail beam -->
    <rect class="rail-beam" x="0" y="0" width="260" height="2" fill="url(#railGrad)"/>

    <!-- Night sky stars -->
{chr(10).join(stars_svg)}

    <!-- Hovering shadow -->
    <polygon class="shadow-float" points="{poly(shadow_pts)}" fill="#03060c" opacity="0.44" filter="url(#shadowBlur)"/>

    <!-- Background high-altitude futuristic flying cars -->
    <g class="post-build">
{chr(10).join(bg_cars_svg)}
    </g>

    <!-- Floating 3D isometric city -->
    <g class="city-float">
      <!-- Slab sides & glowing ribs -->
      <polygon points="{poly(p_left)}" fill="url(#slabLeft)" stroke="#1e3a52" stroke-width="0.8"/>
      <polygon points="{poly(p_right)}" fill="url(#slabRight)" stroke="#243154" stroke-width="0.8"/>
{chr(10).join(rib_svg)}
      <line x1="{p_left[3][0]:.1f}" y1="{p_left[3][1]:.1f}" x2="{p_left[2][0]:.1f}" y2="{p_left[2][1]:.1f}" stroke="#38bdf8" stroke-width="1.4" stroke-opacity="0.6" filter="url(#softGlow)"/>
      <line x1="{p_right[2][0]:.1f}" y1="{p_right[2][1]:.1f}" x2="{p_right[3][0]:.1f}" y2="{p_right[3][1]:.1f}" stroke="#818cf8" stroke-width="1.4" stroke-opacity="0.6" filter="url(#softGlow)"/>

      <!-- Slab top surface, asphalt roads, crosswalks, sidewalks & grid -->
      <polygon points="{poly(p_top)}" fill="url(#slabTop)" stroke="#2c415c" stroke-width="0.9"/>
{chr(10).join(street_lines)}
{chr(10).join(road_svg)}
{chr(10).join(xwalk_svg)}
{chr(10).join(sidewalk_svg)}
{chr(10).join(plazas_svg)}

      <!-- Central blueprint diamond + building foundation plots -->
      <polygon class="bp" points="{poly(bp_ring)}" fill="none" stroke="#38bdf8" stroke-width="1.0" stroke-dasharray="4 4"/>
{chr(10).join(footprints_svg)}

      <!-- Neon avenue traffic (ignites after towers rise) -->
      <g class="post-build">
{chr(10).join(traffic_svg)}
      </g>

      <!-- Depth-sorted self-constructing 3D towers & interior city pedestrians -->
{chr(10).join(scene_svg)}

      <!-- Cantilevered sky landing pad attached to CursorPilot main tower -->
{pad_svg}

      <!-- Hero flying car landing, parking & lifting off from main tower pad -->
{lander_svg}

      <!-- Elevated glowing skybridges -->
{chr(10).join(bridge_svg)}

      <!-- Streetlamps, miniature road cars & animated walking pedestrians on visible front promenades -->
      <g class="post-build">
{chr(10).join(road_cars_svg)}
{chr(10).join(lamps_svg)}
{chr(10).join(peds_svg)}
      </g>

      <!-- Hero callout pills (always rendered above passing vehicles) -->
      <g class="post-build">
{chr(10).join(fg_cars_svg)}
      </g>
{callouts_svg}
    </g>

    <!-- Minimal top HUD -->
    <circle cx="24" cy="22" r="3.6" fill="none" stroke="#38bdf8" stroke-width="1.2"/>
    <circle cx="24" cy="22" r="1.2" fill="#38bdf8"/>
    <text x="36" y="26" class="title">Hiyoku016<tspan class="sub"> // Isometric Skyline</tspan></text>
    <circle class="live-dot" cx="734" cy="22" r="3" fill="#34d399"/>
    <text x="744" y="26" class="hud" fill="#34d399">Live &#183; 3D</text>

    <!-- Bottom phase telemetry + hairline progress indicator -->
    <text x="24" y="{H - 22}" class="hud ph ph-1" fill="#38bdf8">Phase 01 &#183; Foundation Blueprint</text>
    <text x="24" y="{H - 22}" class="hud ph ph-2" fill="#818cf8">Phase 02 &#183; Structural Extrusion</text>
    <text x="24" y="{H - 22}" class="hud ph ph-3" fill="#38bdf8">Phase 03 &#183; Telemetry &amp; Lighting</text>
    <text x="24" y="{H - 22}" class="hud ph ph-4" fill="#34d399">Phase 04 &#183; Skyline Online</text>
    <text x="{W - 24}" y="{H - 22}" text-anchor="end" class="hud">{TOTAL_CONTRIBS:,} Contribs &#183; {ACTIVE_DAYS} Active Days &#183; Live</text>
    <rect x="24" y="{H - 14}" width="{W - 48}" height="2" rx="1" fill="#1f2937"/>
    <rect class="prog-bar" x="24" y="{H - 14}" width="{W - 48}" height="2" rx="1" fill="url(#orbitGrad)"/>
  </g>

  <rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="12" ry="12" fill="none" stroke="#30363d" stroke-width="1"/>
</svg>
"""

out = pathlib.Path(__file__).resolve().parent.parent / "assets" / "city-3d.svg"
out.write_text(svg, encoding="utf-8", newline="\n")
print(f"Wrote {out} ({out.stat().st_size} bytes, {len(buildings)} towers, contribs={TOTAL_CONTRIBS}, active_days={ACTIVE_DAYS})")
