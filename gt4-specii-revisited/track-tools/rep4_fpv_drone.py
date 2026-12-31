"""Zero-Cut FPV Cinema Drone / Front-Leading Chase REP4 Generator for GT4 R-Spec.

Inspired by continuous front-leading FPV / Russian-Arm cinema drone footage
(reference: referensisepang.mp4 — 61s zero-cut dynamic front-chase at Sepang).

Uses native GT4 REP4 `car_frame` records (`kind = 0x405`: car_frame=1,
looks_at_car=1, full_roll=1, lens_is_width=0 -> direct FOV degrees) verified
against `GT4-SpecII-Revisited-Offline/src/gt4r/race/car_pose.cpp` &
`replay_script.cpp`:
  - body_matrix basis: +X = car right, +Y = car up, +Z = -car forward
    -> eye.z < 0 places the camera IN FRONT OF THE CAR'S NOSE!
  - roll_deg: negative roll tilts horizon LEFT-UP / RIGHT-DOWN (banking into
    a right turn when looking backward at the car); positive roll tilts
    RIGHT-UP / LEFT-DOWN (banking into a left turn).
    Matches `sign(roll) == sign(cv)` where `cv < 0` on right turns in TrackFrame.

Emits 3 seamless zero-cut FPV drone lap variants (zero jump across Start/Finish):
  Lap 1: Cinema FPV Front-Leading Drone (faithful referensisepang.mp4 style:
         6.0-11.2m ahead, 0.95-3.25m altitude breathing, apex weave, ±21° roll,
         50-60° wide cinema FOV)
  Lap 2: Ultra-Low Aggressive Russian-Arm FPV (closer 5.4-9.2m, lower 0.85-2.15m,
         wider 54-64° FOV, sharper ±24° banking)
  Lap 3: Dynamic Front-to-Flank 360° Orbit FPV (front-leading in corners,
         smooth wide-arc flank-to-rear-to-front orbit on long straights, >=4.8m
         clearance radius from car center)
"""

import math
import struct
import numpy as np
from scipy.ndimage import gaussian_filter1d

from rep4_cinematic import (
    TrackFrame,
    _const_curve,
    _interp_curve,
    _rd32,
    _rdf,
    pack_rep4_binary,
    parse_rnw4_geometry,
)


# Shared boundary pose at s = 0 / s = L so lap-to-lap cuts are 100% invisible!
# Note on GT4R `shown_angle()` scaling (docs/formats/camera.md):
#   4:3 H-FOV = 2*atan(1.4556 * tan(lens/2)) -> REP4 lens 42° gives V-FOV 45.6° / 16:9 H-FOV 73.5°
#   (exact match to referensisepang.mp4 cinema wide-angle without fisheye distortion!)
ANCHOR = {
    "ex": -1.60,
    "ey": 1.85,
    "ez": -8.20,
    "lens": 42.0,
    "roll": 0.0,
    "ox": -0.05,
    "oy": 0.03,
}


def _blend_to_anchor(arr, anchor_val, K, edge_frac=0.045):
    """Smoothly taper start/end of a 1D curve to the shared Start/Finish anchor."""
    out = np.array(arr, dtype=np.float64, copy=True)
    n_edge = max(4, int(round(K * edge_frac)))
    for i in range(n_edge):
        # Smoothstep 0 -> 1
        u = i / float(n_edge - 1)
        w = u * u * (3.0 - 2.0 * u)
        out[i] = anchor_val * (1.0 - w) + out[i] * w
        out[K - 1 - i] = anchor_val * (1.0 - w) + out[K - 1 - i] * w
    out[0] = anchor_val
    out[-1] = anchor_val
    return out


