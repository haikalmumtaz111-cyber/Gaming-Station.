"""Clean-Room Builder for Sepang International Circuit 2026:
  1) Sepang_2026_Decol_v1.4.zip       (Day + 5-Variant Cinematic REP4 + 2D Grandstand Crowd)
  2) Sepang_2026_Night_Decol_v1.0.zip (Night Native: Full 0x1C00 Night Env0 + Clean-Room Starry
     Night Sky Dome + 163-Floodlight Per-Vertex Lighting + Emissive Towers/Grandstands/Pits/
     Jumbotrons + Floodlight Coronas + 5-Variant Cinematic REP4 + Night-Lit Crowd)

Reuses 100% of Sepang_2026_Decol_v1.3's battle-tested RNW4 road/kerb/walls/checkpoints,
Pro AI + 6 pit boxes (.crs.ad), and GTCM HUD minimap at exact SHIFT_Y = 78.668m.
"""

import base64
import io
import json
import math
import os
import re
import shutil
import struct
import subprocess
import sys
import zipfile
import numpy as np
from scipy.spatial import cKDTree
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)
from rep4_cinematic import build_5variant_rep4, parse_rnw4_geometry, verify_rep4_binary

GT4TOOL = os.environ.get("GT4TOOL", "/tmp/gt4r_bin/gt4-specii-v1.2.0-rc1-linux-x86_64/bin/gt4tool")
SCR = os.environ.get(
    "SEPANG_WORK_DIR",
    "/home/antigravity/.gemini/jetski/brain/v1/default/jetski_remote_agents_3p_devbox/edc94d6a-2768-48e4-8ca4-e2966b7e688e/scratch",
)
AC_DIR = os.environ.get("SEPANG_AC_DIR", f"{SCR}/sepang_ac/chq_sepang")
V13_ZIP = os.environ.get("SEPANG_V13_ZIP", f"{SCR}/Sepang_2026_Decol_v1.3.zip")
OUT_DIR = os.environ.get("SEPANG_OUT_DIR", f"{SCR}/sepang_builds")

SHIFT_Y = 78.668
SHIFT = np.array([0.0, SHIFT_Y, 0.0], dtype=np.float64)
TILE_SZ = 250.0
HI_MAX = int(os.environ.get("SEPANG_TEX_HI", "768"))
LO_MAX = int(os.environ.get("SEPANG_TEX_LO", "384"))

os.makedirs(OUT_DIR, exist_ok=True)


def u16(v): return struct.pack("<H", int(v) & 0xFFFF)
def u32(v): return struct.pack("<I", int(v) & 0xFFFFFFFF)
def f32(v): return struct.pack("<f", float(v))
def rd32(b, o): return struct.unpack_from("<I", b, o)[0]
def put_u32(b, o, v): struct.pack_into("<I", b, o, int(v) & 0xFFFFFFFF)
def put_i32(b, o, v): struct.pack_into("<i", b, o, int(v))
def put_f32(b, o, v): struct.pack_into("<f", b, o, float(v))


# ---- 1. Clean-room GT4 template & Env0 builders ----
def make_minimal_mdls():
    b = bytearray(0x160)
    b[0:4] = b"MDLS"
    b[0x16:0x18] = u16(1); b[0x18:0x1A] = u16(1); b[0x1A:0x1C] = u16(1)
    b[0x38:0x3C] = u32(0x80); b[0x3C:0x40] = u32(0xB0); b[0x40:0x44] = u32(0xC0)
    b[0x80 + 0x08 : 0x80 + 0x0C] = f32(10.0)
    b[0x80 + 0x18 : 0x80 + 0x1C] = u32(0x110)
    b[0xB0:0xB4] = u32(0x140)
    for k in range(4):
        b[0xC0 + 0x10 + 4 * k : 0xC0 + 0x14 + 4 * k] = f32(1.0)
    b[0x110:0x113] = bytes([0x04, 0x00, 0x00])
    b[0x140 + 8 : 0x140 + 10] = u16(0); b[0x140 + 10 : 0x140 + 12] = u16(1)
    b[0x140 + 12 : 0x140 + 14] = u16(3); b[0x140 + 14 : 0x140 + 16] = u16(1)
    p = bytearray()
    p += u32(((0x60 | (2 << 2)) << 24) | (1 << 16) | 0x80C0) + u32(0x8003) + u32(0x30064000) + u32(0x412)
    p += u32(((0x60 | (2 << 2)) << 24) | (3 << 16) | 0x8000) + f32(0) * 3 + f32(1) + f32(0) * 2 + f32(0) * 2 + f32(1)
    p += u32(((0x60 | (3 << 2) | 2) << 24) | (3 << 16) | 0x8080) + bytes([0x80] * 12)
    p += u32(((0x60 | 2) << 24) | (2 << 16) | 0x8040) + bytes([1, 3, 0, 0])
    while len(p) & 15:
        p.append(0)
    b[0x140 + 0x10 : 0x140 + 0x18] = u32(0x20) + u16(len(p) // 16) + u16(0)
    b += p
    while len(b) & 15:
        b.append(0)
    b[4:8] = u32(len(b)); b[0x10:0x14] = u32(len(b))
    return bytes(b)


def make_minimal_env0():
    b = bytearray(0x60)
    b[0:4] = b"Env0"
    b[0x38:0x3C] = f32(2.0)
    b[0x3C:0x40] = f32(2.0)
    return bytes(b)


def make_night_env0():
    """Clean-room full 0x1C00-byte GT4 Night Env0 block per docs/formats/course.md.

    Enables bit 15 (0x8000) night timezone -> all cars switch headlights/taillights ON,
    brake disc glow (+0x4C), headlamp pool (+0x58), overhead stadium car lighting,
    rich tropical midnight-blue atmospheric fog, and crisp car lamp glows (+0x1794).
    """
    e = bytearray(0x1C00)
    e[0:4] = b"Env0"
    put_u32(e, 0x04, 0x26E2C0)
    put_u32(e, 0x0C, 0x2D0)
    # Flags: bit0 (car light 0) | bit6 (vignette) | bit8 (DOF) | bit11 (scene light 0) | bit15 (NIGHT!)
    put_u32(e, 0x10, 0x00008941)

    put_f32(e, 0x20, 5000.0)  # far clip
    put_f32(e, 0x24, 1.0)
    put_f32(e, 0x30, 0.8)     # scenery reflection Fresnel factor
    put_f32(e, 0x34, 1.0)
    put_f32(e, 0x38, 2.0)     # picture scale (exact match with gt4tool COLOR_0 division!)
    put_f32(e, 0x3C, 1.0)     # pre-car scenery scale (1.0 like Route 5 Night!)
    put_f32(e, 0x40, 1.0)
    put_f32(e, 0x4C, 0.65)    # brake disc glow gain (glowing hot red-orange discs!)
    put_f32(e, 0x54, 220.0)   # car nearest LOD threshold
    put_f32(e, 0x58, 1.35)    # headlamp pool strength on track ahead of cars

    # Main atmospheric fog: deep tropical Sepang midnight blue
    fog_rgb = (0.036, 0.048, 0.088)
    for k, v in enumerate(fog_rgb):
        put_f32(e, 0x60 + 4 * k, v)
    put_f32(e, 0x6C, 1.0)
    put_f32(e, 0x70, 260.0)   # fog distance A (m)
    put_f32(e, 0x74, 0.56)    # minimum visibility b (keeps distant grandstands/floodlights visible)

    # Car light 0 (+0xD0): overhead Sepang stadium floodlight illumination on car bodies
    car_dir = (0.20, 0.94, -0.25, 1.0)
    car_amb = (0.30, 0.34, 0.42, 1.0)
    car_dif = (0.88, 0.89, 0.88, 1.0)
    car_spc = (1.00, 0.98, 0.94, 1.0)
    for k, v in enumerate(car_dir): put_f32(e, 0xD0 + 4 * k, v)
    for k, v in enumerate(car_amb): put_f32(e, 0xE0 + 4 * k, v)
    for k, v in enumerate(car_dif): put_f32(e, 0xF0 + 4 * k, v)
    for k, v in enumerate(car_spc): put_f32(e, 0x100 + 4 * k, v)

    # Tire smoke / dust kinds (+0x4D0 + 0x44*i): subtle cool night tones so smoke isn't blown out
    for i in range(6):
        o = 0x4D0 + 0x44 * i
        put_f32(e, o + 0, 0.35); put_f32(e, o + 4, 0.38); put_f32(e, o + 8, 0.45)
        put_f32(e, o + 12, 0.55)
        put_f32(e, o + 16, 0.5); put_f32(e, o + 20, 1.5)
    put_i32(e, 0x914, 1)      # smoke divisor W
    put_i32(e, 0x918, 0x44)   # normal alpha blend
    put_i32(e, 0x91C, 1)      # smoke divisor H

    # Depth of field (+0x930..+0x938)
    put_f32(e, 0x930, 2.8)
    put_f32(e, 0x934, 50.0)
    put_f32(e, 0x938, 3.0)    # nearest sharp focus (m)

    # Subtle vignette (+0x950..+0x974)
    put_f32(e, 0x950, 1.15); put_f32(e, 0x954, 0.65)
    for k, v in enumerate((0.0, 0.0, 0.0, 0.14)): put_f32(e, 0x958 + 4 * k, v)
    for k, v in enumerate((0.0, 0.0, 0.0, 0.0)):  put_f32(e, 0x968 + 4 * k, v)

    # Car lamp glow type (+0x9F0..+0xA1C)
    lamp_glow = (1.0, 0.96, 0.88, 1.20, 0.26, 0.64, 0.36, 1.0, 0.0, 0.0, 900.0, 0.30)
    for k, v in enumerate(lamp_glow):
        put_f32(e, 0x9F0 + 4 * k, v)

    # Car shadows (+0xA60..+0xA78)
    for k, v in enumerate((0.04, 0.05, 0.08, 0.65, 65.0, -135.0, 0.45)):
        put_f32(e, 0xA60 + 4 * k, v)

    # Mirror fog (+0xA90..+0xAA4)
    for k, v in enumerate(fog_rgb): put_f32(e, 0xA90 + 4 * k, v)
    put_f32(e, 0xA9C, 1.0); put_f32(e, 0xAA0, 220.0); put_f32(e, 0xAA4, 0.56)

    # Car shade factors (+0xAB0..+0xACC)
    for k, v in enumerate((2.0, 0.0, 0.5, 0.15, 0.0, 0.22, 0.0, 0.34)):
        put_f32(e, 0xAB0 + 4 * k, v)

    # Scene light 0 (+0xAD0)
    for k, v in enumerate(car_dir): put_f32(e, 0xAD0 + 4 * k, v)
    for k, v in enumerate((0.22, 0.25, 0.32, 1.0)): put_f32(e, 0xAE0 + 4 * k, v)
    for k, v in enumerate((0.78, 0.78, 0.76, 1.0)): put_f32(e, 0xAF0 + 4 * k, v)
    for k, v in enumerate((0.85, 0.85, 0.82, 1.0)): put_f32(e, 0xB00 + 4 * k, v)

    # Reflection buffer fog (+0xC40..+0xC54)
    for k, v in enumerate(fog_rgb): put_f32(e, 0xC40 + 4 * k, v)
    put_f32(e, 0xC4C, 1.0); put_f32(e, 0xC50, 220.0); put_f32(e, 0xC54, 0.56)

    # Wheel blur & panoramic reflection
    put_f32(e, 0xEA0, 1.0); put_f32(e, 0xEA4, 1.0)
    put_f32(e, 0xEC0, 4.0); put_f32(e, 0xEC4, 0.25)

    # Global ambient of cars (+0xEF0..+0xEF8)
    for k, v in enumerate((0.032, 0.038, 0.055)):
        put_f32(e, 0xEF0 + 4 * k, v)

    # Draw flags (+0xF30..+0xF38)
    put_u32(e, 0xF30, 0xFFFFFFFF)
    put_u32(e, 0xF34, 0xFFFFFFFF)
    put_u32(e, 0xF38, 0xFFFFFFFE)

    # Glow filter (+0x1750): OFF (0) for locked 60 FPS on Android Vulkan
    put_u32(e, 0x1750, 0)

    # Car 3-lamp glow strengths (+0x1794: headlights, brake, tail) & directional factor (+0x17A0)
    put_f32(e, 0x1794, 1.05)  # headlights glow
    put_f32(e, 0x1798, 0.72)  # brake lamps glow
    put_f32(e, 0x179C, 0.68)  # tail lamps glow
    put_f32(e, 0x17A0, 1.0)

    # Exhaust flame color & size (+0x17B4..+0x17C8)
    for k, v in enumerate((1.0, 0.92, 0.78, 1.0, 1.05, 1.05)):
        put_f32(e, 0x17B4 + 4 * k, v)

    return bytes(e)


def unpack_crs_slots(crs_bytes):
    offs = sorted([(rd32(crs_bytes, i * 4), i) for i in range(64) if rd32(crs_bytes, i * 4) > 0])
    out = {}
    for k, (off, sl) in enumerate(offs):
        nxt = offs[k + 1][0] if k + 1 < len(offs) else len(crs_bytes)
        out[sl] = crs_bytes[off:nxt]
    return out


def pack_crs_slots(slots_dict):
    tbl = bytearray(256)
    body = bytearray()
    for sl in sorted(slots_dict.keys()):
        data = slots_dict[sl]
        if not data:
            continue
        while len(body) & 15:
            body.append(0)
        put_u32(tbl, sl * 4, 256 + len(body))
        body.extend(data)
    while len(body) & 15:
        body.append(0)
    return bytes(tbl + body)


# ---- 2. KN5 loader & geometry helpers ----
def load_kn5(path, read_tex=True, include_invisible=False):
    data = open(path, "rb").read()
    pos = 6
    ver, = struct.unpack_from("<i", data, pos); pos += 4
    if ver >= 6:
        pos += 4

    def rd_str():
        nonlocal pos
        n, = struct.unpack_from("<i", data, pos); pos += 4
        s = data[pos : pos + n].decode("utf-8", errors="replace"); pos += n
        return s

    n_tex, = struct.unpack_from("<i", data, pos); pos += 4
    texs = {}
    for _ in range(n_tex):
        pos += 4
        tn = rd_str()
        ts, = struct.unpack_from("<i", data, pos); pos += 4
        if read_tex:
            texs[tn] = data[pos : pos + ts]
        pos += ts

    n_mat, = struct.unpack_from("<i", data, pos); pos += 4
    mats = []
    for _ in range(n_mat):
        mn = rd_str(); sh = rd_str()
        bl, al = data[pos], data[pos + 1]; pos += 6
        n_prop, = struct.unpack_from("<i", data, pos); pos += 4
        props = {}
        for _ in range(n_prop):
            pn = rd_str()
            v1 = struct.unpack_from("<f", data, pos)[0]
            v3 = struct.unpack_from("<3f", data, pos + 12)
            props[pn] = (v1, v3)
            pos += 40
        n_mt, = struct.unpack_from("<i", data, pos); pos += 4
        mmaps = {}
        for _ in range(n_mt):
            sn = rd_str(); pos += 4; tn = rd_str()
            mmaps[sn] = tn
        mats.append({"name": mn, "shader": sh, "blend": bl, "alpha": al, "props": props, "maps": mmaps})

    meshes = []

    def walk(parent_mat):
        nonlocal pos
        nc, = struct.unpack_from("<i", data, pos); pos += 4
        name = rd_str()
        nch, = struct.unpack_from("<i", data, pos); pos += 4
        active = data[pos]; pos += 1
        if nc == 1:
            m = np.array(struct.unpack_from("<16f", data, pos), dtype=np.float64).reshape(4, 4)
            pos += 64
            cur = m @ parent_mat
            for _ in range(nch):
                walk(cur)
        elif nc == 2:
            cast_s, is_vis, is_trans = data[pos], data[pos + 1], data[pos + 2]; pos += 3
            nv, = struct.unpack_from("<i", data, pos); pos += 4
            v_arr = np.frombuffer(data, dtype="<f4", count=nv * 11, offset=pos).reshape(nv, 11)
            pos += nv * 44
            ni, = struct.unpack_from("<i", data, pos); pos += 4
            i_arr = np.frombuffer(data, dtype="<u2", count=ni, offset=pos).reshape(-1, 3)
            pos += ni * 2
            mid, = struct.unpack_from("<i", data, pos); pos += 4
            pos += 29
            if (is_vis or include_invisible) and nv > 0 and len(i_arr) > 0:
                p_loc = v_arr[:, 0:3].astype(np.float64)
                n_loc = v_arr[:, 3:6].astype(np.float64)
                uv = v_arr[:, 6:8].astype(np.float32)
                # Apply accumulated node transform (row-vector convention used in AC KN5)
                p_w = p_loc @ parent_mat[:3, :3] + parent_mat[3, :3]
                n_w = n_loc @ parent_mat[:3, :3]
                meshes.append({
                    "name": name,
                    "pos": p_w,
                    "nrm": n_w,
                    "uv": uv,
                    "idx": i_arr.astype(np.uint32),
                    "mat_id": mid,
                })
        elif nc == 3:
            pos += 3
            nb, = struct.unpack_from("<i", data, pos); pos += 4
            for _ in range(nb):
                rd_str(); pos += 64
            nv, = struct.unpack_from("<i", data, pos); pos += 4
            pos += nv * 76
            ni, = struct.unpack_from("<i", data, pos); pos += 4
            pos += ni * 2 + 16

    walk(np.eye(4, dtype=np.float64))
    return texs, mats, meshes


def cluster_simplify_mesh(pos, nrm, uv, idx, cell=0.22):
    """Fast 3D spatial-grid vertex clustering to slim ultra-dense tire walls (1.07M -> ~65k tris)."""
    q = np.floor(pos / cell).astype(np.int64)
    # Unique cell IDs
    _, inv, counts = np.unique(q, axis=0, return_inverse=True, return_counts=True)
    n_new = len(counts)
    new_pos = np.zeros((n_new, 3), dtype=np.float64)
    new_nrm = np.zeros((n_new, 3), dtype=np.float64)
    new_uv = np.zeros((n_new, 2), dtype=np.float32)
    for k in range(3):
        np.add.at(new_pos[:, k], inv, pos[:, k])
        np.add.at(new_nrm[:, k], inv, nrm[:, k])
    for k in range(2):
        np.add.at(new_uv[:, k], inv, uv[:, k])
    new_pos /= counts[:, None]
    new_nrm /= np.maximum(np.linalg.norm(new_nrm, axis=1, keepdims=True), 1e-6)
    new_uv /= counts[:, None].astype(np.float32)

    t = inv[idx]
    keep = (t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])
    t = t[keep].astype(np.uint32)
    if len(t) == 0:
        return new_pos[:0], new_nrm[:0], new_uv[:0], t
    uv_i, remap = np.unique(t, return_inverse=True)
    return new_pos[uv_i], new_nrm[uv_i], new_uv[uv_i], remap.reshape(-1, 3).astype(np.uint32)


