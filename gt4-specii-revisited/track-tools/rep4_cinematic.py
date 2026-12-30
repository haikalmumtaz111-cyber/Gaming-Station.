"""Reusable 5-Variant Cinematic REP4 Replay Camera Generator for GT4 R-Spec.

Emits a standards-compliant GT4 REP4 block (slot 44) with 5 distinct professional
broadcast/cinematic camera variants cycling automatically across laps:
  Lap 1: F1 Classic TV Broadcast  (elevated official TV towers, crisp auto-zoom)
  Lap 2: Aerial & Drone/Crane     (100-keyframe heli lead/chase & arc crane sweeps)
  Lap 3: GTWC Low-Kerb Speed Rush (0.9-1.35 m kerb whip-pans & guardrail dollies + roll)
  Lap 4: WEC Telephoto Bokeh      (distant long-lens slow drift + f/2.0 DOF bokeh)
  Lap 5: Apex Sniper & Chase Mix  (braking 3/4 hero, oblique chicane, rear exit tracking)

All coordinates are in GT4 RNW4 world space: (-x_ac, y_ac + shift_y, -z_ac).
Verified against GT4 R-Spec's ReplayScript::parse / period / variant_count / choose.
"""

import math
import re
import struct
import numpy as np
from scipy.spatial import cKDTree


def _u32(v):
    return struct.pack("<I", int(v) & 0xFFFFFFFF)


def _f32(v):
    return struct.pack("<f", float(v))


def _rd16(b, o):
    return struct.unpack_from("<H", b, o)[0]


def _rd32(b, o):
    return struct.unpack_from("<I", b, o)[0]


def _rdf(b, o):
    return struct.unpack_from("<f", b, o)[0]


def parse_rnw4_geometry(rnw4_bytes):
    """Extract track length, checkpoint centerline/left/right, road vertices, and wall vertices."""
    assert rnw4_bytes[:4] == b"RNW4", "Not a valid RNW4 block"
    lap_len = _rdf(rnw4_bytes, 0x14)
    ncp = _rd16(rnw4_bytes, 0x3C)
    cp_at = _rd32(rnw4_bytes, 0x60)
    cp_l = np.zeros((ncp, 3), dtype=np.float64)
    cp_m = np.zeros((ncp, 3), dtype=np.float64)
    cp_r = np.zeros((ncp, 3), dtype=np.float64)
    cp_v = np.zeros(ncp, dtype=np.float64)
    for i in range(ncp):
        o = cp_at + 0x28 * i
        cp_l[i] = struct.unpack_from("<3f", rnw4_bytes, o)
        cp_m[i] = struct.unpack_from("<3f", rnw4_bytes, o + 12)
        cp_r[i] = struct.unpack_from("<3f", rnw4_bytes, o + 24)
        cp_v[i] = _rdf(rnw4_bytes, o + 36)

    nv = _rd16(rnw4_bytes, 0x46)
    v_at = _rd32(rnw4_bytes, 0x74)
    road_v = np.array(
        [struct.unpack_from("<3f", rnw4_bytes, v_at + 16 * i) for i in range(nv)],
        dtype=np.float64,
    )

    nw = _rd16(rnw4_bytes, 0x4E)
    w_at = _rd32(rnw4_bytes, 0x84)
    wall_v = np.array(
        [struct.unpack_from("<3f", rnw4_bytes, w_at + 16 * i) for i in range(nw)],
        dtype=np.float64,
    )
    return {
        "lap_len": float(lap_len),
        "cp_l": cp_l,
        "cp_m": cp_m,
        "cp_r": cp_r,
        "cp_v": cp_v,
        "road_v": road_v,
        "wall_v": wall_v,
    }


def parse_ac_cameras_ini(path):
    """Parse Assetto Corsa data/cameras.ini into deduplicated contiguous [0..1] shots."""
    txt = open(path, errors="ignore").read()
    raw = []
    for blk in re.split(r"(?m)^\[CAMERA_\d+\]\s*$", txt)[1:]:
        kv = {}
        for line in blk.splitlines():
            if "=" in line:
                k, v = line.split("=", 1)
                kv[k.strip()] = v.strip()
        if "POSITION" not in kv:
            continue
        px, py, pz = [float(x) for x in kv["POSITION"].split(",")]
        raw.append(
            {
                "name": kv.get("NAME", "cam"),
                "pos": (px, py, pz),
                "in": float(kv.get("IN_POINT", 0.0)),
                "out": float(kv.get("OUT_POINT", 1.0)),
            }
        )
    dedup = []
    for c in raw:
        if any(abs(c["in"] - x["in"]) < 1e-4 for x in dedup):
            continue
        dedup.append(c)
    dedup.sort(key=lambda x: x["in"])
    cams = []
    if dedup and dedup[-1]["in"] > 0.9 and dedup[0]["in"] > 0.005:
        c_sf = dedup[-1]
        cams.append({"name": c_sf["name"] + "_sf", "pos": c_sf["pos"], "in": 0.0, "out": dedup[0]["in"]})
    for i, c in enumerate(dedup):
        nxt = dedup[i + 1]["in"] if i + 1 < len(dedup) else 1.0
        cams.append({"name": c["name"], "pos": c["pos"], "in": c["in"], "out": nxt})
    if cams:
        cams[0]["in"] = 0.0
        cams[-1]["out"] = 1.0
    return cams