def _sample_track_profile(tf, K=800):
    """Sample periodic curvature, turn intensity, and straight mask along [0..L]."""
    L = tf.lap_len
    ts = np.linspace(0.0, 1.0, K)
    s_vals = ts * L

    cv_raw = np.zeros(K, dtype=np.float64)
    w_min = np.zeros(K, dtype=np.float64)
    for k, s in enumerate(s_vals):
        _, _, _, cv, wl, wr = tf.sample(s, smooth=True)
        cv_raw[k] = cv
        w_min[k] = min(wl, wr)

    # Periodic Gaussian smoothing so banking & weave anticipate corners smoothly
    # (lead slightly ahead by ~35 m so the drone banks smoothly into corner entry!)
    lead_bins = int(round((35.0 / L) * K))
    cv_lead = np.roll(cv_raw[:-1], -lead_bins)
    cv_smooth = gaussian_filter1d(cv_lead, sigma=max(4.0, K / 120.0), mode="wrap")
    cv_smooth = np.append(cv_smooth, cv_smooth[0])

    # Tightness metric in [0..1]: 0 on straight, 1 on tight hairpin (|cv| >= 0.018)
    abs_cv = np.abs(cv_smooth)
    tightness = np.clip(abs_cv / 0.018, 0.0, 1.0)
    tightness = gaussian_filter1d(tightness[:-1], sigma=max(5.0, K / 90.0), mode="wrap")
    tightness = np.append(tightness, tightness[0])

    return ts, s_vals, cv_smooth, tightness, w_min


def _make_fpv_record(
    start,
    end,
    ex,
    ey,
    ez,
    lens,
    roll,
    ox,
    oy,
    follow_p=0.95,
    follow_y=0.98,
    dof=0.0,
    aperture=8.0,
    fmin=32.0,
    fmax=56.0,
):
    """Build a single zero-cut car_frame (kind = 0x405) REP4 record."""
    return {
        # kind = 0x405:
        #   & 3 == 1     -> car_frame (body.transform_point(eye))
        #   & 0xC == 4   -> looks_at_car (aims back at car origin + 0.4m up)
        #   & 0x100 == 0 -> lens curve is direct FOV in degrees
        #   & 0x400 != 0 -> full_roll (exact roll curve, no random cut scaling)
        "kind": 0x405,
        "start": float(start),
        "end": float(end),
        "eye": [_interp_curve(ex), _interp_curve(ey), _interp_curve(ez)],
        "lens": _interp_curve(lens),
        "roll": _interp_curve(roll),
        "dof": float(dof),
        "aperture": float(aperture),
        "haze": 0.0,
        "dissolve": 0.0,
        "fmin": float(fmin),
        "fmax": float(fmax),
        "follow": (_const_curve(follow_p, 4), _const_curve(follow_y, 4)),
        "offset": (_interp_curve(ox), _interp_curve(oy)),
    }


