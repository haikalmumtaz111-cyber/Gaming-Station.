#!/usr/bin/env python3
"""
Builds F1 TV Broadcast HUD by Decol v2.2 — Authentic F1 2026 Telemetry & Dynamic Rotating Minimap:
  1. Custom 4x HD Modern F1 Font Atlases (Jura-Bold & SpaceGrotesk-Bold) + ASCII 127 '-' dash fix!
  2. Ultra-Sharp Official F1 RACE Header from latest HD PNG (photo-20261230-144036-2fwemh.png)
     with vertically dead-centered LAP + bold {lap} + / {laps}.
  3. Full-Row Purple Fastest Lap + Protruding White Stopwatch Tab (fl_stopwatch.png).
  4. Pure Clean Top-Right F1 26 Electric-Blue Timing Card (Fuel removed per user request).
  5. F1 2026 Dynamic Heading-Up Rotating Track Ribbon Minimap (dynamic = yes) + map_dot.png + map_player.png.
  6. Full 6-State Real-Time Visual ERS Battery (BATT %) + Clean Unlit/Lit S MODE + Curved Approach Banners
     (OVERTAKE XXXM & XXXM S MODE) matching F1 25 Season 2026 gameplay video!
"""
import math
import os
import re
import zipfile
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

REF_DIR = "/home/antigravity/upload/4aa8f815-c0d6-4e30-a974-973ccc64545a"
REF_HEADER_NEW = "/home/antigravity/upload/951dd261-8059-48e1-9967-87bed67e7c68/photo-20261230-144036-2fwemh.png"
WORK_DIR = "/tmp/work/f1_hud_v22"
BASE = os.path.join(WORK_DIR, "F1_TV_Broadcast_HUD_Decol")
HUD_DIR = os.path.join(BASE, "huds", "f1-tv-broadcast")
os.makedirs(HUD_DIR, exist_ok=True)

FONT_JURA_BOLD = "/usr/share/fonts/opentype/jura/Jura-Bold.otf"
FONT_SPACE_BOLD = "/usr/share/fonts/truetype/space-grotesk/SpaceGrotesk-Bold.ttf"


