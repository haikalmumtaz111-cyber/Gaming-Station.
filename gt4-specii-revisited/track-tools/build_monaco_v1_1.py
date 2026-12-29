import base64, fnmatch, io, json, math, os, re, shutil, struct, subprocess, zipfile
from collections import defaultdict
import numpy as np
from scipy import ndimage
from scipy.spatial import cKDTree
from PIL import Image, ImageDraw

GT4TOOL = os.environ.get("GT4TOOL", "/tmp/gt4r_bin/gt4-specii-v1.2.0-rc1-linux-x86_64/bin/gt4tool")
SCR = os.environ.get("MONACO_WORK_DIR", os.path.abspath("./work/monaco"))
BASE = os.environ.get("MONACO_AC_DIR", f"{SCR}/ac_extracted/monaco_gp22")
MOD_NAME = "Monaco_2022_Decol_v1.1"
MOD_DIR = f"{SCR}/{MOD_NAME}"
if os.path.exists(MOD_DIR):
    shutil.rmtree(MOD_DIR)
os.makedirs(f"{MOD_DIR}/data", exist_ok=True)
os.makedirs(f"{MOD_DIR}/courses", exist_ok=True)
os.makedirs(f"{MOD_DIR}/pictures", exist_ok=True)

def u16(v): return struct.pack("<H", v & 0xFFFF)
def u32(v): return struct.pack("<I", v & 0xFFFFFFFF)
def f32(v): return struct.pack("<f", float(v))
def rd16(b,o): return struct.unpack_from("<H", b, o)[0]
def rd32(b,o): return struct.unpack_from("<I", b, o)[0]
def rdf(b,o):  return struct.unpack_from("<f", b, o)[0]
def putf(b,o,v): struct.pack_into("<f", b, o, float(v))

