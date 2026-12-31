#!/usr/bin/env python3
"""
Build GT7_Dark_UI_Decol_v1.0.zip — In-Game GT7 Dark Edition UI Texture Mod
for Gran Turismo 4 Spec II v1.10 (GT4-SpecII-Revisited-Offline / GT4 D-Spec 7).

All native texture replacements follow GT4R's exact crop_picture() rule:
  - Canvas size = (fw * scale, fh * scale) matching the Tex1 full power-of-two tex0 size
  - Visible artwork placed at (rx * scale, ry * scale, rw * scale, rh * scale)
  - 4px edge-clamp extrusion along right/bottom region borders to prevent bilinear seams
  - Filenames end with `-<16-hex native_key>.png` inside `textures/`
"""

import argparse
import json
import math
import os
import zipfile
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageOps


def place_in_tex0_canvas(art: Image.Image, fw: int, fh: int, rx: int, ry: int, rw: int, rh: int, scale: int, pad_edges: bool = True) -> Image.Image:
    """Place cropped HD art (rw*scale x rh*scale) into full (fw*scale x fh*scale) Tex0 canvas."""
    art_rgba = art.convert("RGBA")
    tw, th = rw * scale, rh * scale
    if art_rgba.size != (tw, th):
        art_rgba = art_rgba.resize((tw, th), Image.Resampling.LANCZOS)
    cw, ch = fw * scale, fh * scale
    canvas = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    ox, oy = rx * scale, ry * scale
    canvas.paste(art_rgba, (ox, oy))
    if pad_edges:
        # Clamp edge pixels 4px past right & bottom borders so linear sampling never bleeds black/alpha
        right_x = ox + tw
        bot_y = oy + th
        if right_x < cw:
            strip = art_rgba.crop((tw - 1, 0, tw, th))
            for k in range(min(4, cw - right_x)):
                canvas.paste(strip, (right_x + k, oy))
        if bot_y < ch:
            strip = canvas.crop((ox, bot_y - 1, min(cw, right_x + 4), bot_y))
            for k in range(min(4, ch - bot_y)):
                canvas.paste(strip, (ox, bot_y + k))
    return canvas


def make_white_logo_from_disc(src_png: str, scale: int = 2, keep_ribbon_white: bool = True) -> Image.Image:
    """Convert GT4's dark-ink title logo into a crisp luminous GT7 pure-white emblem."""
    raw = Image.open(src_png).convert("RGBA")
    w, h = raw.width * scale, raw.height * scale
    up = raw.resize((w, h), Image.Resampling.LANCZOS)
    px = up.load()
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    opx = out.load()

    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            if a < 16:
                continue
            is_color = (abs(r - b) > 42) or (r > 130 and g < 82) or (b > 130 and r < 82)
            if is_color and y < int(h * 0.64):
                if keep_ribbon_white:
                    opx[x, y] = (248, 250, 255, min(255, int(a * 1.12)))
                else:
                    opx[x, y] = (r, g, b, min(255, int(a * 1.12)))
            else:
                lum = 0.299 * r + 0.587 * g + 0.114 * b
                # GT4's dark text has a pale grey glow around it; extract the crisp ink core!
                if lum < 152:
                    ink = int(min(255, (152 - lum) * 2.55))
                    opx[x, y] = (246, 249, 255, min(a, ink))

    # Subtle dark drop shadow for crisp readability over the cobalt/crimson studio cars
    sh = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    sh.paste((0, 0, 0, 175), (0, max(2, scale * 2)), out.split()[3])
    sh = sh.filter(ImageFilter.GaussianBlur(max(2, scale * 2)))
    sh.alpha_composite(out)
    return sh


def make_small_white_gt4_logo(src_png: str, scale: int = 2) -> Image.Image:
    """GT4_logo.png already has white lettering + blue/red top bars; upscale cleanly and whiten top bars."""
    raw = Image.open(src_png).convert("RGBA")
    w, h = raw.width * scale, raw.height * scale
    up = raw.resize((w, h), Image.Resampling.LANCZOS)
    px = up.load()
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    opx = out.load()
    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            if a < 16:
                continue
            is_color = (abs(r - b) > 45)
            if is_color:
                opx[x, y] = (246, 249, 255, a)
            else:
                opx[x, y] = (min(255, int(r * 1.05)), min(255, int(g * 1.05)), min(255, int(b * 1.05)), a)
    return out