# =====================================================================
# 1. CUSTOM 4x HD PNG FONT ATLAS GENERATOR (ASCII 32..126 + 127='-')
# =====================================================================
def build_font_atlas(slot_name, ttf_path, px_size, px_per_unit=4.0, tabular_digits=True, stretch_x=1.0, letter_extra=0.0):
    font = ImageFont.truetype(ttf_path, px_size)
    chars = [chr(c) for c in range(32, 127)]
    pad = 3
    rendered = {}
    digit_advs = []

    for ch in chars:
        adv_px = font.getlength(ch) * stretch_x + letter_extra
        if ch == " ":
            rendered[ch] = (None, 0.0, 0.0, adv_px)
            continue
        bbox = font.getbbox(ch, anchor="ls")
        if not bbox or bbox[2] <= bbox[0] or bbox[3] <= bbox[1]:
            rendered[ch] = (None, 0.0, 0.0, adv_px)
            continue
        l, t, r, b = bbox
        gw, gh = r - l, b - t
        m = 4
        tmp = Image.new("RGBA", (gw + 2 * m, gh + 2 * m), (255, 255, 255, 0))
        td = ImageDraw.Draw(tmp)
        td.text((m - l, m - t), ch, font=font, fill=(255, 255, 255, 255), anchor="ls")
        if abs(stretch_x - 1.0) > 1e-3:
            nw = max(1, int(round(tmp.width * stretch_x)))
            tmp = tmp.resize((nw, tmp.height), Image.LANCZOS)
        ab = tmp.getchannel("A").getbbox()
        if not ab:
            rendered[ch] = (None, 0.0, 0.0, adv_px)
            continue
        crop = tmp.crop(ab)
        ox_px = (l - m) * stretch_x + ab[0]
        oy_px = (t - m) + ab[1]
        rendered[ch] = (crop, ox_px, oy_px, adv_px)
        if ch in "0123456789":
            digit_advs.append(adv_px)

    if tabular_digits and digit_advs:
        max_d = max(digit_advs)
        for dch in "0123456789":
            crop, ox_px, oy_px, adv_px = rendered[dch]
            if crop is not None:
                shift = (max_d - adv_px) * 0.5
                rendered[dch] = (crop, ox_px + shift, oy_px, max_d)

    atlas_w = 1024
    cx, cy, row_h = pad, pad, 0
    placements = {}
    for ch in chars:
        crop, ox_px, oy_px, adv_px = rendered[ch]
        if crop is None:
            placements[ch] = (0, 0, 0, 0, 0.0, 0.0, adv_px / px_per_unit)
            continue
        cw, chh = crop.size
        if cx + cw + pad > atlas_w:
            cx = pad
            cy += row_h + pad * 2
            row_h = 0
        placements[ch] = (cx, cy, cw, chh, ox_px / px_per_unit, oy_px / px_per_unit, adv_px / px_per_unit)
        cx += cw + pad * 2
        row_h = max(row_h, chh)

    atlas_h = max(64, int(math.ceil((cy + row_h + pad * 2) / 16.0)) * 16)
    atlas = Image.new("RGBA", (atlas_w, atlas_h), (255, 255, 255, 0))
    for ch in chars:
        crop = rendered[ch][0]
        if crop is not None:
            sx, sy = placements[ch][0], placements[ch][1]
            atlas.paste(crop, (sx, sy))

    png_path = os.path.join(HUD_DIR, f"font_{slot_name}.png")
    txt_path = os.path.join(HUD_DIR, f"font_{slot_name}.txt")
    atlas.save(png_path, optimize=True)

    lines = [f"# Custom HD F1 Font Atlas: {slot_name}", f"scale {px_per_unit:.3f}"]
    for ch in chars:
        sx, sy, sw, sh, ox, oy, adv = placements[ch]
        lines.append(f"{ord(ch)} {sx} {sy} {sw} {sh} {ox:.3f} {oy:.3f} {adv:.3f}")
    # Map GT4 blank lap time glyph 0x7F (127) directly to '-' so Lap 1 shows -'--.--- cleanly!
    if "-" in placements:
        sx, sy, sw, sh, ox, oy, adv = placements["-"]
        lines.append(f"127 {sx} {sy} {sw} {sh} {ox:.3f} {oy:.3f} {adv:.3f}")
        placements[chr(127)] = placements["-"]
    with open(txt_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print(f"Font atlas '{slot_name}': {atlas_w}x{atlas_h} ({os.path.getsize(png_path)} bytes)")
    return atlas, placements, px_per_unit


FONTS_META = {}
FONTS_META["text"] = build_font_atlas("text", FONT_JURA_BOLD, 56, px_per_unit=4.0, tabular_digits=True, stretch_x=1.06, letter_extra=1.2)
FONTS_META["times"] = build_font_atlas("times", FONT_JURA_BOLD, 56, px_per_unit=4.0, tabular_digits=True, stretch_x=1.08, letter_extra=1.2)
FONTS_META["digits"] = build_font_atlas("digits", FONT_SPACE_BOLD, 80, px_per_unit=4.0, tabular_digits=True, stretch_x=1.12, letter_extra=1.2)
FONTS_META["big_digits"] = build_font_atlas("big_digits", FONT_SPACE_BOLD, 142, px_per_unit=4.0, tabular_digits=True, stretch_x=1.14, letter_extra=1.5)


# =====================================================================
# 2. DIRECT HD ASSET EXTRACTION & CRAFTED F1 2026 UI ELEMENTS
# =====================================================================
def make_frosted_alpha(rgba_arr, dark_alpha_scale=0.84):
    """Makes dark card backgrounds gracefully translucent while keeping bright logos/glows opaque."""
    out = rgba_arr.copy()
    rgb = out[..., :3].astype(np.float32)
    lum = (0.299 * rgb[..., 0] + 0.587 * rgb[..., 1] + 0.114 * rgb[..., 2]) / 255.0
    sat = (rgb.max(axis=-1) - rgb.min(axis=-1)) / 255.0
    keep = np.clip(lum * 2.2 + sat * 1.4, 0.0, 1.0)
    scale = dark_alpha_scale + (1.0 - dark_alpha_scale) * keep
    out[..., 3] = np.clip(out[..., 3].astype(np.float32) * scale, 0, 255).astype(np.uint8)
    return out


# --- 2A. ULTRA-SHARP OFFICIAL F1 RACE HEADER (from user's newest HD PNG!) ---
def extract_f1_header(path):
    src = Image.open(REF_HEADER_NEW).convert("RGBA")
    # Inner dark glass card spans x=66..582 (516 px), y=82..276 (194 px) -> zero white crop margin!
    crop = src.crop((66, 82, 582, 276))
    arr = np.array(crop)
    # Cleanly erase baked "LAP 5 / 5" in sub-bar (local y=132..188, x=140..390) using clean left sub-bar strip (x=25..95)
    clean_strip = arr[132:188, 25:95].mean(axis=1, keepdims=True).astype(np.uint8)
    arr[132:188, 130:400] = clean_strip
    # Cleanly round top-left corner and remove any stray bright edge pixel at outer corner (0..12, 0..12)
    H, W = arr.shape[:2]
    mask = Image.new("L", (W, H), 255)
    md = ImageDraw.Draw(mask)
    # Round only top-left corner cleanly (radius=14)
    md.rectangle([0, 0, 14, 14], fill=0)
    md.pieslice([0, 0, 28, 28], 180, 270, fill=255)
    m_arr = np.array(mask, dtype=np.float32) / 255.0
    arr[..., 3] = np.clip(arr[..., 3].astype(np.float32) * m_arr, 0, 255).astype(np.uint8)
    # Frosted dark glass translucency (~86%), keeping crisp white F1® logo & metallic RACE 100% solid!
    arr = make_frosted_alpha(arr, dark_alpha_scale=0.86)
    out = Image.fromarray(arr, "RGBA")
    out.save(path, optimize=True)
    print("Extracted ultra-sharp f1_header_glass.png:", out.size)


# --- 2B. OFFICIAL F1 26 ELECTRIC-BLUE TIMING CARD (from p0z54v.png) ---
def extract_f1_timing_card(path):
    src = Image.open(os.path.join(REF_DIR, "photo-20261230-111009-p0z54v.png")).convert("RGBA")
    crop = src.crop((64, 232, 960, 480))
    arr = np.array(crop)

    for px0, px1, sample_x in [(14, 290, 45), (306, 586, 345), (602, 882, 635)]:
        col = arr[10:50, sample_x:sample_x + 12].mean(axis=1, keepdims=True).astype(np.uint8)
        arr[10:50, px0 + 60:px1 - 60] = col

    clean_main = arr[54:158, 360:540].mean(axis=1, keepdims=True).astype(np.uint8)
    arr[54:158, 22:340] = clean_main
    arr[54:158, 560:874] = clean_main

    clean_bot = arr[160:236, 360:540].mean(axis=1, keepdims=True).astype(np.uint8)
    arr[160:236, 22:340] = clean_bot
    arr[160:236, 560:874] = clean_bot

    extra_h = 66
    new_arr = np.zeros((arr.shape[0] + extra_h, arr.shape[1], 4), dtype=np.uint8)
    new_arr[0:226] = arr[0:226]
    new_arr[226:228] = arr[224:226]
    new_arr[226:228, 16:-16, :3] = np.clip(new_arr[226:228, 16:-16, :3].astype(np.int32) + 30, 0, 255).astype(np.uint8)
    fill_row = arr[200:201]
    new_arr[228:228 + extra_h] = fill_row
    new_arr[226 + extra_h:248 + extra_h] = arr[226:248]

    new_arr = make_frosted_alpha(new_arr, dark_alpha_scale=0.80)
    out = Image.fromarray(new_arr, "RGBA").resize((448, 157), Image.LANCZOS)
    out.save(path, optimize=True)
    print("Extracted authentic f1_timing_glass.png:", out.size)


# --- 2C. OFFICIAL F1 2026 TWIN-POD SPEEDOMETER (CLEAN UNLIT BASE + ACTIVE NEON-PINK S MODE OVERLAY!) ---
def extract_f1_twinpod():
    cyan_src = Image.open(os.path.join(REF_DIR, "photo-20261230-111009-fmdsuv.png")).convert("RGBA")
    CROP = (86, 76, 1014, 480)
    base = cyan_src.crop(CROP)
    arr = np.array(base)
    H, W = arr.shape[:2]  # 404 x 928

    LCX, LCY = 164, 230
    RCX, RCY = 678, 230
    yy, xx = np.mgrid[0:H, 0:W]

    # 1. Clean LEFT POD interior (erase baked BATT 83% + static cyan arc)
    dl = np.hypot(xx - LCX, yy - LCY)
    ang_l = np.degrees(np.arctan2(xx - LCX, -(yy - LCY)))
    arc_l_mask = (dl >= 103) & (dl <= 129) & (np.abs(ang_l) <= 145)
    arr[arc_l_mask] = [16, 22, 32, 220]

    d_mini = np.hypot(xx - LCX, yy - (LCY + 114))
    inner_l = (dl < 93) & (d_mini > 32)
    t_l = np.clip(dl / 93.0, 0.0, 1.0)
    arr[inner_l, 0] = (14 + 5 * (1.0 - t_l[inner_l])).astype(np.uint8)
    arr[inner_l, 1] = (18 + 7 * (1.0 - t_l[inner_l])).astype(np.uint8)
    arr[inner_l, 2] = (26 + 10 * (1.0 - t_l[inner_l])).astype(np.uint8)
    arr[inner_l, 3] = 212

    # 2. Clean RIGHT POD interior (erase baked KPH 220 RPM 12400 + static arc)
    dr = np.hypot(xx - RCX, yy - RCY)
    ang_r = np.degrees(np.arctan2(xx - RCX, -(yy - RCY)))
    arc_r_mask = (dr >= 103) & (dr <= 129) & (np.abs(ang_r) <= 145)
    arr[arc_r_mask] = [18, 16, 28, 220]
    inner_r = dr < 88
    t_r = np.clip(dr / 88.0, 0.0, 1.0)
    arr[inner_r, 0] = (12 + 7 * (1.0 - t_r[inner_r])).astype(np.uint8)
    arr[inner_r, 1] = (14 + 6 * (1.0 - t_r[inner_r])).astype(np.uint8)
    arr[inner_r, 2] = (22 + 11 * (1.0 - t_r[inner_r])).astype(np.uint8)
    arr[inner_r, 3] = 215

    # 3. Clean CENTER BRIDGE demo elements
    arr[132:168, 276:570] = [10, 14, 22, 222]
    for gy in range(182, 296):
        col = arr[gy, 336:356].mean(axis=0).astype(np.uint8)
        arr[gy, 368:478] = col
    for gy in range(298, 342):
        col = arr[gy, 304:316].mean(axis=0).astype(np.uint8)
        arr[gy, 318:528] = col
    arr[352:382, 490:646] = [12, 18, 26, 215]
    arr[352:382, 200:356] = [12, 18, 26, 215]

    # 4. Extract UNCLIPPED Neon-Pink S MODE fin via polar wedge around right pod (zero notches on bridge/chin!)
    smode_arr = np.zeros_like(arr)
    not_bridge_corner = ~((xx < 590) & (yy > 100) & (arr[..., 0].astype(np.int32) < 110))
    smode_fin = (dr > 162) & (ang_r >= -46.0) & (ang_r <= 156.0) & not_bridge_corner & (arr[..., 3] > 6)
    smode_arr[smode_fin] = arr[smode_fin]
    smode_img = Image.fromarray(smode_arr, "RGBA").resize((464, 202), Image.LANCZOS)
    smode_img.save(os.path.join(HUD_DIR, "pod_smode_glow.png"), optimize=True)

    # Completely REMOVE the S MODE fin from base texture (0% alpha when S MODE is OFF — matches F1 26 video!)
    arr[smode_fin] = [0, 0, 0, 0]
    # Neutralize any subtle pink light spill on the outer metallic bezel of the right pod (dr = 146..164)
    bezel_spill = (dr >= 146) & (dr <= 164) & (ang_r >= -55.0) & (ang_r <= 160.0) & (arr[..., 0].astype(np.int32) > arr[..., 1].astype(np.int32) + 20)
    if np.any(bezel_spill):
        lum_b = (0.28 * arr[bezel_spill, 0] + 0.56 * arr[bezel_spill, 1] + 0.16 * arr[bezel_spill, 2]).astype(np.uint8)
        arr[bezel_spill, 0] = np.clip(lum_b.astype(np.int32) - 4, 0, 255).astype(np.uint8)
        arr[bezel_spill, 1] = lum_b
        arr[bezel_spill, 2] = np.clip(lum_b.astype(np.int32) + 12, 0, 255).astype(np.uint8)

    # 5. Sleek frosted glass translucency (~78% on dark areas, 100% on bright rims/ticks)
    arr = make_frosted_alpha(arr, dark_alpha_scale=0.78)
    base_img = Image.fromarray(arr, "RGBA").resize((464, 202), Image.LANCZOS)
    base_img.save(os.path.join(HUD_DIR, "f1_twinpod_base.png"), optimize=True)
    print("Extracted CLEAN base f1_twinpod_base.png & active pod_smode_glow.png:", base_img.size)

    # 6. Intense Radial Pod Cores for ERS BOOST ACTIVE (yellow) & OVERTAKE BOOST (cyan) — matches F1 26 video!
    for fname, c_in, c_out, a_max in [
        ("pod_left_yellow.png", (255, 252, 128), (238, 208, 18), 238),
        ("pod_left_cyan.png", (130, 248, 255), (26, 182, 232), 232),
    ]:
        S = 240
        g_arr = np.zeros((S, S, 4), dtype=np.uint8)
        gy, gx = np.mgrid[0:S, 0:S]
        dist = np.hypot(gx - S / 2.0, gy - S / 2.0) / (S * 0.44)
        m = dist < 1.0
        t = dist[m]
        fade = np.clip(1.0 - (t ** 2.6), 0.0, 1.0)
        g_arr[m, 0] = (c_in[0] + (c_out[0] - c_in[0]) * t).astype(np.uint8)
        g_arr[m, 1] = (c_in[1] + (c_out[1] - c_in[1]) * t).astype(np.uint8)
        g_arr[m, 2] = (c_in[2] + (c_out[2] - c_in[2]) * t).astype(np.uint8)
        g_arr[m, 3] = (a_max * fade).astype(np.uint8)
        Image.fromarray(g_arr, "RGBA").resize((120, 120), Image.LANCZOS).save(os.path.join(HUD_DIR, fname), optimize=True)


# --- 2D. PROTRUDING PURPLE FASTEST LAP STOPWATCH TAB (fl_stopwatch.png) ---
def make_fl_stopwatch(path):
    # 144x128 (2x) -> 72x64: straight left edge fuses with purple FL row, rounded right corners, crisp white stopwatch!
    W, H = 144, 128
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    # Slightly lighter vibrant purple tab matching photo-20261230-144036-2fwemh.png Row 4!
    tab_col = (182, 58, 232, 242)
    r = 22
    d.rounded_rectangle([0, 0, W - 1, H - 1], radius=r, fill=tab_col)
    # Square off left corners so it merges seamlessly with row's right border
    d.rectangle([0, 0, r, H - 1], fill=tab_col)
    # Subtle top & bottom hairlines inside rounded right corners
    d.line([0, 0, W - r - 4, 0], fill=(255, 255, 255, 45), width=2)
    d.line([0, H - 2, W - r - 4, H - 2], fill=(255, 255, 255, 28), width=2)

    # Crisp white stopwatch centered at (W*0.50, H*0.54)
    cx, cy, rad = 72, 70, 34
    # Main dial ring
    d.ellipse([cx - rad, cy - rad, cx + rad, cy + rad], outline=(255, 255, 255, 255), width=8)
    # Top crown stem + cap
    d.rectangle([cx - 5, cy - rad - 13, cx + 5, cy - rad - 2], fill=(255, 255, 255, 255))
    d.rounded_rectangle([cx - 14, cy - rad - 19, cx + 14, cy - rad - 10], radius=4, fill=(255, 255, 255, 255))
    # Top-right angled pusher button (at ~45 deg)
    d.line([cx + 24, cy - 24, cx + 33, cy - 33], fill=(255, 255, 255, 255), width=9)
    # Stopwatch hand pointing ~2 o'clock + center hub dot
    d.line([cx, cy, cx + 17, cy - 15], fill=(255, 255, 255, 255), width=8)
    d.ellipse([cx - 6, cy - 6, cx + 6, cy + 6], fill=(255, 255, 255, 255))

    img.resize((72, 64), Image.LANCZOS).save(path, optimize=True)
    print("Created fl_stopwatch.png")


# --- 2E. DYNAMIC ROTATING MINIMAP RIVAL DOT & RED PLAYER ARROW ---
def make_map_dot(path):
    # Pure white filled circle with dark outline -> SDL vertex color tints fill with exact team color while outline stays dark!
    S = 96
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.ellipse([6, 6, S - 7, S - 7], fill=(16, 20, 28, 245))
    d.ellipse([15, 15, S - 16, S - 16], fill=(255, 255, 255, 255))
    img.resize((48, 48), Image.LANCZOS).save(path, optimize=True)


def make_map_player(path):
    # Vivid Ferrari crimson-red upward triangle with crisp dark outline (matches map_yt01_zoom.jpg!)
    S = 128
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    outer = [(64, 10), (114, 110), (64, 96), (14, 110)]
    inner = [(64, 24), (102, 100), (64, 88), (26, 100)]
    d.polygon(outer, fill=(10, 14, 22, 248))
    d.polygon(inner, fill=(242, 20, 34, 255))
    # Subtle inner bright bevel on left facet
    d.polygon([(64, 24), (64, 88), (26, 100)], fill=(255, 48, 56, 255))
    img.resize((64, 64), Image.LANCZOS).save(path, optimize=True)


# --- 2F. CURVED APPROACH COUNTDOWN BANNERS (OVERTAKE XXXM & XXXM S MODE) ---
def make_approach_banner(path, accent_rgb):
    # Sleek translucent dark-frosted pill banner (280x64 -> 140x32) matching F1 26 video!
    W, H = 280, 64
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    # Soft dark glass body
    d.rounded_rectangle([8, 10, W - 9, H - 11], radius=16, fill=(16, 21, 31, 212))
    # Subtle top metallic accent rim
    d.rounded_rectangle([8, 10, W - 9, H - 11], radius=16, outline=(255, 255, 255, 72), width=2)
    # Soft accent bottom underline glow
    d.line([34, H - 12, W - 34, H - 12], fill=accent_rgb + (185,), width=3)
    img.resize((140, 32), Image.LANCZOS).save(path, optimize=True)


# --- 2G. HD PIRELLI TIRE RINGS, SECTOR PILLS, MAP BADGES & 6-STATE ERS STRIPS ---
def make_tire_icon(path, letter, ring_rgb, text_rgb):
    S = 256
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.ellipse([8, 8, S - 9, S - 9], fill=(8, 11, 18, 248))
    d.ellipse([16, 16, S - 17, S - 17], outline=ring_rgb + (255,), width=28)
    d.ellipse([46, 46, S - 47, S - 47], fill=(12, 16, 24, 252))
    f = ImageFont.truetype(FONT_SPACE_BOLD, 128)
    bbox = d.textbbox((0, 0), letter, font=f)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    d.text(((S - tw) / 2 - bbox[0], (S - th) / 2 - bbox[1]), letter, font=f, fill=text_rgb + (255,))
    img.resize((64, 64), Image.LANCZOS).save(path, optimize=True)


def make_sector_pill(path, c_left, c_right):
    W, H = 216, 52
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    grad = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(grad)
    for x in range(W):
        t = x / float(W - 1)
        r = int(c_left[0] + (c_right[0] - c_left[0]) * t)
        g = int(c_left[1] + (c_right[1] - c_left[1]) * t)
        b = int(c_left[2] + (c_right[2] - c_left[2]) * t)
        gd.line([x, 0, x, H], fill=(r, g, b, 240))
    mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, W - 1, H - 1], radius=10, fill=255)
    img.paste(grad, (0, 0), mask)
    ImageDraw.Draw(img).line([10, 2, W - 10, 2], fill=(255, 255, 255, 95), width=2)
    img.resize((108, 26), Image.LANCZOS).save(path, optimize=True)