class TrackFrame:
    """Continuous Frenet-like query frame along the RNW4 track centerline."""

    def __init__(self, geom, obstacle_boxes=None):
        self.lap_len = geom["lap_len"]
        self.cp_m = geom["cp_m"]
        self.cp_l = geom["cp_l"]
        self.cp_r = geom["cp_r"]
        self.cp_v = geom["cp_v"]
        self.ncp = len(self.cp_m)
        self.obstacle_boxes = obstacle_boxes or []  # list of (xmin, xmax, ymin, ymax, zmin, zmax) in RNW4 coords

        # Build dense 1-meter arc-length lookup along checkpoints (periodic)
        self.n_samples = max(720, int(round(self.lap_len / 2.0)))
        self.s_grid = np.linspace(0.0, self.lap_len, self.n_samples, endpoint=False)

        # Ensure monotonic v with wrap point at lap_len
        v_ext = np.concatenate([self.cp_v, [self.lap_len]])
        m_ext = np.vstack([self.cp_m, self.cp_m[0:1]])
        l_ext = np.vstack([self.cp_l, self.cp_l[0:1]])
        r_ext = np.vstack([self.cp_r, self.cp_r[0:1]])

        self.pos = np.column_stack([np.interp(self.s_grid, v_ext, m_ext[:, k]) for k in range(3)])
        self.pos_l = np.column_stack([np.interp(self.s_grid, v_ext, l_ext[:, k]) for k in range(3)])
        self.pos_r = np.column_stack([np.interp(self.s_grid, v_ext, r_ext[:, k]) for k in range(3)])

        # Smooth tangent in XZ
        nxt = np.roll(self.pos, -2, axis=0)
        prv = np.roll(self.pos, 2, axis=0)
        tang = nxt - prv
        tang[:, 1] = 0.0
        t_len = np.maximum(np.linalg.norm(tang, axis=1, keepdims=True), 1e-6)
        self.fwd = tang / t_len
        # Right vector perpendicular to fwd in XZ: cross(fwd, up) = (-fwd_z, 0, fwd_x)
        # Verify sign against (pos_r - pos_l)
        cand_r = np.column_stack([-self.fwd[:, 2], np.zeros(self.n_samples), self.fwd[:, 0]])
        actual_lr = self.pos_r - self.pos_l
        actual_lr[:, 1] = 0.0
        sign = 1.0 if np.mean(np.sum(cand_r * actual_lr, axis=1)) >= 0 else -1.0
        self.right = cand_r * sign

        # Half-width to left/right checkpoint edges (clamped to realistic track corridor)
        self.w_left = np.clip(np.linalg.norm((self.pos_l - self.pos)[:, [0, 2]], axis=1), 6.0, 22.0)
        self.w_right = np.clip(np.linalg.norm((self.pos_r - self.pos)[:, [0, 2]], axis=1), 6.0, 22.0)

        # Signed horizontal curvature (rad/m): positive = turning right, negative = turning left
        ds = self.lap_len / self.n_samples
        ang = np.arctan2(self.fwd[:, 0], self.fwd[:, 2])
        dang = np.unwrap(ang)
        # Periodic finite diff over ~24m window for clean corner detection
        win = max(3, int(round(12.0 / ds)))
        curv = np.zeros(self.n_samples)
        for i in range(self.n_samples):
            a0 = ang[(i - win) % self.n_samples]
            a1 = ang[(i + win) % self.n_samples]
            da = math.remainder(a1 - a0, 2.0 * math.pi)
            # Sign relative to right vector
            curv[i] = da / (2.0 * win * ds)
        self.curv = curv

        # KD-trees for road elevation & wall clearance
        self.road_tree = cKDTree(geom["road_v"][:, [0, 2]])
        self.road_y = geom["road_v"][:, 1]
        self.wall_tree = cKDTree(geom["wall_v"][:, [0, 2]]) if len(geom["wall_v"]) else None
        self.center_tree = cKDTree(self.pos[:, [0, 2]])

    def sample(self, s):
        """Return (pos, fwd, right, curv, w_left, w_right) at distance s (wrapped mod lap_len)."""
        sm = s % self.lap_len
        u = (sm / self.lap_len) * self.n_samples
        i0 = int(math.floor(u)) % self.n_samples
        i1 = (i0 + 1) % self.n_samples
        f = u - math.floor(u)
        p = self.pos[i0] * (1.0 - f) + self.pos[i1] * f
        fw = self.fwd[i0] * (1.0 - f) + self.fwd[i1] * f
        fn = math.hypot(fw[0], fw[2])
        if fn > 1e-6:
            fw = fw / fn
        rt = self.right[i0] * (1.0 - f) + self.right[i1] * f
        rn = math.hypot(rt[0], rt[2])
        if rn > 1e-6:
            rt = rt / rn
        cv = self.curv[i0] * (1.0 - f) + self.curv[i1] * f
        wl = self.w_left[i0] * (1.0 - f) + self.w_left[i1] * f
        wr = self.w_right[i0] * (1.0 - f) + self.w_right[i1] * f
        return p, fw, rt, cv, wl, wr

    def ground_y(self, x, z, fallback_y):
        d, idx = self.road_tree.query([x, z], k=min(6, len(self.road_y)))
        if np.ndim(d) == 0:
            return float(self.road_y[idx]) if d < 45.0 else fallback_y
        if d[0] > 45.0:
            return fallback_y
        w = 1.0 / np.maximum(d, 0.25) ** 2
        return float(np.sum(w * self.road_y[idx]) / np.sum(w))

    def max_safe_offset(self, pos, side_vec, target_off, min_off=7.5, max_off=18.0):
        """Clamp lateral offset so kerbside cameras stay safely inside the open track/runoff."""
        if self.wall_tree is None:
            return float(np.clip(target_off, min_off, max_off))
        best = min_off
        for step in np.linspace(min_off, max(min_off, target_off), 10):
            cand = pos + side_vec * step
            dw, _ = self.wall_tree.query([cand[0], cand[2]])
            if dw < 1.35:
                break
            best = step
        return float(np.clip(best, min_off, max_off))

    def clear_obstacles(self, x, y, z, prefer_above=True, min_y=None):
        """Ensure camera (x,y,z) is never inside a grandstand/pit building bounding box."""
        if min_y is not None and y < min_y:
            y = min_y
        for xmin, xmax, ymin, ymax, zmin, zmax in self.obstacle_boxes:
            pad = 2.5
            if (xmin - pad) <= x <= (xmax + pad) and (zmin - pad) <= z <= (zmax + pad):
                if (ymin - 1.5) <= y <= (ymax + 2.5):
                    if prefer_above:
                        y = max(y, ymax + 3.8)
                    else:
                        # Push horizontally out toward nearest track centerline point
                        _, ci = self.center_tree.query([x, z])
                        cp = self.pos[ci]
                        vx, vz = cp[0] - x, cp[2] - z
                        vl = math.hypot(vx, vz)
                        if vl > 1e-3:
                            x = cp[0] - (vx / vl) * min(vl, 11.0)
                            z = cp[2] - (vz / vl) * min(vl, 11.0)
                        y = max(y, cp[1] + 1.1)
        return float(x), float(y), float(z)