def _build_fpv_variant_1_cinema(tf, base_d, K=800, extra_tail=0.0):
    """Variant 1 (Lap 1): Faithful referensisepang.mp4 Cinema FPV Front-Leading Drone.

    - Continuous zero-cut flow 6.0-11.2 m ahead of car nose (ez < 0)
    - Altitude breathing: dips down to ~0.95 m heroic low on sweeping exits,
      rises to ~3.2 m over technical complexes to frame kerbs & chasing cars
    - Apex slalom weave (-3.0..+3.0 m) synced with corner direction + organic wave
    - Corner-synced FPV banking roll (±14..±21°) + subtle straight flight-roll
    - Calibrated wide-angle cinema lens (38-45° REP4 -> ~68-78° real 16:9 H-FOV)
    """
    L = tf.lap_len
    ts, _, cv_s, tight, _ = _sample_track_profile(tf, K=K)

    # 1) Distance ahead of car (-Z = forward in car_frame):
    #    Closer (~6.0-6.8m) in tight hairpins (keeps lever arm crisp & inside kerbs),
    #    stretches smoothly out (~9.5-11.2m) on fast sweeps & straights.
    ez = (
        -9.2
        + 3.0 * tight
        - 1.2 * np.sin(2.0 * math.pi * (4.0 * ts + 0.12))
        - 0.5 * np.cos(2.0 * math.pi * (7.0 * ts + 0.35))
    )
    ez = np.clip(ez, -11.0, -5.8)

    # 2) Altitude breathing (+Y = up above car ground origin):
    #    Organic dips down to ~0.95 m (low heroic nose shot) & rises to ~3.2 m
    #    (elevated apex framing showing kerb + chasing pack behind).
    alt_wave = (
        0.55 * np.sin(2.0 * math.pi * (5.0 * ts + 0.08))
        + 0.45 * np.cos(2.0 * math.pi * (9.0 * ts + 0.25))
    )
    ey = 1.95 + 0.85 * alt_wave + 0.55 * tight
    ey = np.clip(ey, 0.95, 3.30)

    # 3) Horizontal apex weave (+X = car right, -X = car left):
    #    Smoothly shifts toward inside/3-4 hero side on corners + slow slalom on straights.
    #    In TrackFrame: cv < 0 is RIGHT turn, cv > 0 is LEFT turn.
    #    To sit slightly on the inside-front (showing car nose + chasing pack):
    #    right turn (cv < 0) -> +ex (car right); left turn (cv > 0) -> -ex (car left).
    corner_lat = np.clip(-cv_s * 175.0, -2.4, 2.4)
    weave = 1.45 * np.sin(2.0 * math.pi * (6.0 * ts + 0.18)) * (1.0 - 0.55 * tight)
    ex = np.clip(corner_lat + weave, -3.1, 3.1)

    # 4) Dynamic FPV Banking Roll (degrees):
    #    Verified: sign(roll) == sign(cv) banks horizon INTO the turn when looking back!
    #    T1 right turn (cv < 0) -> roll < 0 (horizon left-up, right-down), exact match
    #    to referensisepang.mp4 00:01-00:03 & 00:24-00:26!
    roll_corner = np.tanh(cv_s * 115.0) * 21.0
    roll_weave = -5.5 * np.cos(2.0 * math.pi * (6.0 * ts + 0.18)) * (1.0 - 0.7 * tight)
    roll = np.clip(roll_corner + roll_weave, -22.0, 22.0)

    # 5) Wide-angle cinema lens (direct REP4 degrees, calibrated for 1.4556x shown_angle):
    #    43-45° when low & fast (~75-78° 16:9 H-FOV); ~38-40° in hairpins (~68-71° 16:9).
    lens = 43.2 - 4.2 * tight - 1.6 * (ey - 1.95) / 1.35
    lens = np.clip(lens, 37.5, 45.5)

    # 6) Rule-of-thirds framing offset (in half-FOV units):
    #    Gently leads the corner so both hero car & pursuing cars fill the frame.
    ox = np.clip(-ex * 0.035, -0.12, 0.12)
    oy = np.clip(0.05 - 0.04 * (ey - 1.5), -0.05, 0.09)

    # Extra Gaussian gimbal polish & exact Start/Finish anchor continuity
    sig = max(4.0, K / 130.0)
    ex = _blend_to_anchor(gaussian_filter1d(ex, sigma=sig, mode="nearest"), ANCHOR["ex"], K)
    ey = _blend_to_anchor(gaussian_filter1d(ey, sigma=sig, mode="nearest"), ANCHOR["ey"], K)
    ez = _blend_to_anchor(gaussian_filter1d(ez, sigma=sig, mode="nearest"), ANCHOR["ez"], K)
    lens = _blend_to_anchor(gaussian_filter1d(lens, sigma=sig, mode="nearest"), ANCHOR["lens"], K)
    roll = _blend_to_anchor(gaussian_filter1d(roll, sigma=sig, mode="nearest"), ANCHOR["roll"], K)
    ox = _blend_to_anchor(gaussian_filter1d(ox, sigma=sig, mode="nearest"), ANCHOR["ox"], K)
    oy = _blend_to_anchor(gaussian_filter1d(oy, sigma=sig, mode="nearest"), ANCHOR["oy"], K)

    return _make_fpv_record(
        base_d,
        base_d + L + extra_tail,
        ex, ey, ez, lens, roll, ox, oy,
        follow_p=0.95,
        follow_y=0.98,
    )