def make_map_sector_badge(path, label, rim_rgb):
    W, H = 128, 92
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([4, 4, W - 5, H - 5], radius=18, fill=(10, 15, 26, 236), outline=rim_rgb + (248,), width=6)
    f = ImageFont.truetype(FONT_SPACE_BOLD, 50)
    bbox = d.textbbox((0, 0), label, font=f)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    d.text(((W - tw) / 2 - bbox[0], (H - th) / 2 - bbox[1]), label, font=f, fill=(250, 252, 255, 255))
    img.resize((64, 46), Image.LANCZOS).save(path, optimize=True)


def make_ers_strip(path, label, text_rgb, glow_rgb, glow_alpha=120, font_px=28):
    W, H = 400, 52
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    if glow_alpha > 0:
        glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(glow).rounded_rectangle([24, 10, W - 25, H - 11], radius=14, fill=glow_rgb + (glow_alpha,))
        glow = glow.filter(ImageFilter.GaussianBlur(radius=9))
        img.alpha_composite(glow)
    d = ImageDraw.Draw(img)
    f = ImageFont.truetype(FONT_SPACE_BOLD, font_px)
    bbox = d.textbbox((0, 0), label, font=f)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    # Subtle dark shadow for contrast over bright backgrounds
    d.text(((W - tw) / 2 - bbox[0] + 2, (H - th) / 2 - bbox[1] + 2), label, font=f, fill=(0, 0, 0, 180))
    d.text(((W - tw) / 2 - bbox[0], (H - th) / 2 - bbox[1]), label, font=f, fill=text_rgb + (255,))
    img.resize((200, 26), Image.LANCZOS).save(path, optimize=True)


extract_f1_header(os.path.join(HUD_DIR, "f1_header_glass.png"))
extract_f1_timing_card(os.path.join(HUD_DIR, "f1_timing_glass.png"))
extract_f1_twinpod()
make_fl_stopwatch(os.path.join(HUD_DIR, "fl_stopwatch.png"))
make_map_dot(os.path.join(HUD_DIR, "map_dot.png"))
make_map_player(os.path.join(HUD_DIR, "map_player.png"))
make_approach_banner(os.path.join(HUD_DIR, "pod_ovtk_banner.png"), (56, 234, 255))
make_approach_banner(os.path.join(HUD_DIR, "pod_smode_banner.png"), (242, 36, 160))

make_tire_icon(os.path.join(HUD_DIR, "tire_s.png"), "S", (238, 34, 28), (248, 250, 255))
make_tire_icon(os.path.join(HUD_DIR, "tire_m.png"), "M", (250, 204, 21), (250, 204, 21))
make_tire_icon(os.path.join(HUD_DIR, "tire_h.png"), "H", (240, 244, 250), (244, 248, 255))
make_tire_icon(os.path.join(HUD_DIR, "tire_i.png"), "I", (34, 197, 94), (74, 222, 128))
make_tire_icon(os.path.join(HUD_DIR, "tire_w.png"), "W", (36, 152, 255), (56, 178, 255))

make_map_sector_badge(os.path.join(HUD_DIR, "map_s1.png"), "S1", (56, 189, 248))
make_map_sector_badge(os.path.join(HUD_DIR, "map_s2.png"), "S2", (250, 204, 21))
make_map_sector_badge(os.path.join(HUD_DIR, "map_s3.png"), "S3", (216, 110, 255))

make_sector_pill(os.path.join(HUD_DIR, "sec_yellow.png"), (168, 128, 12), (234, 186, 18))
make_sector_pill(os.path.join(HUD_DIR, "sec_green.png"), (16, 116, 46), (26, 168, 72))
make_sector_pill(os.path.join(HUD_DIR, "sec_purple.png"), (126, 34, 206), (176, 68, 248))