def _const_curve(val, n=4):
    return [(i / float(n - 1), float(val)) for i in range(n)]


def _interp_curve(values):
    n = len(values)
    return [(i / float(n - 1), float(values[i])) for i in range(n)]


def _make_record(
    start,
    end,
    eye_xyz,
    lens_keys,
    kind=0x104,
    roll_keys=None,
    dof=0.0,
    aperture=8.0,
    haze=0.0,
    dissolve=0.0,
    fmin=6.5,
    fmax=52.0,
    follow_p=0.88,
    follow_y=0.92,
    offset_x=0.0,
    offset_y=0.0,
):
    """Create a REP4 record dict. eye_xyz can be (x,y,z) static or array of shape (K, 3)."""
    arr = np.asarray(eye_xyz, dtype=np.float64)
    if arr.ndim == 1:
        eye = [_const_curve(arr[0], 4), _const_curve(arr[1], 4), _const_curve(arr[2], 4)]
    else:
        eye = [_interp_curve(arr[:, k]) for k in range(3)]
    return {
        "kind": int(kind),
        "start": float(start),
        "end": float(end),
        "eye": eye,
        "lens": lens_keys,
        "roll": roll_keys if roll_keys is not None else _const_curve(0.0, 4),
        "dof": float(dof),
        "aperture": float(aperture),
        "haze": float(haze),
        "dissolve": float(dissolve),
        "fmin": float(fmin),
        "fmax": float(fmax),
        "follow": (_const_curve(follow_p, 4), _const_curve(follow_y, 4)),
        "offset": (_const_curve(offset_x, 4), _const_curve(offset_y, 4)),
    }


def _build_variant_1_f1_tv(tf, ac_cams, shift_y, base_d, extra_tail=0.0):
    """Variant 1: F1 Classic TV Broadcast — elevated official TV cameras with crisp auto-zoom."""
    L = tf.lap_len
    recs = []
    for idx, c in enumerate(ac_cams):
        ax, ay, az = c["pos"]
        rx, ry_raw, rz = -ax, ay + shift_y, -az
        _, ci = tf.center_tree.query([rx, rz])
        cp = tf.pos[ci]
        d_cl = math.hypot(rx - cp[0], rz - cp[2])
        if d_cl < 16.0:
            vx, vz = rx - cp[0], rz - cp[2]
            vl = max(math.hypot(vx, vz), 1e-3)
            rx = cp[0] + (vx / vl) * 19.0
            rz = cp[2] + (vz / vl) * 19.0
        gy = tf.ground_y(rx, rz, cp[1])
        ry = max(ry_raw, max(gy, cp[1]) + 6.5)
        rx, ry, rz = tf.clear_obstacles(rx, ry, rz, prefer_above=True, min_y=cp[1] + 5.0)

        s0 = base_d + c["in"] * L
        s1 = base_d + c["out"] * L + (extra_tail if idx == len(ac_cams) - 1 else 0.0)
        lens = [(0.0, 17.0), (0.48, 12.0), (1.0, 15.5)]
        recs.append(
            _make_record(
                s0,
                s1,
                (rx, ry, rz),
                lens_keys=lens,
                kind=0x104,
                roll_keys=_const_curve(0.0, 4),
                dof=0.0,
                aperture=8.0,
                fmin=7.5,
                fmax=44.0,
                follow_p=0.90,
                follow_y=0.94,
            )
        )
    return recs