# ---- 1. Minimal clean-room GT4 template blobs ----
def make_minimal_mdls():
    b = bytearray(0x160)
    b[0:4] = b"MDLS"
    b[0x16:0x18] = u16(1); b[0x18:0x1A] = u16(1); b[0x1A:0x1C] = u16(1)
    b[0x38:0x3C] = u32(0x80); b[0x3C:0x40] = u32(0xB0); b[0x40:0x44] = u32(0xC0)
    b[0x80+0x08:0x80+0x0C] = f32(10.0)
    b[0x80+0x18:0x80+0x1C] = u32(0x110)
    b[0xB0:0xB4] = u32(0x140)
    for k in range(4): b[0xC0+0x10+4*k:0xC0+0x14+4*k] = f32(1.0)
    b[0x110:0x113] = bytes([0x04, 0x00, 0x00])
    b[0x140+8:0x140+10] = u16(0); b[0x140+10:0x140+12] = u16(1)
    b[0x140+12:0x140+14] = u16(3); b[0x140+14:0x140+16] = u16(1)
    p = bytearray()
    p += u32(((0x60|(2<<2))<<24)|(1<<16)|0x80C0) + u32(0x8003) + u32(0x30064000) + u32(0x412)
    p += u32(((0x60|(2<<2))<<24)|(3<<16)|0x8000) + f32(0)*3 + f32(1)+f32(0)*2 + f32(0)*2+f32(1)
    p += u32(((0x60|(3<<2)|2)<<24)|(3<<16)|0x8080) + bytes([0x80]*12)
    p += u32(((0x60|2)<<24)|(2<<16)|0x8040) + bytes([1,3,0,0])
    while len(p) & 15: p.append(0)
    b[0x140+0x10:0x140+0x18] = u32(0x20) + u16(len(p)//16) + u16(0)
    b += p
    while len(b) & 15: b.append(0)
    b[4:8] = u32(len(b)); b[0x10:0x14] = u32(len(b))
    return bytes(b)

def make_minimal_env0():
    b = bytearray(0x60); b[0:4] = b"Env0"
    b[0x38:0x3C] = f32(2.0); b[0x3C:0x40] = f32(2.0)
    return bytes(b)

def make_minimal_rnw4(s1_frac, s2_frac):
    b = bytearray(0xA0); b[0:4] = b"RNW4"
    b[0x10:0x14] = u32(4); b[0x14:0x18] = f32(20.0); b[0x1C:0x20] = f32(20.0)
    for i, v in enumerate([0,0,0, 10,1,10]): b[0x20+4*i:0x24+4*i] = f32(v)
    def al16():
        while len(b) & 15: b.append(0)
    lists_at = len(b); sp_at = lists_at + 16
    b += u32(2) + u32(sp_at) + u32(0) + u32(0) + f32(20.0*s1_frac) + f32(20.0*s2_frac); al16()
    grid_at = len(b); b += f32(5)+f32(0)+f32(2)+f32(0); al16()
    cp_at = len(b)
    b += f32(0)*3 + f32(5)+f32(0)*2 + f32(10)+f32(0)*2 + f32(0)
    b += f32(0)*2+f32(10) + f32(5)+f32(0)+f32(10) + f32(10)+f32(0)+f32(10) + f32(10); al16()
    lk_at = len(b); b += u16(0)+u16(1); al16()
    vert_at = len(b)
    for x, y, z in [(0,0,0),(10,0,0),(0,0,10),(10,0,10)]:
        b += f32(x)+f32(y)+f32(z) + struct.pack("<hBB", -1, 255, 0x80|127)
    tri_at = len(b)
    b += u16(0)+u16(2)+u16(1)+bytes([0,0])+u32(0) + u16(1)+u16(2)+u16(3)+bytes([0,0])+u32(0)
    tree_at = len(b); b += bytes([0x20]); al16()
    cl_at = len(b); c_list_at = cl_at + 32
    b += (u16(2)+u16(2)+u16(0)+u16(0)+u32(c_list_at)+u32(0))*2 + u16(0)+u16(1); al16()
    wall_at = len(b); b += f32(0)*3+u32(2) + f32(0)*2+f32(10)+u32(0xFFFE); al16()
    wlk_at = len(b); b += u16(0)+u16(1); al16()
    pit_at = len(b); b += f32(5)+f32(0)+f32(5)+f32(0); al16()
    b[0x08:0x0C] = u32(len(b))
    b[0x38:0x3A]=u16(1); b[0x58:0x5C]=u32(lists_at)
    b[0x3A:0x3C]=u16(1); b[0x5C:0x60]=u32(grid_at)
    b[0x3C:0x3E]=u16(2); b[0x60:0x64]=u32(cp_at)
    b[0x3E:0x40]=u16(2); b[0x64:0x68]=u32(lk_at)
    b[0x46:0x48]=u16(4); b[0x74:0x78]=u32(vert_at)
    b[0x48:0x4A]=u16(2); b[0x78:0x7C]=u32(tri_at)
    b[0x4A:0x4C]=u16(2); b[0x7C:0x80]=u32(cl_at)
    b[0x4C:0x4E]=u16(1); b[0x80:0x84]=u32(tree_at)
    b[0x4E:0x50]=u16(2); b[0x84:0x88]=u32(wall_at)
    b[0x88:0x8C]=u32(2); b[0x8C:0x90]=u32(wlk_at)
    b[0x52:0x54]=u16(1); b[0x90:0x94]=u32(pit_at)
    return bytes(b)

def make_minimal_ad():
    adln = bytearray(0x80); adln[0:4] = b"ADLN"
    adln[0x0C:0x10] = u32(len(adln)); adln[0x14:0x18] = u32(8); adln[0x18:0x1C] = u32(0x30)
    hdr = bytearray(0x80); hdr[4:8] = u32(0x80)
    return bytes(hdr + adln)

# ---- 2. Generic KN5 loader ----
def load_kn5(path, read_tex=True, include_invisible=False):
    data = open(path, "rb").read()
    pos = 6; ver, = struct.unpack_from("<i", data, pos); pos += 4
    if ver >= 6: pos += 4
    def rd_str():
        nonlocal pos
        n, = struct.unpack_from("<i", data, pos); pos += 4
        s = data[pos:pos+n].decode("utf-8", errors="replace"); pos += n
        return s
    n_tex, = struct.unpack_from("<i", data, pos); pos += 4
    texs = {}
    for _ in range(n_tex):
        pos += 4; tn = rd_str(); ts, = struct.unpack_from("<i", data, pos); pos += 4
        if read_tex: texs[tn] = data[pos:pos+ts]
        pos += ts
    n_mat, = struct.unpack_from("<i", data, pos); pos += 4
    mats = []
    for _ in range(n_mat):
        mn = rd_str(); sh = rd_str(); bl, al = data[pos], data[pos+1]; pos += 2
        if ver >= 5: pos += 4
        np_, = struct.unpack_from("<i", data, pos); pos += 4
        for _ in range(np_): _ = rd_str(); pos += 40
        nm, = struct.unpack_from("<i", data, pos); pos += 4
        maps = {}
        for _ in range(nm): mpn = rd_str(); pos += 4; maps[mpn] = rd_str()
        mats.append({"name": mn, "shader": sh, "blend": bl, "alpha": al, "maps": maps})
    meshes = []; empties = {}
    def rd_node(pmat):
        nonlocal pos
        nc, = struct.unpack_from("<i", data, pos); pos += 4
        name = rd_str(); nch, = struct.unpack_from("<i", data, pos); pos += 4; act = data[pos]; pos += 1
        cmat = pmat
        if nc == 1:
            m = np.array(struct.unpack_from("<16f", data, pos), dtype=np.float64).reshape(4,4); pos += 64
            cmat = m @ pmat
            if name.startswith("AC_"): empties[name] = cmat
        elif nc == 2:
            cs, vis, transp = data[pos], data[pos+1], data[pos+2]; pos += 3
            nv, = struct.unpack_from("<i", data, pos); pos += 4
            vr = np.frombuffer(data, dtype="<f4", offset=pos, count=nv*11).reshape(nv, 11)
            vp = (vr[:,0:3].astype(np.float64) @ cmat[:3,:3]) + cmat[3,:3]
            vn = vr[:,3:6].astype(np.float64) @ cmat[:3,:3]
            vu = vr[:,6:8].astype(np.float32).copy()
            pos += nv * 44
            ni, = struct.unpack_from("<i", data, pos); pos += 4
            ix = np.frombuffer(data, dtype="<u2", offset=pos, count=ni).reshape(-1, 3).copy()
            pos += ni * 2
            mat_id, _ = struct.unpack_from("<ii", data, pos); pos += 8 + 25
            if act and len(ix) > 0 and (include_invisible or vis):
                meshes.append({"name": name, "pos": vp, "nrm": vn, "uv": vu, "idx": ix, "mat_id": mat_id})
        elif nc == 3:
            pos += 3; nb, = struct.unpack_from("<i", data, pos); pos += 4
            for _ in range(nb): _ = rd_str(); pos += 64
            nv, = struct.unpack_from("<i", data, pos); pos += 4 + nv*76
            ni, = struct.unpack_from("<i", data, pos); pos += 4 + ni*2 + 8
        for _ in range(nch): rd_node(cmat)
    rd_node(np.eye(4))
    return texs, mats, meshes, empties

print("Loading Monaco F1 2022 KN5 files...", flush=True)
_, _, wall_meshes, _ = load_kn5(f"{BASE}/monacophysics.kn5", read_tex=False, include_invisible=True)
_, _, _, empties = load_kn5(f"{BASE}/monacostartobjects.kn5", read_tex=False, include_invisible=True)
main_texs, main_mats, main_meshes, _ = load_kn5(f"{BASE}/07_monaco_gp22.kn5", read_tex=True, include_invisible=False)
spon_texs, spon_mats, spon_meshes, _ = load_kn5(f"{BASE}/sponsors2022.kn5", read_tex=True, include_invisible=False)
ppl_texs,  ppl_mats,  ppl_meshes,  _ = load_kn5(f"{BASE}/people2022.kn5", read_tex=True, include_invisible=False)
lgt_texs,  lgt_mats,  lgt_meshes,  _ = load_kn5(f"{BASE}/100.kn5", read_tex=True, include_invisible=False)

# Parse Pyyer's ext_config hidden meshes (old sponsors & old screens) so sponsors2022 renders cleanly!
def load_hidden_patterns():
    pats = []
    for fn in ("ext_config-pyyer-monaco-sponsors.ini", "ext_config-pyyer-monaco-displays.ini"):
        fp = f"{BASE}/extension/{fn}"
        if not os.path.exists(fp): continue
        for line in open(fp, errors="ignore").read().splitlines():
            m = re.match(r"^\s*(BridgesSponsorsToHide|RailSponsorsTohide|OtherSponsorsToHide|OriginalScreenMeshes)\s*=\s*(.+)$", line)
            if m:
                for it in m.group(2).split(","):
                    it = it.strip()
                    if it: pats.append(it)
    return pats

HIDDEN_PATS = load_hidden_patterns()
def is_hidden_old_sponsor(name):
    for p in HIDDEN_PATS:
        if "?" in p or "*" in p:
            if fnmatch.fnmatch(name, p): return True
        elif name == p:
            return True
    return False

# Classify road physics meshes inside 07_monaco_gp22.kn5
def is_tarmac_mesh(nm):
    if not re.match(r"^\d+", nm): return False
    u = nm.upper()
    return any(k in u for k in ("TARMAC", "GRIP", "MEDIOG", "TOMB", "PEN01"))

def is_pit_mesh(nm):
    return bool(re.match(r"^\d+", nm)) and ("PITLANE" in nm.upper())

def is_offtrack_mesh(nm):
    return bool(re.match(r"^\d+", nm)) and ("OFFTRACK" in nm.upper())

def is_kerb_mesh(nm):
    return bool(re.match(r"^\d+", nm)) and ("KERB" in nm.upper()) and (nm != "01KERB2")

tarm_all = np.vstack([m["pos"] for m in main_meshes if is_tarmac_mesh(m["name"]) or is_pit_mesh(m["name"])])
SHIFT_Y = float(-tarm_all[:, 1].min() + 5.0)
SHIFT = np.array([0.0, SHIFT_Y, 0.0], dtype=np.float64)
ELEV_CHANGE = float(tarm_all[:, 1].max() - tarm_all[:, 1].min())
print(f"World SHIFT_Y = {SHIFT_Y:.3f}m, tarmac Y -> [5.00, {tarm_all[:,1].max()+SHIFT_Y:.2f}]m (elev={ELEV_CHANGE:.1f}m)")

# ---- 3. Load AC fast_lane.ai & pit_lane.ai ----
ai_raw = open(f"{BASE}/ai/fast_lane.ai", "rb").read()
_, ai_cnt, _, _ = struct.unpack_from("<4i", ai_raw, 0)
ai_pts = np.frombuffer(ai_raw, dtype=np.dtype([("x","<f4"),("y","<f4"),("z","<f4"),("dist","<f4"),("id","<i4")]), offset=16, count=ai_cnt)
ai_det = np.frombuffer(ai_raw, dtype="<f4", offset=16 + ai_cnt*20, count=ai_cnt*18).reshape(ai_cnt, 18)
fl_all_xz = np.stack([ai_pts["x"], ai_pts["z"]], axis=1).astype(np.float64)

pai_raw = open(f"{BASE}/ai/pit_lane.ai", "rb").read()
_, pai_cnt, _, _ = struct.unpack_from("<4i", pai_raw, 0)
pai_pts = np.frombuffer(pai_raw, dtype=np.dtype([("x","<f4"),("y","<f4"),("z","<f4"),("dist","<f4"),("id","<i4")]), offset=16, count=pai_cnt)
pit_ai_xz = np.stack([pai_pts["x"], pai_pts["z"]], axis=1).astype(np.float64)

t0_mid = 0.5 * (empties["AC_TIME_0_L"][3, :3] + empties["AC_TIME_0_R"][3, :3])
i_start = int(np.argmin(np.hypot(fl_all_xz[:,0] - t0_mid[0], fl_all_xz[:,1] - t0_mid[2])))
raw_xz = np.roll(fl_all_xz, -i_start, axis=0)
raw_wl = np.roll(ai_det[:, 6].astype(np.float64), -i_start, axis=0)
raw_wr = np.roll(ai_det[:, 7].astype(np.float64), -i_start, axis=0)

seg_d = np.hypot(np.diff(raw_xz[:,0], append=raw_xz[0,0]), np.diff(raw_xz[:,1], append=raw_xz[0,1]))
cum_d = np.concatenate([[0.0], np.cumsum(seg_d[:-1])])
total_ai_len = float(np.sum(seg_d))

def interp_loop(arr, s_vals):
    xp = np.append(cum_d, total_ai_len)
    if arr.ndim == 1:
        return np.interp(s_vals % total_ai_len, xp, np.append(arr, arr[0]))
    out = np.zeros((len(s_vals), arr.shape[1]), dtype=np.float64)
    for c in range(arr.shape[1]):
        out[:, c] = np.interp(s_vals % total_ai_len, xp, np.append(arr[:, c], arr[0, c]))
    return out

N_ST = 320
target_s = np.linspace(0.0, total_ai_len, N_ST, endpoint=False)
fl_xz = interp_loop(raw_xz, target_s)
fl_wl = interp_loop(raw_wl, target_s)
fl_wr = interp_loop(raw_wr, target_s)
fwd = np.roll(fl_xz, -1, axis=0) - np.roll(fl_xz, 1, axis=0)
fwd /= np.linalg.norm(fwd, axis=1, keepdims=True)
left_dir = np.stack([fwd[:, 1], -fwd[:, 0]], axis=1)
center_xz = fl_xz + left_dir * ((fl_wl - fl_wr) * 0.5)[:, None]

def sector_frac(ln, rn):
    mid = 0.5 * (empties[ln][3, :3] + empties[rn][3, :3])
    return int(np.argmin(np.hypot(fl_xz[:,0] - mid[0], fl_xz[:,1] - mid[2]))) / float(N_ST)
s1_frac = sector_frac("AC_TIME_1_L", "AC_TIME_1_R")
s2_frac = sector_frac("AC_TIME_2_L", "AC_TIME_2_R")
print(f"Monaco fast_lane.ai: len={total_ai_len:.1f}m, S1={s1_frac*100:.1f}%, S2={s2_frac*100:.1f}%")

# ---- 4. Extract EXACT 3 closed barrier loops from monacophysics.kn5 ----
wall_segs = []
for m in wall_meshes:
    if "wall" not in m["name"].lower(): continue
    p, ix = m["pos"], m["idx"]
    xz_to_miny = {}
    for i in range(len(p)):
        key = (round(float(p[i,0]), 2), round(float(p[i,2]), 2))
        if key not in xz_to_miny or p[i,1] < xz_to_miny[key]:
            xz_to_miny[key] = float(p[i,1])
    seen_e = set()
    for a, b, c in ix:
        for u, v in ((a,b),(b,c),(c,a)):
            du, dv = p[u], p[v]; hl = math.hypot(du[0]-dv[0], du[2]-dv[2])
            if hl > 0.12 and abs(du[1]-dv[1]) < hl*0.65 + 0.50:
                ku = (round(float(du[0]),2), round(float(du[2]),2))
                kv = (round(float(dv[0]),2), round(float(dv[2]),2))
                if ku != kv and du[1] <= xz_to_miny[ku]+0.65 and dv[1] <= xz_to_miny[kv]+0.65:
                    ek = (min(ku,kv), max(ku,kv))
                    if ek not in seen_e:
                        seen_e.add(ek); wall_segs.append((ku, kv))

pts_list = []; pt_map = {}
def get_pid(q):
    if q in pt_map: return pt_map[q]
    for idx, (x, z) in enumerate(pts_list):
        if math.hypot(x-q[0], z-q[1]) < 0.25:
            pt_map[q] = idx; return idx
    idx = len(pts_list); pts_list.append(q); pt_map[q] = idx; return idx

adj = defaultdict(set)
for a, b in wall_segs:
    ia, ib = get_pid(a), get_pid(b)
    if ia != ib: adj[ia].add(ib); adj[ib].add(ia)

# Close the single 2.51m inner wall gap cleanly
deg1 = [u for u in range(len(pts_list)) if len(adj[u]) == 1]
assert len(deg1) == 2, f"Expected 2 degree-1 endpoints in Monaco inner wall, got {len(deg1)}"
adj[deg1[0]].add(deg1[1]); adj[deg1[1]].add(deg1[0])

def trace_cycle(start_node):
    cycle = [start_node]
    prev = None
    cur = start_node
    while True:
        nbs = list(adj[cur])
        nxt = nbs[0] if nbs[0] != prev else (nbs[1] if len(nbs) > 1 else None)
        if nxt is None or nxt == start_node:
            break
        cycle.append(nxt)
        prev, cur = cur, nxt
    return np.array([pts_list[u] for u in cycle], dtype=np.float64)

vis_n = set(); raw_loops = []
for node in range(len(pts_list)):
    if node in vis_n or not adj[node]: continue
    st = [node]; comp = []
    while st:
        u = st.pop()
        if u in vis_n: continue
        vis_n.add(u); comp.append(u)
        for v in adj[u]:
            if v not in vis_n: st.append(v)
    assert all(len(adj[u]) == 2 for u in comp), f"Non-cycle wall component!"
    loop = trace_cycle(comp[0])
    area = float(0.5 * np.sum(loop[:,0]*np.roll(loop,-1,0)[:,1] - np.roll(loop,-1,0)[:,0]*loop[:,1]))
    raw_loops.append((abs(area), area, loop))

raw_loops.sort(key=lambda x: x[0], reverse=True)
assert len(raw_loops) == 3, f"Expected 3 exact wall loops, got {len(raw_loops)}"

def orient_loop(pts, want_positive_area):
    area = float(0.5 * np.sum(pts[:,0]*np.roll(pts,-1,0)[:,1] - np.roll(pts,-1,0)[:,0]*pts[:,1]))
    if (want_positive_area and area < 0) or ((not want_positive_area) and area > 0):
        pts = pts[::-1].copy()
        area = -area
    return pts, area

wall_outer_xz, area0 = orient_loop(raw_loops[0][2], want_positive_area=False)
wall_inner_xz, area1 = orient_loop(raw_loops[1][2], want_positive_area=True)
wall_pit_xz,   area2 = orient_loop(raw_loops[2][2], want_positive_area=True)
ALL_WALLS = [wall_outer_xz, wall_inner_xz, wall_pit_xz]
print("EXACT monacophysics.kn5 WALL LOOPS:")
print(f"  wall 0 (outer)   : {len(wall_outer_xz):3d} pts, signed_area={area0:+.1f}")
print(f"  wall 1 (inner)   : {len(wall_inner_xz):3d} pts, signed_area={area1:+.1f}")
print(f"  wall 2 (pitwall) : {len(wall_pit_xz):3d} pts, signed_area={area2:+.1f}")

def scross(a, b, c, d):
    ab = b-a; cd = d-c; den = ab[0]*cd[1] - ab[1]*cd[0]
    if abs(den) < 1e-9: return False
    ac = c-a; t = (ac[0]*cd[1]-ac[1]*cd[0])/den; u = (ac[0]*ab[1]-ac[1]*ab[0])/den
    return 0.0 <= t <= 1.0 and 0.0 <= u <= 1.0

def count_wall_crossings_vec(path_xz, closed=False):
    P = path_xz if closed else path_xz[:-1]
    Q = np.roll(path_xz, -1, axis=0) if closed else path_xz[1:]
    PQ = Q - P
    hits = 0
    for w in ALL_WALLS:
        wa = w; wb = np.roll(w, -1, axis=0); wab = wb - wa
        for s0 in range(0, len(P), 256):
            s1 = min(len(P), s0 + 256)
            Pb, PQb = P[s0:s1], PQ[s0:s1]
            den = PQb[:, None, 0]*wab[None, :, 1] - PQb[:, None, 1]*wab[None, :, 0]
            acx = wa[None, :, 0] - Pb[:, None, 0]; acy = wa[None, :, 1] - Pb[:, None, 1]
            sden = np.where(np.abs(den) < 1e-9, 1.0, den)
            t = (acx*wab[None, :, 1] - acy*wab[None, :, 0]) / sden
            u = (acx*PQb[:, None, 1] - acy*PQb[:, None, 0]) / sden
            hits += int(((np.abs(den) >= 1e-9) & (t >= 0.0) & (t <= 1.0) & (u >= 0.0) & (u <= 1.0)).sum())
    return hits

fl_cross = count_wall_crossings_vec(fl_all_xz, closed=True)
pit_cross = count_wall_crossings_vec(pit_ai_xz[300:600], closed=False)
print(f"WALL CROSSINGS CHECK: fast_lane={fl_cross}, pit_lane[300..600]={pit_cross}")
assert fl_cross == 0 and pit_cross == 0, "Wall crosses drivable racing or pit line!"

# ---- 5. Rasterize surfaces & build watertight smooth heightfield road (< 65,535 tris) ----
xmin = float(min(wall_outer_xz[:,0].min(), tarm_all[:,0].min())) - 25.0
xmax = float(max(wall_outer_xz[:,0].max(), tarm_all[:,0].max())) + 25.0
zmin = float(min(wall_outer_xz[:,1].min(), tarm_all[:,2].min())) - 25.0
zmax = float(max(wall_outer_xz[:,1].max(), tarm_all[:,2].max())) + 25.0
RES = 0.5
RW, RH = int((xmax - xmin) / RES), int((zmax - zmin) / RES)

def raster_pred(pred):
    im = Image.new("L", (RW, RH), 0); dr = ImageDraw.Draw(im)
    for m in main_meshes:
        if not pred(m["name"]): continue
        p, ix = m["pos"], m["idx"]
        px = (p[:,0] - xmin)/RES; pz = (p[:,2] - zmin)/RES
        for a, b, c in ix:
            dr.polygon([(px[a],pz[a]), (px[b],pz[b]), (px[c],pz[c])], fill=255)
    return np.array(im) > 127

def poly_mask(pts):
    im = Image.new("L", (RW, RH), 0); dr = ImageDraw.Draw(im)
    dr.polygon([((x-xmin)/RES, (z-zmin)/RES) for x, z in pts], fill=255)
    return np.array(im) > 127

m_tarm = raster_pred(is_tarmac_mesh)
m_off  = raster_pred(is_offtrack_mesh)
m_kerb = raster_pred(is_kerb_mesh)
m_pit  = raster_pred(is_pit_mesh)

# Strict drivable corridor between outer wall and inner wall
corridor_m = poly_mask(wall_outer_xz) & (~poly_mask(wall_inner_xz))

# Surface priority: street runoff/escape (2 tarmac!) < kerbs (3) < pit lane (4)
# Note: Monaco is an all-tarmac/concrete street circuit (no grass infield!)
surf_map = np.zeros((RH, RW), dtype=np.uint8)
surf_map[corridor_m] = 2
surf_map[m_off | m_tarm] = 2
surf_map[m_kerb] = 3

# Exact Pit Lane Surface (code 4) STRICTLY on the pit-lane side of wall 2 (pit_ai[340..540])!
pit_core_xz = pit_ai_xz[340:540]
pit_core_tree = cKDTree(pit_core_xz)
pit_rib_im = Image.new("L", (RW, RH), 0); prdr = ImageDraw.Draw(pit_rib_im)
prdr.line([((p[0]-xmin)/RES, (p[1]-zmin)/RES) for p in pit_core_xz], fill=255, width=int(24.0/RES))
pit_cand_m = (np.array(pit_rib_im) > 127) | m_pit
py_i, px_i = np.where(pit_cand_m & corridor_m)
cand_xz = np.stack([xmin + px_i*RES, zmin + py_i*RES], axis=1)
d_pit_c, idx_pit_c = pit_core_tree.query(cand_xz)

# Reject any pixel whose segment to pit_core_xz crosses wall_pit_xz OR wall_inner_xz (keeps Swimming Pool & Main Straight 100% clean!)
wp_all_a = np.vstack([wall_pit_xz, wall_inner_xz])
wp_all_b = np.vstack([np.roll(wall_pit_xz, -1, axis=0), np.roll(wall_inner_xz, -1, axis=0)])
wp_all_ab = wp_all_b - wp_all_a
pit_keep = np.zeros(len(cand_xz), dtype=bool)
for s0 in range(0, len(cand_xz), 2048):
    s1 = min(len(cand_xz), s0 + 2048)
    P = cand_xz[s0:s1]
    Q = pit_core_xz[idx_pit_c[s0:s1]]
    d_ok = d_pit_c[s0:s1] <= 12.5
    if not d_ok.any(): continue
    Pb = P[d_ok]; Qb = Q[d_ok]; PQ = Qb - Pb
    den = PQ[:, None, 0]*wp_all_ab[None, :, 1] - PQ[:, None, 1]*wp_all_ab[None, :, 0]
    acx = wp_all_a[None, :, 0] - Pb[:, None, 0]
    acy = wp_all_a[None, :, 1] - Pb[:, None, 1]
    safe_den = np.where(np.abs(den) < 1e-9, 1.0, den)
    t = (acx*wp_all_ab[None, :, 1] - acy*wp_all_ab[None, :, 0]) / safe_den
    u = (acx*PQ[:, None, 1] - acy*PQ[:, None, 0]) / safe_den
    hit = (np.abs(den) >= 1e-9) & (t >= 0.0) & (t <= 1.0) & (u >= 0.0) & (u <= 1.0)
    ok_sub = ~hit.any(axis=1)
    idx_sub = np.where(d_ok)[0]
    pit_keep[s0 + idx_sub[ok_sub]] = True

surf_map[py_i[pit_keep], px_i[pit_keep]] = 4
fl_px = np.clip(((fl_all_xz[:,0]-xmin)/RES).astype(int), 0, RW-1)
fl_pz = np.clip(((fl_all_xz[:,1]-zmin)/RES).astype(int), 0, RH-1)
fl_on_pit = int((surf_map[fl_pz, fl_px] == 4).sum())
print(f"Pit lane mask: {int(pit_keep.sum()):,} px strictly inside pit lane, fast_lane_on_pit={fl_on_pit} (must be 0)")
assert fl_on_pit == 0, "Pit surface leaked onto main racing line!"

# Source ground height triangles (STRICTLY road/offtrack/pitlane — NO kerb bounce, NO tunnel roof!)
sg_pos_l, sg_tri_l = [], []; voff = 0
for m in main_meshes:
    if not (is_tarmac_mesh(m["name"]) or is_offtrack_mesh(m["name"]) or is_pit_mesh(m["name"])): continue
    p = m["pos"] + SHIFT; ix = m["idx"]
    p0, p1, p2 = p[ix[:,0]], p[ix[:,1]], p[ix[:,2]]
    nrm = np.cross(p1-p0, p2-p0); nlen = np.linalg.norm(nrm, axis=1)
    ix = ix[(nlen > 1e-5) & (np.abs(nrm[:,1]) > 0.35 * nlen)]
    sg_pos_l.append(p); sg_tri_l.append(ix.astype(np.int32) + voff); voff += len(p)
sg_pos = np.vstack(sg_pos_l); sg_tris = np.vstack(sg_tri_l)

HCELL = 14.0; h_hash = {}
for ti, (a, b, c) in enumerate(sg_tris):
    pa, pb, pc = sg_pos[a], sg_pos[b], sg_pos[c]
    for gx in range(int(math.floor(min(pa[0],pb[0],pc[0])/HCELL)), int(math.floor(max(pa[0],pb[0],pc[0])/HCELL))+1):
        for gz in range(int(math.floor(min(pa[2],pb[2],pc[2])/HCELL)), int(math.floor(max(pa[2],pb[2],pc[2])/HCELL))+1):
            h_hash.setdefault((gx, gz), []).append(ti)
sg_tree = cKDTree(sg_pos[:, [0, 2]])

def sample_smooth_y(x, z):
    gx, gz = int(math.floor(x/HCELL)), int(math.floor(z/HCELL))
    best = None
    for ti in h_hash.get((gx, gz), ()):
        a, b, c = sg_tris[ti]; pa, pb, pc = sg_pos[a], sg_pos[b], sg_pos[c]
        det = (pb[2]-pc[2])*(pa[0]-pc[0]) + (pc[0]-pb[0])*(pa[2]-pc[2])
        if abs(det) < 1e-9: continue
        u = ((pb[2]-pc[2])*(x-pc[0]) + (pc[0]-pb[0])*(z-pc[2]))/det
        v = ((pc[2]-pa[2])*(x-pc[0]) + (pa[0]-pc[0])*(z-pc[2]))/det
        w = 1.0 - u - v
        if u >= -2e-3 and v >= -2e-3 and w >= -2e-3:
            y = u*pa[1] + v*pb[1] + w*pc[1]
            if best is None or y > best: best = y
    if best is not None: return best
    d, idx = sg_tree.query([x, z], k=6)
    w = 1.0 / np.maximum(d, 0.05)
    return float(np.sum(sg_pos[idx, 1] * w) / np.sum(w))

# Auto-pick finest grid STEP keeping total tris < 63,000 (Monaco corridor is narrow -> super crisp 2.0m grid!)
for cand_step in (1.6, 1.8, 2.0, 2.2, 2.5, 2.8, 3.0):
    xs = np.arange(xmin + 4.0, xmax - 4.0, cand_step)
    zs = np.arange(zmin + 4.0, zmax - 4.0, cand_step)
    qcx = np.clip((((xs[:-1]+cand_step*0.5)-xmin)/RES).astype(int), 0, RW-1)
    qcz = np.clip((((zs[:-1]+cand_step*0.5)-zmin)/RES).astype(int), 0, RH-1)
    # Include a 1-cell border dilation around corridor_m so road meets walls cleanly with zero edge gaps!
    quad_in = ndimage.binary_dilation(corridor_m[np.ix_(qcz, qcx)], iterations=1)
    if int(quad_in.sum()) * 2 < 63000:
        STEP = cand_step
        break
NX, NZ = len(xs), len(zs)
quad_surf = np.where((quad_in) & (surf_map[np.ix_(qcz, qcx)] == 0), 2, surf_map[np.ix_(qcz, qcx)])

v_used = np.zeros((NZ, NX), dtype=bool)
v_used[:-1,:-1] |= quad_in; v_used[:-1,1:] |= quad_in; v_used[1:,:-1] |= quad_in; v_used[1:,1:] |= quad_in
v_idx_map = np.full((NZ, NX), -1, dtype=np.int32)
vj, vi = np.where(v_used)
road_pos = np.zeros((len(vi), 3), dtype=np.float64)
for k in range(len(vi)):
    j, i = int(vj[k]), int(vi[k]); v_idx_map[j, i] = k
    road_pos[k] = [float(xs[i]), sample_smooth_y(float(xs[i]), float(zs[j])), float(zs[j])]

# 1-pass Laplacian polish on non-asphalt/non-pit vertices (kerb edge smoothing)
vy_grid = np.full((NZ, NX), np.nan, dtype=np.float64); vy_grid[vj, vi] = road_pos[:, 1]
vcx = np.clip(((xs[vi]-xmin)/RES).astype(int), 0, RW-1)
vcz = np.clip(((zs[vj]-zmin)/RES).astype(int), 0, RH-1)
new_y = road_pos[:, 1].copy()
for k in np.where((surf_map[vcz, vcx] != 2) & (surf_map[vcz, vcx] != 4))[0]:
    j, i = int(vj[k]), int(vi[k])
    nb = [vy_grid[j+dj, i+di] for dj, di in ((-1,0),(1,0),(0,-1),(0,1)) if 0<=j+dj<NZ and 0<=i+di<NX and not math.isnan(vy_grid[j+dj, i+di])]
    if len(nb) >= 3: new_y[k] = 0.55*road_pos[k, 1] + 0.45*(sum(nb)/len(nb))
road_pos[:, 1] = new_y

CODE_TO_SURF = {2: "surface tarmac", 3: "surface 1", 4: "surface tarmac pit"}
rt_by_surf = {s: [] for s in CODE_TO_SURF.values()}
for j, i in zip(*np.where(quad_in)):
    v00, v10, v01, v11 = v_idx_map[j,i], v_idx_map[j,i+1], v_idx_map[j+1,i], v_idx_map[j+1,i+1]
    s = CODE_TO_SURF.get(int(quad_surf[j, i]), "surface tarmac")
    rt_by_surf[s].append((v00, v01, v10)); rt_by_surf[s].append((v10, v01, v11))
road_prims = {}; total_rt = 0
for s, tl in rt_by_surf.items():
    if not tl: continue
    t = np.array(tl, dtype=np.uint32)
    p0, p1, p2 = road_pos[t[:,0]], road_pos[t[:,1]], road_pos[t[:,2]]
    flip = np.cross(p1-p0, p2-p0)[:, 1] < 0
    if flip.any(): t[flip, 1], t[flip, 2] = t[flip, 2].copy(), t[flip, 1].copy()
    road_prims[s] = t; total_rt += len(t)
print(f"WATERTIGHT ROAD MESH (STEP={STEP:.1f}m): {len(road_pos):,} verts, {total_rt:,} tris (limit 65,535)")
for s, t in road_prims.items(): print(f"  {s:22s}: {len(t):6,} tris")
assert len(road_pos) < 65500 and total_rt < 65500

def road_y_at(x, z):
    i0 = int(math.floor((x-xs[0])/STEP)); j0 = int(math.floor((z-zs[0])/STEP))
    if 0 <= i0 < NX-1 and 0 <= j0 < NZ-1:
        vals = [road_pos[v_idx_map[jj,ii],1] for jj in (j0,j0+1) for ii in (i0,i0+1) if v_idx_map[jj,ii]>=0]
        if vals: return float(sum(vals)/len(vals))
    return sample_smooth_y(x, z)

# ---- 6. Polyphony-style sparse AI racing lines (tuned for Monaco tight street hairpins!) ----
N_FINE = int(round(total_ai_len / 3.0))
s_fine = np.linspace(0.0, total_ai_len, N_FINE, endpoint=False)
step_fine = total_ai_len / N_FINE
fine_xz = ndimage.gaussian_filter1d(interp_loop(raw_xz, s_fine), sigma=1.1, axis=0, mode="wrap")
fine_wl = interp_loop(raw_wl, s_fine); fine_wr = interp_loop(raw_wr, s_fine)
fine_fwd = np.roll(fine_xz,-1,0) - np.roll(fine_xz,1,0); fine_fwd /= np.linalg.norm(fine_fwd, axis=1, keepdims=True)
fine_left = np.stack([fine_fwd[:,1], -fine_fwd[:,0]], axis=1)

# Drivable tarmac mask for AI (strictly inside corridor, excluding pit lane, >= 1.2m from walls!)
m_ai_tarm = (m_tarm | m_kerb) & corridor_m & (surf_map != 4)
# Erode slightly by 1px (0.5m) from walls so passing lines never scrape Armco barriers
wall_dist_px = ndimage.distance_transform_edt(corridor_m & (surf_map != 4))
m_ai_safe = m_ai_tarm & (wall_dist_px >= 2.4)  # >= 1.2m from wall

def clamp_to_tarmac(base_xz, dir_v, desired_shift):
    out = base_xz.copy()
    for i in range(len(base_xz)):
        best_s = 0.0
        for frac in (1.0, 0.75, 0.5, 0.25):
            sh = desired_shift[i] * frac
            cand = base_xz[i] + dir_v[i] * sh
            px = int(np.clip((cand[0]-xmin)/RES, 0, RW-1))
            pz = int(np.clip((cand[1]-zmin)/RES, 0, RH-1))
            if m_ai_safe[pz, px]:
                best_s = sh; break
        out[i] = base_xz[i] + dir_v[i] * best_s
    return ndimage.gaussian_filter1d(out, 1.4, axis=0, mode="wrap")

def signed_kappa(pts, span=3):
    n = len(pts); ka = np.zeros(n, dtype=np.float64)
    for i in range(n):
        p0, p1, p2 = pts[(i-span)%n], pts[i], pts[(i+span)%n]
        ax, az = p1[0]-p0[0], p1[1]-p0[1]; bx, bz = p2[0]-p1[0], p2[1]-p1[1]; cx, cz = p2[0]-p0[0], p2[1]-p0[1]
        la, lb, lc = math.hypot(ax,az), math.hypot(bx,bz), math.hypot(cx,cz); cl = az*bx - ax*bz
        if la*lb*lc > 1e-6: ka[i] = (2.0*cl)/(la*lb*lc)
    return ka

def chord_is_on_tarmac(a, b, samples=21):
    for f in np.linspace(0.05, 0.95, samples):
        sx = a[0] + (b[0] - a[0]) * f
        sz = a[1] + (b[1] - a[1]) * f
        px = int(np.clip((sx - xmin) / RES, 0, RW - 1))
        pz = int(np.clip((sz - zmin) / RES, 0, RH - 1))
        if not m_ai_tarm[pz, px]:
            return False
    return True

def build_polyphony_ai(shift_mode):
    if shift_mode == 0:
        pts_f = fine_xz.copy()
    elif shift_mode > 0:
        sh = np.clip(fine_wr - 2.0, 0.0, 1.3)
        pts_f = clamp_to_tarmac(fine_xz, -fine_left, sh)
    else:
        sh = np.clip(fine_wl - 2.0, 0.0, 1.3)
        pts_f = clamp_to_tarmac(fine_xz, fine_left, sh)
    kap = signed_kappa(pts_f, span=3)
    is_corner = ndimage.binary_opening(ndimage.binary_closing(np.abs(kap) >= (1.0/230.0), np.ones(5), border_value=0), np.ones(2), border_value=0)
    nodes_idx, nodes_rad = [], []

    def emit_straight_run(a_idx, b_idx):
        a, b = pts_f[a_idx], pts_f[b_idx % N_FINE]
        ab = b - a; ab_l = math.hypot(ab[0], ab[1])
        on_tarm = chord_is_on_tarmac(a, b, samples=23)
        if ab_l > 1e-3 and (b_idx - a_idx) >= 5:
            sp = pts_f[a_idx+1:b_idx]
            devs = np.abs((sp[:,0]-a[0])*ab[1] - (sp[:,1]-a[1])*ab[0]) / ab_l
            mi = int(np.argmax(devs))
            split_idx = a_idx + 1 + mi
            need_split = (not on_tarm) or (devs[mi] > 1.6) or (devs[mi] > 1.1 and (b_idx - split_idx) * step_fine > 120.0)
            if need_split and (split_idx - a_idx) >= 2 and (b_idx - split_idx) >= 2:
                emit_straight_run(a_idx, split_idx)
                emit_straight_run(split_idx, b_idx)
                return
        nodes_idx.append(a_idx); nodes_rad.append(0.0)

    i = 4; end_limit = N_FINE - 3
    while i < end_limit:
        if not is_corner[i]:
            j = i + 1
            while j < end_limit and not is_corner[j]: j += 1
            emit_straight_run(i, j)
            i = j
        else:
            cs = 1.0 if kap[i] >= 0 else -1.0; j = i
            while j < end_limit and is_corner[j] and (kap[j]*cs >= 0): j += 1
            cur = i; first_c = True
            while cur < j:
                we = min(j, cur + (16 if first_c else 6))
                k_pk = float(np.max(np.abs(kap[cur:we])))
                k_lc = float(np.mean(np.abs(kap[cur:min(j, cur+5)])))
                k_u = max(k_lc, k_pk * (1.20 if first_c else 1.10))
                Ra = max(9.5, min(220.0, 1.0 / max(k_u, 1e-5)))
                sn = max(3, int(round(max(9.0, min(32.0, 0.72 * Ra)) / step_fine)))
                nxt = min(j, cur + sn)
                if j - nxt < 3: nxt = j
                chord = math.hypot(pts_f[nxt%N_FINE,0]-pts_f[cur,0], pts_f[nxt%N_FINE,1]-pts_f[cur,1])
                nodes_idx.append(cur); nodes_rad.append(float(cs * max(Ra, chord * 0.62)))
                cur = nxt; first_c = False
            i = j
    pts_3d = np.array([[pts_f[k,0], road_y_at(pts_f[k,0], pts_f[k,1]), pts_f[k,1]] for k in nodes_idx], dtype=np.float32)
    rads = np.array(nodes_rad, dtype=np.float32)
    print(f"  Polyphony AI line mode={shift_mode:+d}: {len(pts_3d)} nodes ({int((rads==0).sum())} str, {int((rads!=0).sum())} arc), minR={min(abs(r) for r in rads if r!=0):.1f}m")
    return pts_3d, rads

ai_lines = {6: build_polyphony_ai(0), 1: build_polyphony_ai(+1), 2: build_polyphony_ai(-1)}

# 6 spaced pit boxes along AC_PIT_0..21 in driving direction along pit_lane.ai
all_pits = []
for k in range(22):
    m = empties[f"AC_PIT_{k}"]
    p = m[3, :3]; fx, fz = float(m[2, 0]), float(m[2, 2])
    pi = int(np.argmin(np.hypot(pit_ai_xz[:,0]-p[0], pit_ai_xz[:,1]-p[2])))
    all_pits.append((pi, k, float(p[0]), road_y_at(p[0], p[2]), float(p[2]), math.atan2(-fx, -fz)))
all_pits.sort(key=lambda x: x[0])
pick_idx = np.linspace(1, len(all_pits)-2, 6, dtype=int)
chosen_pits = [all_pits[i] for i in pick_idx]
pit_places = [(x, y, z, yaw) for _, _, x, y, z, yaw in chosen_pits]
p_first_ai, p_last_ai = chosen_pits[0][0], chosen_pits[-1][0]
print(f"  Chosen 6 pit boxes at pit_lane.ai indices {[c[0] for c in chosen_pits]} (AC_PIT {[c[1] for c in chosen_pits]})")

# Pit stop markers (Monaco pit wall nose ~338, boxes 382..493, pit wall tail ~542, S/F line ~537)
# Note: Start/Finish line is right near pit exit tail (Z=211.7). Keep m0..me2 BEFORE S/F line, and me1 AFTER S/F line!
m0  = 315
m1  = 352
m2  = 372
me3 = 505
me2 = 532
me1 = 566

def pit_pt3(idx):
    x, z = float(pit_ai_xz[idx,0]), float(pit_ai_xz[idx,1])
    return [x, road_y_at(x, z), z]

for name_m, idx_m in [("m0",m0),("m1",m1),("m2",m2),("me3",me3),("me2",me2),("me1",me1)]:
    px = int(np.clip((pit_ai_xz[idx_m,0]-xmin)/RES, 0, RW-1))
    pz = int(np.clip((pit_ai_xz[idx_m,1]-zmin)/RES, 0, RH-1))
    print(f"    pit {name_m:3s}: ai_idx={idx_m:3d}, xz=({pit_ai_xz[idx_m,0]:7.1f},{pit_ai_xz[idx_m,1]:6.1f}), surf={surf_map[pz,px]} (4=pit)")
    if name_m in ("m1", "m2", "me3", "me2"):
        assert surf_map[pz, px] == 4, f"Pit marker {name_m} is NOT on surface tarmac pit!"
for k, (x, y, z, _) in enumerate(pit_places):
    px = int(np.clip((x-xmin)/RES, 0, RW-1)); pz = int(np.clip((z-zmin)/RES, 0, RH-1))
    assert surf_map[pz, px] == 4, f"pit box {k+1} is NOT on surface tarmac pit!"

kpitstop_pts = np.array([
    pit_pt3(m0), pit_pt3(m1), pit_pt3(m2),
    *[[x,y,z] for x,y,z,_ in pit_places],
    pit_pt3(me3), pit_pt3(me2), pit_pt3(me1),
], dtype=np.float32)

# Build kPitLane (line 3) strictly monotonic in dist with ZERO wall crossings around Rascasse, pit entry, and pit exit!
fl_tree = cKDTree(fine_xz)
def s_main_only(xz):
    _, fi = fl_tree.query(xz)
    return fi * step_fine

l6_pts, l6_rads = ai_lines[6]
_, l6_fi = fl_tree.query(l6_pts[:, [0, 2]])
l6_s = l6_fi * step_fine
s_me1 = s_main_only(pit_ai_xz[me1])
s_m0  = s_main_only(pit_ai_xz[m0])

kpitlane_l, kpitlane_r = [], []
# Pit exit past S/F line merging onto main straight
for pi in list(range(546, me1 + 1, 6)):
    kpitlane_l.append(pit_pt3(pi)); kpitlane_r.append(0.0)
# Full main racing line including La Rascasse hairpin right up to pit turn-in
for k in range(len(l6_pts)):
    if s_me1 + 18.0 <= l6_s[k] <= s_m0 - 8.0:
        kpitlane_l.append(l6_pts[k].tolist()); kpitlane_r.append(float(l6_rads[k]))
# Smooth pit entry S-bend -> pit lane straight -> narrow pit exit up to just before S/F line
pit_in_indices = list(range(m0, 370, 6)) + list(range(370, 502, 14)) + list(range(502, 535, 6))
for pi in pit_in_indices:
    kpitlane_l.append(pit_pt3(pi)); kpitlane_r.append(0.0)
ai_lines[3] = (np.array(kpitlane_l, dtype=np.float32), np.array(kpitlane_r, dtype=np.float32))
ai_lines[4] = (kpitstop_pts, np.zeros(len(kpitstop_pts), dtype=np.float32))

grid_places = []
for k in range(16):
    m = empties[f"AC_START_{k}"]
    p = m[3, :3]; fx, fz = float(m[2, 0]), float(m[2, 2])
    grid_places.append((float(p[0]), road_y_at(p[0], p[2]), float(p[2]), math.atan2(-fx, -fz)))

# ---- 7. SCENERY (250m frustum-culled tiles; hide old sponsors, cull KSLAYER4/5 clutter for 60 FPS!) ----
print("Packing Monaco 2022 scenery tiles...", flush=True)
HIDDEN_AC_PREFIXES = ("AC_START", "AC_PIT", "AC_TIME", "AC_HOTLAP", "AC_AB_")
SUN_DIR = np.array([0.45, 0.80, -0.38], dtype=np.float64); SUN_DIR /= np.linalg.norm(SUN_DIR)
TILE_SZ = 250.0
scenery_sources = [
    ("main", main_texs, main_mats, main_meshes),
    ("spon", spon_texs, spon_mats, spon_meshes),
    ("ppl",  ppl_texs,  ppl_mats,  ppl_meshes),
    ("lgt",  lgt_texs,  lgt_mats,  lgt_meshes),
]
all_tex_raw = {(tag, tn): td for tag, tdict, _, _ in scenery_sources for tn, td in tdict.items()}
tiles = {}; used_mats = {}; sc_tris = 0; hid_cnt = 0; ksl_cnt = 0

for tag, _, mats_list, meshes_list in scenery_sources:
    for m in meshes_list:
        nm = m["name"]
        if any(nm.startswith(p) for p in HIDDEN_AC_PREFIXES): continue
        if tag == "main":
            if is_hidden_old_sponsor(nm):
                hid_cnt += 1; continue
            if re.search(r"KSLAYER[45]\b", nm, re.I):
                ksl_cnt += 1; continue
        pos = m["pos"] + SHIFT
        nrm = np.nan_to_num(m["nrm"], nan=0.0, posinf=0.0, neginf=0.0)
        uv = np.nan_to_num(m["uv"], nan=0.0, posinf=0.0, neginf=0.0)
        idx = m["idx"]; mi = m["mat_id"]
        if mi < 0 or mi >= len(mats_list): continue
        mkey = (tag, mi); used_mats[mkey] = mats_list[mi]
        nlen = np.linalg.norm(nrm, axis=1, keepdims=True)
        dot_s = np.divide(nrm, np.maximum(nlen, 1e-6)) @ SUN_DIR
        shade = np.clip(0.84 + 0.16 * np.where(nlen[:, 0] > 1e-5, dot_s, 0.5), 0.78, 1.0)
        col = np.empty((len(pos), 4), dtype=np.uint8)
        s_u8 = np.round(shade * 255.0).astype(np.uint8)
        col[:,0]=s_u8; col[:,1]=s_u8; col[:,2]=s_u8; col[:,3]=255
        mn_low = nm.lower()
        mesh_span = max(float(pos[:,0].max()-pos[:,0].min()), float(pos[:,2].max()-pos[:,2].min()))
        in_track_box = (pos[:,0].max() >= xmin - 120.0) and (pos[:,0].min() <= xmax + 120.0) and (pos[:,2].max() >= zmin - 120.0) and (pos[:,2].min() <= zmax + 120.0)
        if (not in_track_box) or mesh_span > 900.0 or any(k in mn_low for k in ("landscape", "distant", "mountain", "horizon", "sky", "sea", "water", "ocean")):
            uv_i, remap = np.unique(idx, return_inverse=True)
            tiles.setdefault((9999, 9999), {}).setdefault(mkey, []).append(
                (pos[uv_i].astype(np.float32), uv[uv_i], col[uv_i], remap.reshape(-1, 3).astype(np.uint32))
            )
            sc_tris += len(idx); continue
        cent = pos[idx].mean(axis=1)
        tx = np.floor(cent[:,0]/TILE_SZ).astype(np.int32); tz = np.floor(cent[:,2]/TILE_SZ).astype(np.int32)
        tkeys = tx*10000 + tz; sc_tris += len(idx)
        for tk in np.unique(tkeys):
            mask = tkeys == tk; t_sub = idx[mask]
            uv_i, remap = np.unique(t_sub, return_inverse=True)
            tiles.setdefault((int(tx[mask][0]), int(tz[mask][0])), {}).setdefault(mkey, []).append(
                (pos[uv_i].astype(np.float32), uv[uv_i], col[uv_i], remap.reshape(-1, 3).astype(np.uint32))
            )
print(f"SCENERY: {sc_tris:,} tris across {len(tiles)} tiles, {len(used_mats)} materials (hid {hid_cnt} old sponsors, culled {ksl_cnt} KSLAYER4/5)")

# ---- 8. Pack GLB ----
bin_buf = bytearray()
buffer_views, accessors, images_out, textures_out = [], [], [], []
samplers_out = [{"magFilter": 9729, "minFilter": 9729, "wrapS": 10497, "wrapT": 10497}]
materials_out, meshes_out, nodes_out = [], [], []

def add_bv(data: bytes, target=None):
    while len(bin_buf) & 3: bin_buf.append(0)
    off = len(bin_buf); bin_buf.extend(data)
    bv = {"buffer": 0, "byteOffset": off, "byteLength": len(data)}
    if target is not None: bv["target"] = target
    buffer_views.append(bv); return len(buffer_views) - 1

def add_acc(arr, at, ct, target=None, mm=False, norm=False):
    bvi = add_bv(arr.tobytes(), target)
    acc = {"bufferView": bvi, "componentType": ct, "count": len(arr), "type": at}
    if norm: acc["normalized"] = True
    if mm:
        acc["min"] = [float(x) for x in arr.min(axis=0)] if arr.ndim > 1 else [float(arr.min())]
        acc["max"] = [float(x) for x in arr.max(axis=0)] if arr.ndim > 1 else [float(arr.max())]
    accessors.append(acc); return len(accessors) - 1

surf_mat_idx = {}
for s in sorted(road_prims.keys()):
    surf_mat_idx[s] = len(materials_out)
    materials_out.append({"name": s, "pbrMetallicRoughness": {"baseColorFactor":[0.2,0.2,0.2,1],"metallicFactor":0,"roughnessFactor":1}, "extensions":{"KHR_materials_unlit":{}}})
line_mat_idx = len(materials_out)
materials_out.append({"name":"layout_line","pbrMetallicRoughness":{"baseColorFactor":[1,1,1,1],"metallicFactor":0,"roughnessFactor":1},"extensions":{"KHR_materials_unlit":{}}})

tex_cache = {}; mat_to_out = {}
HI_MAX = int(os.environ.get("MONACO_TEX_HI", "768"))
LO_MAX = int(os.environ.get("MONACO_TEX_LO", "320"))
for mkey, mat in sorted(used_mats.items()):
    tag, mi = mkey; sh = mat["shader"]; mn = mat["name"].lower()
    is_blend = (mat["blend"] == 1) or (sh == "ksPerPixelAlpha")
    is_mask  = (not is_blend) and ((mat["alpha"] == 1) or ("AT" in sh) or (sh == "ksTree"))
    out_m = {"name": f"sc_{tag}_{mat['name']}", "pbrMetallicRoughness":{"baseColorFactor":[1,1,1,1],"metallicFactor":0,"roughnessFactor":1}, "doubleSided": True, "extensions":{"KHR_materials_unlit":{}}}
    if is_blend: out_m["alphaMode"] = "BLEND"
    elif is_mask: out_m["alphaMode"] = "MASK"; out_m["alphaCutoff"] = 0.5
    else: out_m["alphaMode"] = "OPAQUE"
    tn = mat["maps"].get("txDiffuse")
    if tn and (tag, tn) in all_tex_raw:
        tck = (tag, tn, is_blend or is_mask)
        if tck not in tex_cache:
            try:
                im = Image.open(io.BytesIO(all_tex_raw[(tag, tn)]))
            except Exception:
                im = None
            if im is not None:
                is_hi = any(k in mn or k in tn.lower() for k in ("asph", "tarmac", "road", "track", "kerb", "rumble", "curb", "tunnel"))
                max_dim = HI_MAX if is_hi else LO_MAX
                if max(im.size) > max_dim:
                    sc = max_dim / float(max(im.size))
                    im = im.resize((max(16, int(round(im.size[0]*sc))), max(16, int(round(im.size[1]*sc)))), Image.LANCZOS)
                im = im.convert("RGBA" if (is_blend or is_mask) else "RGB")
                buf = io.BytesIO(); im.save(buf, format="PNG", optimize=True)
                bvi = add_bv(buf.getvalue()); ii = len(images_out)
                images_out.append({"name": f"{tag}_{os.path.splitext(tn)[0]}".replace(".","_"), "mimeType":"image/png", "bufferView": bvi})
                textures_out.append({"sampler": 0, "source": ii})
                tex_cache[tck] = len(textures_out) - 1
        if tck in tex_cache:
            out_m["pbrMetallicRoughness"]["baseColorTexture"] = {"index": tex_cache[tck]}
    mat_to_out[mkey] = len(materials_out); materials_out.append(out_m)

print(f"Encoded {len(images_out)} optimized PNG textures ({len(bin_buf)/1024/1024:.1f} MB, HI={HI_MAX}px LO={LO_MAX}px)")

# ROAD layer
rp_acc = add_acc(road_pos.astype(np.float32), "VEC3", 5126, 34962, True)
rp_prims = [{"attributes":{"POSITION": rp_acc}, "indices": add_acc(t.ravel(),"SCALAR",5125,34963), "material": surf_mat_idx[s]} for s, t in sorted(road_prims.items())]
rm_i = len(meshes_out); meshes_out.append({"name":"segment 0","primitives":rp_prims})
s0_i = len(nodes_out); nodes_out.append({"name":"segment 0","mesh":rm_i})
road_root_idx = len(nodes_out); nodes_out.append({"name":"road","children":[s0_i],"extras":{"gt3r":{"layer":"road"}}})

# SCENERY layer
sc_children = []
for (tx, tz), mdict in sorted(tiles.items()):
    t_prims = []
    for mkey, chunks in mdict.items():
        if len(chunks) == 1: p_arr, uv_arr, c_arr, i_arr = chunks[0]
        else:
            p_l, u_l, c_l, i_l, off = [], [], [], [], 0
            for pa, ua, ca, ia in chunks: p_l.append(pa); u_l.append(ua); c_l.append(ca); i_l.append(ia+off); off += len(pa)
            p_arr, uv_arr, c_arr, i_arr = np.vstack(p_l), np.vstack(u_l), np.vstack(c_l), np.vstack(i_l)
        t_prims.append({"attributes":{"POSITION":add_acc(p_arr,"VEC3",5126,34962,True),"TEXCOORD_0":add_acc(uv_arr,"VEC2",5126,34962),"COLOR_0":add_acc(c_arr,"VEC4",5121,34962,norm=True)},"indices":add_acc(i_arr.ravel(),"SCALAR",5125,34963),"material":mat_to_out[mkey]})
    mi = len(meshes_out); tn = f"tile_{tx}_{tz}"
    meshes_out.append({"name":tn,"primitives":t_prims})
    ni = len(nodes_out); nodes_out.append({"name":tn,"mesh":mi}); sc_children.append(ni)
sc_root_idx = len(nodes_out); nodes_out.append({"name":"scenery","children":sc_children,"extras":{"gt3r":{"layer":"scenery"}}})

# LAYOUT layer: 3 exact walls (outer, inner, pitwall island)
lay_children = []
for wi, wxz in enumerate(ALL_WALLS):
    n = len(wxz)
    wpos = np.array([[wxz[i,0], road_y_at(wxz[i,0], wxz[i,1]), wxz[i,1]] for i in range(n)], dtype=np.float32)
    widx = np.array([x for i in range(n) for x in (i, (i+1)%n)], dtype=np.uint32)
    mi = len(meshes_out); meshes_out.append({"name":f"wall {wi}","primitives":[{"attributes":{"POSITION":add_acc(wpos,"VEC3",5126,34962,True)},"indices":add_acc(widx,"SCALAR",5125,34963),"mode":1,"material":line_mat_idx}]})
    ni = len(nodes_out); nodes_out.append({"name":f"wall {wi}","mesh":mi}); lay_children.append(ni)

# Checkpoints — CRITICAL MONACO v1.1 DESIGN (ZERO BOW-TIE, ZERO SWIMMING POOL OVERLAP):
# 1. Keep tight street widths (9..12m) around the entire circuit.
# 2. Keep Anthony Noghes (2940..3025m) strictly narrow (<= 9.5m) so NO checkpoint spikes across the corner!
# 3. After Anthony Noghes (si >= 3035m or si <= 12m), widen RIGHT side ONLY as far as the pit lane needs
#    while staying STRICTLY >= 6.5m short of the parallel Swimming Pool track!
# 4. Run BOTH adjacent de-crossing AND global all-pairs de-crossing across all 320 checkpoints!
cp_fwd = np.roll(center_xz,-1,0) - np.roll(center_xz,1,0); cp_fwd /= np.linalg.norm(cp_fwd, axis=1, keepdims=True)
cp_left = np.stack([cp_fwd[:,1], -cp_fwd[:,0]], axis=1)

cp_wL = np.clip(fl_wl + 5.5, 8.5, 12.5)
cp_wR = np.clip(fl_wr + 5.5, 8.5, 12.5)

# Precompute Swimming Pool track points (s in [2450..2900m]) to guarantee ZERO overlap across pit garages
swim_mask = (target_s >= 2450.0) & (target_s <= 2900.0)
swim_pts = center_xz[swim_mask]

for i in range(N_ST):
    si = target_s[i]
    # Swimming Pool parallel to pit garages: keep right side tight inside Swimming Pool barrier!
    if 2460.0 <= si <= 2905.0:
        cp_wR[i] = min(cp_wR[i], 6.5)
        cp_wL[i] = min(cp_wL[i], 9.0)
    # Rascasse & Anthony Noghes tight hairpins: strictly compact up to Noghes apex (NO bow-tie spike!)
    if 2870.0 <= si < 2985.0:
        cp_wL[i] = min(cp_wL[i], 9.5)
        cp_wR[i] = min(cp_wR[i], 9.5)
    # Main straight + pit lane RIGHT AFTER Anthony Noghes apex (cp[291..319] + cp[0..1]):
    # reach cleanly across pit entry & all 6 pit boxes while stopping >= 7.5m short of Swimming Pool!
    if si >= 2985.0 or si <= 12.0:
        rel = swim_pts - center_xz[i]
        proj_r = rel @ (-cp_left[i])
        proj_f = np.abs(rel @ cp_fwd[i])
        near_swim = proj_r[(proj_r > 8.0) & (proj_f < 14.0)]
        max_safe_r = float(near_swim.min() - 7.5) if len(near_swim) > 0 else 42.0
        cp_wR[i] = max(18.0, min(42.0, max_safe_r))
        cp_wL[i] = min(cp_wL[i], 9.5)
    # Loews / Mirabeau tight switchback zone: keep narrow so adjacent legs don't overlap!
    if 1080.0 <= si <= 1460.0:
        cp_wL[i] = min(cp_wL[i], 8.0)
        cp_wR[i] = min(cp_wR[i], 8.0)

for i in range(N_ST):
    p0, p1, p2 = center_xz[(i-1)%N_ST], center_xz[i], center_xz[(i+1)%N_ST]
    ax, az = p1[0]-p0[0], p1[1]-p0[1]; bx, bz = p2[0]-p1[0], p2[1]-p1[1]; cx, cz = p2[0]-p0[0], p2[1]-p0[1]
    la, lb, lc = math.hypot(ax,az), math.hypot(bx,bz), math.hypot(cx,cz); cl = az*bx - ax*bz
    if abs(cl) > 1e-4:
        Rc = (la*lb*lc)/(2.0*cl)
        if 0 < Rc < 55.0: cp_wL[i] = min(cp_wL[i], max(6.0, 0.55*Rc))
        elif -55.0 < Rc < 0 and not (target_s[i] >= 2985.0 or target_s[i] <= 12.0):
            cp_wR[i] = min(cp_wR[i], max(6.0, 0.55*abs(Rc)))

# Pass 1: Adjacent de-crossing
for _ in range(50):
    fx = 0
    for i in range(N_ST):
        j = (i+1)%N_ST
        Li, Ri = center_xz[i]+cp_left[i]*cp_wL[i], center_xz[i]-cp_left[i]*cp_wR[i]
        Lj, Rj = center_xz[j]+cp_left[j]*cp_wL[j], center_xz[j]-cp_left[j]*cp_wR[j]
        if scross(center_xz[i], Li, center_xz[j], Lj) or np.dot(Lj-Li, cp_fwd[i]) <= 0.4:
            cp_wL[i]*=0.85; cp_wL[j]*=0.85; fx += 1
        if scross(center_xz[i], Ri, center_xz[j], Rj) or np.dot(Rj-Ri, cp_fwd[i]) <= 0.4:
            cp_wR[i]*=0.85; cp_wR[j]*=0.85; fx += 1
    if fx == 0: break

# Pass 2: GLOBAL ALL-PAIRS de-crossing (guarantees ZERO bow-ties or across-track overlaps anywhere!)
for it in range(40):
    fx = 0
    Ls = center_xz + cp_left * cp_wL[:, None]
    Rs = center_xz - cp_left * cp_wR[:, None]
    for i in range(N_ST):
        for j in range(i + 2, N_ST):
            if i == 0 and j == N_ST - 1: continue
            if scross(Ls[i], Rs[i], Ls[j], Rs[j]):
                # Shrink whichever half-segments actually cross
                if scross(center_xz[i], Rs[i], Ls[j], Rs[j]): cp_wR[i] *= 0.85
                if scross(center_xz[i], Ls[i], Ls[j], Rs[j]): cp_wL[i] *= 0.85
                if scross(Ls[i], Rs[i], center_xz[j], Rs[j]): cp_wR[j] *= 0.85
                if scross(Ls[i], Rs[i], center_xz[j], Ls[j]): cp_wL[j] *= 0.85
                fx += 1
    if fx == 0:
        print(f"GLOBAL ALL-PAIRS CHECKPOINT DE-CROSSER: 0 crossings after {it} iteration(s)!")
        break
assert fx == 0, f"Checkpoints still have {fx} global crossing(s)!"

# Smooth non-crossing fan for cp[288..291] right endpoints hugging inner wall behind pit entry mouth
PIT_ENTRY_FAN_AC = {
    288: (-231.5, 492.5),
    289: (-233.5, 489.5),
    290: (-233.0, 485.0),
    291: (-228.5, 479.5),
}
cp_pos = np.zeros((N_ST*2, 3), dtype=np.float32)
cp_num = np.zeros(N_ST*2, dtype=np.float32); cp_end = np.zeros(N_ST*2, dtype=np.float32); cp_idx = np.zeros(N_ST*2, dtype=np.uint32)
for i in range(N_ST):
    pL = center_xz[i]+cp_left[i]*cp_wL[i]
    pR = np.array(PIT_ENTRY_FAN_AC[i], dtype=np.float64) if i in PIT_ENTRY_FAN_AC else (center_xz[i]-cp_left[i]*cp_wR[i])
    y = road_y_at(center_xz[i,0], center_xz[i,1])
    cp_pos[2*i] = [pL[0], y, pL[1]]; cp_pos[2*i+1] = [pR[0], y, pR[1]]
    cp_num[2*i]=float(i); cp_num[2*i+1]=float(i); cp_end[2*i]=0.0; cp_end[2*i+1]=1.0
    cp_idx[2*i]=2*i; cp_idx[2*i+1]=2*i+1
cp_mi = len(meshes_out); meshes_out.append({"name":"checkpoints","primitives":[{"attributes":{"POSITION":add_acc(cp_pos,"VEC3",5126,34962,True),"_GT3R_CHECKPOINT":add_acc(cp_num,"SCALAR",5126,34962),"_GT3R_END":add_acc(cp_end,"SCALAR",5126,34962)},"indices":add_acc(cp_idx,"SCALAR",5125,34963),"mode":1,"material":line_mat_idx}]})
cp_ni = len(nodes_out); nodes_out.append({"name":"checkpoints","mesh":cp_mi}); lay_children.append(cp_ni)

for lid, (apts, arads) in sorted(ai_lines.items()):
    n = len(apts)
    aidx = np.array([x for i in range(n-1 if lid==4 else n) for x in (i, (i+1)%n)], dtype=np.uint32)
    anum = np.arange(n, dtype=np.float32)
    mi = len(meshes_out); meshes_out.append({"name":f"ai line {lid}","primitives":[{"attributes":{"POSITION":add_acc(apts,"VEC3",5126,34962,True),"_GT3R_AI_POINT":add_acc(anum,"SCALAR",5126,34962),"_GT3R_AI_RADIUS":add_acc(arads,"SCALAR",5126,34962)},"indices":add_acc(aidx,"SCALAR",5125,34963),"mode":1,"material":line_mat_idx}]})
    ni = len(nodes_out); nodes_out.append({"name":f"ai line {lid}","mesh":mi}); lay_children.append(ni)

for k, (gx, gy, gz, yaw) in enumerate(grid_places):
    ni = len(nodes_out); nodes_out.append({"name":f"grid {k+1}","translation":[gx,gy,gz],"rotation":[0.0,float(math.sin(yaw*0.5)),0.0,float(math.cos(yaw*0.5))]}); lay_children.append(ni)
for k, (px, py, pz, yaw) in enumerate(pit_places):
    ni = len(nodes_out); nodes_out.append({"name":f"pit {k+1}","translation":[px,py,pz],"rotation":[0.0,float(math.sin(yaw*0.5)),0.0,float(math.cos(yaw*0.5))]}); lay_children.append(ni)

lay_root_idx = len(nodes_out); nodes_out.append({"name":"layout","children":lay_children,"extras":{"gt3r":{"layer":"layout"}}})
blobs = [
    {"name":"table","data":base64.b64encode(bytes(256)).decode()},
    {"name":"slot 1","data":base64.b64encode(make_minimal_mdls()).decode()},
    {"name":"slot 32","data":base64.b64encode(make_minimal_env0()).decode()},
    {"name":"slot 55","data":base64.b64encode(make_minimal_rnw4(s1_frac, s2_frac)).decode()},
    {"name":"drivers","data":base64.b64encode(make_minimal_ad()).decode()},
]
data_root_idx = len(nodes_out); nodes_out.append({"name":"course data","extras":{"gt3r":{"blobs":blobs}}})

out_gltf = {
    "asset":{"version":"2.0","generator":"Decol GT4R AC->GT4 Track Builder v1.1 (Monaco)"},
    "extensionsUsed":["KHR_materials_unlit"],"scene":0,
    "scenes":[{"name":"monaco_2022","nodes":[road_root_idx,sc_root_idx,lay_root_idx,data_root_idx]}],
    "nodes":nodes_out,"meshes":meshes_out,"materials":materials_out,
    "images":images_out,"textures":textures_out,"samplers":samplers_out,
    "accessors":accessors,"bufferViews":buffer_views,"buffers":[{"byteLength":len(bin_buf)}],
}
jb = json.dumps(out_gltf, separators=(",",":")).encode("utf-8")
while len(jb)&3: jb += b" "
while len(bin_buf)&3: bin_buf.append(0)
glb_out = f"{SCR}/monaco_v1_1_source.glb"
with open(glb_out, "wb") as f:
    f.write(struct.pack("<4sII", b"glTF", 2, 12+8+len(jb)+8+len(bin_buf)))
    f.write(struct.pack("<II", len(jb), 0x4E4F534A)); f.write(jb)
    f.write(struct.pack("<II", len(bin_buf), 0x004E4942)); f.write(bin_buf)

# ---- 9. Compile with gt4tool + patch exact arc start-tangents & hairpin brake margins ----
crs_out = f"{MOD_DIR}/data/monaco_2022.crs"
print("Compiling Monaco 2022 v1.1 with gt4tool course-import...", flush=True)
res = subprocess.run([GT4TOOL, "course-import", glb_out, crs_out], capture_output=True, text=True)
print("GT4TOOL EXIT:", res.returncode)
if res.stdout: print(res.stdout.strip())
if res.stderr: print("STDERR:", res.stderr.strip())
assert res.returncode == 0

ad_b = bytearray(open(crs_out + ".ad", "rb").read())
adln_off = rd32(ad_b, 4); tbl_off = adln_off + rd32(ad_b, adln_off + 0x18)
for li in (6, 1, 2, 3):
    lo = adln_off + rd32(ad_b, tbl_off + li*4); cnt = rd32(ad_b, lo)
    for k in range(cnt):
        po = lo + 0x40 + k*0x40; npo = lo + 0x40 + ((k+1)%cnt)*0x40
        ax, ay = rdf(ad_b, po+4), rdf(ad_b, po+8); bx, by = rdf(ad_b, npo+4), rdf(ad_b, npo+8)
        dx, dy = bx-ax, by-ay; L = math.hypot(dx, dy); c = math.atan2(-dx, dy)
        if ad_b[po] == 1 and L > 1e-4:
            rv = rdf(ad_b, po+0x18)
            if abs(rv) < 0.6*L: rv = math.copysign(0.6*L, rv); putf(ad_b, po+0x18, rv)
            half = math.asin(min(0.95, L/(2.0*abs(rv)))) * (1.0 if rv > 0 else -1.0)
            putf(ad_b, po+0x24, math.remainder(c - half, 2.0*math.pi))
            if abs(rv) < 28.0: ad_b[po+1] = 20
            elif abs(rv) < 65.0: ad_b[po+1] = 15
        else:
            putf(ad_b, po+0x24, math.remainder(c, 2.0*math.pi))
open(crs_out + ".ad", "wb").write(ad_b)

# ---- 10. Inject Slot 33 (GTCM HUD Minimap) + Slot 44 (21 Official F1 TV Cams) + Slot 48 (Scenic) ----
raw_crs = open(crs_out, "rb").read()
slot_offs = sorted([(rd32(raw_crs, i*4), i) for i in range(64) if rd32(raw_crs, i*4) > 0])
secs = {}
for k, (off, sl) in enumerate(slot_offs):
    nxt = slot_offs[k+1][0] if k+1 < len(slot_offs) else len(raw_crs)
    secs[sl] = raw_crs[off:nxt]

rnw4 = secs[55]; lap_len = rdf(rnw4, 0x14)
cp_at = rd32(rnw4, 0x60); n_cp = rd16(rnw4, 0x3C)
cp_mids = np.array([[rdf(rnw4, cp_at+40*k+12), rdf(rnw4, cp_at+40*k+16), rdf(rnw4, cp_at+40*k+20)] for k in range(n_cp)], dtype=np.float64)

# Slot 33 GTCM HUD minimap
MAP_W, MAP_H = 256, 256
cx_m = 0.5*(cp_mids[:,0].min() + cp_mids[:,0].max())
cz_m = 0.5*(cp_mids[:,2].min() + cp_mids[:,2].max())
sc_m = (MAP_W - 36.0) / max(cp_mids[:,0].max()-cp_mids[:,0].min(), cp_mids[:,2].max()-cp_mids[:,2].min())
SS = 4; hi = Image.new("RGBA", (MAP_W*SS, MAP_H*SS), (0,0,0,0)); dr = ImageDraw.Draw(hi)
def hpx(x, z): return ((MAP_W*0.5 + sc_m*(x-cx_m))*SS, (MAP_H*0.5 + sc_m*(z-cz_m))*SS)
trk_p = [hpx(p[0], p[2]) for p in cp_mids] + [hpx(cp_mids[0,0], cp_mids[0,2])]
dr.line(trk_p, fill=(10,12,16,225), width=8*SS, joint="curve")
dr.line(trk_p, fill=(245,248,255,255), width=4*SS, joint="curve")
c0, c1 = cp_mids[0], cp_mids[1]; dx, dz = c1[0]-c0[0], c1[2]-c0[2]; L = math.hypot(dx, dz)
dr.line([hpx(c0[0]-dz/L*24, c0[2]+dx/L*24), hpx(c0[0]+dz/L*24, c0[2]-dx/L*24)], fill=(255,45,45,255), width=3*SS)
hud_im = hi.resize((MAP_W, MAP_H), Image.LANCZOS)
bp = io.BytesIO(); hud_im.save(bp, format="PNG")

def make_tex1_gt4(png_data):
    bin_b = bytearray(); bvs, accs = [], []
    def abv(d, t=None):
        while len(bin_b)&3: bin_b.append(0)
        o=len(bin_b); bin_b.extend(d); v={"buffer":0,"byteOffset":o,"byteLength":len(d)}
        if t: v["target"]=t
        bvs.append(v); return len(bvs)-1
    def aacc(arr, tp, ct, t=None, mm=False):
        i=abv(arr.tobytes(), t); a={"bufferView":i,"componentType":ct,"count":len(arr),"type":tp}
        if mm: a["min"]=[float(x) for x in arr.min(axis=0)]; a["max"]=[float(x) for x in arr.max(axis=0)]
        accs.append(a); return len(accs)-1
    pos = np.array([[0,0,0],[1,0,0],[0,0,1]], dtype=np.float32)
    uv = np.array([[0,0],[1,0],[0,1]], dtype=np.float32); idx = np.array([0,1,2], dtype=np.uint32)
    pbv = abv(png_data)
    g = {"asset":{"version":"2.0"},"extensionsUsed":["KHR_materials_unlit"],"scene":0,"scenes":[{"nodes":[0,2]}],
         "nodes":[{"name":"scenery","children":[1],"extras":{"gt3r":{"layer":"scenery"}}},{"name":"q","mesh":0},
                  {"name":"course data","extras":{"gt3r":{"blobs":[{"name":"table","data":base64.b64encode(bytes(256)).decode()},{"name":"slot 1","data":base64.b64encode(make_minimal_mdls()).decode()},{"name":"slot 32","data":base64.b64encode(secs[32]).decode()}]}}}],
         "meshes":[{"name":"q","primitives":[{"attributes":{"POSITION":aacc(pos,"VEC3",5126,34962,True),"TEXCOORD_0":aacc(uv,"VEC2",5126,34962)},"indices":aacc(idx,"SCALAR",5125,34963),"material":0}]}],
         "materials":[{"name":"m","alphaMode":"BLEND","pbrMetallicRoughness":{"baseColorTexture":{"index":0},"metallicFactor":0,"roughnessFactor":1},"extensions":{"KHR_materials_unlit":{}}}],
         "images":[{"mimeType":"image/png","bufferView":pbv}],"textures":[{"sampler":0,"source":0}],"samplers":[{"magFilter":9729,"minFilter":9729}],
         "accessors":accs,"bufferViews":bvs,"buffers":[{"byteLength":len(bin_b)}]}
    jb = json.dumps(g, separators=(",",":")).encode()
    while len(jb)&3: jb += b" "
    while len(bin_b)&3: bin_b.append(0)
    tg, tc = f"{SCR}/_tmp_m.glb", f"{SCR}/_tmp_m.crs"
    with open(tg, "wb") as f:
        f.write(struct.pack("<4sII", b"glTF", 2, 12+8+len(jb)+8+len(bin_b)))
        f.write(struct.pack("<II", len(jb), 0x4E4F534A)); f.write(jb)
        f.write(struct.pack("<II", len(bin_b), 0x004E4942)); f.write(bin_b)
    assert subprocess.run([GT4TOOL, "course-import", tg, tc], capture_output=True).returncode == 0
    rb = open(tc, "rb").read(); s1 = rb[rd32(rb, 4):rd32(rb, 32*4)]
    tx = s1[s1.find(b"Tex1"):]; os.remove(tg); os.remove(tc)
    return tx

t1_map = make_tex1_gt4(bp.getvalue())
gtcm = bytearray(0x30); gtcm[0:4] = b"GTCM"; gtcm[0x08:0x0C] = u32(0x30+len(t1_map))
gtcm[0x18:0x1C]=f32(cx_m); gtcm[0x1C:0x20]=f32(cz_m); gtcm[0x20:0x24]=f32(sc_m); gtcm[0x28:0x2C]=u32(0x30)
gtcm += t1_map
while len(gtcm)&15: gtcm.append(0)
secs[33] = bytes(gtcm)

# Slot 44 REP4 (21 Official Monaco F1 TV Broadcast Cameras — preserve tunnel & balcony sightlines!)
def parse_ac_cams(path):
    txt = open(path, errors="ignore").read(); raw_cams = []
    for blk in re.split(r"(?m)^\[CAMERA_\d+\]\s*$", txt)[1:]:
        kv = dict(line.split("=",1) for line in blk.splitlines() if "=" in line)
        kv = {k.strip(): v.strip() for k, v in kv.items()}
        if "POSITION" not in kv: continue
        px, py, pz = [float(x) for x in kv["POSITION"].split(",")]
        raw_cams.append({"name":kv.get("NAME","cam"),"pos":(px,py,pz),"in":float(kv.get("IN_POINT",0)),"out":float(kv.get("OUT_POINT",1))})
    dedup = []
    for c in raw_cams:
        if any(abs(c["in"] - x["in"]) < 1e-4 for x in dedup): continue
        dedup.append(c)
    dedup.sort(key=lambda x: x["in"])
    cams = []
    if dedup[-1]["in"] > 0.9 and dedup[0]["in"] > 0.001:
        c_sf = dedup[-1]
        cams.append({"name": c_sf["name"] + "_sf", "pos": c_sf["pos"], "in": 0.0, "out": dedup[0]["in"]})
    for i, c in enumerate(dedup):
        nxt_in = dedup[i+1]["in"] if i + 1 < len(dedup) else 1.0
        cams.append({"name": c["name"], "pos": c["pos"], "in": c["in"], "out": nxt_in})
    return cams

ac_cams = parse_ac_cams(f"{BASE}/data/cameras.ini")
cams_rnw = []
fl_all_tree = cKDTree(fl_all_xz)
print("Official Monaco F1 TV Broadcast Cameras (Slot 44 REP4):")
for c in ac_cams:
    ax, ay, az = c["pos"]
    d_fl, idx_fl = fl_all_tree.query([ax, az])
    rd_y = sample_smooth_y(float(fl_all_xz[idx_fl, 0]), float(fl_all_xz[idx_fl, 1]))
    is_tunnel = "tunnel" in c["name"].lower()
    if is_tunnel:
        # Preserve exact tunnel interior camera height so it stays BELOW tunnel ceiling!
        ry = ay + SHIFT_Y
    else:
        # Ensure outdoor cameras clear the 1.2m Armco barrier without clipping into balconies/trees
        ry = max(ay + SHIFT_Y, rd_y + 2.2)
    rx, rz = -ax, -az
    cams_rnw.append({"name":c["name"],"eye":(rx,ry,rz),"s":c["in"],"e":c["out"],"tunnel":is_tunnel})
    print(f"  {c['name']:18s} [{c['in']:.3f}..{c['out']:.3f}] d_fl={d_fl:5.1f}m agl={ry - rd_y:+5.1f}m")

def pack_rep4(lap_length, records_spec, points_spec=None):
    hdr = bytearray(0x40); hdr[0:4] = b"REP4"
    hdr[0x14:0x18]=f32(lap_length); hdr[0x18:0x1C]=f32(max(r["end"] for r in records_spec))
    hdr[0x1C:0x20]=u32(1); hdr[0x20:0x24]=u32(len(records_spec)); hdr[0x24:0x28]=u32(0x40)
    recs_buf = bytearray(0x7C * len(records_spec))
    pts_spec = points_spec or []; pts_at = 0x40 + len(recs_buf)
    while pts_at & 15: recs_buf.append(0); pts_at += 1
    hdr[0x2C:0x30]=u32(len(pts_spec)); hdr[0x30:0x34]=u32(pts_at if pts_spec else 0)
    pts_buf = bytearray(0x30 * len(pts_spec))
    for i, pt in enumerate(pts_spec):
        o = 0x30*i; pts_buf[o+4:o+16]=f32(pt["at"][0])+f32(pt["at"][1])+f32(pt["at"][2])
        pts_buf[o+16:o+24]=f32(pt["start"])+f32(pt["end"]); pts_buf[o+36:o+40]=f32(26.0)
    cb = pts_at + len(pts_buf); cbuf = bytearray()
    def add_c(keys):
        if not keys: return 0
        while len(cbuf)&3: cbuf.append(0)
        o = cb + len(cbuf); cbuf.extend(u32(len(keys)))
        for t, v in keys: cbuf.extend(f32(t)+f32(v))
        return o
    for i, r in enumerate(records_spec):
        o = 0x7C*i; recs_buf[o:o+12]=u32(r["kind"])+f32(r["start"])+f32(r["end"])
        recs_buf[o+0x18:o+0x20]=f32(r.get("dissolve",0.0))+f32(8.0)
        for k in range(3):
            recs_buf[o+0x34+4*k:o+0x38+4*k]=u32(add_c(r["eye"][k]))
            if "look" in r: recs_buf[o+0x40+4*k:o+0x44+4*k]=u32(add_c(r["look"][k]))
        recs_buf[o+0x4C:o+0x50]=u32(add_c(r["lens"]))
        recs_buf[o+0x50:o+0x58]=u32(add_c([(0,0),(1,0)]))+u32(add_c([(0,0),(1,0)]))
        recs_buf[o+0x5C:o+0x64]=f32(r.get("fmin",8.5))+f32(r.get("fmax",48.0))
        recs_buf[o+0x64:o+0x6C]=u32(add_c([(0,0.88),(1,0.88)]))+u32(add_c([(0,0.92),(1,0.92)]))
    out = hdr + recs_buf + pts_buf + cbuf
    while len(out)&15: out.append(0)
    out[0x0C:0x10] = u32(len(out)); return bytes(out)

tv_recs = []
for li in range(2):
    bd = li * lap_len
    for ci, c in enumerate(cams_rnw):
        sd, ed = bd + c["s"]*lap_len, bd + c["e"]*lap_len + (25.0 if li==1 and ci==len(cams_rnw)-1 else 0.0)
        ex, ey, ez = c["eye"]
        wm = 20.0 if c["tunnel"] else (15.0 if li == 0 else 13.0)
        tv_recs.append({"kind":0x104,"start":sd,"end":ed,"eye":[[(0,ex),(1,ex)],[(0,ey),(1,ey)],[(0,ez),(1,ez)]],"lens":[(0,wm),(1,wm)],"fmin":10.0 if c["tunnel"] else 8.0,"fmax":52.0 if c["tunnel"] else 46.0})
secs[44] = pack_rep4(lap_len, tv_recs, [{"at":c["eye"],"start":c["s"]*lap_len,"end":c["e"]*lap_len} for c in cams_rnw])

# Slot 48 REP4 (4 Monaco scenic pre-race flyovers: Start/Harbor, Casino Square, Loews Hairpin, Swimming Pool)
scenic_recs = []
for ia, ib, dxo, dyo, dzo in [
    (310, 12,  18.0, 18.0, -18.0),  # Start/Finish & Ste Devote
    (80,  96,  20.0, 22.0,  20.0),  # Casino Square
    (116, 130, 25.0, 24.0,  15.0),  # Grand Hotel (Loews) Hairpin
    (242, 260, -25.0, 20.0, 15.0),  # Harbor & Swimming Pool
]:
    pA, pB = cp_mids[ia], cp_mids[ib]; mid = 0.5*(pA+pB)
    scenic_recs.append({"kind":0x10,"start":0,"end":7.5,"dissolve":1.0,"eye":[[(0,pA[0]+dxo),(1,pB[0]+dxo)],[(0,pA[1]+dyo),(1,pB[1]+dyo)],[(0,pA[2]+dzo),(1,pB[2]+dzo)]],"look":[[(0,pA[0]),(1,mid[0])],[(0,pA[1]+2),(1,mid[1]+2)],[(0,pA[2]),(1,mid[2])]],"lens":[(0,38),(1,38)],"fmin":20,"fmax":60})
secs[48] = pack_rep4(lap_len, scenic_recs)

final_crs = bytearray(256)
for sl in sorted(secs.keys()):
    while len(final_crs)&15: final_crs.append(0)
    final_crs[sl*4:sl*4+4] = u32(len(final_crs)); final_crs.extend(secs[sl])
while len(final_crs)&15: final_crs.append(0)
open(crs_out, "wb").write(final_crs)

# ---- 11. MANDATORY FULL VERIFIER (All 3 RNW4 Walls, CourseLines::prepare() 0 drops, 0 Off-Tarmac AI Straights) ----
chk = open(crs_out, "rb").read(); r = chk[rd32(chk, 55*4):]
bmin_r=[rdf(r,0x20),rdf(r,0x24),rdf(r,0x28)]; bmax_r=[rdf(r,0x2C),rdf(r,0x30),rdf(r,0x34)]
depth_r=rd16(r,0x4C); tree_r=rd32(r,0x80); cl_r=rd32(r,0x7C); lk_r=rd32(r,0x64)
cp_r=rd32(r,0x60); ncp_r=rd16(r,0x3C)
cps_r=[(np.array([rdf(r,cp_r+40*k),rdf(r,cp_r+40*k+4),rdf(r,cp_r+40*k+8)]),
        np.array([rdf(r,cp_r+40*k+12),rdf(r,cp_r+40*k+16),rdf(r,cp_r+40*k+20)]),
        np.array([rdf(r,cp_r+40*k+24),rdf(r,cp_r+40*k+28),rdf(r,cp_r+40*k+32)]),
        rdf(r,cp_r+40*k+36)) for k in range(ncp_r)]
def _clat(x,y,z):
    lo, hi, p = list(bmin_r), list(bmax_r), [x,y,z]; nd, lf = 0, 0
    for d in range(depth_r,0,-1):
        b=r[tree_r+nd]; ax=b>>6; bel=(1<<(d-1))-1; rt=False
        if ax<3: sp=lo[ax]+(hi[ax]-lo[ax])*((b&63)+0.5)/64.0; rt=p[ax]>=sp; (lo if rt else hi).__setitem__(ax,sp)
        lf=lf*2+(1 if rt else 0); nd+=1+(bel if rt else 0)
    return lf
def _qp(px,pz,a,b,c,d):
    ax,az=a[0],a[2]; bx,bz=b[0],b[2]; cx,cz=c[0],c[2]; dx,dz=d[0],d[2]
    acx,acz=cx-ax,cz-az; dbx,dbz=bx-dx,bz-dz; apx,apz=px-ax,pz-az
    s1=apz*acx-apx*acz
    if s1>0: return None
    abx,abz=bx-ax,bz-az; s2=apz*abx-apx*abz
    if s2<0: return None
    dpx,dpz=px-dx,pz-dz
    if dpz*dbx-dpx*dbz>0: return None
    dcx,dcz=cx-dx,cz-dz
    if dpz*dcx-dpx*dcz<0: return None
    ex,ez=-dcx-abx,-dcz-abz; kv=apz*ex-apx*ez
    if acx==0 and acz==0: return -s2/kv
    q=abz*acx-abx*acz; rv=acz*ex-acx*ez; b0,b1=kv+q,q-kv
    disc=math.sqrt(max(0.0,b0*b0+4.0*s2*rv))
    return (2.0*s1)/(b1-disc) if (b1-disc)!=0 else 0.0
def _cdist(rx,rz):
    cl=_clat(rx,20.0,rz); co=cl_r+16*cl; cnt=rd16(r,co+2); fst=rd16(r,co+4)
    for k in range(cnt):
        i=rd16(r,lk_r+2*(fst+k)); j=(i+1)%ncp_r; a,b=cps_r[i],cps_r[j]
        u=_qp(rx,rz,a[0],b[0],a[1],b[1])
        if u is None: u=_qp(rx,rz,a[1],b[1],a[2],b[2])
        if u is not None:
            fr,to=a[3],b[3]; to=to+lap_len if to<fr else to
            dv=fr+(to-fr)*u; return dv-lap_len if dv>lap_len else dv
    return 0.0

ad_chk = open(crs_out + ".ad", "rb").read(); av = ad_chk[rd32(ad_chk,4):]; tv = rd32(av,0x18)
for li in (6, 1, 2, 3, 4):
    off = rd32(av, tv + li*4); cnt = rd32(av, off); ld_ = 0.0; drops = 0; ds = []; la = False
    off_tarm_str = 0
    for k in range(cnt):
        po = off + 0x40 + k*0x40; d = _cdist(-rdf(av,po+4), rdf(av,po+8))
        if li == 4:
            if d < lap_len*0.5: la = True
            if la: d += lap_len
        ds.append(d)
        if not (ld_ < d): drops += 1
        ld_ = d
        if li in (6, 1, 2) and av[po] == 0:
            npo = off + 0x40 + ((k+1)%cnt)*0x40
            a_ac = np.array([rdf(av,po+4), -rdf(av,po+8)])
            b_ac = np.array([rdf(av,npo+4), -rdf(av,npo+8)])
            if not chord_is_on_tarmac(a_ac, b_ac, samples=19):
                off_tarm_str += 1
    print(f"VERIFIED CourseLines::prepare() line {li}: cnt={cnt:3d}, dist=[{ds[0]:.1f}..{ds[-1]:.1f}]m, drops={drops}, off_tarm_straights={off_tarm_str}")
    if li == 4:
        print(f"  line 4 dists: {[round(x,1) for x in ds]}")
    assert drops == 0, f"AI line {li} drops={drops} (ds={ds})"
    if li in (6, 1, 2, 3):
        line_xz = np.array([[rdf(av, off + 0x40 + k*0x40 + 4), -rdf(av, off + 0x40 + k*0x40 + 8)] for k in range(cnt)], dtype=np.float64)
        wc_ai = count_wall_crossings_vec(line_xz, closed=True)
        print(f"  VERIFIED compiled line {li} wall_crossings={wc_ai} (must be 0)")
        assert wc_ai == 0, f"Compiled AI line {li} crosses a wall ({wc_ai} hits)!"
    if li in (6, 1, 2):
        assert off_tarm_str == 0, f"AI line {li} still has {off_tarm_str} off-tarmac straight(s)!"

# Verify ALL 320 compiled RNW4 checkpoints have ZERO all-pairs crossings (including adjacent!) and ZERO fast_lane misses / multi-hits!
cp_cross_compiled = 0
for i in range(ncp_r):
    Li = np.array([cps_r[i][0][0], cps_r[i][0][2]])
    Ri = np.array([cps_r[i][2][0], cps_r[i][2][2]])
    for j in range(i + 1, ncp_r):
        if i == 0 and j == ncp_r - 1: continue
        Lj = np.array([cps_r[j][0][0], cps_r[j][0][2]])
        Rj = np.array([cps_r[j][2][0], cps_r[j][2][2]])
        if scross(Li, Ri, Lj, Rj):
            cp_cross_compiled += 1
print(f"VERIFIED compiled RNW4 ALL-PAIRS checkpoint crossings: {cp_cross_compiled} (must be 0)")
assert cp_cross_compiled == 0, f"Compiled RNW4 checkpoints have {cp_cross_compiled} crossings!"

fl_misses, fl_multi = 0, 0
for idx_f in range(0, len(fl_all_xz), 3):
    rx, rz = -float(fl_all_xz[idx_f, 0]), -float(fl_all_xz[idx_f, 1])
    hits = []
    for i in range(ncp_r):
        j = (i + 1) % ncp_r; a, b = cps_r[i], cps_r[j]
        if _qp(rx, rz, a[0], b[0], a[1], b[1]) is not None or _qp(rx, rz, a[1], b[1], a[2], b[2]) is not None:
            hits.append(i)
    if len(hits) == 0: fl_misses += 1
    elif len(hits) > 1: fl_multi += 1
print(f"VERIFIED compiled RNW4 fast_lane full scan ({len(fl_all_xz)//3} pts): misses={fl_misses}, multi_hits={fl_multi} (both must be 0)")
assert fl_misses == 0 and fl_multi == 0, f"Compiled RNW4 checkpoint scan failed: misses={fl_misses}, multi_hits={fl_multi}"

# Verify ALL 3 compiled RNW4 wall loops!
n_w, w_at = rd16(r,0x4E), rd32(r,0x84)
wv = [(rdf(r,w_at+16*i), rdf(r,w_at+16*i+8), rd32(r,w_at+16*i+12)) for i in range(n_w)]
wc, cur = [], []
for v in wv:
    cur.append(v)
    if struct.unpack("<h", struct.pack("<H", v[2]&0xFFFF))[0] < 0: wc.append(cur); cur = []
assert len(wc) == 3, f"Expected 3 compiled RNW4 wall chains, got {len(wc)}"
for ci, ch in enumerate(wc):
    pts_w = np.array([[v[0], v[1]] for v in ch], dtype=np.float64)
    sa = float(0.5 * np.sum(pts_w[:,0]*np.roll(pts_w,-1,0)[:,1] - np.roll(pts_w,-1,0)[:,0]*pts_w[:,1]))
    want = "inward (area<0)" if ci == 0 else "outward island (area>0)"
    ok = (sa < 0) if ci == 0 else (sa > 0)
    print(f"VERIFIED RNW4 wall {ci}: {len(ch):3d} pts, signed_area={sa:+.1f} [{want}] -> {'OK' if ok else 'FLIPPED!'}")
    assert ok, f"RNW4 wall {ci} was flipped by gt4tool!"

# Save zoomed compiled checkpoint overlay around Swimming Pool / Rascasse / Noghes / Pit Lane!
CW, CH = 960, 1200
c_xmin, c_xmax, c_zmin, c_zmax = 150.0, 390.0, -530.0, -150.0
def cpx(x, z): return ((x-c_xmin)/(c_xmax-c_xmin)*CW, (z-c_zmin)/(c_zmax-c_zmin)*CH)
cim = Image.new("RGB", (CW, CH), (18, 22, 26)); cdr = ImageDraw.Draw(cim)
for k in list(range(250, ncp_r)) + list(range(0, 12)):
    L, M, R, d = cps_r[k]
    col = (0, 220, 255) if k >= 292 or k <= 2 else (255, 180, 0)
    cdr.line([cpx(L[0], L[2]), cpx(R[0], R[2])], fill=col, width=1)
    if k % 4 == 0 or (286 <= k <= 296):
        mx, my = cpx(M[0], M[2]); cdr.text((mx, my), str(k), fill=(255,255,255))
for ch in wc:
    wpts = [cpx(v[0], v[1]) for v in ch]
    cdr.line(wpts + [wpts[0]], fill=(255, 50, 50), width=2)
cim.save(f"{SCR}/diag_cp_v1_1.png")
print(f"Saved {SCR}/diag_cp_v1_1.png")

# Save full-track AI + Pit + Camera verification plot!
PW, PH = 1280, 1520
sc_p = min((PW-40)/(xmax-xmin), (PH-40)/(zmax-zmin))
ox_p, oz_p = (PW - (xmax-xmin)*sc_p)*0.5, (PH - (zmax-zmin)*sc_p)*0.5
aim = Image.new("RGB", (PW, PH), (20, 24, 28)); adr = ImageDraw.Draw(aim)
def apx(x, z): return (ox_p + (x - xmin)*sc_p, oz_p + (z - zmin)*sc_p)
for j, i in zip(*np.where(quad_in)):
    c = int(quad_surf[j, i])
    col = {2:(95,100,110), 3:(180,65,65), 4:(205,140,40)}.get(c, (45,45,45))
    adr.rectangle([apx(xs[i], zs[j]), apx(xs[i]+STEP, zs[j]+STEP)], fill=col)
for wxz in ALL_WALLS:
    wp = [apx(p[0], p[1]) for p in wxz]
    adr.line(wp + [wp[0]], fill=(255, 65, 65), width=2)
for li, lcol, lw in [(1, (80,170,255), 2), (2, (255,110,220), 2), (3, (0,240,255), 2), (6, (255,255,0), 3)]:
    off = rd32(av, tv + li*4); cnt = rd32(av, off)
    for k in range(cnt):
        po = off + 0x40 + k*0x40; npo = off + 0x40 + ((k+1)%cnt)*0x40
        a_ac = (rdf(av,po+4), -rdf(av,po+8)); b_ac = (rdf(av,npo+4), -rdf(av,npo+8))
        adr.line([apx(*a_ac), apx(*b_ac)], fill=lcol, width=lw)
        if li == 6:
            px, py = apx(*a_ac)
            adr.ellipse([px-2, py-2, px+2, py+2], fill=(255,60,60) if av[po]==1 else (0,255,120))
for c in cams_rnw:
    cx, _, cz = c["eye"]
    px, py = apx(-cx, -cz)
    adr.polygon([(px,py-6),(px+6,py),(px,py+6),(px-6,py)], fill=(0,240,255), outline=(0,0,0))
aim.save(f"{SCR}/monaco_v1_1_ai_verify.png")
print(f"Saved {SCR}/monaco_v1_1_ai_verify.png")
print(f"VERIFIED Slot 33 GTCM + Slot 44 REP4 ({len(cams_rnw)} F1 TV cams) + Slot 48 Scenic! Lap={lap_len:.2f}m, pits={rd16(r,0x52)}")

# ---- 12. UI Pictures + mod.ini + courses/monaco_2022.ini + ZIP ----
prev = Image.open(f"{BASE}/ui/preview.png").convert("RGB")
prev.resize((640,360), Image.LANCZOS).save(f"{MOD_DIR}/pictures/monaco_photo.png", optimize=True)
prev.resize((320,180), Image.LANCZOS).save(f"{MOD_DIR}/pictures/monaco_thumb.png", optimize=True)
outl = Image.open(f"{BASE}/ui/outline_cropped.png").convert("RGBA")
mi_ = Image.new("RGBA", (512,512), (0,0,0,0)); outl.thumbnail((460,460), Image.LANCZOS)
mi_.paste(outl, ((512-outl.size[0])//2, (512-outl.size[1])//2), outl)
mi_.save(f"{MOD_DIR}/pictures/monaco_map.png", optimize=True)

with open(f"{MOD_DIR}/mod.ini", "w", newline="\n") as f:
    f.write("""[mod]
name = Circuit de Monaco 2022
version = 1.1
author = Decol (decolgenz, Indonesia) - AC -> GT4 R-Spec conversion; original AC track: monaco_gp22 (Pyyer)
description = [ID] Mod sirkuit 3D Circuit de Monaco 2022 (Monte Carlo, 3.34 km, 19 tikungan, elevasi 43 m) untuk GT4 SpecII Revisited / GT4 R-Spec: 60 FPS Android Vulkan, 3-loop street barrier & pitwall solid, rolling start bersih (0 checkpoint crossing), AI hairpin-tuned (Loews & Rascasse), pit stop aktif (6 box), sponsor F1 2022, live GTCM HUD minimap, 21 kamera TV F1 (termasuk Fairmont Tunnel) + 4 scenic menu shots. Dikonversi oleh kreator Indonesia: Decol (decolgenz) | TikTok: @rotiirebus_. [EN] Full 3D Circuit de Monaco (Monte Carlo, 3.34 km, 19 turns, 43 m elevation change, clockwise) converted from Assetto Corsa (2022 F1 Grand Prix edition): watertight smooth street & kerb collision, exact 3-loop barrier walls (outer, inner, pit wall island with clean Sainte Devote pit exit), tarmac-locked Polyphony-style AI tuned for Grand Hotel Hairpin & Rascasse, working pit stops (6 boxes), 2022 F1 sponsors, live GTCM HUD minimap, 21 official F1 TV broadcast replay cameras (including Fairmont Tunnel), and 4 scenic menu flyover shots. v1.1 fixes: eliminated Anthony Noghes bow-tie & Swimming Pool checkpoint overlaps via global all-pairs de-crosser (0 crossings, 0 multi-hits across all 320 checkpoints for clean 32-car rolling starts) and moved to World Circuits category alongside Sepang & Red Bull Ring. Original AC track: monaco_gp22 (Pyyer).
""")

with open(f"{MOD_DIR}/courses/monaco_2022.ini", "w", newline="\n") as f:
    f.write("""[course]
name = Circuit de Monaco
short_name = Monaco
category = circuit
description = Circuit de Monaco in Monte Carlo (3.34 km, 19 turns, 43 m elevation change, clockwise). Full 3D 2022 F1 Grand Prix conversion with smooth street kerbs, exact barrier & pit walls, hairpin-tuned AI, working pit stops, live HUD minimap, and 21 official F1 TV broadcast replay cameras including Fairmont Tunnel.
cars = 6
surface = tarmac
height = 43
base = tsukuba

[parts]
road = data/monaco_2022.crs
scenery = data/monaco_2022.crs

[pictures]
photo = pictures/monaco_photo.png
map = pictures/monaco_map.png
thumb = pictures/monaco_thumb.png
""")

zip_out = f"{SCR}/{MOD_NAME}.zip"
with zipfile.ZipFile(zip_out, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
    for root, dirs, files in os.walk(MOD_DIR):
        for fn in sorted(files):
            full = os.path.join(root, fn)
            zf.write(full, f"{MOD_NAME}/{os.path.relpath(full, MOD_DIR)}")
print(f"PACKAGED: {zip_out} ({os.path.getsize(zip_out)/1024/1024:.2f} MB)")