make_ers_strip(os.path.join(HUD_DIR, "pod_deploying.png"), "DEPLOYING", (236, 242, 250), (250, 204, 21), glow_alpha=55, font_px=28)
make_ers_strip(os.path.join(HUD_DIR, "pod_harvesting.png"), "HARVESTING", (210, 252, 108), (132, 204, 22), glow_alpha=88, font_px=27)
make_ers_strip(os.path.join(HUD_DIR, "pod_boost_active.png"), "BOOST ACTIVE", (248, 255, 130), (234, 200, 18), glow_alpha=145, font_px=27)
make_ers_strip(os.path.join(HUD_DIR, "pod_overtake_mode.png"), "OVERTAKE MODE", (96, 242, 255), (34, 211, 238), glow_alpha=105, font_px=25)
make_ers_strip(os.path.join(HUD_DIR, "pod_overtake_boost.png"), "OVERTAKE BOOST", (166, 252, 255), (20, 220, 245), glow_alpha=155, font_px=24)
make_ers_strip(os.path.join(HUD_DIR, "pod_batt_depleted.png"), "BATTERY DEPLETED", (255, 92, 92), (220, 24, 38), glow_alpha=135, font_px=23)


# =====================================================================
# 3. HUD.INI (v2.2 — Authentic F1 2026 ERS Telemetry + Dynamic Rotating Minimap!)
# =====================================================================
HUD_INI = """; F1 TV Broadcast HUD by Decol (v2.2 — Authentic F1 2026 Telemetry & Rotating Minimap)
; Requires GT4 R-Spec Offline APK (commit f59f6ff+ for ERS/S-Mode/Overtake telemetry,
; dynamic rotating track ribbon minimap, full-row purple FL + stopwatch tab, and ASCII 127 dash fix).
;
; v2.2 upgrades:
;   1. Top-Left F1 RACE Header from ultra-sharp HD ref + dead-centered LAP / bold {lap} / {laps}!
;   2. Full-Row Purple Fastest Lap + protruding white stopwatch tab (fl_stopwatch.png)!
;   3. Pure clean Top-Right F1 26 Electric-Blue Timing Card (Fuel removed, Lap-1 -'--.--- fixed)!
;   4. F1 2026 Dynamic Heading-Up Rotating Track Ribbon Minimap (pink S MODE strip, colored dots, red arrow)!
;   5. Live 6-State Visual ERS Battery (BATT 0-100%: DEPLOYING / HARVESTING / BOOST ACTIVE / OVERTAKE MODE /
;      OVERTAKE BOOST / BATTERY DEPLETED), clean unlit/lit neon-pink S MODE fin, and curved approach banners
;      (OVERTAKE XXXM & XXXM S MODE)!

[hud]
name = F1 TV Broadcast HUD by Decol
author = Decol (decolgenz, Indonesia)
description = v2.2 Authentic F1 2026 HUD: Dynamic heading-up rotating track ribbon minimap with pink S MODE zones, real-time 6-state ERS BATT % & OVERTAKE/S MODE distance countdown banners, clean unlit/lit S MODE active aero pod, ultra-sharp F1 RACE header with centered LAP, full-row purple Fastest Lap with stopwatch tab, and clean F1 26 timing card.

; =====================================================================
; TOP LEFT — ULTRA-SHARP F1 RACE HEADER + 2-COLUMN SPLIT TOWER (5 DRIVERS)
; =====================================================================
[picture f1 race header]
x = 14
y = 10
w = 156
h = 58
picture = f1_header_glass.png
side = left
option = position

[text lap lbl]
x = 76
y = 61.8
text = LAP
font = text
size = 76
align = right
color = #B8C4D6
side = left
option = lap

[text lap cur]
x = 89
y = 62.2
text = {lap}
font = digits
size = 66
align = center
color = #FFFFFF
side = left
option = lap

[text lap total 1d]
x = 98
y = 61.8
text = / {laps}
font = times
size = 76
align = left
color = #C0CAD8
side = left
when = laps > 0, lap < 10

[text lap total 2d]
x = 102
y = 61.8
text = / {laps}
font = times
size = 76
align = left
color = #C0CAD8
side = left
when = laps > 0, lap >= 10

[leaderboard tower]
x = 14
y = 68
w = 244
rows = 5
row_height = 17.5
font = text
size = 76
color = #141822DC
text_color = #F0F5FC
own_color = #243044EA
own_text = #FFFFFF
f1_style = yes
side = left

; =====================================================================
; LEFT MIDDLE — F1 2026 DYNAMIC HEADING-UP ROTATING TRACK RIBBON MINIMAP
; Positioned cleanly below the 5-row tower and clear of left touch controls.
; =====================================================================
[map course map]
x = 14
y = 166
w = 152
h = 138
side = left
sectors = yes
dynamic = yes

; =====================================================================
; TOP RIGHT — PURE CLEAN F1 26 ELECTRIC-BLUE TIMING CARD (NO DUPLICATE FUEL)
; =====================================================================
[picture timing glass]
x = 446
y = 10
w = 180
h = 84
picture = f1_timing_glass.png
side = right
option = time

; --- Top 3-Sector Full Pill Header (S1 | S2 | S3) ---
[picture s1 yellow]
x = 449
y = 12.5
w = 57
h = 12.5
picture = sec_yellow.png
side = right
option = time
when = s1_state = 1

[picture s1 green]
x = 449
y = 12.5
w = 57
h = 12.5
picture = sec_green.png
side = right
option = time
when = s1_state = 2

[picture s1 purple]
x = 449
y = 12.5
w = 57
h = 12.5
picture = sec_purple.png
side = right
option = time
when = s1_state = 3

[picture s2 yellow]
x = 507.5
y = 12.5
w = 57
h = 12.5
picture = sec_yellow.png
side = right
option = time
when = s2_state = 1

[picture s2 green]
x = 507.5
y = 12.5
w = 57
h = 12.5
picture = sec_green.png
side = right
option = time
when = s2_state = 2

[picture s2 purple]
x = 507.5
y = 12.5
w = 57
h = 12.5
picture = sec_purple.png
side = right
option = time
when = s2_state = 3

[picture s3 yellow]
x = 566
y = 12.5
w = 57
h = 12.5
picture = sec_yellow.png
side = right
option = time
when = s3_state = 1

[picture s3 green]
x = 566
y = 12.5
w = 57
h = 12.5
picture = sec_green.png
side = right
option = time
when = s3_state = 2

[picture s3 purple]
x = 566
y = 12.5
w = 57
h = 12.5
picture = sec_purple.png
side = right
option = time
when = s3_state = 3

[text s1 lbl]
x = 477.5
y = 22
text = S1
font = times
size = 66
align = center
color = #FFFFFF
side = right
option = time
shadow = 1

[text s2 lbl]
x = 536
y = 22
text = S2
font = times
size = 66
align = center
color = #FFFFFF
side = right
option = time
shadow = 1

[text s3 lbl]
x = 594.5
y = 22
text = S3
font = times
size = 66
align = center
color = #FFFFFF
side = right
option = time
shadow = 1

; --- Main Row: Big Place (5 / 22) + Live Lap Time above Glowing Electric-Blue Line ---
[text pos big]
x = 454
y = 45
text = {place}
font = digits
size = 94
color = #FFFFFF
side = right
shadow = 1

[text pos total 1d]
x = 472
y = 45
text = / {cars}
font = times
size = 80
color = #9CA8BC
side = right
when = cars > 1, place < 10

[text pos total 2d]
x = 489
y = 45
text = / {cars}
font = times
size = 80
color = #9CA8BC
side = right
when = cars > 1, place >= 10

[text live lap]
x = 618
y = 45
text = {lap_time}
font = times
size = 112
align = right
color = #FFFFFF
side = right
shadow = 1

; --- Row 2: BEST (turns F1 purple when holding overall Fastest Lap!) ---
[text best lbl normal]
x = 454
y = 66
text = BEST
font = text
size = 76
color = #B0BDD0
side = right
option = time
when = !fastest_lap

[text best lbl fl]
x = 454
y = 66
text = BEST
font = text
size = 76
color = #D28CFF
side = right
option = time
when = fastest_lap

[text best val normal]
x = 618
y = 66
text = {best_time}
font = times
size = 96
align = right
color = #E4ECF8
side = right
when = !fastest_lap

[text best val fl]
x = 618
y = 66
text = {best_time}
font = times
size = 96
align = right
color = #DC9EFF
side = right
shadow = 1
when = fastest_lap

; --- Row 3: PREVIOUS ---
[text prev lbl]
x = 454
y = 85
text = PREVIOUS
font = text
size = 68
color = #94A2B8
side = right
option = time

[text prev val]
x = 618
y = 85
text = {last_time}
font = times
size = 88
align = right
color = #CBD6E6
side = right

; =====================================================================
; BOTTOM CENTER — AUTHENTIC F1 2026 TWIN-POD (OPSI 1: LIVE 6-STATE ERS BATT %)
; Base image: 276 x 120 at (182, 358) -> clean unlit right pod + active S MODE overlay!
; =====================================================================
[picture twinpod base]
x = 182
y = 358
w = 276
h = 120
picture = f1_twinpod_base.png
option = meter

; Neon-Pink S MODE fin lights up ONLY when active on a straight (s_mode)!
[picture smode glow]
x = 182
y = 358
w = 276
h = 120
picture = pod_smode_glow.png
option = meter
when = s_mode

; --- Approach Countdown Banners above Left & Right Pods ---
[picture ovtk banner]
x = 187
y = 363
w = 88
h = 20
picture = pod_ovtk_banner.png
option = meter
when = overtake_dist > 0

[text ovtk meters]
x = 231
y = 375.5
text = {overtake_m}
font = text
size = 56
align = center
color = #F4F8FF
shadow = 1
when = overtake_dist > 0

[picture smode banner]
x = 340
y = 363
w = 88
h = 20
picture = pod_smode_banner.png
option = meter
when = !s_mode, s_mode_dist > 0

[text smode meters]
x = 384
y = 375.5
text = {s_mode_m}
font = text
size = 56
align = center
color = #F4F8FF
shadow = 1
when = !s_mode, s_mode_dist > 0

; --- LEFT POD (center 230.8, 426.4): LIVE 6-STATE ERS BATT 0-100% ---
; Radial core glow ONLY when BOOST ACTIVE (2 = yellow) or OVERTAKE BOOST (4 = cyan)!
[picture left glow boost]
x = 195
y = 390
w = 72
h = 72
picture = pod_left_yellow.png
option = meter
when = ers_state = 2

[picture left glow ovtk boost]
x = 195
y = 390
w = 72
h = 72
picture = pod_left_cyan.png
option = meter
when = ers_state = 4

; Left pod ERS battery arc (colored per exact F1 26 ERS state)
[arc ers arc deploying]
x = 230.8
y = 426.4
radius = 34.4
thickness = 4.5
from = -140
to = 140
value = ers_batt
min = 0
max = 1
color = #FACC15
back = #FFFFFF1C
when = ers_state = 0

[arc ers arc harvesting]
x = 230.8
y = 426.4
radius = 34.4
thickness = 4.5
from = -140
to = 140
value = ers_batt
min = 0
max = 1
color = #C8F526
back = #FFFFFF1C
when = ers_state = 1

[arc ers arc boost]
x = 230.8
y = 426.4
radius = 34.4
thickness = 4.5
from = -140
to = 140
value = ers_batt
min = 0
max = 1
color = #FEF08A
back = #00000038
when = ers_state = 2

[arc ers arc ovtk]
x = 230.8
y = 426.4
radius = 34.4
thickness = 4.5
from = -140
to = 140
value = ers_batt
min = 0
max = 1
color = #22D3EE
back = #FFFFFF1C
when = ers_state = 3

[arc ers arc ovtk boost]
x = 230.8
y = 426.4
radius = 34.4
thickness = 4.5
from = -140
to = 140
value = ers_batt
min = 0
max = 1
color = #A5F3FC
back = #00000038
when = ers_state = 4

[arc ers arc depleted]
x = 230.8
y = 426.4
radius = 34.4
thickness = 4.5
from = -140
to = 140
value = ers_batt
min = 0
max = 1
color = #EF4444
back = #EF444434
when = ers_state = 5

; Left pod BATT label + {ers_pct}% digits (high-contrast per state!)
[text batt lbl yel]
x = 230.8
y = 417
text = BATT
font = text
size = 64
align = center
color = #FDE047
option = meter
when = ers_state <= 1

[text batt val yel]
x = 230.8
y = 434
text = {ers_pct}%
font = digits
size = 76
align = center
color = #FEF08A
shadow = 1
when = ers_state <= 1

[text batt lbl cyan]
x = 230.8
y = 417
text = BATT
font = text
size = 64
align = center
color = #67E8F9
option = meter
when = ers_state = 3

[text batt val cyan]
x = 230.8
y = 434
text = {ers_pct}%
font = digits
size = 76
align = center
color = #38EAFF
shadow = 1
when = ers_state = 3

[text batt lbl dark boost]
x = 230.8
y = 417
text = BATT
font = text
size = 64
align = center
color = #0B1220
option = meter
when = ers_state = 2

[text batt val dark boost]
x = 230.8
y = 434
text = {ers_pct}%
font = digits
size = 76
align = center
color = #0B1220
when = ers_state = 2

[text batt lbl dark ovtk]
x = 230.8
y = 417
text = BATT
font = text
size = 64
align = center
color = #0B1220
option = meter
when = ers_state = 4

[text batt val dark ovtk]
x = 230.8
y = 434
text = {ers_pct}%
font = digits
size = 76
align = center
color = #0B1220
when = ers_state = 4

[text batt lbl red]
x = 230.8
y = 417
text = BATT
font = text
size = 64
align = center
color = #FF4D4D
option = meter
when = ers_state = 5

[text batt val red]
x = 230.8
y = 434
text = {ers_pct}%
font = digits
size = 76
align = center
color = #FF3B3B
shadow = 1
when = ers_state = 5

; --- CENTER BRIDGE (center x=307.8): 15 F1 LEDs + HUGE GEAR + 6-STATE ERS STRIP + PEDALS ---
[bar rpm led main]
x = 268
y = 401
w = 80
h = 5
value = rpm
min = 0
max = rpm_max
segments = 15
gap = 1.4
color = #22C55E
color_to = #EF4444
back = #FFFFFF1C
red_from = red_line
red = #6366F1

[bar shift flash]
x = 268
y = 401
w = 80
h = 5
value = 1
min = 0
max = 1
segments = 15
gap = 1.4
color = #818CF8
when = shift_lamp
blink = yes
option = meter

[text gear big]
x = 307.8
y = 442
text = {gear}
font = big_digits
size = 104
align = center
color = #FFFFFF
shadow = 1

[text gear suggest]
x = 332
y = 423
text = {suggested_gear}
font = digits
size = 54
align = center
color = #FF9F1C
blink = yes

; 6-State Authentic F1 2026 ERS Status Strip below Gear
[picture status deploying]
x = 264
y = 446.5
w = 88
h = 11.5
picture = pod_deploying.png
option = meter
when = ers_state = 0

[picture status harvesting]
x = 264
y = 446.5
w = 88
h = 11.5
picture = pod_harvesting.png
option = meter
when = ers_state = 1

[picture status boost active]
x = 264
y = 446.5
w = 88
h = 11.5
picture = pod_boost_active.png
option = meter
when = ers_state = 2

[picture status ovtk mode]
x = 264
y = 446.5
w = 88
h = 11.5
picture = pod_overtake_mode.png
option = meter
when = ers_state = 3

[picture status ovtk boost]
x = 264
y = 446.5
w = 88
h = 11.5
picture = pod_overtake_boost.png
option = meter
when = ers_state = 4

[picture status depleted]
x = 264
y = 446.5
w = 88
h = 11.5
picture = pod_batt_depleted.png
option = meter
when = ers_state = 5
blink = yes

[bar chin brake]
x = 244
y = 464.5
w = 43
h = 4.5
value = brake
min = 0
max = 1
toward = left
segments = 12
gap = 0.9
color = #FF2E2E
back = #FFFFFF1C

[bar chin throttle]
x = 329.5
y = 464.5
w = 43
h = 4.5
value = throttle
min = 0
max = 1
toward = right
segments = 12
gap = 0.9
color = #22C55E
color_to = #4ADE80
back = #FFFFFF1C

; --- RIGHT POD (center 383.6, 426.4): LIVE PURPLE->PINK RPM ARC + MODERN SPEED + RPM ---
[arc right rpm arc]
x = 383.6
y = 426.4
radius = 34.4
thickness = 4.5
from = -140
to = 140
value = rpm
min = 0
max = rpm_max
color = #C04CFF
red_from = red_line
red = #FF1E8E
back = #FFFFFF1A

[text spd unit]
x = 383.6
y = 410
text = {speed_unit}
font = text
size = 50
align = center
color = #CBD5E1

[text spd big]
x = 383.6
y = 428
text = {speed}
font = digits
size = 86
align = center
color = #FFFFFF
shadow = 1

[text rpm lbl]
x = 383.6
y = 438
text = RPM
font = text
size = 44
align = center
color = #94A3B8
option = meter

[text rpm num]
x = 383.6
y = 449
text = {rpm}
font = times
size = 72
align = center
color = #F1F5F9

[box asm bg]
x = 460
y = 444
w = 32
h = 15
color = #FFB020D8
when = asm
blink = yes
option = meter

[text asm lbl]
x = 476
y = 455
text = ASM
font = text
size = 58
align = center
color = #0F172A
when = asm
blink = yes
option = meter
"""