def _build_variant_2_aerial_crane(tf, base_d, n_shots=18, extra_tail=0.0):
    """Variant 2: Aerial & Drone/Crane Flow — 100-keyframe sweeping heli & rising arc cranes."""
    L = tf.lap_len
    edges = np.linspace(0.0, L, n_shots + 1)
    recs = []
    K = 100
    ts = np.linspace(0.0, 1.0, K)

    for i in range(n_shots):
        s0_l, s1_l = float(edges[i]), float(edges[i + 1])
        s_mid = 0.5 * (s0_l + s1_l)
        _, _, _, cv_mid, _, _ = tf.sample(s_mid)
        seg_len = s1_l - s0_l

        # Choose movement archetype based on corner severity
        mode = "heli" if abs(cv_mid) < 0.0045 else ("crane" if abs(cv_mid) < 0.014 else "cable")
        side_sign = -1.0 if cv_mid > 0 else 1.0  # outside of corner (or alternating on straights)
        if mode == "heli":
            side_sign = 1.0 if (i % 2 == 0) else -1.0

        pts = np.zeros((K, 3), dtype=np.float64)
        rolls = np.zeros(K, dtype=np.float64)

        for k, t in enumerate(ts):
            if mode == "heli":
                # Heli lead-to-chase glide along the track at 18-26 m height
                s_cam = s0_l + (0.14 + 0.72 * t) * seg_len
                p, fw, rt, _, _, _ = tf.sample(s_cam)
                lat = side_sign * (24.0 + 7.0 * math.sin(math.pi * t))
                h = 17.5 + 6.0 * (1.0 - math.cos(math.pi * t)) * 0.5
                cx, cz = p[0] + rt[0] * lat, p[2] + rt[2] * lat
                cy = max(p[1], tf.ground_y(cx, cz, p[1])) + h
                rolls[k] = side_sign * (-1.8 + 3.6 * t)
            elif mode == "crane":
                # Rising arc crane around outside of fast sweeper
                s_cam = s0_l + (0.28 + 0.44 * t) * seg_len
                p, fw, rt, _, _, _ = tf.sample(s_cam)
                lat = side_sign * (18.0 + 14.0 * math.sin(math.pi * t))
                h = 9.5 + 13.5 * t
                cx, cz = p[0] + rt[0] * lat, p[2] + rt[2] * lat
                cy = max(p[1], tf.ground_y(cx, cz, p[1])) + h
                rolls[k] = side_sign * (2.5 * math.sin(math.pi * t))
            else:
                # Overhead cable-cam diagonal sweep across hairpin/braking complex
                s_cam = s0_l + (0.20 + 0.60 * t) * seg_len
                p, fw, rt, _, _, _ = tf.sample(s_cam)
                lat = side_sign * (18.0 - 30.0 * t)
                h = 19.0 + 4.0 * math.sin(math.pi * t)
                cx, cz = p[0] + rt[0] * lat, p[2] + rt[2] * lat
                cy = max(p[1], tf.ground_y(cx, cz, p[1])) + h
                rolls[k] = -1.5 + 3.0 * t

            cx, cy, cz = tf.clear_obstacles(cx, cy, cz, prefer_above=True, min_y=p[1] + 9.0)
            pts[k] = (cx, cy, cz)

        s0 = base_d + s0_l
        s1 = base_d + s1_l + (extra_tail if i == n_shots - 1 else 0.0)
        lens = [(0.0, 26.0), (0.5, 21.0), (1.0, 28.0)] if mode != "cable" else [(0.0, 22.0), (0.5, 18.0), (1.0, 25.0)]
        recs.append(
            _make_record(
                s0,
                s1,
                pts,
                lens_keys=lens,
                kind=0x504,  # lens_is_width + full_roll + look_at_car
                roll_keys=_interp_curve(rolls),
                dof=0.0,
                aperture=8.0,
                dissolve=0.20 if (i % 3 == 2) else 0.0,
                fmin=13.0,
                fmax=58.0,
                follow_p=0.92,
                follow_y=0.95,
            )
        )
    return recs