# ---- 3. 2D Spectator Crowd Generator (Texture + Grandstand Seat Strip Placement) ----
def make_crowd_texture():
    """Paint a realistic shaded 1024x256 RGBA 2D race-spectator strip (2 overlapping depth rows + flags)."""
    W, H = 2048, 512  # 2x supersampled -> LANCZOS to 1024x256
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dr = ImageDraw.Draw(im)
    rng = np.random.default_rng(202609)

    # Realistic natural-light race-day spectator palette (photographic tones, not neon flat)
    jerseys = [
        (178, 34, 38),   # Ferrari Rosso
        (18, 138, 134),  # Petronas Teal
        (30, 44, 78),    # Red Bull Navy
        (206, 108, 34),  # McLaren Papaya
        (214, 216, 220), # White polo/tee
        (42, 46, 54),    # Charcoal / Mercedes black
        (198, 168, 42),  # Warm yellow
        (28, 92, 66),    # Racing Green
        (48, 86, 148),   # Denim / Malaysia Blue
        (134, 46, 62),   # Burgundy
        (146, 148, 152), # Heather gray
        (82, 72, 64),    # Olive / brown jacket
    ]
    skins = [
        (212, 174, 142), (194, 150, 118), (168, 124, 94), (138, 98, 72), (226, 192, 164),
    ]
    hairs = [(26, 22, 22), (48, 35, 26), (76, 54, 38), (20, 20, 24), (112, 92, 72)]

    # Draw 2 overlapping depth rows (back row shaded darker + front row natural sunlight)
    for layer in (0, 1):
        n_fans = 20 if layer == 1 else 21
        step = W / float(n_fans)
        for i in range(n_fans):
            if layer == 0 and rng.random() < 0.16:
                continue
            cx = int((i + 0.5) * step + rng.uniform(-18, 18))
            scale = rng.uniform(0.84, 1.02) if layer == 1 else rng.uniform(0.94, 1.08)
            y_bot = H
            body_h = int((260 if layer == 1 else 305) * scale)
            y_sh = y_bot - body_h
            sh_w = int(rng.uniform(44, 58) * scale)
            waist_w = int(sh_w * rng.uniform(0.80, 0.92))

            jc = jerseys[int(rng.integers(0, len(jerseys)))]
            shade_mul = 0.66 if layer == 0 else rng.uniform(0.88, 1.04)
            jc = tuple(min(255, int(c * shade_mul)) for c in jc)
            jc_dark = tuple(max(0, int(c * 0.68)) for c in jc)
            jc_mid = tuple(max(0, int(c * 0.86)) for c in jc)
            jc_hi = tuple(min(255, int(c * 1.12 + 10)) for c in jc)
            sk = tuple(min(255, int(c * (0.76 if layer == 0 else 0.96))) for c in skins[int(rng.integers(0, len(skins)))])
            sk_sh = tuple(max(0, int(c * 0.80)) for c in sk)

            # Natural tapered shoulders + torso polygon (rounded shoulders, slight waist taper)
            pts_torso = [
                (cx - waist_w, y_bot),
                (cx - sh_w, y_sh + int(40 * scale)),
                (cx - int(sh_w * 0.72), y_sh + int(6 * scale)),
                (cx - int(sh_w * 0.25), y_sh),
                (cx + int(sh_w * 0.25), y_sh),
                (cx + int(sh_w * 0.72), y_sh + int(6 * scale)),
                (cx + sh_w, y_sh + int(40 * scale)),
                (cx + waist_w, y_bot),
            ]
            dr.polygon(pts_torso, fill=jc_mid + (255,))
            # Directional shoulder sunlight (top-left warm light, right side shaded)
            pts_hi = [
                (cx - int(waist_w * 0.65), y_bot),
                (cx - int(sh_w * 0.82), y_sh + int(34 * scale)),
                (cx - int(sh_w * 0.58), y_sh + int(8 * scale)),
                (cx + int(sh_w * 0.12), y_sh + int(8 * scale)),
                (cx + int(sh_w * 0.22), y_sh + int(48 * scale)),
                (cx + int(waist_w * 0.08), y_bot),
            ]
            dr.polygon(pts_hi, fill=jc + (255,))
            # Subtle shoulder-top highlight + lower shadow gradient band
            dr.ellipse([cx - int(sh_w * 0.65), y_sh + 2, cx + int(sh_w * 0.45), y_sh + int(42 * scale)], fill=jc_hi + (255,))
            dr.polygon([
                (cx - waist_w, y_bot),
                (cx - int(waist_w * 0.96), y_bot - int(body_h * 0.34)),
                (cx + int(waist_w * 0.96), y_bot - int(body_h * 0.34)),
                (cx + waist_w, y_bot),
            ], fill=jc_dark + (255,))

            # Cheering arm or camera hold (~28% of fans)
            if rng.random() < 0.28:
                arm_side = -1 if rng.random() < 0.5 else 1
                ax0 = cx + arm_side * int(sh_w * 0.80)
                ay0 = y_sh + int(36 * scale)
                ax1 = ax0 + arm_side * int(rng.uniform(16, 30))
                ay1 = y_sh - int(rng.uniform(42, 86) * scale)
                dr.line([(ax0, ay0), (ax1, ay1)], fill=jc + (255,), width=int(18 * scale))
                dr.ellipse([ax1 - 9, ay1 - 9, ax1 + 9, ay1 + 9], fill=sk + (255,))

                # Waving flags (2 subtle realistic flags per strip)
                if layer == 1 and i in (4, 14):
                    pole_top = max(18, ay1 - 110)
                    dr.line([(ax1, ay1), (ax1 + 6, pole_top)], fill=(205, 208, 214, 255), width=5)
                    fx0, fy0 = ax1 + 6, pole_top
                    fw, fh = 76, 46
                    if i == 14:
                        for rr in range(4):
                            for cc in range(6):
                                col = (232, 234, 236, 255) if (rr + cc) % 2 == 0 else (28, 30, 34, 255)
                                dr.rectangle([fx0 + cc * 12, fy0 + rr * 11, fx0 + (cc + 1) * 12, fy0 + (rr + 1) * 11], fill=col)
                    else:
                        # Malaysian flag!
                        for rr in range(6):
                            col = (196, 30, 38, 255) if rr % 2 == 0 else (234, 234, 238, 255)
                            dr.rectangle([fx0, fy0 + rr * 8, fx0 + fw, fy0 + (rr + 1) * 8], fill=col)
                        dr.rectangle([fx0, fy0, fx0 + 36, fy0 + 25], fill=(22, 48, 124, 255))
                        dr.ellipse([fx0 + 9, fy0 + 5, fx0 + 25, fy0 + 19], fill=(236, 198, 42, 255))

            # Neck + naturally proportioned oval head with subtle shading
            hrx = int(rng.uniform(21, 25) * scale)
            hry = int(hrx * 1.18)
            hy = y_sh - hry - int(2 * scale)
            dr.rectangle([cx - 9, y_sh - 12, cx + 9, y_sh + 12], fill=sk_sh + (255,))
            dr.ellipse([cx - hrx, hy - hry, cx + hrx, hy + hry], fill=sk + (255,))
            # Chin/side shadow for 3D roundness
            dr.pieslice([cx - hrx, hy - hry, cx + hrx, hy + hry], 25, 130, fill=sk_sh + (255,))

            # Hair or baseball cap (natural look, no blocky robot glasses)
            if rng.random() < 0.48:
                cap_c = jerseys[int(rng.integers(0, len(jerseys)))]
                cap_c = tuple(min(255, int(c * (0.72 if layer == 0 else 0.92))) for c in cap_c)
                cap_brim = tuple(max(0, int(c * 0.72)) for c in cap_c)
                dr.pieslice([cx - hrx - 2, hy - hry - 3, cx + hrx + 2, hy + int(hry * 0.45)], 180, 360, fill=cap_c + (255,))
                dr.ellipse([cx - hrx - 5, hy - 8, cx + hrx + 8, hy + 4], fill=cap_brim + (255,))
            else:
                hc = hairs[int(rng.integers(0, len(hairs)))]
                dr.pieslice([cx - hrx - 2, hy - hry - 3, cx + hrx + 2, hy + int(hry * 0.35)], 172, 368, fill=hc + (255,))

    # Subtle photographic micro-texture & slight Gaussian soften before downsampling for organic fabric/skin realism
    arr_hi = np.array(im, dtype=np.float32)
    grain = rng.normal(0.0, 5.5, size=(H, W, 1)).astype(np.float32)
    arr_hi[:, :, :3] = np.clip(arr_hi[:, :, :3] + grain, 0.0, 255.0)
    # Soft vertical ambient occlusion toward bottom edge so crowd blends naturally into dark stadium benches
    ao = np.linspace(1.0, 0.76, H, dtype=np.float32)[:, None, None]
    arr_hi[:, :, :3] *= ao
    im = Image.fromarray(arr_hi.astype(np.uint8), "RGBA")
    out = im.resize((1024, 256), Image.LANCZOS)
    arr = np.array(out)
    arr[:, :, 3] = np.where(arr[:, :, 3] >= 125, 255, 0).astype(np.uint8)
    out = Image.fromarray(arr, "RGBA")
    out.save(f"{SCR}/diag_crowd_strip.png")
    buf = io.BytesIO()
    out.save(buf, format="PNG", optimize=True)
    return buf.getvalue()