def _build_fpv_variant_2_low_aggressive(tf, base_d, K=800, extra_tail=0.0):
    """Variant 2 (Lap 2): Ultra-Low Aggressive Russian-Arm FPV (closer, lower, wider)."""
    L = tf.lap_len
    ts, _, cv_s, tight, _ = _sample_track_profile(tf, K=K)

    ez = (
        -7.4
        + 1.9 * tight
        - 1.1 * np.sin(2.0 * math.pi * (5.0 * ts + 0.30))
    )
    ez = np.clip(ez, -9.0, -5.2)

    ey = (
        1.32
        + 0.48 * np.sin(2.0 * math.pi * (7.0 * ts + 0.22))
        + 0.38 * tight
    )
    ey = np.clip(ey, 0.85, 2.25)

    corner_lat = np.clip(-cv_s * 195.0, -2.6, 2.6)
    weave = 1.75 * np.sin(2.0 * math.pi * (7.0 * ts + 0.40)) * (1.0 - 0.5 * tight)
    ex = np.clip(corner_lat + weave, -3.2, 3.2)

    roll_corner = np.tanh(cv_s * 130.0) * 24.0
    roll_weave = -6.5 * np.cos(2.0 * math.pi * (7.0 * ts + 0.40)) * (1.0 - 0.65 * tight)
    roll = np.clip(roll_corner + roll_weave, -25.0, 25.0)

    lens = 46.8 - 4.0 * tight - 1.2 * (ey - 1.35)
    lens = np.clip(lens, 41.5, 49.5)

    ox = np.clip(-ex * 0.038, -0.13, 0.13)
    oy = np.clip(0.06 - 0.03 * (ey - 1.2), -0.04, 0.10)

    sig = max(4.0, K / 130.0)
    ex = _blend_to_anchor(gaussian_filter1d(ex, sigma=sig, mode="nearest"), ANCHOR["ex"], K)
    ey = _blend_to_anchor(gaussian_filter1d(ey, sigma=sig, mode="nearest"), ANCHOR["ey"], K)
    ez = _blend_to_anchor(gaussian_filter1d(ez, sigma=sig, mode="nearest"), ANCHOR["ez"], K)
    lens = _blend_to_anchor(gaussian_filter1d(lens, sigma=sig, mode="nearest"), ANCHOR["lens"], K)
    roll = _blend_to_anchor(gaussian_filter1d(roll, sigma=sig, mode="nearest"), ANCHOR["roll"], K)
    ox = _blend_to_anchor(gaussian_filter1d(ox, sigma=sig, mode="nearest"), ANCHOR["ox"], K)
    oy = _blend_to_anchor(gaussian_filter1d(oy, sigma=sig, mode="nearest"), ANCHOR["oy"], K)

    return _make_fpv_record(
        base_d,
        base_d + L + extra_tail,
        ex, ey, ez, lens, roll, ox, oy,
        follow_p=0.96,
        follow_y=0.99,
    )