def _build_variant_3_gtwc_low_kerb(tf, base_d, n_shots=22, extra_tail=0.0):
    """Variant 3: GTWC Low-Kerb & Speed Rush — 0.9-1.35 m kerbside whip-pans & guardrail dollies + roll."""
    L = tf.lap_len
    edges = np.linspace(0.0, L, n_shots + 1)
    recs = []
    K = 100
    ts = np.linspace(0.0, 1.0, K)

    for i in range(n_shots):
        s0_l, s1_l = float(edges[i]), float(edges[i + 1])
        s_mid = 0.5 * (s0_l + s1_l)
        p_mid, fw_mid, rt_mid, cv_mid, wl_mid, wr_mid = tf.sample(s_mid)
        seg_len = s1_l - s0_l

        is_straight = abs(cv_mid) < 0.004
        # Alternate guardrail dolly on straights and low-kerb inside/outside whip-pan on corners
        if is_straight:
            side_sign = 1.0 if (i % 2 == 0) else -1.0
            pts = np.zeros((K, 3), dtype=np.float64)
            rolls = np.zeros(K, dtype=np.float64)
            for k, t in enumerate(ts):
                # Lateral guardrail speed dolly gliding 45m alongside car
                s_cam = s0_l + (0.35 + 0.25 * t) * seg_len
                p, fw, rt, _, wl, wr = tf.sample(s_cam)
                side_vec = rt * side_sign
                edge_w = wr if side_sign > 0 else wl
                off = tf.max_safe_offset(p, side_vec, edge_w + 1.5, min_off=8.5, max_off=15.0)
                cx, cz = p[0] + side_vec[0] * off, p[2] + side_vec[2] * off
                cy = max(p[1], tf.ground_y(cx, cz, p[1])) + 1.15
                cx, cy, cz = tf.clear_obstacles(cx, cy, cz, prefer_above=False, min_y=p[1] + 0.95)
                pts[k] = (cx, cy, cz)
                rolls[k] = side_sign * (3.2 * math.sin(math.pi * t))
            lens = [(0.0, 12.5), (0.55, 7.8), (1.0, 14.5)]
            roll_k = _interp_curve(rolls)
            eye_in = pts
        else:
            # Punchy low-kerb apex whip-pan! Inside of fast corners, outside exit on hairpins
            side_sign = (1.0 if cv_mid > 0 else -1.0) if (i % 2 == 0) else (-1.0 if cv_mid > 0 else 1.0)
            s_anchor = s0_l + 0.56 * seg_len
            p, fw, rt, cv, wl, wr = tf.sample(s_anchor)
            side_vec = rt * side_sign
            edge_w = wr if side_sign > 0 else wl
            off = tf.max_safe_offset(p, side_vec, edge_w + 1.2, min_off=8.0, max_off=14.5)
            cx, cz = p[0] + side_vec[0] * off, p[2] + side_vec[2] * off
            cy = max(p[1], tf.ground_y(cx, cz, p[1])) + (0.95 if (i % 3 != 0) else 1.35)
            cx, cy, cz = tf.clear_obstacles(cx, cy, cz, prefer_above=False, min_y=p[1] + 0.90)
            tilt = (4.8 if cv > 0 else -4.8)
            eye_in = (cx, cy, cz)
            roll_k = [(0.0, tilt * 0.6), (0.55, tilt), (1.0, -tilt * 0.4)]
            lens = [(0.0, 13.0), (0.52, 7.2), (1.0, 15.0)]

        s0 = base_d + s0_l
        s1 = base_d + s1_l + (extra_tail if i == n_shots - 1 else 0.0)
        recs.append(
            _make_record(
                s0,
                s1,
                eye_in,
                lens_keys=lens,
                kind=0x504,
                roll_keys=roll_k,
                dof=0.0,
                aperture=8.0,
                fmin=14.0,
                fmax=62.0,
                follow_p=0.96,
                follow_y=0.98,
            )
        )
    return recs


def _build_variant_4_wec_telephoto_bokeh(tf, base_d, n_shots=16, is_night=False, extra_tail=0.0):
    """Variant 4: WEC / Le Mans Telephoto Bokeh — long lens, slow artistic drift, f/2.0 DOF."""
    L = tf.lap_len
    edges = np.linspace(0.0, L, n_shots + 1)
    recs = []
    K = 100
    ts = np.linspace(0.0, 1.0, K)

    for i in range(n_shots):
        s0_l, s1_l = float(edges[i]), float(edges[i + 1])
        seg_len = s1_l - s0_l
        # Place camera far ahead looking back down the track (classic Le Mans long-lens compression!)
        s_anchor = (s0_l + 0.78 * seg_len) % L
        p, fw, rt, cv, _, _ = tf.sample(s_anchor)
        side_sign = -1.0 if cv > 0 else 1.0
        if abs(cv) < 0.003:
            side_sign = 1.0 if (i % 2 == 0) else -1.0
        lat = side_sign * (26.0 + 10.0 * ((i % 3) / 2.0))
        bx, bz = p[0] + rt[0] * lat, p[2] + rt[2] * lat
        gy = tf.ground_y(bx, bz, p[1])
        by = max(p[1], gy) + 4.2 + 2.8 * (i % 3)

        # Gentle 6m slider drift perpendicular to sightline
        pts = np.zeros((K, 3), dtype=np.float64)
        for k, t in enumerate(ts):
            drift = (t - 0.5) * 6.5
            cx = bx + fw[0] * drift
            cz = bz + fw[2] * drift
            cy = by + 0.6 * math.sin(math.pi * t)
            cx, cy, cz = tf.clear_obstacles(cx, cy, cz, prefer_above=True, min_y=p[1] + 3.8)
            pts[k] = (cx, cy, cz)

        s0 = base_d + s0_l
        s1 = base_d + s1_l + (extra_tail if i == n_shots - 1 else 0.0)
        lens = [(0.0, 8.2), (0.55, 6.0), (1.0, 7.6)]
        recs.append(
            _make_record(
                s0,
                s1,
                pts,
                lens_keys=lens,
                kind=0x504,
                roll_keys=_const_curve(1.2 * side_sign, 4),
                dof=1.0,
                aperture=2.0,  # creamy f/2.0 bokeh!
                haze=0.0 if is_night else (1.0 if abs(cv) < 0.003 else 0.0),
                dissolve=0.28 if (i % 2 == 1) else 0.0,
                fmin=4.5,
                fmax=26.0,
                follow_p=0.84,
                follow_y=0.88,
            )
        )
    return recs