with open(os.path.join(HUD_DIR, "hud.ini"), "w", encoding="utf-8") as f:
    f.write(HUD_INI)

MOD_INI = """[mod]
name = F1 TV Broadcast HUD by Decol
version = 2.2
author = Decol (decolgenz, Indonesia)
description = [ID] Upgrade besar F1 2026 HUD v2.2 untuk GT4 R-Spec Offline: (1) Minimap pita trek berputar dinamis ala F1 2026 (panah merah menghadap atas, jalur S MODE pink paralel, titik rival sesuai warna tim, fade pinggir halus), (2) Simulasi ERS BATT 0-100% 6-state real-time (DEPLOYING / HARVESTING / BOOST ACTIVE / OVERTAKE MODE / OVERTAKE BOOST / BATTERY DEPLETED), sirip S MODE pink menyala otomatis di trek lurus & mati transparan di tikungan, plus banner hitung mundur OVERTAKE XXXM & XXXM S MODE, (3) Header F1 RACE HD baru dengan LAP presisi di tengah + baris penuh ungu Fastest Lap beserta tab stopwatch putih, dan (4) Kartu timing kanan atas super bersih (tanpa indikator fuel duplikat, fix dash Lap 1 -'--.---). Wajib APK GT4 R-Spec Offline terbaru. Kreator Indonesia: Decol (decolgenz) | TikTok: @rotiirebus_. [EN] Major F1 2026 HUD v2.2 upgrade for GT4 R-Spec Offline: (1) Dynamic heading-up rotating track ribbon minimap with parallel neon-pink S MODE straight zones, team-colored rival dots, red player arrow, and smooth edge fade, (2) Real-time 6-state ERS BATT 0-100% simulation (DEPLOYING / HARVESTING / BOOST ACTIVE / OVERTAKE MODE / OVERTAKE BOOST / BATTERY DEPLETED), clean unlit/lit neon-pink S MODE fin, and curved OVERTAKE XXXM & XXXM S MODE countdown banners, (3) Ultra-sharp F1 RACE header with centered LAP + full-row purple Fastest Lap with protruding white stopwatch tab, and (4) Clean top-right F1 26 timing card (Fuel removed, Lap-1 -'--.--- fixed). Requires latest GT4 R-Spec Offline APK. Created by Decol (decolgenz, Indonesia) | TikTok: @rotiirebus_.
priority = 10
"""