def make_arrow(up: bool, w: int, h: int, scale: int = 4) -> Image.Image:
    """Render 4x oversampled razor-sharp minimalist GT7 chevron arrow."""
    W, H = w * scale, h * scale
    OS = 4
    img = Image.new("RGBA", (W * OS, H * OS), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    cx = (W * OS) // 2
    if up:
        pts = [(cx - int(W * OS * 0.28), int(H * OS * 0.74)), (cx, int(H * OS * 0.24)), (cx + int(W * OS * 0.28), int(H * OS * 0.74))]
    else:
        pts = [(cx - int(W * OS * 0.28), int(H * OS * 0.26)), (cx, int(H * OS * 0.76)), (cx + int(W * OS * 0.28), int(H * OS * 0.26))]
    d.line(pts, fill=(242, 246, 252, 240), width=max(8, int(H * OS * 0.13)), joint="curve")
    return img.resize((W, H), Image.Resampling.LANCZOS)


def build_title_backdrop(src_art: str) -> Image.Image:
    """1920x1080 GT7-style dual-tone cobalt-blue & crimson-red GT3 studio backdrop."""
    bg = Image.open(src_art).convert("RGBA")
    bg = ImageOps.fit(bg, (1920, 1080), Image.Resampling.LANCZOS)
    # Soft central radial darkness behind logo + bottom gradient behind menu scroll list
    halo = Image.new("RGBA", (1920, 1080), (0, 0, 0, 0))
    hd = ImageDraw.Draw(halo)
    hd.ellipse([460, 80, 1460, 760], fill=(4, 6, 12, 105))
    halo = halo.filter(ImageFilter.GaussianBlur(75))
    bg.alpha_composite(halo)

    vig = Image.new("RGBA", (1920, 1080), (0, 0, 0, 0))
    vd = ImageDraw.Draw(vig)
    for y in range(620, 1080):
        a = int(min(215, (y - 620) * 0.52))
        vd.line([(0, y), (1920, y)], fill=(5, 7, 11, a))
    # Subtle top vignette so v1.10 and SELECT D-Spec 7 stay crisp
    for y in range(0, 160):
        a = int((160 - y) * 0.65)
        vd.line([(0, y), (1920, y)], fill=(5, 7, 11, a))
    bg.alpha_composite(vig)
    return bg.convert("RGB")


def build_world_map_hd(src_map: str, landmarks: list) -> Image.Image:
    """Build 2880x2160 (2x HD of 1440x1080) GT7 Midnight Resort World Map with subtle plaza lights at all 39 landmarks."""
    W, H = 2880, 2160
    base = Image.open(src_map).convert("RGBA")
    base = ImageOps.fit(base, (W, H), Image.Resampling.LANCZOS)
    # Slightly lift shadow clarity & contrast so mobile OLED renders crisp architectural depth
    base = ImageEnhance.Contrast(base).enhance(1.06)
    base = ImageEnhance.Brightness(base).enhance(1.04)

    # Subtle architectural night uplight plaza rings precisely under GT4's 39 3D landmark positions!
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    ring_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    rd = ImageDraw.Draw(ring_layer)

    for name, lx, ly, lw, lh in landmarks:
        cx = int((lx + lw * 0.5) * 2)
        cy = int((ly + lh * 0.45) * 2)
        # Category-coded refined subtle architectural lighting (warm amber / cool steel / emerald / crimson)
        if name == "Home":
            col, rad = (255, 205, 115), 110
        elif "Dealer" in name:
            col, rad = (135, 185, 245), 76
        elif "Race" in name or "Hall" in name or name in ("Endurance", "Rally", "Mission", "EventGen"):
            col, rad = (235, 165, 105), 96
        elif name in ("RealCircuit", "RoadTrack", "CityCourse", "DirtAndSnow", "DrivingPark"):
            col, rad = (125, 215, 175), 92
        else:
            col, rad = (175, 200, 235), 82

        # Soft ground uplight pool
        gd.ellipse([cx - rad, cy - int(rad * 0.65), cx + rad, cy + int(rad * 0.65)], fill=(col[0], col[1], col[2], 32))
        gd.ellipse([cx - int(rad * 0.55), cy - int(rad * 0.36), cx + int(rad * 0.55), cy + int(rad * 0.36)], fill=(col[0], col[1], col[2], 58))
        # Subtle recessed architectural stone plinth circle
        pr = int(rad * 0.58)
        rd.ellipse([cx - pr, cy - int(pr * 0.62), cx + pr, cy + int(pr * 0.62)], fill=(8, 11, 16, 115), outline=(col[0], col[1], col[2], 95), width=2)

    glow = glow.filter(ImageFilter.GaussianBlur(24))
    base.alpha_composite(glow)
    base.alpha_composite(ring_layer.filter(ImageFilter.GaussianBlur(1)))

    # Subtle architectural dark vignette along very outer edges
    vig = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    vd = ImageDraw.Draw(vig)
    for k in range(80):
        a = int((80 - k) * 1.4)
        vd.rectangle([k, k, W - 1 - k, H - 1 - k], outline=(4, 6, 10, a))
    base.alpha_composite(vig)
    return base.convert("RGB")


def build_category_mask_mesh(scale: int = 2) -> Image.Image:
    """
    GT7 Dark Obsidian Dial replacing image/arcade/category/mask_mesh.png (640x438).
    Leaves the 4 corner live race video windows 100% transparent, while turning the
    white Ford GT center & crossbars into a sleek dark carbon-obsidian precision bezel.
    """
    W, H = 640 * scale, 438 * scale
    cx, cy = 318 * scale, 224 * scale
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    # Dark horizontal & vertical crossbars concealing the white Ford GT band between corner clips
    bar_h = 46 * scale
    bar_w = 18 * scale
    d.rectangle([0, cy - bar_h, W, cy + bar_h], fill=(10, 12, 18, 238))
    d.rectangle([cx - bar_w, 0, cx + bar_w, H], fill=(10, 12, 18, 232))
    # Subtle silver hairlines framing the 4 live corner video windows
    d.line([(0, cy - bar_h), (W, cy - bar_h)], fill=(255, 255, 255, 48), width=scale)
    d.line([(0, cy + bar_h), (W, cy + bar_h)], fill=(255, 255, 255, 48), width=scale)
    d.line([(cx - bar_w, 0), (cx - bar_w, H)], fill=(255, 255, 255, 36), width=scale)
    d.line([(cx + bar_w, 0), (cx + bar_w, H)], fill=(255, 255, 255, 36), width=scale)

    # Outer soft dark shadow halo around dial
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    R_out = 208 * scale
    ImageDraw.Draw(sh).ellipse([cx - R_out - 14, cy - R_out - 14, cx + R_out + 14, cy + R_out + 14], fill=(0, 0, 0, 170))
    img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(12)))

    # Main obsidian dial body
    dial = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dd = ImageDraw.Draw(dial)
    dd.ellipse([cx - R_out, cy - R_out, cx + R_out, cy + R_out], fill=(11, 14, 21, 248))
    # Subtle concentric technical rings
    dd.ellipse([cx - R_out, cy - R_out, cx + R_out, cy + R_out], outline=(255, 255, 255, 78), width=max(2, scale))
    r_mid = 186 * scale
    dd.ellipse([cx - r_mid, cy - r_mid, cx + r_mid, cy + r_mid], outline=(255, 255, 255, 28), width=scale)
    r_in = 84 * scale
    dd.ellipse([cx - r_in, cy - r_in, cx + r_in, cy + r_in], fill=(15, 19, 28, 242), outline=(255, 255, 255, 42), width=scale)

    # Precision GT7 radial tachometer ticks
    for deg in range(0, 360, 4):
        rad = math.radians(deg)
        r1 = (194 if deg % 20 == 0 else 200) * scale
        r2 = 206 * scale
        a = 105 if deg % 20 == 0 else 40
        dd.line(
            [(cx + r1 * math.cos(rad), cy + r1 * math.sin(rad)),
             (cx + r2 * math.cos(rad), cy + r2 * math.sin(rad))],
            fill=(240, 244, 252, a),
            width=scale,
        )
    img.alpha_composite(dial)
    return img