def _build_variant_5_apex_sniper_mix(tf, base_d, n_shots=20, extra_tail=0.0):
    """Variant 5: Apex Sniper & Chase Mix — braking 3/4 hero, oblique chicane, low rear exit tracking."""
    L = tf.lap_len
    edges = np.linspace(0.0, L, n_shots + 1)
    recs = []
    K = 100
    ts = np.linspace(0.0, 1.0, K)

    for i in range(n_shots):
        s0_l, s1_l = float(edges[i]), float(edges[i + 1])
        seg_len = s1_l - s0_l
        s_mid = 0.5 * (s0_l + s1_l)
        _, _, _, cv_mid, _, _ = tf.sample(s_mid)
        # Look ahead curvature to spot heavy braking zones
        _, _, _, cv_end, _, _ = tf.sample(s0_l + 0.85 * seg_len)

        if abs(cv_end) > 0.011:
            archetype = "braking_hero"
        elif abs(cv_mid) > 0.0065:
            archetype = "oblique_chicane"
        else:
            archetype = "rear_exit"

        pts = np.zeros((K, 3), dtype=np.float64)
        rolls = np.zeros(K, dtype=np.float64)

        if archetype == "braking_hero":
            # Front 3/4 low hero shot ahead of apex, slowly pulling back as cars dive under braking
            side_sign = -1.0 if cv_end > 0 else 1.0
            for k, t in enumerate(ts):
                s_cam = s0_l + (0.88 + 0.10 * t) * seg_len
                p, fw, rt, _, wl, wr = tf.sample(s_cam)
                side_vec = rt * side_sign
                off = tf.max_safe_offset(p, side_vec, (wr if side_sign > 0 else wl) + 1.5, min_off=8.5, max_off=14.0)
                cx, cz = p[0] + side_vec[0] * off, p[2] + side_vec[2] * off
                cy = max(p[1], tf.ground_y(cx, cz, p[1])) + 1.45
                cx, cy, cz = tf.clear_obstacles(cx, cy, cz, prefer_above=False, min_y=p[1] + 1.1)
                pts[k] = (cx, cy, cz)
                rolls[k] = side_sign * (3.0 * (1.0 - t) - 1.0 * t)
            lens = [(0.0, 9.5), (0.65, 6.8), (1.0, 11.0)]
            dof, aper, fmin, fmax, diss = 1.0, 2.8, 6.0, 38.0, 0.22
        elif archetype == "oblique_chicane":
            # Oblique high-angle tracking sweeping cleanly over rapid S-curves / chicanes
            side_sign = 1.0 if cv_mid > 0 else -1.0
            for k, t in enumerate(ts):
                s_cam = s0_l + (0.18 + 0.64 * t) * seg_len
                p, fw, rt, _, _, _ = tf.sample(s_cam)
                lat = side_sign * 13.5
                cx, cz = p[0] + rt[0] * lat, p[2] + rt[2] * lat
                cy = max(p[1], tf.ground_y(cx, cz, p[1])) + 13.5
                cx, cy, cz = tf.clear_obstacles(cx, cy, cz, prefer_above=True, min_y=p[1] + 10.0)
                pts[k] = (cx, cy, cz)
                rolls[k] = side_sign * 2.2 * math.sin(math.pi * t)
            lens = [(0.0, 20.0), (0.5, 16.5), (1.0, 21.0)]
            dof, aper, fmin, fmax, diss = 0.0, 8.0, 11.0, 50.0, 0.0
        else:
            # Low rear exit tracking: camera chases behind/beside at 0.52x speed so car blasts away + zooms on exhaust!
            side_sign = 1.0 if (i % 2 == 0) else -1.0
            for k, t in enumerate(ts):
                s_cam = s0_l + (-0.04 + 0.46 * t) * seg_len
                p, fw, rt, _, wl, wr = tf.sample(s_cam)
                side_vec = rt * side_sign
                off = tf.max_safe_offset(p, side_vec, 7.5 + 3.0 * t, min_off=6.5, max_off=12.5)
                cx, cz = p[0] + side_vec[0] * off, p[2] + side_vec[2] * off
                cy = max(p[1], tf.ground_y(cx, cz, p[1])) + 1.55 + 0.5 * t
                cx, cy, cz = tf.clear_obstacles(cx, cy, cz, prefer_above=False, min_y=p[1] + 1.2)
                pts[k] = (cx, cy, cz)
                rolls[k] = side_sign * (-2.2 * (1.0 - t))
            lens = [(0.0, 11.5), (0.5, 8.5), (1.0, 6.2)]
            dof, aper, fmin, fmax, diss = 1.0, 2.8, 5.5, 42.0, 0.25

        s0 = base_d + s0_l
        s1 = base_d + s1_l + (extra_tail if i == n_shots - 1 else 0.0)
        recs.append(
            _make_record(
                s0,
                s1,
                pts,
                lens_keys=lens,
                kind=0x504,
                roll_keys=_interp_curve(rolls),
                dof=dof,
                aperture=aper,
                dissolve=diss,
                fmin=fmin,
                fmax=fmax,
                follow_p=0.92,
                follow_y=0.95,
            )
        )
    return recs