with open(os.path.join(BASE, "mod.ini"), "w", encoding="utf-8") as f:
    f.write(MOD_INI)


# =====================================================================
# STRICT VALIDATOR AGAINST GT4R mod_hud.cpp (v2.2)
# =====================================================================
VALID_VALUES = {
    "speed", "speed_max", "rpm", "rpm_max", "red_line", "revs", "gear", "suggested_gear", "throttle", "brake",
    "clutch", "steering", "side_force", "boost", "fuel", "nitrous", "place", "cars", "lap", "laps",
    "turbo", "has_nitrous", "has_fuel", "has_tires", "has_clutch", "shift_lamp", "asm",
    "brake_sign", "oil_sign", "driver", "chase", "touch", "mph", "online", "long_race", "leader",
    "s1_state", "s2_state", "s3_state", "fastest_lap", "tire_kind",
    "ers_batt", "ers_state", "s_mode", "s_mode_dist", "overtake_dist",
}
VALID_WORDS = {
    "speed", "speed_unit", "rpm", "gear", "suggested_gear", "place", "cars", "lap", "laps",
    "lap_time", "best_time", "last_time", "total_time", "odometer", "fuel", "boost",
    "gap_leader", "gap_ahead", "gap_behind", "name_ahead", "name_behind",
    "s1_time", "s2_time", "s3_time", "throttle_pct",
    "ers_pct", "s_mode_m", "overtake_m",
}
VALID_KINDS = {"picture", "box", "bar", "needle", "arc", "scale", "text", "map", "tires", "leaderboard"}
COMMON_KEYS = {"x", "y", "y_under_mirror", "when", "color", "side", "edge", "option", "blink"}
KIND_KEYS = {
    "picture": {"w", "h", "picture"},
    "box": {"w", "h"},
    "bar": {"w", "h", "picture", "min", "max", "value", "red_from", "red", "back", "toward", "segments", "gap", "color_to"},
    "arc": {"from", "to", "radius", "thickness", "min", "max", "value", "red_from", "red", "back"},
    "text": {"w", "text", "font", "size", "align", "shadow"},
    "map": {"w", "h", "sectors", "dynamic"},
    "tires": {"w", "h"},
    "leaderboard": {"w", "rows", "row_height", "font", "size", "text_color", "own_color", "own_text", "f1_style"},
}

warnings = []
section = None
kind = None
part_count = 0
for lineno, raw in enumerate(HUD_INI.splitlines(), 1):
    line = raw.split(";", 1)[0].strip()
    if not line:
        continue
    if line.startswith("[") and line.endswith("]"):
        section = line[1:-1].strip()
        kind = "hud" if section == "hud" else section.split()[0].lower()
        if kind != "hud":
            part_count += 1
            if kind not in VALID_KINDS:
                warnings.append(f"L{lineno}: unknown kind '{kind}'")
        continue
    if "=" not in line:
        warnings.append(f"L{lineno}: missing '='")
        continue
    k, v = [p.strip() for p in line.split("=", 1)]
    k_lo = k.lower()
    if kind == "hud":
        if k_lo not in {"name", "author", "description"}:
            warnings.append(f"L{lineno}: unknown [hud] key '{k}'")
        continue
    if k_lo not in (COMMON_KEYS | KIND_KEYS.get(kind, set())):
        warnings.append(f"L{lineno}: key '{k}' invalid in [{section}]")
    if k_lo == "picture" and not os.path.exists(os.path.join(HUD_DIR, v)):
        warnings.append(f"L{lineno}: missing picture '{v}'")
    if k_lo == "text":
        for m in re.finditer(r"\{([^}]*)\}", v):
            w = m.group(1).strip().lower()
            if w not in VALID_WORDS:
                warnings.append(f"L{lineno}: unknown word '{{{w}}}'")
    if k_lo == "when":
        for part in v.split(","):
            p = part.strip()
            matched = False
            for op in ("<=", ">=", "<", ">", "="):
                if op in p:
                    a, b = [x.strip() for x in p.split(op, 1)]
                    for opnd in (a, b):
                        try:
                            float(opnd)
                        except ValueError:
                            if opnd.lower() not in VALID_VALUES:
                                warnings.append(f"L{lineno}: unknown when operand '{opnd}'")
                    matched = True
                    break
            if not matched:
                p2 = p[1:].strip() if p.startswith("!") else p
                if p2.lower() not in VALID_VALUES:
                    warnings.append(f"L{lineno}: unknown when flag '{p2}'")
    if k_lo in {"value", "min", "max", "red_from"}:
        try:
            float(v)
        except ValueError:
            if v.lower() not in VALID_VALUES:
                warnings.append(f"L{lineno}: unknown operand '{v}'")
    if k_lo in {"f1_style", "sectors", "dynamic", "blink"} and v.lower() not in {"yes", "no"}:
        warnings.append(f"L{lineno}: invalid yes/no '{v}'")

print(f"Validation result: {len(warnings)} warnings ({part_count} parts)")
for w in warnings:
    print("  WARN:", w)
assert not warnings, "HUD v2.2 validation failed!"
assert part_count <= 400, f"Too many parts ({part_count} > 400)"


# =====================================================================
# 4. PIXEL-EXACT 1280x720 PREVIEW + 6-STATE ERS COMPARISON SHEET
# =====================================================================
def draw_atlas_text(bg, slot, size_pct, x, y, align, rgb, text, pt_fn, S, room=0.0):
    atlas, placements, ppu = FONTS_META[slot]
    sc = size_pct / 100.0
    tw = sum((placements[ch][6] if ch in placements else placements[" "][6]) * sc for ch in text)
    sq = (room / tw) if (room > 0 and tw > room and tw > 0) else 1.0
    tw *= sq
    pen_x = x - tw * 0.5 if align == "center" else (x - tw if align == "right" else x)
    for ch in text:
        sx, sy, sw, sh, ox, oy, adv = placements[ch] if ch in placements else placements[" "]
        if sw > 0 and sh > 0:
            glyph = atlas.crop((sx, sy, sx + sw, sy + sh))
            gw = max(1, int(round((sw / ppu) * sc * sq * S)))
            gh = max(1, int(round((sh / ppu) * sc * S)))
            glyph = glyph.resize((gw, gh), Image.LANCZOS)
            ga = np.array(glyph)
            ga[..., 0] = rgb[0]
            ga[..., 1] = rgb[1]
            ga[..., 2] = rgb[2]
            px, py = pt_fn(pen_x + ox * sc * sq, y + oy * sc)
            bg.alpha_composite(Image.fromarray(ga, "RGBA"), (int(round(px)), int(round(py))))
        pen_x += adv * sc * sq