def build_quarter_arc(quadrant: int, scale: int = 2) -> Image.Image:
    """
    Sleek GT7 pure-white metallic quadrant arc for quater_0..3.png (204x204).
    GT4 multiplies each quarter by its category RGB color (red/green/amber/blue),
    so keeping pure crisp white + smooth alpha gradient gives rich glowing GT7 arcs!
    quadrant: 0=TL, 1=BL, 2=BR, 3=TR
    """
    S = 204 * scale
    # Render on 2x oversampled canvas for razor-sharp anti-aliasing
    OS = S * 2
    img = Image.new("RGBA", (OS, OS), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    # Circle center sits at the inner corner of each 204x204 tile!
    centers = {
        0: (OS, OS),     # TL tile -> center at bottom-right
        1: (OS, 0),      # BL tile -> center at top-right
        2: (0, 0),       # BR tile -> center at top-left
        3: (0, OS),      # TR tile -> center at bottom-left
    }
    angles = {
        0: (187, 263),
        1: (97, 173),
        2: (7, 83),
        3: (277, 353),
    }
    cx, cy = centers[quadrant]
    a0, a1 = angles[quadrant]

    # Outer sleek bright metallic band + soft inner luminous trail
    r_outer = int(178 * scale * 2)
    r_inner = int(156 * scale * 2)
    for r in range(r_inner - int(22 * scale * 2), r_outer + 1, 2):
        if r >= r_inner:
            alpha = 255
        else:
            t = max(0.0, (r - (r_inner - 22 * scale * 2)) / (22 * scale * 2))
            alpha = int(135 * (t ** 1.8))
        d.arc([cx - r, cy - r, cx + r, cy + r], start=a0, end=a1, fill=(255, 255, 255, alpha), width=3)

    return img.resize((S, S), Image.Resampling.LANCZOS)


def build_sweep_arc(cw: bool, scale: int = 2) -> Image.Image:
    """Crisp hairline white focus sweep arc for arc_cw.png / arc_ccw.png (204x204)."""
    S = 204 * scale
    OS = S * 2
    img = Image.new("RGBA", (OS, OS), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    cx, cy = OS, OS
    r = int(186 * scale * 2)
    # Tapered arc
    steps = 36
    for i in range(steps):
        t = i / (steps - 1)
        a_start = 190 + t * 66
        a_end = a_start + 3.0
        fade = math.sin(t * math.pi)
        al = int(240 * fade) if cw else int(190 * fade)
        d.arc([cx - r, cy - r, cx + r, cy + r], start=a_start, end=a_end, fill=(255, 255, 255, al), width=max(4, scale * 3))
    return img.resize((S, S), Image.Resampling.LANCZOS)


def build_header_bar(scale: int = 2) -> Image.Image:
    """Sleek GT7 obsidian translucent top bar for image/gtmode/common/headerbg2.png (640x54).
    Note: GT4 tints headerbg2 with RGBA(0,0,0,242), so the alpha channel controls the bar's sleekness!"""
    W, H = 640 * scale, 54 * scale
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for y in range(H):
        t = y / max(1, H - 1)
        if t < 0.86:
            a = int(232 - t * 28)
        else:
            # Smooth fade along bottom edge
            u = (t - 0.86) / 0.14
            a = int(205 * (1.0 - u) ** 1.4)
        d.line([(0, y), (W, y)], fill=(255, 255, 255, a))
    return img


def build_cr_coin(font_path: str, scale: int = 4) -> Image.Image:
    """Crisp metallic GT7 Credits coin (22x22 -> 88x88 HD). GT4 tints it gold RGBA(255,191,0,255)."""
    S = 22 * scale
    OS = S * 2
    img = Image.new("RGBA", (OS, OS), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    pad = 8
    d.ellipse([pad, pad, OS - pad, OS - pad], fill=(240, 240, 240, 255), outline=(255, 255, 255, 255), width=8)
    d.ellipse([pad + 10, pad + 10, OS - pad - 10, OS - pad - 10], fill=(215, 215, 215, 255), outline=(145, 145, 145, 255), width=4)
    try:
        f = ImageFont.truetype(font_path, int(OS * 0.46))
    except Exception:
        f = ImageFont.load_default()
    bb = d.textbbox((0, 0), "Cr", font=f)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    d.text(((OS - tw) // 2 - bb[0], (OS - th) // 2 - bb[1] - 2), "Cr", font=f, fill=(32, 32, 32, 255))
    return img.resize((S, S), Image.Resampling.LANCZOS)


def build_cursor(scale: int = 4, muted: bool = False) -> Image.Image:
    """Razor-sharp GT7 precision white-silver pointer replacing 2004 chunky yellow cursor (32x32)."""
    S = 32 * scale
    OS = S * 2
    img = Image.new("RGBA", (OS, OS), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    # Sleek symmetric arrow matching GT4's hotspot (top center tip)
    cx = OS // 2
    tip = (cx, int(OS * 0.08))
    left = (int(OS * 0.22), int(OS * 0.86))
    notch = (cx, int(OS * 0.68))
    right = (int(OS * 0.78), int(OS * 0.86))

    # Soft dark drop shadow
    sh = Image.new("RGBA", (OS, OS), (0, 0, 0, 0))
    ImageDraw.Draw(sh).polygon([(p[0] + 6, p[1] + 8) for p in (tip, right, notch, left)], fill=(0, 0, 0, 175))
    img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(7)))

    c_left = (190, 196, 206, 255) if muted else (250, 252, 255, 255)
    c_right = (140, 148, 160, 255) if muted else (202, 210, 224, 255)
    c_edge = (255, 255, 255, 220) if not muted else (220, 226, 236, 180)
    d.polygon([tip, left, notch], fill=c_left)
    d.polygon([tip, notch, right], fill=c_right)
    d.line([tip, right, notch, left, tip], fill=c_edge, width=4)
    return img.resize((S, S), Image.Resampling.LANCZOS)


def build_gameroot_card(w: int, h: int, scale: int = 2) -> Image.Image:
    """Sleek matte dark translucent GT7 glass button backing for image/arcade/game/over.png (172x116)."""
    W, H = w * scale, h * scale
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([6, 6, W - 7, H - 7], radius=12 * scale, fill=(10, 13, 20, 222), outline=(235, 242, 255, 115), width=max(2, scale))
    d.line([(20 * scale, 8), (W - 20 * scale, 8)], fill=(255, 255, 255, 48), width=scale)
    return img


def build_dark_garage(src_png: str, scale: int = 2) -> Image.Image:
    """Grade GT4 Home Garage background into moody GT7 dark architectural concrete while preserving alpha bay."""
    raw = Image.open(src_png).convert("RGBA")
    w, h = raw.width * scale, raw.height * scale
    up = raw.resize((w, h), Image.Resampling.LANCZOS)
    r, g, b, a = up.split()
    rgb = Image.merge("RGB", (r, g, b))
    # Deep cool obsidian architectural tone
    rgb = ImageEnhance.Brightness(rgb).enhance(0.42)
    rgb = ImageEnhance.Contrast(rgb).enhance(1.28)
    rgb = ImageEnhance.Color(rgb).enhance(0.55)
    # Cool slate-blue studio tint
    r2, g2, b2 = rgb.split()
    b2 = b2.point(lambda v: min(255, int(v * 1.12 + 6)))
    g2 = g2.point(lambda v: min(255, int(v * 1.02 + 2)))
    out = Image.merge("RGBA", (r2, g2, b2, a))
    return out


def build_dark_plate_from_disc(src_png: str, scale: int = 2) -> Image.Image:
    """Modernize GameRoot glass plates (plate_a..d4, grid4) into sleek obsidian smoked glass."""
    raw = Image.open(src_png).convert("RGBA")
    w, h = raw.width * scale, raw.height * scale
    up = raw.resize((w, h), Image.Resampling.LANCZOS)
    px = up.load()
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    opx = out.load()
    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            if a < 6:
                continue
            # Dark smoky slate with crisp subtle bright edge accents
            lum = int(0.299 * r + 0.587 * g + 0.114 * b)
            nr = max(8, int(lum * 0.18))
            ng = max(11, int(lum * 0.21))
            nb = max(18, int(lum * 0.29))
            na = min(235, int(a * 1.25))
            opx[x, y] = (nr, ng, nb, na)
    return out


def build_crisp_white_icon_from_disc(src_png: str, scale: int = 2) -> Image.Image:
    """Sharpen & whiten Arcade mode icons (single, timetrial, 2p, photo, multi)."""
    raw = Image.open(src_png).convert("RGBA")
    w, h = raw.width * scale, raw.height * scale
    up = raw.resize((w, h), Image.Resampling.LANCZOS)
    r, g, b, a = up.split()
    # Keep shape crisp pure white with subtle shadow
    white = Image.new("RGBA", (w, h), (244, 247, 252, 255))
    white.putalpha(a)
    sh = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    sh.paste((0, 0, 0, 140), (0, 4), a)
    sh = sh.filter(ImageFilter.GaussianBlur(3))
    sh.alpha_composite(white)
    return sh


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--menu-dump", required=True, help="Directory with dump_menu_gpb manifest.json & PNGs")
    ap.add_argument("--gtmode-tree", required=True, help="gtmode_tree.txt for exact 39 landmark coordinates")
    ap.add_argument("--title-art", required=True, help="Clean-room GT7-style dual-tone GT3 studio image")
    ap.add_argument("--worldmap-art", required=True, help="Clean-room GT7-style midnight resort aerial map")
    ap.add_argument("--font", required=True, help="Path to BarlowCondensed-SemiBold.ttf")
    ap.add_argument("--out-dir", required=True, help="Staging output folder for the mod")
    ap.add_argument("--out-zip", required=True, help="Output .zip mod archive path")
    args = ap.parse_args()

    with open(os.path.join(args.menu_dump, "manifest.json")) as f:
        manifest = json.load(f)

    # Index manifest by (container, entry)
    by_entry = {(it["container"], it["entry"]): it for it in manifest}

    # Parse 39 GT Mode landmarks from gtmode_tree.txt
    import re
    with open(args.gtmode_tree) as f:
        tree_txt = f.read()
    ox, oy = -319.0, -353.0
    landmarks = []
    for m in re.finditer(r'           Composite (\w+)\s+\[([-\d.]+) ([-\d.]+) ([-\d.]+) ([-\d.]+)\]', tree_txt):
        name = m.group(1)
        if name == "NoticeBase":
            continue
        landmarks.append((name, float(m.group(2)) - ox, float(m.group(3)) - oy, float(m.group(4)), float(m.group(5))))
    landmarks.append(("Leaderboard", 1012.0, 994.0, 88.0, 72.0))
    print(f"Loaded {len(landmarks)} GT Mode World Map landmarks.")

    tex_dir = os.path.join(args.out_dir, "textures")
    movie_dir = os.path.join(args.out_dir, "files", "mpeg", "main")
    os.makedirs(tex_dir, exist_ok=True)
    os.makedirs(movie_dir, exist_ok=True)

    written = []

    def save_replacement(container: str, entry: str, art_img: Image.Image, short_name: str, scale: int = 2, pad_edges: bool = True):
        it = by_entry[(container, entry)]
        full_canvas = place_in_tex0_canvas(
            art_img, it["fw"], it["fh"], it["rx"], it["ry"], it["rw"], it["rh"], scale=scale, pad_edges=pad_edges
        )
        fname = f"{short_name}-{it['native_key']}.png"
        out_path = os.path.join(tex_dir, fname)
        full_canvas.save(out_path, optimize=True)
        written.append((short_name, fname, art_img.size, full_canvas.size))
        print(f"  [TEX] {fname} (art {art_img.width}x{art_img.height} -> tex0 {full_canvas.width}x{full_canvas.height})")

    # ------------------------------------------------------------------
    # 1. TITLE SCREEN (TopRoot.gpb + files/mpeg/main/start_game.png)
    # ------------------------------------------------------------------
    print("\n--- 1. Title Screen ---")
    title_bg = build_title_backdrop(args.title_art)
    title_bg_path = os.path.join(movie_dir, "start_game.png")
    title_bg.save(title_bg_path, optimize=True)
    print(f"  [BG ] files/mpeg/main/start_game.png ({title_bg.width}x{title_bg.height})")

    c_top = "projects/arcade/US/TopRoot.gpb"
    for entry, short in [
        ("image/arcade/top/JP/gt.png", "title_gt_logo"),
        ("image/arcade/top/JP/gt4ol.png", "title_gt4ol_logo"),
    ]:
        src = os.path.join(args.menu_dump, by_entry[(c_top, entry)]["png"])
        save_replacement(c_top, entry, make_white_logo_from_disc(src, scale=2, keep_ribbon_white=True), short, scale=2, pad_edges=False)

    src_small = os.path.join(args.menu_dump, by_entry[(c_top, "image/arcade/top/GT4_logo.png")]["png"])
    save_replacement(c_top, "image/arcade/top/GT4_logo.png", make_small_white_gt4_logo(src_small, scale=2), "title_gt4_small", scale=2, pad_edges=False)
    save_replacement(c_top, "image/arcade/common/arrow_top.png", make_arrow(True, 30, 15, scale=4), "title_arrow_top", scale=4, pad_edges=False)
    save_replacement(c_top, "image/arcade/common/arrow_down.png", make_arrow(False, 30, 15, scale=4), "title_arrow_down", scale=4, pad_edges=False)

    # ------------------------------------------------------------------
    # 2. GRAN TURISMO MODE WORLD MAP (16 HD Tiles = 2880x2160)
    # ------------------------------------------------------------------
    print("\n--- 2. GT Mode World Map (16 HD tiles) ---")
    world_hd = build_world_map_hd(args.worldmap_art, landmarks)
    grid = [
        ["2005map1.png",  "2005map2.png",  "2005map3.png",  "2005map4.png"],
        ["2005map5.png",  "2005map6.png",  "2005map7.png",  "2005map8.png"],
        ["2005map9.png",  "2005map10.png", "2005map11.png", "2006map12.png"],
        ["2005map13.png", "2005map14.png", "2005map15.png", "2005map16.png"],
    ]
    c_map = "projects/gtmode/US/TopRoot.gpb"
    for r in range(4):
        for c in range(4):
            tile_name = grid[r][c]
            entry = f"image/gtmode/map/{tile_name}"
            crop = world_hd.crop((c * 720, r * 540, (c + 1) * 720, (r + 1) * 540))
            save_replacement(c_map, entry, crop, f"gtmode_map_r{r}c{c}", scale=2, pad_edges=True)

    # ------------------------------------------------------------------
    # 3. GT MODE HEADER, GOLD CR COIN, CURSOR, & HOME GARAGE
    # ------------------------------------------------------------------
    print("\n--- 3. GT Mode Header, Cr Coin, Cursor, & Home Garage ---")
    c_tpl = "projects/gtmode/US/Template.gpb"
    save_replacement(c_tpl, "image/gtmode/common/headerbg2.png", build_header_bar(scale=2), "gtmode_header_bar", scale=2, pad_edges=True)
    save_replacement(c_tpl, "image/gtmode/common/Cr2.png", build_cr_coin(args.font, scale=4), "gtmode_cr_coin", scale=4, pad_edges=False)

    c_cur = "projects/cursor/US/CursorRoot.gpb"
    save_replacement(c_cur, "image/cursor/cursor.png", build_cursor(scale=4, muted=False), "cursor_main", scale=4, pad_edges=False)
    save_replacement(c_cur, "image/cursor/load.png", build_cursor(scale=4, muted=True), "cursor_load", scale=4, pad_edges=False)

    c_home = "projects/gtmode/US/HomeRoot.gpb"
    for entry, short in [
        ("image/gtmode/home/garage0_1.png", "home_garage_bg0"),
        ("image/gtmode/home/garage1_1.png", "home_garage_bg1"),
    ]:
        src = os.path.join(args.menu_dump, by_entry[(c_home, entry)]["png"])
        save_replacement(c_home, entry, build_dark_garage(src, scale=2), short, scale=2, pad_edges=True)

    # ------------------------------------------------------------------
    # 4. ARCADE MODE (CategoryRoot Single Race Dial + GameRoot Plates)
    # ------------------------------------------------------------------
    print("\n--- 4. Arcade Mode (Single Race Dial & Mode Selection) ---")
    c_cat = "projects/arcade/US/CategoryRoot.gpb"
    save_replacement(c_cat, "image/arcade/category/mask_mesh.png", build_category_mask_mesh(scale=2), "arcade_cat_dial", scale=2, pad_edges=True)
    for q in range(4):
        save_replacement(c_cat, f"image/arcade/category/quater_{q}.png", build_quarter_arc(q, scale=2), f"arcade_cat_q{q}", scale=2, pad_edges=False)
    save_replacement(c_cat, "image/arcade/category/arc_cw.png", build_sweep_arc(True, scale=2), "arcade_cat_arc_cw", scale=2, pad_edges=False)
    save_replacement(c_cat, "image/arcade/category/arc_ccw.png", build_sweep_arc(False, scale=2), "arcade_cat_arc_ccw", scale=2, pad_edges=False)

    c_game = "projects/arcade/US/GameRoot.gpb"
    save_replacement(c_game, "image/arcade/game/over.png", build_gameroot_card(172, 116, scale=2), "arcade_mode_card", scale=2, pad_edges=False)
    for entry, short in [
        ("image/arcade/game/plate_a.png", "arcade_plate_a"),
        ("image/arcade/game/plate_b.png", "arcade_plate_b"),
        ("image/arcade/game/plate_c.png", "arcade_plate_c"),
        ("image/arcade/game/plate_d4.png", "arcade_plate_d4"),
        ("image/arcade/game/grid4.png", "arcade_grid4"),
    ]:
        src = os.path.join(args.menu_dump, by_entry[(c_game, entry)]["png"])
        save_replacement(c_game, entry, build_dark_plate_from_disc(src, scale=2), short, scale=2, pad_edges=False)

    for entry, short in [
        ("image/arcade/game/single.png", "arcade_icon_single"),
        ("image/arcade/game/timetrial.png", "arcade_icon_timetrial"),
        ("image/arcade/game/2p.png", "arcade_icon_2p"),
        ("image/arcade/game/photo.png", "arcade_icon_photo"),
        ("image/arcade/game/multi.png", "arcade_icon_multi"),
    ]:
        src = os.path.join(args.menu_dump, by_entry[(c_game, entry)]["png"])
        save_replacement(c_game, entry, build_crisp_white_icon_from_disc(src, scale=2), short, scale=2, pad_edges=False)

    # ------------------------------------------------------------------
    # 5. Write mod.ini & pack clean ZIP
    # ------------------------------------------------------------------
    mod_ini = """[mod]
name = GT7 Dark Edition UI (Decol v1.0)
author = Decol
version = 1.0
description = GT7-inspired dark UI overhaul for GT4 Spec II: Title Screen studio backdrop & luminous white emblem, 2880x2160 Midnight Resort GT Mode World Map (16 HD tiles), Obsidian Arcade Single Race dial, dark Garage, gold Cr. coin, and precision GT7 pointer.
"""
    with open(os.path.join(args.out_dir, "mod.ini"), "w") as f:
        f.write(mod_ini)

    os.makedirs(os.path.dirname(args.out_zip), exist_ok=True)
    with zipfile.ZipFile(args.out_zip, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for root, _, files in os.walk(args.out_dir):
            for fn in sorted(files):
                full = os.path.join(root, fn)
                rel = os.path.relpath(full, args.out_dir)
                zf.write(full, rel)

    sz = os.path.getsize(args.out_zip) / (1024 * 1024)
    print(f"\nSUCCESS! Built {args.out_zip} ({sz:.2f} MB, {len(written)} HD textures + 1 HD backdrop)")


if __name__ == "__main__":
    main()