def pack_rep4_binary(lap_length, records_spec, variants=5, points_spec=None, marks_spec=None):
    """Pack a full GT4 REP4 section (with curves, ReplayPoints, and distance marks)."""
    records_spec = sorted(records_spec, key=lambda r: r["start"])
    script_end = max(r["end"] for r in records_spec)

    # Header (0x40) + 8-byte standard GT4 pad -> records at 0x48
    hdr = bytearray(0x48)
    hdr[0:4] = b"REP4"
    hdr[0x14:0x18] = _f32(lap_length)
    hdr[0x18:0x1C] = _f32(script_end)
    hdr[0x1C:0x20] = _u32(variants)
    hdr[0x20:0x24] = _u32(len(records_spec))
    hdr[0x24:0x28] = _u32(0x48)

    recs_buf = bytearray(0x7C * len(records_spec))
    while (len(hdr) + len(recs_buf)) & 15:
        recs_buf.append(0)

    pts_spec = points_spec or []
    pts_at = len(hdr) + len(recs_buf)
    hdr[0x2C:0x30] = _u32(len(pts_spec))
    hdr[0x30:0x34] = _u32(pts_at if pts_spec else 0)
    pts_buf = bytearray(0x30 * len(pts_spec))
    for i, pt in enumerate(pts_spec):
        o = 0x30 * i
        pts_buf[o : o + 4] = _u32(pt.get("kind", 0xC))
        pts_buf[o + 4 : o + 16] = _f32(pt["at"][0]) + _f32(pt["at"][1]) + _f32(pt["at"][2])
        pts_buf[o + 16 : o + 24] = _f32(pt["start"]) + _f32(pt["end"])
        pts_buf[o + 36 : o + 40] = _f32(pt.get("fov", 28.0))
    while len(pts_buf) & 15:
        pts_buf.append(0)

    marks = marks_spec or []
    marks_at = pts_at + len(pts_buf)
    hdr[0x34:0x38] = _u32(len(marks))
    hdr[0x38:0x3C] = _u32(marks_at if marks else 0)
    marks_buf = bytearray()
    for m in marks:
        marks_buf += _f32(m)
    while len(marks_buf) & 15:
        marks_buf.append(0)

    cb = marks_at + len(marks_buf)
    cbuf = bytearray()

    def add_curve(keys):
        if not keys:
            return 0
        while len(cbuf) & 3:
            cbuf.append(0)
        off = cb + len(cbuf)
        cbuf.extend(_u32(len(keys)))
        for t, v in keys:
            cbuf.extend(_f32(t) + _f32(v))
        return off

    for i, r in enumerate(records_spec):
        o = 0x7C * i
        recs_buf[o : o + 12] = _u32(r["kind"]) + _f32(r["start"]) + _f32(r["end"])
        recs_buf[o + 0x0C : o + 0x10] = _f32(r.get("haze", 0.0))
        recs_buf[o + 0x10 : o + 0x14] = _f32(r.get("dof", 0.0))
        recs_buf[o + 0x18 : o + 0x20] = _f32(r.get("dissolve", 0.0)) + _f32(r.get("aperture", 8.0))
        for k in range(3):
            recs_buf[o + 0x34 + 4 * k : o + 0x38 + 4 * k] = _u32(add_curve(r["eye"][k]))
            if "look" in r and r["look"]:
                recs_buf[o + 0x40 + 4 * k : o + 0x44 + 4 * k] = _u32(add_curve(r["look"][k]))
        recs_buf[o + 0x4C : o + 0x50] = _u32(add_curve(r["lens"]))
        ox, oy = r.get("offset", (_const_curve(0.0), _const_curve(0.0)))
        recs_buf[o + 0x50 : o + 0x58] = _u32(add_curve(ox)) + _u32(add_curve(oy))
        recs_buf[o + 0x5C : o + 0x64] = _f32(r.get("fmin", 6.5)) + _f32(r.get("fmax", 52.0))
        fp, fy = r.get("follow", (_const_curve(0.88), _const_curve(0.92)))
        recs_buf[o + 0x64 : o + 0x6C] = _u32(add_curve(fp)) + _u32(add_curve(fy))
        rc_off = add_curve(r.get("roll"))
        recs_buf[o + 0x6C : o + 0x70] = _u32(rc_off)
        recs_buf[o + 0x70 : o + 0x74] = _u32(rc_off)

    out = hdr + recs_buf + pts_buf + marks_buf + cbuf
    while len(out) & 15:
        out.append(0)
    out[0x0C:0x10] = _u32(len(out))
    return bytes(out)