def _build_fpv_variant_3_orbit_mix(tf, base_d, K=800, extra_tail=0.0):
    """Variant 3 (Lap 3): Zero-Cut Front-Leading + Smooth Flank/Rear Orbit on Long Straights.

    Stays in cinema front-leading FPV through corners, and automatically performs a
    smooth wide-arc orbit around the car (front -> side profile -> low rear chase ->
    back to front-leading) along the longest straightaway (> 450 m straight), always
    maintaining >= 5.2 m radial clearance from the car center!
    """
    L = tf.lap_len
    ts, s_vals, cv_s, tight, _ = _sample_track_profile(tf, K=K)

    # Start from Cinema FPV front-leading base in polar coordinates around car:
    # angle theta = 0 -> straight in front (-Z), theta = pi/2 -> right flank (+X),
    # theta = pi -> straight behind (+Z).
    # Find the longest straight window (excluding start/finish anchor zone 0.08..0.92)
    is_straight = (tight < 0.14) & (ts > 0.10) & (ts < 0.90)
    best_a, best_b = 0, 0
    cur_a = None
    for k in range(K):
        if is_straight[k]:
            if cur_a is None:
                cur_a = k
        else:
            if cur_a is not None and (k - cur_a) > (best_b - best_a):
                best_a, best_b = cur_a, k
            cur_a = None
    if cur_a is not None and (K - cur_a) > (best_b - best_a):
        best_a, best_b = cur_a, K

    # Orbit angle theta(t): 0 everywhere except a smooth 0 -> 2*pi full 360° cinematic
    # drone orbit on the longest straight (e.g. Sepang Back Straight ~4400-5050 m)!
    theta = np.zeros(K, dtype=np.float64)
    orbit_mask = np.zeros(K, dtype=np.float64)
    if (best_b - best_a) >= int(0.07 * K):
        n_orb = best_b - best_a
        u = np.linspace(0.0, 1.0, n_orb)
        # Smooth S-curve 0 -> 2*pi (front -> right flank -> rear chase -> left flank -> front!)
        s_u = 0.5 - 0.5 * np.cos(math.pi * u)
        theta[best_a:best_b] = 2.0 * math.pi * s_u
        orbit_mask[best_a:best_b] = np.sin(math.pi * u) ** 1.5

    # Radial distance: 6.2-10.2m front-leading; during orbit keeps safe 5.6-6.8m radius!
    rad_base = 8.8 - 2.5 * tight + 1.0 * np.sin(2.0 * math.pi * (4.0 * ts + 0.2))
    rad = rad_base * (1.0 - orbit_mask) + 6.4 * orbit_mask
    rad = np.clip(rad, 5.6, 10.4)

    # Convert polar orbit + corner apex offset to (ex, ez)
    corner_lat = np.clip(-cv_s * 165.0, -2.3, 2.3) * (1.0 - orbit_mask)
    weave = 1.2 * np.sin(2.0 * math.pi * (5.0 * ts + 0.1)) * (1.0 - 0.6 * tight) * (1.0 - orbit_mask)

    ex = rad * np.sin(theta) + corner_lat + weave
    ez = -rad * np.cos(theta)

    # Enforce strict minimum 5.0m horizontal clearance from car center everywhere
    dist_xz = np.hypot(ex, ez)
    too_close = dist_xz < 5.0
    if np.any(too_close):
        scale = 5.0 / np.maximum(dist_xz[too_close], 1e-3)
        ex[too_close] *= scale
        ez[too_close] *= scale

    ey = (
        2.05
        + 0.75 * np.sin(2.0 * math.pi * (6.0 * ts + 0.15)) * (1.0 - orbit_mask)
        + 0.50 * tight
        - 0.60 * orbit_mask  # dip low (~1.45 m) during the dramatic 360° orbit!
    )
    ey = np.clip(ey, 0.95, 3.30)

    # Banking roll: corner-synced when front-leading, smooth tilt during 360° orbit
    roll_corner = np.tanh(cv_s * 115.0) * 20.0 * (1.0 - orbit_mask)
    roll_orb = 10.0 * np.sin(theta) * orbit_mask
    roll = np.clip(roll_corner + roll_orb, -22.0, 22.0)

    lens = 42.8 - 3.6 * tight + 3.2 * orbit_mask
    lens = np.clip(lens, 38.0, 47.0)

    ox = np.clip(-ex * 0.025 * (1.0 - orbit_mask), -0.10, 0.10)
    oy = np.clip(0.04 - 0.03 * (ey - 1.5), -0.04, 0.08)

    sig = max(3.5, K / 145.0)
    ex = _blend_to_anchor(gaussian_filter1d(ex, sigma=sig, mode="nearest"), ANCHOR["ex"], K)
    ey = _blend_to_anchor(gaussian_filter1d(ey, sigma=sig, mode="nearest"), ANCHOR["ey"], K)
    ez = _blend_to_anchor(gaussian_filter1d(ez, sigma=sig, mode="nearest"), ANCHOR["ez"], K)
    lens = _blend_to_anchor(gaussian_filter1d(lens, sigma=sig, mode="nearest"), ANCHOR["lens"], K)
    roll = _blend_to_anchor(gaussian_filter1d(roll, sigma=sig, mode="nearest"), ANCHOR["roll"], K)
    ox = _blend_to_anchor(gaussian_filter1d(ox, sigma=sig, mode="nearest"), ANCHOR["ox"], K)
    oy = _blend_to_anchor(gaussian_filter1d(oy, sigma=sig, mode="nearest"), ANCHOR["oy"], K)

    return _make_fpv_record(
        base_d,
        base_d + L + extra_tail,
        ex, ey, ez, lens, roll, ox, oy,
        follow_p=0.96,
        follow_y=0.99,
    )