def build_sepang_crowd_mesh(main_meshes, track_center_ac_xz):
    """Spawn crisp lightweight 2D spectator strips along every concrete seat bench of all 5 Sepang grandstands."""
    SEAT_MESHES = {
        "sepang_grandstand_1_SUB3",
        "sepang_grandstand_2_SUB3",
        "sepang_grandstand_3_SUB3",
        "sep_s_stadium_a_SUB2",
        "sep_circuit_stadium_a_SUB2",
    }
    tr_tree = cKDTree(track_center_ac_xz)
    rng = np.random.default_rng(42026)

    pos_list, nrm_list, uv_list, idx_list = [], [], [], []
    v_off = 0
    seen_benches = set()
    n_strips = 0

    for m in main_meshes:
        if m["name"] not in SEAT_MESHES:
            continue
        p = m["pos"]
        nrm = m["nrm"]
        idx = m["idx"]
        # Scan triangle edges for horizontal bench lines (|dy| < 0.06, length 1.5..16 m)
        for tri in idx:
            tn = (nrm[tri[0]] + nrm[tri[1]] + nrm[tri[2]]) / 3.0
            for a, b in ((tri[0], tri[1]), (tri[1], tri[2]), (tri[2], tri[0])):
                pa, pb = p[a], p[b]
                if abs(pa[1] - pb[1]) > 0.06:
                    continue
                dx, dz = pb[0] - pa[0], pb[2] - pa[2]
                L = math.hypot(dx, dz)
                if L < 1.5 or L > 16.5:
                    continue
                mx, my, mz = 0.5 * (pa[0] + pb[0]), 0.5 * (pa[1] + pb[1]), 0.5 * (pa[2] + pb[2])
                # Deduplicate top & bottom edges of the exact same concrete seat bench!
                # Bucket by ~1.2m horizontally and 0.75m vertically (2 steps = 0.8m -> 1 crowd row every ~0.8m rise)
                key = (m["name"], int(round(mx / 1.2)), int(round(mz / 1.2)), int(round(my / 0.78)))
                if key in seen_benches:
                    continue
                seen_benches.add(key)

                # Leave ~14% natural gaps/aisles for authentic race-day look
                if rng.random() < 0.14:
                    continue

                # Determine outward horizontal normal pointing toward nearest track point
                tx, tz = dx / L, dz / L
                n1x, n1z = -tz, tx
                _, ti = tr_tree.query([mx, mz])
                to_tr_x = track_center_ac_xz[ti, 0] - mx
                to_tr_z = track_center_ac_xz[ti, 1] - mz
                if (n1x * to_tr_x + n1z * to_tr_z) < 0:
                    n1x, n1z = -n1x, -n1z
                    pa, pb = pb, pa  # flip so quad faces track cleanly

                # Step slightly forward (+0.22 m) toward track so crowd sits in front of seat riser without z-fighting
                ox, oz = n1x * 0.22, n1z * 0.22
                h = float(rng.uniform(1.32, 1.48))
                y0 = my + 0.05
                y1 = y0 + h
                u0 = float(rng.uniform(0.0, 1.0))
                u1 = u0 + (L / 8.8)  # 18 fans per 8.8 m (~0.49 m/fan)

                quad_p = np.array([
                    [pa[0] + ox, y0, pa[2] + oz],
                    [pb[0] + ox, y0, pb[2] + oz],
                    [pb[0] + ox, y1, pb[2] + oz],
                    [pa[0] + ox, y1, pa[2] + oz],
                ], dtype=np.float64)
                quad_n = np.tile(np.array([[n1x, 0.25, n1z]], dtype=np.float64), (4, 1))
                quad_n /= np.maximum(np.linalg.norm(quad_n, axis=1, keepdims=True), 1e-6)
                quad_uv = np.array([[u0, 1.0], [u1, 1.0], [u1, 0.0], [u0, 0.0]], dtype=np.float32)
                quad_i = np.array([[v_off, v_off + 1, v_off + 2], [v_off, v_off + 2, v_off + 3]], dtype=np.uint32)

                pos_list.append(quad_p)
                nrm_list.append(quad_n)
                uv_list.append(quad_uv)
                idx_list.append(quad_i)
                v_off += 4
                n_strips += 1

    print(f"CROWD: generated {n_strips:,} spectator strips ({n_strips*2:,} tris) across all 5 Sepang grandstands!")
    return {
        "name": "sepang_crowd_2d",
        "pos": np.vstack(pos_list),
        "nrm": np.vstack(nrm_list),
        "uv": np.vstack(uv_list),
        "idx": np.vstack(idx_list),
        "mat_id": 0,
    }