def build_5variant_rep4(rnw4_bytes, ac_cameras_ini, shift_y, obstacle_boxes=None, is_night=False):
    """Build complete 5-variant cinematic REP4 (slot 44) and verify exact GT4R playback invariants."""
    geom = parse_rnw4_geometry(rnw4_bytes)
    tf = TrackFrame(geom, obstacle_boxes=obstacle_boxes)
    ac_cams = parse_ac_cameras_ini(ac_cameras_ini)
    L = tf.lap_len

    # Emit 6 lap blocks [0..6L+25m]:
    #   [0 .. 1L]      : pre-start / rolling start (Variant 1 F1 TV)
    #   [1L .. 2L]     : Race Lap 1 -> Variant 1 (F1 Classic TV Broadcast)
    #   [2L .. 3L]     : Race Lap 2 -> Variant 2 (Aerial & Drone/Crane Flow)
    #   [3L .. 4L]     : Race Lap 3 -> Variant 3 (GTWC Low-Kerb & Speed Rush)
    #   [4L .. 5L]     : Race Lap 4 -> Variant 4 (WEC Telephoto Bokeh)
    #   [5L .. 6L+25m] : Race Lap 5 -> Variant 5 (Apex Sniper & Chase Mix) + 25m finish wrap tail
    # GT4R ReplayScript::period() = L * (int((6L+25)/L) - 1 - int(0/L)) = 5 * L -> variant_count() == 5!
    all_recs = []
    all_recs.extend(_build_variant_1_f1_tv(tf, ac_cams, shift_y, base_d=0.0 * L))
    all_recs.extend(_build_variant_1_f1_tv(tf, ac_cams, shift_y, base_d=1.0 * L))
    all_recs.extend(_build_variant_2_aerial_crane(tf, base_d=2.0 * L, n_shots=18))
    all_recs.extend(_build_variant_3_gtwc_low_kerb(tf, base_d=3.0 * L, n_shots=22))
    all_recs.extend(_build_variant_4_wec_telephoto_bokeh(tf, base_d=4.0 * L, n_shots=16, is_night=is_night))
    all_recs.extend(_build_variant_5_apex_sniper_mix(tf, base_d=5.0 * L, n_shots=20, extra_tail=25.0))

    # Build ~200 roadside ReplayPoints every ~28m (used by Dive / fallback roadside cameras)
    n_pts = max(80, int(round(L / 28.0)))
    pts_spec = []
    for i in range(n_pts):
        s = (i / float(n_pts)) * L
        p, fw, rt, cv, wl, wr = tf.sample(s)
        side = -1.0 if (i % 2 == 0) else 1.0
        off = tf.max_safe_offset(p, rt * side, 16.0, min_off=10.0, max_off=20.0)
        px, pz = p[0] + rt[0] * side * off, p[2] + rt[2] * side * off
        py = max(p[1], tf.ground_y(px, pz, p[1])) + 3.2
        px, py, pz = tf.clear_obstacles(px, py, pz, prefer_above=True, min_y=p[1] + 2.5)
        pts_spec.append(
            {
                "kind": 0xC,
                "at": (px, py, pz),
                "start": max(0.0, s - 65.0),
                "end": min(L, s + 65.0),
                "fov": 28.0,
            }
        )

    marks = [round(L * f, 2) for f in np.linspace(0.0, 1.0, 16, endpoint=False)]
    rep4_bytes = pack_rep4_binary(L, all_recs, variants=5, points_spec=pts_spec, marks_spec=marks)

    # Self-verify against exact GT4R ReplayScript::period / variant_count / choose logic!
    verify_rep4_binary(rep4_bytes, expected_variants=5)
    return rep4_bytes, {
        "lap_len": L,
        "records": len(all_recs),
        "points": len(pts_spec),
        "marks": len(marks),
        "size_bytes": len(rep4_bytes),
    }


def verify_rep4_binary(rep4, expected_variants=5):
    """Simulate GT4R's exact ReplayScript::parse / period / distance / choose over 7 full laps."""
    assert rep4[:4] == b"REP4"
    size = _rd32(rep4, 0x0C)
    assert 0x40 <= size <= len(rep4)
    lap_len = _rdf(rep4, 0x14)
    end_hdr = _rdf(rep4, 0x18)
    n = _rd32(rep4, 0x20)
    at = _rd32(rep4, 0x24)
    assert n <= 4096 and at + 0x7C * n <= size

    recs = []
    end = end_hdr
    for i in range(n):
        o = at + 0x7C * i
        kind = _rd32(rep4, o)
        s = _rdf(rep4, o + 4)
        e = _rdf(rep4, o + 8)
        assert math.isfinite(s) and math.isfinite(e) and e > s, f"Bad record {i}: [{s}, {e}]"
        if recs:
            assert s >= recs[-1][1] - 1e-4, f"Records not sorted at {i}: {s} < {recs[-1][1]}"
        # Check eye curves finite
        for k in range(3):
            co = _rd32(rep4, o + 0x34 + 4 * k)
            assert 0 < co < size
            kn = _rd32(rep4, co)
            assert 1 <= kn <= 4096 and co + 4 + 8 * kn <= size
            for j in range(kn):
                tv, vv = struct.unpack_from("<2f", rep4, co + 4 + 8 * j)
                assert math.isfinite(tv) and math.isfinite(vv)
        end = max(end, e)
        recs.append((kind, s, e))

    period = lap_len * float(int(end / lap_len) - 1 - int(recs[0][1] / lap_len))
    variants = max(1, int(period / lap_len + 0.5)) if (lap_len > 0 and period > 0) else 1
    assert variants == expected_variants, f"Expected {expected_variants} variants, got {variants} (period={period:.1f}, L={lap_len:.1f})"

    # Simulate ReplayCamera choose() across 7 laps (every 5 meters) -> must have 0 misses!
    misses = 0
    seen_laps = {}
    for lap in range(-1, 7):
        hits = set()
        for v in np.linspace(0.5, lap_len - 0.5, 400):
            d = float(lap + 1) * lap_len + float(v)
            if d >= end and period > 0:
                d = d - period * float(int(d / period))
            idx = 0
            for k, (_, rs, _) in enumerate(recs):
                if rs <= d:
                    idx = k
                else:
                    break
            if d < recs[idx][2]:
                hits.add(idx)
            else:
                misses += 1
        seen_laps[lap + 1] = (min(hits), max(hits), len(hits))
    assert misses == 0, f"REP4 had {misses} uncovered sample points across 7 laps!"
    # Verify Race Laps 1..5 use disjoint record ranges, and Lap 6 wraps back to Lap 1!
    for l1 in range(1, 6):
        for l2 in range(l1 + 1, 6):
            assert seen_laps[l1][1] < seen_laps[l2][0], f"Lap {l1} and Lap {l2} overlap!"
    assert seen_laps[6][0] == seen_laps[1][0], f"Lap 6 did not wrap cleanly to Lap 1: {seen_laps[6]} vs {seen_laps[1]}"
    return variants, seen_laps