def render_preview(out_path):
    PW, PH = 1280, 720
    S = 1.5
    OX_MID = (PW - 640 * S) / 2.0
    OX_LEFT = 0.0
    OX_RIGHT = PW - 640 * S

    def pt(x, y, side="middle"):
        ox = OX_LEFT if side == "left" else OX_RIGHT if side == "right" else OX_MID
        return (ox + x * S, y * S)

    # Daylight Suzuka backdrop
    bg = Image.new("RGBA", (PW, PH), (110, 155, 210, 255))
    d = ImageDraw.Draw(bg)
    for yy in range(PH):
        if yy < 320:
            t = yy / 320.0
            c = (int(78 + 90 * t), int(124 + 78 * t), int(198 + 42 * t), 255)
        else:
            t = (yy - 320) / 400.0
            c = (int(70 + 22 * t), int(94 + 18 * t), int(58 + 12 * t), 255)
        d.line([0, yy, PW, yy], fill=c)
    d.polygon([(PW // 2 - 75, 320), (PW // 2 + 75, 320), (PW + 200, PH), (-200, PH)], fill=(64, 66, 70, 255))
    d.line([PW // 2 - 75, 320, -160, PH], fill=(230, 230, 230, 220), width=5)
    d.line([PW // 2 + 75, 320, PW + 160, PH], fill=(230, 230, 230, 220), width=5)

    def paste_png(name, x, y, w, h, side="middle"):
        im = Image.open(os.path.join(HUD_DIR, name)).convert("RGBA").resize((int(round(w * S)), int(round(h * S))), Image.LANCZOS)
        px, py = pt(x, y, side)
        bg.alpha_composite(im, (int(round(px)), int(round(py))))

    # 1. TOP-LEFT: Ultra-Sharp F1 RACE Header + Centered LAP + 5-Row Split Tower (Row 4 Full Purple FL + Stopwatch Tab!)
    paste_png("f1_header_glass.png", 14, 10, 156, 58, "left")
    draw_atlas_text(bg, "text", 76, 76, 61.8, "right", (184, 196, 214), "LAP", lambda x, y: pt(x, y, "left"), S)
    draw_atlas_text(bg, "digits", 66, 89, 62.2, "center", (255, 255, 255), "2", lambda x, y: pt(x, y, "left"), S)
    draw_atlas_text(bg, "times", 76, 98, 61.8, "left", (192, 202, 216), "/ 5", lambda x, y: pt(x, y, "left"), S)

    rows = [
        (1, "NORRIS", (255, 128, 0), "tire_s.png", "-2.454", False, False),
        (2, "SF-26 '26", (232, 0, 45), "tire_s.png", "--:--.---", True, False),
        (3, "Mercedes-AMG GT3", (39, 244, 210), "tire_s.png", "+0.283", False, False),
        (4, "PIASTRI", (255, 128, 0), "tire_s.png", "+0.735", False, True),
        (5, "VERSTAPPEN", (54, 113, 198), "tire_m.png", "+1.035", False, False),
    ]
    ry = 68.0
    h = 17.5
    left_w = math.floor(244 * 0.64)
    for pos, nm, stripe, tpng, gap, is_me, is_fl in rows:
        ov = Image.new("RGBA", (PW, PH), (0, 0, 0, 0))
        od = ImageDraw.Draw(ov)
        lx0, ly0 = pt(14, ry, "left")
        lx1, ly1 = pt(14 + left_w, ry + h, "left")
        rx1, _ = pt(14 + 244, ry + h, "left")
        lbg = (164, 16, 222, 242) if is_fl else ((36, 48, 68, 234) if is_me else (20, 24, 34, 220))
        rbg = (148, 14, 202, 236) if is_fl else ((84, 94, 110, 204) if is_me else (68, 76, 88, 184))
        od.rectangle([lx0, ly0, lx1, ly1], fill=lbg)
        od.rectangle([lx1, ly0, rx1, ly1], fill=rbg)
        od.line([lx0, ly1 - 1, rx1, ly1 - 1], fill=(255, 255, 255, 24), width=1)
        od.rectangle([lx0 + 21 * S, ly0 + 4, lx0 + 23.4 * S, ly1 - 4], fill=stripe + (255,))
        bg.alpha_composite(ov)
        line_y = ry + h * 0.74
        pcol = (255, 255, 255) if (is_fl or is_me) else (194, 204, 218)
        ncol = (255, 255, 255) if (is_fl or is_me) else (240, 245, 252)
        gcol = (255, 255, 255) if is_fl else ((212, 220, 232) if is_me else (244, 248, 255))
        draw_atlas_text(bg, "times", 73, 14 + 11.5, line_y, "center", pcol, str(pos), lambda x, y: pt(x, y, "left"), S, 16.0)
        draw_atlas_text(bg, "text", 76, 14 + 26.5, line_y, "left", ncol, nm, lambda x, y: pt(x, y, "left"), S, left_w - 29.5)
        paste_png(tpng, 14 + left_w + 5, ry + 1.5, h - 3.0, h - 3.0, "left")
        draw_atlas_text(bg, "times", 73, 14 + 244 - 5, line_y, "right", gcol, gap, lambda x, y: pt(x, y, "left"), S, 56.0)
        if is_fl:
            paste_png("fl_stopwatch.png", 14 + 244, ry, h * 1.12, h, "left")
        ry += h

    # 2. LEFT MIDDLE: Dynamic Rotating Track Ribbon Minimap (152x138 at x=14, y=166)
    map_ov = Image.new("RGBA", (PW, PH), (0, 0, 0, 0))
    md = ImageDraw.Draw(map_ov)
    bx, by, bw, bh = 14.0, 166.0, 152.0, 138.0
    mcx, mcy = bx + bw * 0.50, by + bh * 0.50
    cx, cy = bx + bw * 0.50, by + bh * 0.62
    # Simulated curved chicane ahead + straight with S MODE strip on left
    rib_pts = []
    for k in range(-18, 28):
        t = k / 28.0
        sy = cy - k * 3.8
        sx = cx + (0.0 if k < 8 else (22.0 * math.sin((k - 8) * 0.14)))
        smode = (-10 <= k <= 6)
        rib_pts.append((sx, sy, smode))
    for idx in range(len(rib_pts) - 1):
        x0, y0, sm0 = rib_pts[idx]
        x1, y1, sm1 = rib_pts[idx + 1]
        d0 = math.hypot((x0 - mcx) / (bw * 0.48), (y0 - mcy) / (bh * 0.48))
        f0 = max(0.0, min(1.0, (1.0 - d0) / 0.36))
        if f0 <= 0.02:
            continue
        tx, ty = x1 - x0, y1 - y0
        ln = math.hypot(tx, ty) or 1.0
        nx, ny = -ty / ln, tx / ln
        def pxy(x, y): return pt(x, y, "left")
        # Asphalt core
        md.polygon([pxy(x0 - nx * 3.6, y0 - ny * 3.6), pxy(x0 + nx * 3.6, y0 + ny * 3.6),
                    pxy(x1 + nx * 3.6, y1 + ny * 3.6), pxy(x1 - nx * 3.6, y1 - ny * 3.6)],
                   fill=(15, 20, 29, int(166 * f0)))
        # White rails
        for a, b in [(-4.75, -3.55), (3.55, 4.75)]:
            md.polygon([pxy(x0 + nx * a, y0 + ny * a), pxy(x0 + nx * b, y0 + ny * b),
                        pxy(x1 + nx * b, y1 + ny * b), pxy(x1 + nx * a, y1 + ny * a)],
                       fill=(242, 246, 252, int(242 * f0)))
        # Parallel neon-pink S MODE bar on left
        if sm0 and sm1:
            md.polygon([pxy(x0 - nx * 9.3, y0 - ny * 9.3), pxy(x0 - nx * 7.3, y0 - ny * 7.3),
                        pxy(x1 - nx * 7.3, y1 - ny * 7.3), pxy(x1 - nx * 9.3, y1 - ny * 9.3)],
                       fill=(238, 36, 160, int(240 * f0)))
    # S MODE T-caps
    for cap_i in [8, 24]:
        x0, y0, _ = rib_pts[cap_i]
        md.rectangle([pt(x0 - 11.2, y0 - 1.0, "left"), pt(x0 - 5.6, y0 + 1.0, "left")], fill=(238, 36, 160, 240))
    bg.alpha_composite(map_ov)
    # Rival team-colored dots & player red arrow
    dot_base = Image.open(os.path.join(HUD_DIR, "map_dot.png")).convert("RGBA").resize((int(7.2 * S), int(7.2 * S)), Image.LANCZOS)
    for (rx, ry_m, col) in [(cx, cy - 16, (255, 128, 0)), (cx + 1, cy + 12, (39, 244, 210)), (cx, cy + 24, (54, 113, 198))]:
        da = np.array(dot_base, dtype=np.float32)
        da[..., 0] = da[..., 0] * (col[0] / 255.0)
        da[..., 1] = da[..., 1] * (col[1] / 255.0)
        da[..., 2] = da[..., 2] * (col[2] / 255.0)
        px, py = pt(rx - 3.6, ry_m - 3.6, "left")
        bg.alpha_composite(Image.fromarray(da.astype(np.uint8), "RGBA"), (int(px), int(py)))
    paste_png("map_player.png", cx - 5.0, cy - 5.0, 10.0, 10.0, "left")
    paste_png("map_s2.png", cx + 18.0, cy - 42.0, 15.0, 10.5, "left")

    # 3. TOP-RIGHT: Pure Clean F1 26 Electric-Blue Timing Card (ZERO Fuel box!)
    paste_png("f1_timing_glass.png", 446, 10, 180, 84, "right")
    paste_png("sec_yellow.png", 449, 12.5, 57, 12.5, "right")
    paste_png("sec_green.png", 507.5, 12.5, 57, 12.5, "right")
    paste_png("sec_purple.png", 566, 12.5, 57, 12.5, "right")
    draw_atlas_text(bg, "times", 66, 477.5, 22, "center", (255, 255, 255), "S1", lambda x, y: pt(x, y, "right"), S)
    draw_atlas_text(bg, "times", 66, 536, 22, "center", (255, 255, 255), "S2", lambda x, y: pt(x, y, "right"), S)
    draw_atlas_text(bg, "times", 66, 594.5, 22, "center", (255, 255, 255), "S3", lambda x, y: pt(x, y, "right"), S)
    draw_atlas_text(bg, "digits", 94, 454, 45, "left", (255, 255, 255), "2", lambda x, y: pt(x, y, "right"), S)
    draw_atlas_text(bg, "times", 80, 472, 45, "left", (156, 168, 188), "/ 20", lambda x, y: pt(x, y, "right"), S)
    draw_atlas_text(bg, "times", 112, 618, 45, "right", (255, 255, 255), "1'28.058", lambda x, y: pt(x, y, "right"), S)
    draw_atlas_text(bg, "text", 76, 454, 66, "left", (176, 189, 208), "BEST", lambda x, y: pt(x, y, "right"), S)
    draw_atlas_text(bg, "times", 96, 618, 66, "right", (228, 236, 248), "1'51.925", lambda x, y: pt(x, y, "right"), S)
    draw_atlas_text(bg, "text", 68, 454, 85, "left", (148, 162, 184), "PREVIOUS", lambda x, y: pt(x, y, "right"), S)
    # Test ASCII 127 '-' dash rendering!
    draw_atlas_text(bg, "times", 88, 618, 85, "right", (203, 214, 230), "\x7f'\x7f\x7f.\x7f\x7f\x7f", lambda x, y: pt(x, y, "right"), S)

    # 4. BOTTOM-CENTER: F1 2026 Twin-Pod (Showing OVERTAKE 160M + 206M S MODE banners + Clean unlit right pod + OVERTAKE BOOST!)
    paste_png("f1_twinpod_base.png", 182, 358, 276, 120, "middle")
    paste_png("pod_ovtk_banner.png", 187, 363, 88, 20, "middle")
    draw_atlas_text(bg, "text", 56, 231, 375.5, "center", (244, 248, 255), "OVERTAKE 160M", lambda x, y: pt(x, y, "middle"), S)
    paste_png("pod_smode_banner.png", 340, 363, 88, 20, "middle")
    draw_atlas_text(bg, "text", 56, 384, 375.5, "center", (244, 248, 255), "206M S MODE", lambda x, y: pt(x, y, "middle"), S)
    paste_png("pod_left_cyan.png", 195, 390, 72, 72, "middle")
    paste_png("pod_overtake_boost.png", 264, 446.5, 88, 11.5, "middle")

    d = ImageDraw.Draw(bg)
    lcx, lcy = pt(230.8, 426.4, "middle")
    lr = int(round(34.4 * S))
    d.arc([lcx - lr, lcy - lr, lcx + lr, lcy + lr], start=130, end=330, fill=(165, 243, 252, 255), width=7)
    draw_atlas_text(bg, "text", 64, 230.8, 417, "center", (11, 18, 32), "BATT", lambda x, y: pt(x, y, "middle"), S)
    draw_atlas_text(bg, "digits", 76, 230.8, 434, "center", (11, 18, 32), "64%", lambda x, y: pt(x, y, "middle"), S)

    lx0, ly0 = pt(268, 401, "middle")
    seg_w = (80 * S - 14 * 1.4 * S) / 15.0
    for i in range(15):
        sx = lx0 + i * (seg_w + 1.4 * S)
        col = (34, 197, 94, 255) if i < 5 else ((239, 68, 68, 255) if i < 10 else ((108, 114, 255, 255) if i < 13 else (255, 255, 255, 36)))
        d.rectangle([sx, ly0, sx + seg_w, ly0 + 5 * S], fill=col)

    draw_atlas_text(bg, "big_digits", 104, 307.8, 442, "center", (255, 255, 255), "6", lambda x, y: pt(x, y, "middle"), S)
    bx0, by0 = pt(244, 464.5, "middle")
    d.rectangle([bx0, by0, bx0 + 43 * S, by0 + 4.5 * S], fill=(255, 255, 255, 32))
    tx0, ty0 = pt(329.5, 464.5, "middle")
    d.rectangle([tx0, ty0, tx0 + 43 * S, ty0 + 4.5 * S], fill=(255, 255, 255, 32))
    d.rectangle([tx0, ty0, tx0 + 38 * S, ty0 + 4.5 * S], fill=(34, 197, 94, 255))

    rcx, rcy = pt(383.6, 426.4, "middle")
    d.arc([rcx - lr, rcy - lr, rcx + lr, rcy + lr], start=130, end=330, fill=(192, 76, 255, 255), width=7)
    d.arc([rcx - lr, rcy - lr, rcx + lr, rcy + lr], start=330, end=382, fill=(255, 30, 142, 255), width=7)
    draw_atlas_text(bg, "text", 50, 383.6, 410, "center", (203, 213, 225), "km/h", lambda x, y: pt(x, y, "middle"), S)
    draw_atlas_text(bg, "digits", 86, 383.6, 428, "center", (255, 255, 255), "263", lambda x, y: pt(x, y, "middle"), S)
    draw_atlas_text(bg, "text", 44, 383.6, 438, "center", (148, 163, 184), "RPM", lambda x, y: pt(x, y, "middle"), S)
    draw_atlas_text(bg, "times", 72, 383.6, 449, "center", (241, 245, 249), "10832", lambda x, y: pt(x, y, "middle"), S)

    bg.convert("RGB").save(out_path)


def render_states_sheet(out_path):
    """Render 3x2 grid showing all 6 ERS states + clean unlit vs active S MODE!"""
    CW, CH = 460, 210
    sheet = Image.new("RGBA", (CW * 2, CH * 3), (38, 44, 54, 255))
    S = 1.45
    states = [
        ("0: DEPLOYING (S MODE OFF)", 0.57, None, (250, 204, 21), (253, 224, 71), (254, 240, 138), "pod_deploying.png", False, "143", "3", False, True),
        ("1: HARVESTING (COUNTDOWNS)", 0.75, None, (200, 245, 38), (253, 224, 71), (254, 240, 138), "pod_harvesting.png", False, "100", "2", True, True),
        ("2: BOOST ACTIVE (YELLOW CORE)", 0.42, "pod_left_yellow.png", (254, 240, 138), (11, 18, 32), (11, 18, 32), "pod_boost_active.png", True, "318", "8", False, False),
        ("3: OVERTAKE MODE (CYAN ARC)", 0.37, None, (34, 211, 238), (103, 232, 249), (56, 234, 255), "pod_overtake_mode.png", False, "193", "5", False, True),
        ("4: OVERTAKE BOOST (CYAN CORE + S MODE)", 0.31, "pod_left_cyan.png", (165, 243, 252), (11, 18, 32), (11, 18, 32), "pod_overtake_boost.png", True, "326", "8", False, False),
        ("5: BATTERY DEPLETED (RED 0%)", 0.0, None, (239, 68, 68), (255, 77, 77), (255, 59, 59), "pod_batt_depleted.png", True, "302", "8", False, False),
    ]
    for idx, (title, batt, glow_png, arc_col, lbl_col, val_col, strip_png, smode_on, spd, gear, show_ovtk, show_sm_ban) in enumerate(states):
        col_i, row_i = idx % 2, idx // 2
        cell = Image.new("RGBA", (CW, CH), (44, 52, 64, 255))
        ox = CW / 2.0 - 320 * S
        oy = 28 - 358 * S
        def ptc(x, y): return (ox + x * S, oy + y * S)
        def ppng(name, x, y, w, h):
            im = Image.open(os.path.join(HUD_DIR, name)).convert("RGBA").resize((int(round(w * S)), int(round(h * S))), Image.LANCZOS)
            px, py = ptc(x, y)
            cell.alpha_composite(im, (int(round(px)), int(round(py))))
        ppng("f1_twinpod_base.png", 182, 358, 276, 120)
        if smode_on:
            ppng("pod_smode_glow.png", 182, 358, 276, 120)
        if show_ovtk:
            ppng("pod_ovtk_banner.png", 187, 363, 88, 20)
            draw_atlas_text(cell, "text", 56, 231, 375.5, "center", (244, 248, 255), "OVERTAKE 21M", ptc, S)
        if (not smode_on) and show_sm_ban:
            ppng("pod_smode_banner.png", 340, 363, 88, 20)
            draw_atlas_text(cell, "text", 56, 384, 375.5, "center", (244, 248, 255), "198M S MODE", ptc, S)
        if glow_png:
            ppng(glow_png, 195, 390, 72, 72)
        ppng(strip_png, 264, 446.5, 88, 11.5)
        cd = ImageDraw.Draw(cell)
        lcx, lcy = ptc(230.8, 426.4)
        lr = int(round(34.4 * S))
        if batt > 0:
            cd.arc([lcx - lr, lcy - lr, lcx + lr, lcy + lr], start=130, end=130 + int(280 * batt), fill=arc_col + (255,), width=6)
        draw_atlas_text(cell, "text", 64, 230.8, 417, "center", lbl_col, "BATT", ptc, S)
        draw_atlas_text(cell, "digits", 76, 230.8, 434, "center", val_col, f"{int(round(batt * 100))}%", ptc, S)
        draw_atlas_text(cell, "big_digits", 104, 307.8, 442, "center", (255, 255, 255), gear, ptc, S)
        draw_atlas_text(cell, "digits", 86, 383.6, 428, "center", (255, 255, 255), spd, ptc, S)
        # Label cell header
        f = ImageFont.truetype(FONT_JURA_BOLD, 16)
        cd.text((12, 6), title, font=f, fill=(220, 232, 248, 255))
        sheet.paste(cell, (col_i * CW, row_i * CH))
    sheet.convert("RGB").save(out_path)


preview_path = os.path.join(WORK_DIR, "preview_v22.png")
states_path = os.path.join(WORK_DIR, "preview_v22_states.png")
render_preview(preview_path)
render_states_sheet(states_path)
print("Previews rendered:", preview_path, states_path)

zip_path = os.path.join(WORK_DIR, "F1_TV_Broadcast_HUD_Decol_v2.2.zip")
with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
    for root, _, files in os.walk(BASE):
        for fn in sorted(files):
            full = os.path.join(root, fn)
            rel = os.path.relpath(full, WORK_DIR)
            zf.write(full, rel)
print(f"Packed {zip_path} ({os.path.getsize(zip_path)} bytes)")