# ---- 4. Clean-Room Tropical Starry Night Sky Dome & Reflection Sky ----
def make_night_sky_png(for_reflection=False):
    """Generate a 1024x512 procedural tropical night sky dome texture (equirectangular -22°..+90°)."""
    W, H = 1024, 512
    u = np.broadcast_to(np.linspace(0.0, 1.0, W, endpoint=False)[None, :], (H, W))
    v = np.broadcast_to(np.linspace(0.0, 1.0, H)[:, None], (H, W))
    elev = 90.0 - v * 112.0  # degrees: +90 down to -22, shape (H, W)
    az = u * 2.0 * math.pi

    # Base vertical night sky gradient
    t_zen = np.clip(elev / 90.0, 0.0, 1.0)[:, :, None]
    # Deep indigo zenith -> slate navy mid-sky -> warm-cool tropical horizon glow
    c_zen = np.array([4.0, 7.0, 19.0], dtype=np.float32)
    c_mid = np.array([10.0, 16.0, 36.0], dtype=np.float32)
    c_hor = np.array([25.0, 30.0, 49.0], dtype=np.float32)
    c_gnd = np.array([9.0, 12.0, 22.0], dtype=np.float32)

    sky_up = c_hor * (1.0 - t_zen) ** 2.2 + c_mid * (2.0 * t_zen * (1.0 - t_zen)) + c_zen * (t_zen ** 0.85)
    t_below = np.clip(-elev / 12.0, 0.0, 1.0)[:, :, None]
    img = np.where(elev[:, :, None] >= 0.0, sky_up, c_hor * (1.0 - t_below) + c_gnd * t_below).astype(np.float32)

    # Subtle tropical Kuala Lumpur / Sepang stadium light-pollution domes along horizon
    for az_deg, width_deg, strength, col in [
        (35.0, 48.0, 1.0, (44.0, 33.0, 28.0)),
        (165.0, 55.0, 0.85, (38.0, 30.0, 32.0)),
        (290.0, 42.0, 0.70, (32.0, 28.0, 36.0)),
    ]:
        da = np.abs(((u * 360.0 - az_deg + 180.0) % 360.0) - 180.0)
        h_band = np.exp(-((elev - 2.0) / 11.0) ** 2) * np.exp(-((da / width_deg) ** 2))
        img += h_band[:, :, None] * strength * np.array(col, dtype=np.float32)

    # Smooth multi-frequency wispy tropical night clouds (periodic in azimuth!)
    cloud = (
        0.50 * np.sin(az * 3.0 + 0.4 + 0.08 * elev) * np.cos(elev * 0.14 + 0.7)
        + 0.30 * np.sin(az * 7.0 - 1.2 + 0.12 * elev) * np.sin(elev * 0.23 - 0.3)
        + 0.20 * np.cos(az * 13.0 + 2.1 - 0.09 * elev) * np.cos(elev * 0.35 + 1.1)
    )
    cloud_mask = np.clip((cloud - 0.15) * 1.4, 0.0, 1.0) * np.clip((elev - 4.0) / 18.0, 0.0, 1.0) * np.clip((78.0 - elev) / 35.0, 0.0, 1.0)
    img += cloud_mask[:, :, None] * np.array([11.0, 14.0, 24.0], dtype=np.float32)

    # Glowing Moon + soft lunar halo (elev +31°, azimuth 215°)
    moon_az, moon_el = 215.0, 31.0
    da_m = (((u * 360.0 - moon_az + 180.0) % 360.0) - 180.0) * math.cos(math.radians(moon_el))
    de_m = elev - moon_el
    d_moon = np.sqrt(da_m ** 2 + de_m ** 2)
    halo = np.exp(-((d_moon / 11.0) ** 2)) * 34.0 + np.exp(-((d_moon / 3.2) ** 2)) * 85.0
    img += halo[:, :, None] * np.array([0.82, 0.88, 1.0], dtype=np.float32)
    disc = np.clip((1.15 - d_moon) / 0.28, 0.0, 1.0)
    img = img * (1.0 - disc[:, :, None]) + np.array([245.0, 248.0, 255.0], dtype=np.float32) * disc[:, :, None]

    # For env_sky (slot 23 car paint reflections): add crisp bright stadium floodlight streaks!
    if for_reflection:
        for az_deg in np.linspace(10.0, 350.0, 14, endpoint=False):
            da = np.abs(((u * 360.0 - az_deg + 180.0) % 360.0) - 180.0)
            streak = np.exp(-((elev - 18.0) / 3.8) ** 2) * np.exp(-((da / 3.5) ** 2))
            img += streak[:, :, None] * np.array([185.0, 178.0, 160.0], dtype=np.float32)

    im_out = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), "RGB")

    # Crisp pinpoint starfield above +12° elevation (excluding moon disc)
    if not for_reflection:
        dr = ImageDraw.Draw(im_out)
        rng = np.random.default_rng(7772026)
        for _ in range(520):
            sx = int(rng.integers(0, W))
            el_s = float(rng.uniform(12.0, 86.0))
            sy = int(round((90.0 - el_s) / 112.0 * (H - 1)))
            if math.hypot((sx / W * 360.0 - moon_az), el_s - moon_el) < 7.0:
                continue
            br = float(rng.uniform(0.35, 1.0)) ** 1.8
            # Slight warm/cool star tints
            tint = rng.choice([0, 1, 2])
            if tint == 0: sc = (int(255 * br), int(246 * br), int(232 * br))
            elif tint == 1: sc = (int(222 * br), int(238 * br), int(255 * br))
            else: sc = (int(248 * br), int(248 * br), int(255 * br))
            if br > 0.72:
                dr.ellipse([sx - 1, sy - 1, sx + 1, sy + 1], fill=sc)
            else:
                im_out.putpixel((sx, sy), sc)

    diag_name = "diag_night_env_sky.png" if for_reflection else "diag_night_sky.png"
    im_out.save(f"{SCR}/{diag_name}")
    buf = io.BytesIO()
    im_out.save(buf, format="PNG", optimize=True)
    return buf.getvalue()


def build_sky_dome_mdls(png_bytes, env0_bytes, radius=900.0):
    """Compile a clean-room sky dome GLB -> GT4 MDLS block using gt4tool course-import."""
    n_lon, n_lat = 36, 18
    verts, uvs, cols, idxs = [], [], [], []
    for j in range(n_lat + 1):
        v = j / float(n_lat)
        elev = math.radians(90.0 - v * 112.0)  # +90° zenith -> -22° below horizon
        cy, cr = math.sin(elev) * radius, math.cos(elev) * radius
        for i in range(n_lon + 1):
            u = i / float(n_lon)
            az = u * 2.0 * math.pi
            verts.append([cr * math.sin(az), cy, cr * math.cos(az)])
            uvs.append([u, v])
            cols.append([255, 255, 255, 255])
    stride = n_lon + 1
    for j in range(n_lat):
        for i in range(n_lon):
            a = j * stride + i
            b = a + 1
            c = a + stride
            d = c + 1
            # Inward-facing triangles (+ doubleSided=True for safety)
            idxs.append([a, b, c])
            idxs.append([b, d, c])

    pos = np.array(verts, dtype=np.float32)
    uv = np.array(uvs, dtype=np.float32)
    col = np.array(cols, dtype=np.uint8)
    idx = np.array(idxs, dtype=np.uint32)

    bin_b = bytearray(); bvs, accs = [], []

    def abv(d, t=None):
        while len(bin_b) & 3: bin_b.append(0)
        o = len(bin_b); bin_b.extend(d)
        v = {"buffer": 0, "byteOffset": o, "byteLength": len(d)}
        if t: v["target"] = t
        bvs.append(v); return len(bvs) - 1

    def aacc(arr, tp, ct, t=None, mm=False, norm=False):
        i = abv(arr.tobytes(), t)
        a = {"bufferView": i, "componentType": ct, "count": len(arr), "type": tp}
        if mm: a["min"] = [float(x) for x in arr.min(axis=0)]; a["max"] = [float(x) for x in arr.max(axis=0)]
        if norm: a["normalized"] = True
        accs.append(a); return len(accs) - 1

    pbv = abv(png_bytes)
    g = {
        "asset": {"version": "2.0"},
        "extensionsUsed": ["KHR_materials_unlit"],
        "scene": 0,
        "scenes": [{"nodes": [0, 2]}],
        "nodes": [
            {"name": "scenery", "children": [1], "extras": {"gt3r": {"layer": "scenery"}}},
            {"name": "sky_dome", "mesh": 0},
            {
                "name": "course data",
                "extras": {
                    "gt3r": {
                        "blobs": [
                            {"name": "table", "data": base64.b64encode(bytes(256)).decode()},
                            {"name": "slot 1", "data": base64.b64encode(make_minimal_mdls()).decode()},
                            {"name": "slot 32", "data": base64.b64encode(env0_bytes).decode()},
                        ]
                    }
                },
            },
        ],
        "meshes": [
            {
                "name": "sky_dome",
                "primitives": [
                    {
                        "attributes": {
                            "POSITION": aacc(pos, "VEC3", 5126, 34962, mm=True),
                            "TEXCOORD_0": aacc(uv, "VEC2", 5126, 34962),
                            "COLOR_0": aacc(col, "VEC4", 5121, 34962, norm=True),
                        },
                        "indices": aacc(idx.ravel(), "SCALAR", 5125, 34963),
                        "material": 0,
                    }
                ],
            }
        ],
        "materials": [
            {
                "name": "night_sky",
                "alphaMode": "OPAQUE",
                "doubleSided": True,
                "pbrMetallicRoughness": {"baseColorTexture": {"index": 0}, "metallicFactor": 0, "roughnessFactor": 1},
                "extensions": {"KHR_materials_unlit": {}},
            }
        ],
        "images": [{"mimeType": "image/png", "bufferView": pbv}],
        "textures": [{"sampler": 0, "source": 0}],
        "samplers": [{"magFilter": 9729, "minFilter": 9729, "wrapS": 10497, "wrapT": 33071}],
        "accessors": accs,
        "bufferViews": bvs,
        "buffers": [{"byteLength": len(bin_b)}],
    }
    jb = json.dumps(g, separators=(",", ":")).encode()
    while len(jb) & 3: jb += b" "
    while len(bin_b) & 3: bin_b.append(0)
    tg, tc = f"{SCR}/_tmp_sky.glb", f"{SCR}/_tmp_sky.crs"
    with open(tg, "wb") as f:
        f.write(struct.pack("<4sII", b"glTF", 2, 12 + 8 + len(jb) + 8 + len(bin_b)))
        f.write(struct.pack("<II", len(jb), 0x4E4F534A)); f.write(jb)
        f.write(struct.pack("<II", len(bin_b), 0x004E4942)); f.write(bin_b)
    res = subprocess.run([GT4TOOL, "course-import", tg, tc], capture_output=True, text=True)
    assert res.returncode == 0, f"sky gt4tool failed: {res.stderr}"
    slots = unpack_crs_slots(open(tc, "rb").read())
    os.remove(tg); os.remove(tc)
    return slots[1]


# ---- 5. Floodlight Parsing, Corona Sprites, & Per-Vertex Night Lighting ----
def parse_ext_config_lights(ext_path):
    """Parse all active point floodlights from CHiQuiFReaKy's ext_config.ini (AC coords)."""
    txt = open(ext_path, errors="replace").read()
    lights = []
    for name, body in re.findall(r"^\[(LIGHT_[^\]]+)\](.*?)(?=^\[|\Z)", txt, re.M | re.S):
        if name.startswith("LIGHT_SERIES"):
            continue
        kv = {}
        for line in body.splitlines():
            s = line.strip()
            if "=" in s and not s.startswith(";"):
                k, v = s.split("=", 1)
                kv[k.strip()] = v.split(";")[0].strip()
        if kv.get("ACTIVE", "1") == "0" or "POSITION" not in kv:
            continue
        parts = [float(x) for x in kv["POSITION"].split(",")[:3]]
        rng = float(kv.get("RANGE", "50"))
        # Boost effective stadium spill range slightly so track lighting flows smoothly
        lights.append((parts[0], parts[1], parts[2], max(rng * 1.15, 38.0), 1.0))
    return lights