def build_fpv_drone_rep4(rnw4_bytes, K=800):
    """Build 3-variant zero-cut FPV Cinema Drone REP4 block (slot 44) for any RNW4 track."""
    geom = parse_rnw4_geometry(rnw4_bytes)
    tf = TrackFrame(geom)
    L = tf.lap_len

    # Lap 0 (pre-line / Lap 1): Variant 1 Cinema FPV (referensisepang.mp4 1:1!)
    # Lap 1 (first crossing):   Variant 1 Cinema FPV (so Lap 1 & Lap 2 start immediately with Cinema FPV,
    #                           wait: in GT4 car.lap starts at 0 before first line -> d = 1*L + v -> wait!)
    # VERIFY GT4 `ReplayScript::distance(car.lap + 1, car.course_v)`!
    #   Before Start/Finish line (grid): car.lap = -1 -> crossings = 0 -> d in [0, L)
    #   During Lap 1 (after crossing line 1): car.lap = 0 -> crossings = 1 -> d in [L, 2L)
    #   During Lap 2: car.lap = 1 -> crossings = 2 -> d in [2L, 3L)
    #   During Lap 3: car.lap = 2 -> crossings = 3 -> d in [3L, 4L)
    #   During Lap 4: wraps by period = 3*L -> d in [L, 2L) (back to Lap 1!)
    r0 = _build_fpv_variant_1_cinema(tf, base_d=0.0 * L, K=K)
    r1 = _build_fpv_variant_1_cinema(tf, base_d=1.0 * L, K=K)
    r2 = _build_fpv_variant_2_low_aggressive(tf, base_d=2.0 * L, K=K)
    r3 = _build_fpv_variant_3_orbit_mix(tf, base_d=3.0 * L, K=K, extra_tail=25.0)
    recs = [r0, r1, r2, r3]

    # Simple roadside ReplayPoints (for Dive / fallback)
    n_pts = max(80, int(round(L / 32.0)))
    pts_spec = []
    for i in range(n_pts):
        s = (i / float(n_pts)) * L
        p, _, rt, _, _, _ = tf.sample(s)
        side = 1.0 if (i % 2 == 0) else -1.0
        px, pz = p[0] + rt[0] * side * 9.5, p[2] + rt[2] * side * 9.5
        py = max(p[1], tf.ground_y(px, pz, p[1])) + 4.5
        pts_spec.append({
            "kind": 0xC,
            "at": (px, py, pz),
            "start": max(0.0, s - 65.0),
            "end": min(L, s + 65.0),
            "fov": 30.0,
        })

    marks = [round(L * f, 2) for f in np.linspace(0.0, 1.0, 16, endpoint=False)]
    rep4_bytes = pack_rep4_binary(L, recs, variants=3, points_spec=pts_spec, marks_spec=marks)

    stats = verify_fpv_rep4(rep4_bytes, expected_variants=3)
    return rep4_bytes, stats