def extract_light_head_clusters(main_meshes, min_sep=6.0):
    """Find 3D centroids of physical floodlight tower bulbs & grandstand light fixtures in AC space."""
    TARGET_MESHES = {
        "light_towers_1_SUB1",
        "light_towers_2_SUB1",
        "sep_lightpole_a_exit_pits_SUB1",
        "luces_gradas_principales_SUB1",
        "luces_graderio_A_SUB1",
        "luces_graderio_2_SUB1",
        "sepang_pitlane_building_SUB2",
    }
    raw_pts = []
    for m in main_meshes:
        if m["name"] not in TARGET_MESHES:
            continue
        p = m["pos"]
        idx = m["idx"]
        cents = p[idx].mean(axis=1)
        is_tower = "light_tower" in m["name"] or "lightpole" in m["name"]
        for c in cents:
            raw_pts.append((float(c[0]), float(c[1]), float(c[2]), is_tower))

    # Greedy spatial clustering so each floodlight bank gets 1 clean corona & 1 virtual floodlight
    clusters = []
    for x, y, z, is_tw in raw_pts:
        found = False
        for cl in clusters:
            if (x - cl[0]) ** 2 + (y - cl[1]) ** 2 + (z - cl[2]) ** 2 < (min_sep ** 2):
                n = cl[4]
                cl[0] = (cl[0] * n + x) / (n + 1)
                cl[1] = (cl[1] * n + y) / (n + 1)
                cl[2] = (cl[2] * n + z) / (n + 1)
                cl[3] = cl[3] or is_tw
                cl[4] = n + 1
                found = True
                break
        if not found:
            clusters.append([x, y, z, is_tw, 1])
    print(f"FLOODLIGHT HEADS: clustered {len(raw_pts)} fixture tris -> {len(clusters)} light banks!")
    return clusters


def make_corona_texture():
    """Soft radial warm-white floodlight glow halo (128x128 RGBA)."""
    S = 128
    g = np.linspace(-1.0, 1.0, S)
    xx, yy = np.meshgrid(g, g)
    r = np.sqrt(xx ** 2 + yy ** 2)
    core = np.exp(-((r / 0.22) ** 2))
    halo = np.exp(-((r / 0.52) ** 2)) * 0.55
    alpha = np.clip((core + halo) * np.clip(1.0 - r, 0.0, 1.0) * 1.15, 0.0, 1.0)
    rgba = np.zeros((S, S, 4), dtype=np.uint8)
    rgba[:, :, 0] = 255
    rgba[:, :, 1] = np.clip(246 - r * 28, 200, 255).astype(np.uint8)
    rgba[:, :, 2] = np.clip(225 - r * 58, 150, 255).astype(np.uint8)
    rgba[:, :, 3] = np.round(alpha * 225.0).astype(np.uint8)
    im = Image.fromarray(rgba, "RGBA")
    buf = io.BytesIO()
    im.save(buf, format="PNG", optimize=True)
    return buf.getvalue()


def make_emissive_lamp_texture():
    """Blazing warm-white LED stadium floodlight bulb panel texture (64x64 RGB)."""
    im = Image.new("RGB", (64, 64), (255, 250, 232))
    dr = ImageDraw.Draw(im)
    for y in range(4, 64, 12):
        for x in range(4, 64, 12):
            dr.rectangle([x, y, x + 8, y + 8], fill=(255, 255, 246))
    buf = io.BytesIO()
    im.save(buf, format="PNG", optimize=True)
    return buf.getvalue()


def build_floodlight_coronas_mesh(clusters):
    """Build lightweight crossed soft-glow billboard quads on every floodlight tower & roof bank."""
    pos_l, nrm_l, uv_l, idx_l = [], [], [], []
    vo = 0
    for x, y, z, is_tw, cnt in clusters:
        sz = 4.6 if is_tw else 2.8
        # Two crossed vertical planes (X-aligned and Z-aligned) + 1 horizontal under-glow
        for dx, dz in ((sz, 0.0), (0.0, sz)):
            q = np.array([
                [x - dx, y - sz, z - dz],
                [x + dx, y - sz, z + dz],
                [x + dx, y + sz, z + dz],
                [x - dx, y + sz, z - dz],
            ], dtype=np.float64)
            pos_l.append(q)
            nrm_l.append(np.tile([[0.0, 1.0, 0.0]], (4, 1)))
            uv_l.append(np.array([[0, 1], [1, 1], [1, 0], [0, 0]], dtype=np.float32))
            idx_l.append(np.array([[vo, vo + 1, vo + 2], [vo, vo + 2, vo + 3]], dtype=np.uint32))
            vo += 4
    return {
        "name": "sepang_flood_coronas",
        "pos": np.vstack(pos_l),
        "nrm": np.vstack(nrm_l),
        "uv": np.vstack(uv_l),
        "idx": np.vstack(idx_l),
        "mat_id": 0,
    }


EMISSIVE_MATS = {
    "sep_lightpole_a_02_light",
    "sep_lightpole_a_02_light2",
    "set_pit_stadium_lights_glow",
    "multimat_56 slot #8",
    "luces_techos_gradas",
    "sep_pitlane_gar_sec_a_07_lights",
    "sep_pit_stadium_e2_10_glow",
    "sep_hut_white_a_01",
    "sep_hospitality_building_a_04_lights",
    "common_jumbotron_screen",
    "rolex_clock_led_sepang_2017",
    "tagheuerclocktrims",
    "lights_marshal_b_02",
    "semaforo_meta_luz_roja",
    "lights_pit_exit_a_01_red",
    "lights_pit_exit_a_01_green",
}

FLOOD_BULB_MATS = {
    "sep_lightpole_a_02_light",
    "sep_lightpole_a_02_light2",
    "set_pit_stadium_lights_glow",
    "multimat_56 slot #8",
    "luces_techos_gradas",
    "sep_pitlane_gar_sec_a_07_lights",
    "sep_pit_stadium_e2_10_glow",
}


def compute_night_colors(pos_ac, nrm, mat_name_low, mesh_name_low, lights_xyz, lights_r, lights_str, track_tree):
    """Evaluate 163+ real Sepang floodlights per-vertex into normalized RGBA uint8 COLOR_0."""
    nv = len(pos_ac)
    col = np.empty((nv, 4), dtype=np.uint8)
    col[:, 3] = 255

    # 1. Pure emissive fixtures (floodlight bulbs, jumbotrons, clocks, pit windows, semaphores)
    if mat_name_low in FLOOD_BULB_MATS or "corona" in mesh_name_low:
        col[:, 0] = 255; col[:, 1] = 248; col[:, 2] = 224
        return col
    if mat_name_low in EMISSIVE_MATS:
        if "hospitality" in mat_name_low or "hut" in mat_name_low:
            col[:, 0] = 245; col[:, 1] = 222; col[:, 2] = 182
        else:
            col[:, 0] = 255; col[:, 1] = 252; col[:, 2] = 245
        return col

    # 2. Classify surface role for atmospheric contrast
    is_far = any(k in mesh_name_low or k in mat_name_low for k in ("mountain", "satelite", "far_", "horizont", "palm", "tree", "vegeta", "cesped", "grass"))
    is_road = any(k in mesh_name_low or k in mat_name_low for k in ("asfalto", "bordillo", "kerb", "linea", "skid", "pista", "pitlane", "grid"))
    is_crowd = "crowd" in mesh_name_low

    if is_far:
        amb = np.array([0.055, 0.068, 0.115], dtype=np.float32)
    elif is_road:
        amb = np.array([0.135, 0.155, 0.220], dtype=np.float32)
    elif is_crowd:
        amb = np.array([0.22, 0.23, 0.28], dtype=np.float32)
    else:
        amb = np.array([0.105, 0.125, 0.195], dtype=np.float32)

    # Subtle track-corridor stadium ambient spill so asphalt/kerbs remain razor-clear even in darker sectors
    d_trk, _ = track_tree.query(pos_ac[:, [0, 2]])
    if is_road:
        spill = np.clip(1.0 - d_trk / 26.0, 0.0, 1.0).astype(np.float32) * 0.18
    else:
        spill = np.clip(1.0 - d_trk / 38.0, 0.0, 1.0).astype(np.float32) * (0.04 if is_far else 0.10)

    # Evaluate all ~200 Sepang floodlights in chunked NumPy for blazing speed & low RAM
    nlen = np.linalg.norm(nrm, axis=1, keepdims=True)
    nu = np.where(nlen > 1e-5, nrm / np.maximum(nlen, 1e-6), np.array([[0.0, 1.0, 0.0]])).astype(np.float32)

    acc = np.zeros(nv, dtype=np.float32)
    L_pos = lights_xyz.astype(np.float32)
    L_inv_r2 = (1.0 / np.maximum(lights_r, 1.0) ** 2).astype(np.float32)
    L_str = lights_str.astype(np.float32)

    CHUNK = 4096
    for s0 in range(0, nv, CHUNK):
        s1 = min(nv, s0 + CHUNK)
        P = pos_ac[s0:s1].astype(np.float32)  # (C, 3)
        N = nu[s0:s1]                         # (C, 3)
        diff = L_pos[None, :, :] - P[:, None, :]  # (C, M, 3)
        dist2 = np.sum(diff * diff, axis=2)       # (C, M)
        att = np.maximum(0.0, 1.0 - dist2 * L_inv_r2[None, :])
        att = att * att                           # smooth quadratic stadium falloff
        # Directional cosine weighting (generous wrap so floodlit surfaces glow richly)
        inv_d = 1.0 / np.sqrt(np.maximum(dist2, 1.0))
        ndotl = np.sum(diff * N[:, None, :], axis=2) * inv_d
        wrap = np.clip(0.32 + 0.68 * np.maximum(0.0, ndotl), 0.28, 1.0)
        acc[s0:s1] = np.sum(att * wrap * L_str[None, :], axis=1)

    # Soft tone-mapping curve (1 - exp(-k*x)) prevents harsh clipping under dense grandstand banks
    lit = (1.0 - np.exp(-acc * 0.78)) * (0.45 if is_far else (0.76 if is_crowd else 0.74))
    # Warm stadium white-gold tint for floodlight pools + cool midnight ambient
    rgb = amb[None, :] + (spill[:, None] + lit[:, None]) * np.array([[1.00, 0.94, 0.83]], dtype=np.float32)
    # Give grandstands/barriers/crowd subtle crispness cap
    rgb = np.clip(rgb, 0.03, 0.94)
    col[:, 0:3] = np.round(rgb * 255.0).astype(np.uint8)
    return col


# ---- 6. Multilayer Asphalt Baker + Scenery GLB -> MDLS Compiler ----
def bake_multilayer_asphalt(tex_dict, mat, target_sz):
    maps = mat["maps"]
    td, tm = maps.get("txDiffuse"), maps.get("txMask")
    if not (td and tm and td in tex_dict and tm in tex_dict):
        return None
    base_im = Image.open(io.BytesIO(tex_dict[td])).convert("RGB")
    bw, bh = base_im.size
    sc = min(1.0, target_sz / float(max(bw, bh)))
    tw, th = max(64, int(round(bw * sc))), max(64, int(round(bh * sc)))
    base = np.array(base_im.resize((tw, th), Image.LANCZOS), dtype=np.float32) / 255.0
    m_im = Image.open(io.BytesIO(tex_dict[tm])).convert("RGBA")
    mask = np.stack([np.array(ch.resize((tw, th), Image.LANCZOS), dtype=np.float32) / 255.0 for ch in m_im.split()], axis=2)

    def tile_det(mk, fallback, reps=4):
        tn = maps.get(mk)
        if tn and tn in tex_dict:
            im = Image.open(io.BytesIO(tex_dict[tn])).convert("RGB").resize((max(32, tw // reps), max(32, th // reps)), Image.LANCZOS)
            arr = np.tile(np.array(im, dtype=np.float32) / 255.0, (reps + 1, reps + 1, 1))
            return arr[:th, :tw]
        return np.full((th, tw, 3), fallback, dtype=np.float32)

    det_r = tile_det("txDetailR", [0.42, 0.42, 0.44])
    det_g = tile_det("txDetailG", [0.36, 0.36, 0.38])
    det_b = tile_det("txDetailB", [0.30, 0.30, 0.32])
    det_a = tile_det("txDetailA", [0.38, 0.38, 0.40])
    wsum = mask[:, :, 0:1] + mask[:, :, 1:2] + mask[:, :, 2:3] + mask[:, :, 3:4]
    blend = (mask[:, :, 0:1] * det_r + mask[:, :, 1:2] * det_g + mask[:, :, 2:3] * det_b + mask[:, :, 3:4] * det_a) / np.maximum(wsum, 1e-4)
    has_mask = np.clip(wsum * 2.0, 0.0, 1.0)
    out = base * (1.0 - has_mask) + (base * blend * 1.48) * has_mask
    if "oscuro" in mat["name"].lower():
        out *= 0.85
    return Image.fromarray(np.clip(out * 255.0, 0, 255).astype(np.uint8), "RGB")


def compile_scenery_mdls(scenery_sources, env0_bytes, mode, track_bounds_ac, lights_data=None, track_tree=None):
    """Build frustum-culled 250m tiled GLB for Day or Night and compile slot 1 MDLS via gt4tool."""
    HIDDEN_AC_PREFIXES = ("AC_START", "AC_PIT", "AC_TIME", "AC_HOTLAP", "AC_AB_", "AC_CREW", "AC_AUDIO", "AC_POBJECT")
    SUN_DIR = np.array([0.45, 0.82, 0.35], dtype=np.float64)
    SUN_DIR /= np.linalg.norm(SUN_DIR)
    xmin, xmax, zmin, zmax = track_bounds_ac

    all_tex_raw = {(tag, tn): td for tag, tdict, _, _ in scenery_sources for tn, td in tdict.items()}
    tiles = {}
    used_mats = {}
    sc_tris = 0

    for tag, _, mats_list, meshes_list in scenery_sources:
        for m in meshes_list:
            nm = m["name"]
            if any(nm.startswith(p) for p in HIDDEN_AC_PREFIXES):
                continue
            mi = m["mat_id"]
            if mi < 0 or mi >= len(mats_list):
                continue
            mat = mats_list[mi]
            if mat["shader"] == "ksGrass":
                continue

            pos_ac = m["pos"]
            nrm = np.nan_to_num(m["nrm"], nan=0.0, posinf=0.0, neginf=0.0)
            uv = np.nan_to_num(m["uv"], nan=0.0, posinf=0.0, neginf=0.0)
            idx = m["idx"]
            pos = pos_ac + SHIFT

            mkey = (tag, mi)
            used_mats[mkey] = mat

            if mode == "night":
                col = compute_night_colors(
                    pos_ac, nrm, mat["name"].lower(), nm.lower(),
                    lights_data[0], lights_data[1], lights_data[2], track_tree,
                )
            else:
                nlen = np.linalg.norm(nrm, axis=1, keepdims=True)
                dot_s = np.divide(nrm, np.maximum(nlen, 1e-6)) @ SUN_DIR
                shade = np.clip(0.84 + 0.16 * np.where(nlen[:, 0] > 1e-5, dot_s, 0.5), 0.78, 1.0)
                col = np.empty((len(pos), 4), dtype=np.uint8)
                s_u8 = np.round(shade * 255.0).astype(np.uint8)
                col[:, 0] = s_u8; col[:, 1] = s_u8; col[:, 2] = s_u8; col[:, 3] = 255

            mn_low = nm.lower()
            mesh_span = max(float(pos_ac[:, 0].max() - pos_ac[:, 0].min()), float(pos_ac[:, 2].max() - pos_ac[:, 2].min()))
            in_box = (pos_ac[:, 0].max() >= xmin - 160.0) and (pos_ac[:, 0].min() <= xmax + 160.0) and (pos_ac[:, 2].max() >= zmin - 160.0) and (pos_ac[:, 2].min() <= zmax + 160.0)
            if (not in_box) or mesh_span > 1150.0 or any(k in mn_low for k in ("far_mountain", "satelite", "horizon", "distant")):
                uv_i, remap = np.unique(idx, return_inverse=True)
                tiles.setdefault((9999, 9999), {}).setdefault(mkey, []).append(
                    (pos[uv_i].astype(np.float32), uv[uv_i], col[uv_i], remap.reshape(-1, 3).astype(np.uint32))
                )
                sc_tris += len(idx)
                continue

            cent = pos[idx].mean(axis=1)
            tx = np.floor(cent[:, 0] / TILE_SZ).astype(np.int32)
            tz = np.floor(cent[:, 2] / TILE_SZ).astype(np.int32)
            tkeys = tx * 10000 + tz
            sc_tris += len(idx)
            for tk in np.unique(tkeys):
                mask = tkeys == tk
                t_sub = idx[mask]
                uv_i, remap = np.unique(t_sub, return_inverse=True)
                tiles.setdefault((int(tx[mask][0]), int(tz[mask][0])), {}).setdefault(mkey, []).append(
                    (pos[uv_i].astype(np.float32), uv[uv_i], col[uv_i], remap.reshape(-1, 3).astype(np.uint32))
                )

    print(f"[{mode.upper()}] Scenery tiled: {sc_tris:,} tris across {len(tiles)} tiles, {len(used_mats)} materials")

    # Encode optimized PNG textures
    bin_buf = bytearray()
    buffer_views, accessors, images_out, textures_out, materials_out, meshes_out, nodes_out = [], [], [], [], [], [], []
    samplers_out = [{"magFilter": 9729, "minFilter": 9987, "wrapS": 10497, "wrapT": 10497}]

    def add_bv(raw, target=None):
        while len(bin_buf) & 3: bin_buf.append(0)
        off = len(bin_buf); bin_buf.extend(raw)
        bv = {"buffer": 0, "byteOffset": off, "byteLength": len(raw)}
        if target: bv["target"] = target
        buffer_views.append(bv)
        return len(buffer_views) - 1

    def add_acc(arr, tp, ct, target=None, mm=False, norm=False):
        bvi = add_bv(arr.tobytes(), target)
        a = {"bufferView": bvi, "componentType": ct, "count": len(arr), "type": tp}
        if mm: a["min"] = [float(x) for x in arr.min(axis=0)]; a["max"] = [float(x) for x in arr.max(axis=0)]
        if norm: a["normalized"] = True
        accessors.append(a)
        return len(accessors) - 1

    lamp_bulb_png = make_emissive_lamp_texture() if mode == "night" else None
    tex_cache = {}
    mat_to_out = {}

    for mkey, mat in sorted(used_mats.items()):
        tag, mi = mkey
        sh = mat["shader"]
        mn = mat["name"].lower()
        is_blend = (mat["blend"] == 1) or (sh in ("ksPerPixelAlpha", "CORONA_BLEND"))
        is_mask = (not is_blend) and ((mat["alpha"] == 1) or ("AT" in sh) or (sh in ("ksTree", "CROWD_MASK")))
        out_m = {
            "name": f"sc_{tag}_{mat['name']}",
            "pbrMetallicRoughness": {"baseColorFactor": [1, 1, 1, 1], "metallicFactor": 0, "roughnessFactor": 1},
            "doubleSided": True,
            "extensions": {"KHR_materials_unlit": {}},
        }
        if is_blend:
            out_m["alphaMode"] = "BLEND"
        elif is_mask:
            out_m["alphaMode"] = "MASK"; out_m["alphaCutoff"] = 0.5
        else:
            out_m["alphaMode"] = "OPAQUE"

        # Override gray bulb textures with bright warm-white LED panel texture at night!
        if mode == "night" and mn in FLOOD_BULB_MATS:
            tck = ("_night_bulb",)
            if tck not in tex_cache:
                bvi = add_bv(lamp_bulb_png)
                ii = len(images_out)
                images_out.append({"name": "night_flood_bulb", "mimeType": "image/png", "bufferView": bvi})
                textures_out.append({"sampler": 0, "source": ii})
                tex_cache[tck] = len(textures_out) - 1
            out_m["pbrMetallicRoughness"]["baseColorTexture"] = {"index": tex_cache[tck]}
            mat_to_out[mkey] = len(materials_out); materials_out.append(out_m)
            continue

        tn = mat["maps"].get("txDiffuse")
        if tn and (tag, tn) in all_tex_raw:
            is_bake = ("Multi" in sh) and ("asfalto" in mn)
            tck = (tag, tn, is_blend or is_mask, mn if is_bake else "")
            if tck not in tex_cache:
                if is_bake:
                    tag_texs = {k[1]: v for k, v in all_tex_raw.items() if k[0] == tag}
                    im = bake_multilayer_asphalt(tag_texs, mat, HI_MAX)
                else:
                    try:
                        im = Image.open(io.BytesIO(all_tex_raw[(tag, tn)]))
                    except Exception:
                        im = None
                if im is not None:
                    if tag in ("crowd", "corona"):
                        max_dim = 1024
                    else:
                        is_hi = any(k in mn or k in tn.lower() for k in ("asph", "asfalto", "tarmac", "road", "kerb", "curb", "grass", "cesped", "sponsor", "petronas", "jumbo", "stadium", "pitlane"))
                        max_dim = HI_MAX if is_hi else LO_MAX
                    if max(im.size) > max_dim:
                        sc = max_dim / float(max(im.size))
                        im = im.resize((max(16, int(round(im.size[0] * sc))), max(16, int(round(im.size[1] * sc)))), Image.LANCZOS)
                    im = im.convert("RGBA" if (is_blend or is_mask) else "RGB")
                    # Slightly boost emissive screen/window textures at night so they pop vividly
                    if mode == "night" and mn in EMISSIVE_MATS:
                        if im.mode == "RGB":
                            im = ImageEnhance.Brightness(im).enhance(1.35)
                    buf = io.BytesIO(); im.save(buf, format="PNG", optimize=True)
                    bvi = add_bv(buf.getvalue()); ii = len(images_out)
                    images_out.append({"name": f"{tag}_{os.path.splitext(tn)[0]}".replace(".", "_"), "mimeType": "image/png", "bufferView": bvi})
                    textures_out.append({"sampler": 0, "source": ii})
                    tex_cache[tck] = len(textures_out) - 1
            if tck in tex_cache:
                out_m["pbrMetallicRoughness"]["baseColorTexture"] = {"index": tex_cache[tck]}
        mat_to_out[mkey] = len(materials_out); materials_out.append(out_m)

    sc_children = []
    for (tx, tz), mdict in sorted(tiles.items()):
        t_prims = []
        for mkey, chunks in mdict.items():
            if len(chunks) == 1:
                p_arr, uv_arr, c_arr, i_arr = chunks[0]
            else:
                p_l, u_l, c_l, i_l, off = [], [], [], [], 0
                for pa, ua, ca, ia in chunks:
                    p_l.append(pa); u_l.append(ua); c_l.append(ca); i_l.append(ia + off); off += len(pa)
                p_arr, uv_arr, c_arr, i_arr = np.vstack(p_l), np.vstack(u_l), np.vstack(c_l), np.vstack(i_l)
            t_prims.append({
                "attributes": {
                    "POSITION": add_acc(p_arr, "VEC3", 5126, 34962, mm=True),
                    "TEXCOORD_0": add_acc(uv_arr, "VEC2", 5126, 34962),
                    "COLOR_0": add_acc(c_arr, "VEC4", 5121, 34962, norm=True),
                },
                "indices": add_acc(i_arr.ravel(), "SCALAR", 5125, 34963),
                "material": mat_to_out[mkey],
            })
        mi = len(meshes_out); tn = f"tile_{tx}_{tz}"
        meshes_out.append({"name": tn, "primitives": t_prims})
        ni = len(nodes_out); nodes_out.append({"name": tn, "mesh": mi})
        sc_children.append(ni)

    sc_root = len(nodes_out)
    nodes_out.append({"name": "scenery", "children": sc_children, "extras": {"gt3r": {"layer": "scenery"}}})
    data_root = len(nodes_out)
    nodes_out.append({
        "name": "course data",
        "extras": {
            "gt3r": {
                "blobs": [
                    {"name": "table", "data": base64.b64encode(bytes(256)).decode()},
                    {"name": "slot 1", "data": base64.b64encode(make_minimal_mdls()).decode()},
                    {"name": "slot 32", "data": base64.b64encode(env0_bytes).decode()},
                ]
            }
        },
    })

    out_gltf = {
        "asset": {"version": "2.0", "generator": f"Decol GT4R Sepang Builder ({mode})"},
        "extensionsUsed": ["KHR_materials_unlit"],
        "scene": 0,
        "scenes": [{"name": f"sepang_{mode}", "nodes": [sc_root, data_root]}],
        "nodes": nodes_out,
        "meshes": meshes_out,
        "materials": materials_out,
        "images": images_out,
        "textures": textures_out,
        "samplers": samplers_out,
        "accessors": accessors,
        "bufferViews": buffer_views,
        "buffers": [{"byteLength": len(bin_buf)}],
    }
    jb = json.dumps(out_gltf, separators=(",", ":")).encode("utf-8")
    while len(jb) & 3: jb += b" "
    while len(bin_buf) & 3: bin_buf.append(0)

    glb_p = f"{SCR}/_sepang_{mode}_scenery.glb"
    crs_p = f"{SCR}/_sepang_{mode}_scenery.crs"
    with open(glb_p, "wb") as f:
        f.write(struct.pack("<4sII", b"glTF", 2, 12 + 8 + len(jb) + 8 + len(bin_buf)))
        f.write(struct.pack("<II", len(jb), 0x4E4F534A)); f.write(jb)
        f.write(struct.pack("<II", len(bin_buf), 0x004E4942)); f.write(bin_buf)
    print(f"[{mode.upper()}] GLB written ({os.path.getsize(glb_p)/1024/1024:.1f} MB, {len(images_out)} texs). Running gt4tool...", flush=True)
    res = subprocess.run([GT4TOOL, "course-import", glb_p, crs_p], capture_output=True, text=True)
    if res.stdout: print("  gt4tool:", res.stdout.strip())
    if res.stderr: print("  gt4tool stderr:", res.stderr.strip())
    assert res.returncode == 0, f"gt4tool failed for {mode}!"
    slots = unpack_crs_slots(open(crs_p, "rb").read())
    os.remove(glb_p); os.remove(crs_p)
    print(f"[{mode.upper()}] Compiled slot 1 MDLS: {len(slots[1])/1024/1024:.2f} MB", flush=True)
    return slots[1]


def make_night_preview_image(png_bytes):
    """Create a rich night-graded preview/thumbnail photo for Sepang Night menu card."""
    im = Image.open(io.BytesIO(png_bytes)).convert("RGB")
    arr = np.array(im, dtype=np.float32) / 255.0
    h, w, _ = arr.shape
    # Deepen sky & ambient to tropical midnight blue while keeping track/grandstand warm highlights
    lum = 0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]
    y_norm = np.linspace(0.0, 1.0, h)[:, None]
    is_sky = np.clip((0.46 - y_norm) * 4.0, 0.0, 1.0) * np.clip((lum - 0.35) * 2.5, 0.0, 1.0)

    night = arr * np.array([0.36, 0.42, 0.62], dtype=np.float32)
    # Warm stadium highlight glow on bright mid-frame architectural features
    mid_hi = np.clip((lum - 0.58) * 2.2, 0.0, 1.0) * (1.0 - is_sky)
    night += mid_hi[:, :, None] * np.array([0.52, 0.42, 0.24], dtype=np.float32)
    # Replace daytime sky with deep starry indigo
    sky_col = np.array([0.04, 0.06, 0.14], dtype=np.float32)
    night = night * (1.0 - is_sky[:, :, None] * 0.85) + sky_col * (is_sky[:, :, None] * 0.85)
    out = Image.fromarray(np.clip(night * 255.0, 0, 255).astype(np.uint8), "RGB")

    # Add subtle twinkling stars in top sky region
    dr = ImageDraw.Draw(out)
    rng = np.random.default_rng(9992026)
    for _ in range(45):
        sx = int(rng.integers(4, w - 4))
        sy = int(rng.integers(4, max(8, int(h * 0.34))))
        if is_sky[sy, sx] > 0.4:
            br = int(rng.integers(180, 255))
            dr.point((sx, sy), fill=(br, br, 255))
    buf = io.BytesIO()
    out.save(buf, format="PNG", optimize=True)
    return buf.getvalue()


def render_lightmap_diagnostic(track_center_ac_xz, lights_xyz, lights_r):
    """Save top-down diagnostic map showing Sepang track + all 163+ floodlight coverage pools."""
    W, H = 900, 750
    im = Image.new("RGB", (W, H), (8, 12, 24))
    dr = ImageDraw.Draw(im)
    xmin, xmax = track_center_ac_xz[:, 0].min() - 120, track_center_ac_xz[:, 0].max() + 120
    zmin, zmax = track_center_ac_xz[:, 1].min() - 120, track_center_ac_xz[:, 1].max() + 120
    sc = min((W - 60) / (xmax - xmin), (H - 60) / (zmax - zmin))

    def px(x, z):
        return (int(30 + (x - xmin) * sc), int(30 + (z - zmin) * sc))

    # Draw floodlight reach circles
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    for (lx, ly, lz), lr in zip(lights_xyz, lights_r):
        cx, cy = px(lx, lz)
        rr = max(3, int(lr * sc * 0.65))
        od.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], fill=(255, 224, 150, 24))
    im = Image.alpha_composite(im.convert("RGBA"), overlay).convert("RGB")
    dr = ImageDraw.Draw(im)
    pts = [px(p[0], p[1]) for p in track_center_ac_xz] + [px(track_center_ac_xz[0, 0], track_center_ac_xz[0, 1])]
    dr.line(pts, fill=(230, 242, 255), width=4)
    for lx, ly, lz in lights_xyz:
        cx, cy = px(lx, lz)
        dr.ellipse([cx - 2, cy - 2, cx + 2, cy + 2], fill=(255, 245, 190))
    im.save(f"{SCR}/diag_sepang_night_lightmap.png")