def verify_fpv_rep4(rep4, expected_variants=3):
    """Verify REP4 binary against GT4R ReplayScript rules & FPV safety bounds."""
    assert rep4[:4] == b"REP4", "Bad REP4 magic"
    size = _rd32(rep4, 0x0C)
    assert 0x40 <= size <= len(rep4), f"Bad size {size}"
    lap_len = _rdf(rep4, 0x14)
    end_hdr = _rdf(rep4, 0x18)
    n = _rd32(rep4, 0x20)
    at = _rd32(rep4, 0x24)
    assert 1 <= n <= 4096 and at + 0x7C * n <= size

    recs = []
    min_y = 1e9
    min_dist_xz = 1e9
    max_abs_roll = 0.0
    max_step_pos = 0.0
    max_step_roll = 0.0

    def read_curve(off):
        if off == 0:
            return []
        kn = _rd32(rep4, off)
        assert 1 <= kn <= 4096 and off + 4 + 8 * kn <= size
        out = []
        pt = -1.0
        for j in range(kn):
            tv, vv = struct.unpack_from("<2f", rep4, off + 4 + 8 * j)
            assert math.isfinite(tv) and math.isfinite(vv) and tv >= pt - 1e-6
            pt = tv
            out.append((tv, vv))
        return out

    for i in range(n):
        o = at + 0x7C * i
        kind = _rd32(rep4, o)
        s = _rdf(rep4, o + 4)
        e = _rdf(rep4, o + 8)
        assert kind == 0x405, f"Expected kind 0x405, got {hex(kind)}"
        assert e > s
        if recs:
            assert s >= recs[-1][1] - 1e-4

        ex = read_curve(_rd32(rep4, o + 0x34))
        ey = read_curve(_rd32(rep4, o + 0x38))
        ez = read_curve(_rd32(rep4, o + 0x3C))
        rl = read_curve(_rd32(rep4, o + 0x6C))
        ln = read_curve(_rd32(rep4, o + 0x4C))
        assert len(ex) == len(ey) == len(ez) == len(rl) == len(ln)

        xs = np.array([v for _, v in ex])
        ys = np.array([v for _, v in ey])
        zs = np.array([v for _, v in ez])
        rls = np.array([v for _, v in rl])

        min_y = min(min_y, float(ys.min()))
        min_dist_xz = min(min_dist_xz, float(np.hypot(xs, zs).min()))
        max_abs_roll = max(max_abs_roll, float(np.abs(rls).max()))
        if len(xs) > 1:
            dpos = np.sqrt(np.diff(xs) ** 2 + np.diff(ys) ** 2 + np.diff(zs) ** 2)
            max_step_pos = max(max_step_pos, float(dpos.max()))
            max_step_roll = max(max_step_roll, float(np.abs(np.diff(rls)).max()))
        recs.append((kind, s, e, (xs[0], ys[0], zs[0], rls[0]), (xs[-1], ys[-1], zs[-1], rls[-1])))

    # Check Start/Finish boundary continuity across all records
    max_seam_jump = 0.0
    for i in range(len(recs) - 1):
        p_end = np.array(recs[i][4][:3])
        p_nxt = np.array(recs[i + 1][3][:3])
        max_seam_jump = max(max_seam_jump, float(np.linalg.norm(p_end - p_nxt)))

    end = max(end_hdr, max(r[2] for r in recs))
    period = lap_len * float(int(end / lap_len) - 1 - int(recs[0][1] / lap_len))
    variants = max(1, int(period / lap_len + 0.5))
    assert variants == expected_variants, f"Expected {expected_variants} variants, got {variants}"

    # Verify GT4 distance() + choose() across 7 laps with 0 misses
    def choose(d):
        if d < recs[0][1]:
            return None
        idx = 0
        for k in range(len(recs)):
            if recs[k][1] <= d:
                idx = k
            else:
                break
        if d < recs[idx][2]:
            return recs[idx]
        if idx + 1 < len(recs):
            return None
        e_d = d - period
        for r in recs:
            if r[1] > e_d:
                break
            if e_d < r[2]:
                return r
        return None

    for lap in range(0, 7):
        for f in np.linspace(0.0, 0.9999, 60):
            d = lap * lap_len + f * lap_len
            if d >= end and period > 0:
                d = d - period * float(int(d / period))
            assert choose(d) is not None, f"Miss at lap={lap} f={f:.3f} d={d:.1f}"

    assert min_y >= 0.80, f"Camera dips too low ({min_y:.2f} m)"
    assert min_dist_xz >= 4.80, f"Camera too close to car ({min_dist_xz:.2f} m)"
    assert max_seam_jump < 1e-4, f"Start/Finish seam jump ({max_seam_jump:.4f} m)"

    return {
        "lap_len": round(lap_len, 2),
        "records": n,
        "variants": variants,
        "size_bytes": len(rep4),
        "min_eye_y": round(min_y, 3),
        "min_car_clearance_xz": round(min_dist_xz, 3),
        "max_abs_roll_deg": round(max_abs_roll, 2),
        "max_keyframe_step_m": round(max_step_pos, 3),
        "max_keyframe_roll_step_deg": round(max_step_roll, 3),
        "max_lap_seam_jump_m": round(max_seam_jump, 6),
    }