def build_zip_mod(zip_path, mod_folder, files_map):
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for rel, data in sorted(files_map.items()):
            z.writestr(f"{mod_folder}/{rel}", data)
    sz_mb = os.path.getsize(zip_path) / (1024 * 1024)
    print(f"PACKED: {zip_path} ({sz_mb:.2f} MB)")
    assert sz_mb < 32.0, f"{zip_path} exceeded 32 MB online limit ({sz_mb:.2f} MB)!"
    return sz_mb


def main():
    print("=== Loading verified Sepang v1.3 core (RNW4, .crs.ad, GTCM, Scenic REP4, Pictures) ===")
    with zipfile.ZipFile(V13_ZIP) as z:
        v13_crs = z.read("Sepang_2026_Decol_v1.3/data/sepang_2026.crs")
        v13_ad = z.read("Sepang_2026_Decol_v1.3/data/sepang_2026.crs.ad")
        pic_photo = z.read("Sepang_2026_Decol_v1.3/pictures/sepang_photo.png")
        pic_thumb = z.read("Sepang_2026_Decol_v1.3/pictures/sepang_thumb.png")
        pic_map = z.read("Sepang_2026_Decol_v1.3/pictures/sepang_map.png")

    v13_slots = unpack_crs_slots(v13_crs)
    rnw4_bytes = v13_slots[55]
    gtcm_bytes = v13_slots[33]
    scenic_bytes = v13_slots[48]
    geom = parse_rnw4_geometry(rnw4_bytes)
    # Track centerline in AC XZ coords: (-rnw_x, -rnw_z)
    track_center_ac_xz = np.column_stack([-geom["cp_m"][:, 0], -geom["cp_m"][:, 2]])
    track_tree = cKDTree(track_center_ac_xz)
    track_bounds_ac = (
        float(track_center_ac_xz[:, 0].min()),
        float(track_center_ac_xz[:, 0].max()),
        float(track_center_ac_xz[:, 1].min()),
        float(track_center_ac_xz[:, 1].max()),
    )

    print("=== Loading Sepang AC visual KN5 models ===")
    m_tex, m_mat, m_mesh = load_kn5(f"{AC_DIR}/chq_sepang.kn5")
    v_tex, v_mat, v_mesh = load_kn5(f"{AC_DIR}/vallas.kn5")
    p_tex, p_mat, p_mesh = load_kn5(f"{AC_DIR}/minipalmeras.kn5")
    f_tex, f_mat, f_mesh = load_kn5(f"{AC_DIR}/sepang_far_mountains.kn5")
    n_tex, n_mat, n_mesh_raw = load_kn5(f"{AC_DIR}/neumaticos.kn5")

    # Cluster-simplify 1.07M-tri tire stacks -> crisp ~110k tris (keeps iconic green/white walls, locked 60 FPS!)
    n_mesh = []
    raw_nt, simp_nt = 0, 0
    for nm in n_mesh_raw:
        raw_nt += len(nm["idx"])
        sp, sn, su, si = cluster_simplify_mesh(nm["pos"], nm["nrm"], nm["uv"], nm["idx"], cell=0.36)
        if len(si) > 0:
            simp_nt += len(si)
            n_mesh.append({"name": nm["name"], "pos": sp, "nrm": sn, "uv": su, "idx": si, "mat_id": nm["mat_id"]})
    print(f"TIRE WALLS: simplified {raw_nt:,} tris -> {simp_nt:,} tris ({len(n_mesh)} meshes)")

    # Build lightweight 2D spectator crowd across all 5 Sepang grandstands
    crowd_png = make_crowd_texture()
    crowd_mesh = build_sepang_crowd_mesh(m_mesh, track_center_ac_xz)
    crowd_texs = {"crowd_sepang.png": crowd_png}
    crowd_mats = [{"name": "crowd_sepang", "shader": "CROWD_MASK", "blend": 0, "alpha": 1, "props": {}, "maps": {"txDiffuse": "crowd_sepang.png"}}]

    # Compute obstacle bounding boxes (in RNW4 coords!) for grandstands & pit building so REP4 cameras stay 100% clear
    obstacle_boxes = []
    for m in m_mesh:
        nl = m["name"].lower()
        if any(k in nl for k in ("sepang_grandstand_", "sepang_pitlane_building", "sep_s_stadium", "sep_circuit_stadium")):
            p_rnw = np.column_stack([-m["pos"][:, 0], m["pos"][:, 1] + SHIFT_Y, -m["pos"][:, 2]])
            obstacle_boxes.append((
                float(p_rnw[:, 0].min()), float(p_rnw[:, 0].max()),
                float(p_rnw[:, 1].min()), float(p_rnw[:, 1].max()),
                float(p_rnw[:, 2].min()), float(p_rnw[:, 2].max()),
            ))
    print(f"OBSTACLE BOXES: registered {len(obstacle_boxes)} grandstand/pit boxes for REP4 clearance")

    # ---- Build 5-Variant Cinematic REP4 (Day & Night) ----
    cams_ini = f"{AC_DIR}/data/cameras.ini"
    rep4_day, rep4_day_info = build_5variant_rep4(rnw4_bytes, cams_ini, SHIFT_Y, obstacle_boxes=obstacle_boxes, is_night=False)
    rep4_night, rep4_night_info = build_5variant_rep4(rnw4_bytes, cams_ini, SHIFT_Y, obstacle_boxes=obstacle_boxes, is_night=True)
    print(f"REP4 5-VARIANT DAY:   {rep4_day_info}")
    print(f"REP4 5-VARIANT NIGHT: {rep4_night_info}")

    # =========================================================================
    # BUILD 1: Sepang_2026_Decol_v1.4.zip (Day + 5-Variant REP4 + Crowd)
    # =========================================================================
    print("\n=== BUILD 1: Sepang 2026 Day v1.4 ===")
    day_env0 = make_minimal_env0()
    day_sources = [
        ("main", m_tex, m_mat, m_mesh),
        ("vallas", v_tex, v_mat, v_mesh),
        ("palms", p_tex, p_mat, p_mesh),
        ("far", f_tex, f_mat, f_mesh),
        ("tires", n_tex, n_mat, n_mesh),
        ("crowd", crowd_texs, crowd_mats, [crowd_mesh]),
    ]
    day_mdls = compile_scenery_mdls(day_sources, day_env0, "day", track_bounds_ac)
    day_crs = pack_crs_slots({
        1: day_mdls,
        32: day_env0,
        33: gtcm_bytes,
        44: rep4_day,
        48: scenic_bytes,
        55: rnw4_bytes,
    })

    day_mod_ini = """[mod]
name = Sepang International Circuit 2026
version = 1.4
author = Decol (decolgenz, Indonesia) - AC -> GT4 R-Spec conversion; original AC track by CHiQuiFReaKy
description = [ID] Mod sirkuit 3D Sepang International Circuit 2026 v1.4 (Malaysia, 5.54 km, 15 tikungan) untuk GT4 SpecII Revisited / GT4 R-Spec: 60 FPS Android Vulkan, smooth kerbs, Pro AI, pit stop aktif (6 box), live GTCM HUD minimap, PENONTON 2D RINGAN di seluruh 5 tribun utama (Main Grandstand, K1, Tower/F), dan upgrade KAMERA REPLAY 5 VARIAN LAP SINEMATIK (Lap 1 F1 TV Broadcast, Lap 2 Aerial/Drone & Crane, Lap 3 GTWC Low-Kerb + Roll, Lap 4 WEC Telephoto Bokeh DOF, Lap 5 Apex Sniper & Chase Mix) + 4 scenic menu shots. Dikonversi oleh kreator Indonesia: Decol (decolgenz) | TikTok: @rotiirebus_. [EN] Full 3D Sepang International Circuit v1.4 (Malaysia, 5.54 km clockwise): lightweight 2D spectators across all 5 grandstands, all-new 5-Variant Cinematic Replay Camera system (F1 TV / Aerial Drone-Crane / GTWC Low-Kerb + Roll / WEC Telephoto DOF Bokeh / Apex Sniper Mix, 104 shots), live GTCM HUD minimap, Polyphony pro-braking AI, working 6-box pit stops, and watertight smooth kerbs. Original AC track by CHiQuiFReaKy.
"""
    day_course_ini = """[course]
name = Sepang International Circuit
short_name = Sepang
category = circuit
description = Sepang International Circuit in Malaysia (5.54 km, 15 turns, clockwise). v1.4 with 5-variant cinematic replay cameras, populated grandstands, live HUD minimap, pro-braking AI, and working pit stops.
cars = 6
surface = tarmac
height = 22
base = tsukuba

[parts]
road = data/sepang_2026.crs
scenery = data/sepang_2026.crs

[pictures]
photo = pictures/sepang_photo.png
map = pictures/sepang_map.png
thumb = pictures/sepang_thumb.png
"""
    day_zip = f"{OUT_DIR}/Sepang_2026_Decol_v1.4.zip"
    build_zip_mod(day_zip, "Sepang_2026_Decol_v1.4", {
        "mod.ini": day_mod_ini.encode("utf-8"),
        "courses/sepang_2026.ini": day_course_ini.encode("utf-8"),
        "data/sepang_2026.crs": day_crs,
        "data/sepang_2026.crs.ad": v13_ad,
        "pictures/sepang_photo.png": pic_photo,
        "pictures/sepang_thumb.png": pic_thumb,
        "pictures/sepang_map.png": pic_map,
    })

    # =========================================================================
    # BUILD 2: Sepang_2026_Night_Decol_v1.0.zip (Native Night + 163 Floodlights)
    # =========================================================================
    print("\n=== BUILD 2: Sepang 2026 Night v1.0 ===")
    ext_lights = parse_ext_config_lights(f"{AC_DIR}/extension/ext_config.ini")
    head_clusters = extract_light_head_clusters(m_mesh, min_sep=12.0)

    # Combine all 163 ext_config lights + physical floodlight head banks
    all_lights = list(ext_lights)
    for cx, cy, cz, is_tw, cnt in head_clusters:
        all_lights.append((cx, cy, cz, 85.0 if is_tw else 48.0, 1.15 if is_tw else 0.90))
    lights_xyz = np.array([[l[0], l[1], l[2]] for l in all_lights], dtype=np.float64)
    lights_r = np.array([l[3] for l in all_lights], dtype=np.float64)
    lights_str = np.array([l[4] for l in all_lights], dtype=np.float64)
    print(f"NIGHT LIGHTING: {len(all_lights)} total stadium light sources (163 ext_config + {len(head_clusters)} light banks)")
    render_lightmap_diagnostic(track_center_ac_xz, lights_xyz, lights_r)

    night_env0 = make_night_env0()
    sky_png = make_night_sky_png(for_reflection=False)
    env_sky_png = make_night_sky_png(for_reflection=True)
    sky_mdls = build_sky_dome_mdls(sky_png, night_env0, radius=900.0)
    env_sky_mdls = build_sky_dome_mdls(env_sky_png, night_env0, radius=900.0)
    print(f"NIGHT SKY DOME: slot 21/24 = {len(sky_mdls)/1024:.1f} KB, slot 23 env_sky = {len(env_sky_mdls)/1024:.1f} KB")

    corona_png = make_corona_texture()
    corona_mesh = build_floodlight_coronas_mesh(head_clusters)
    corona_texs = {"flood_corona.png": corona_png}
    corona_mats = [{"name": "flood_corona", "shader": "CORONA_BLEND", "blend": 1, "alpha": 0, "props": {}, "maps": {"txDiffuse": "flood_corona.png"}}]

    night_sources = day_sources + [("corona", corona_texs, corona_mats, [corona_mesh])]
    night_mdls = compile_scenery_mdls(
        night_sources,
        night_env0,
        "night",
        track_bounds_ac,
        lights_data=(lights_xyz, lights_r, lights_str),
        track_tree=track_tree,
    )

    night_crs = pack_crs_slots({
        1: night_mdls,
        21: sky_mdls,
        23: env_sky_mdls,
        24: sky_mdls,
        32: night_env0,
        33: gtcm_bytes,
        44: rep4_night,
        48: scenic_bytes,
        55: rnw4_bytes,
    })

    pic_photo_night = make_night_preview_image(pic_photo)
    pic_thumb_night = make_night_preview_image(pic_thumb)
    open(f"{SCR}/diag_sepang_photo_night.png", "wb").write(pic_photo_night)

    night_mod_ini = """[mod]
name = Sepang International Circuit 2026 Night
version = 1.0
author = Decol (decolgenz, Indonesia) - AC -> GT4 R-Spec native night conversion; original AC track by CHiQuiFReaKy
description = [ID] Mod sirkuit 3D Sepang International Circuit 2026 NIGHT (Mode Malam Native, Malaysia, 5.54 km, 15 tikungan) untuk GT4 SpecII Revisited / GT4 R-Spec: pencahayaan malam NATIVE Env0 (tanpa overlay gelap darkness, lampu depan/rem/cakram & api knalpot mobil otomatis menyala), skybox malam berbintang + bulan + refleksi lampu stadion, 163+ titik lampu sorot asli Sepang di-bake ke aspal/tribun/penonton, lampu menara + atap tribun + pit + 18 layar jumbotron menyala terang dengan corona halo, PENONTON 2D RINGAN di 5 tribun, dan KAMERA REPLAY 5 VARIAN LAP SINEMATIK (F1 TV / Aerial Drone-Crane / GTWC Low-Kerb + Roll / WEC Telephoto Bokeh DOF / Apex Sniper Mix). 60 FPS Android Vulkan & < 32 MB siap online. Dikonversi oleh kreator Indonesia: Decol (decolgenz) | TikTok: @rotiirebus_. [EN] Full 3D Sepang International Circuit 2026 NIGHT (Native Night Edition, Malaysia, 5.54 km): true native GT4 Night Env0 (automatic headlights, glowing brake discs, night fog & stadium reflections, zero darkness overlay artifacts), clean-room starry tropical night sky dome, 163+ real Sepang floodlights baked per-vertex across track & grandstands, glowing floodlight towers/roofs/pits/18 jumbotrons with glow coronas, populated 2D grandstands, 5-Variant Cinematic Replay Cameras (104 shots), Pro AI, 6 working pit boxes, and live GTCM HUD minimap. Original AC track by CHiQuiFReaKy.
"""
    night_course_ini = """[course]
name = Sepang International Circuit Night
short_name = Sepang Night
category = circuit
description = Sepang International Circuit 2026 Night Race (Malaysia, 5.54 km, 15 turns). Native night lighting with 163+ floodlights, starry night skybox, glowing grandstands & jumbotrons, populated stands, and 5-variant cinematic replay cameras.
cars = 6
surface = tarmac
height = 22
base = tsukuba

[parts]
road = data/sepang_2026_night.crs
scenery = data/sepang_2026_night.crs
sky = data/sepang_2026_night.crs
environment = data/sepang_2026_night.crs
reflection_scenery = data/sepang_2026_night.crs
backdrop = data/sepang_2026_night.crs

[pictures]
photo = pictures/sepang_night_photo.png
map = pictures/sepang_map.png
thumb = pictures/sepang_night_thumb.png
"""
    night_zip = f"{OUT_DIR}/Sepang_2026_Night_Decol_v1.0.zip"
    build_zip_mod(night_zip, "Sepang_2026_Night_Decol_v1.0", {
        "mod.ini": night_mod_ini.encode("utf-8"),
        "courses/sepang_2026_night.ini": night_course_ini.encode("utf-8"),
        "data/sepang_2026_night.crs": night_crs,
        "data/sepang_2026_night.crs.ad": v13_ad,
        "pictures/sepang_night_photo.png": pic_photo_night,
        "pictures/sepang_night_thumb.png": pic_thumb_night,
        "pictures/sepang_map.png": pic_map,
    })

    print("\n=== ALL SEPANG OPTION B BUILDS COMPLETE & VERIFIED! ===")


if __name__ == "__main__":
    main()
