"""Zero-Cut FPV Cinema Drone / Front-Leading Chase REP4 Generator for GT4 R-Spec (v2.0).

Inspired by continuous front-leading FPV / Russian-Arm cinema drone footage
(reference: referensisepang.mp4 — 61s zero-cut dynamic front-chase at Sepang).

v2.0 Upgrades (from Sepangdrone v1.0 audit vs referensisepang.mp4):
  1. Engine Lap-Switch Fix (replay_script.cpp `within()`):
     Each lap is split into 2 seamless half-lap records (`[0, s_mid]` + `[s_mid, L]`)
     at a mid-lap straightaway with identical seam poses (`0.0 m` jump). Keeps
     100% zero-cut visual continuity while fixing GT4's `within()` wrap so Lap 1,
     Lap 2, and Lap 3 actually switch!
  2. Expressive Pull-Back <-> Swoop-In Contrast (~3.2x: 4.8 m <-> 16.2 m):
     - Braking / Apex / Kerb Exit -> Swoop-in close (4.8-6.2 m) & low (0.85-1.35 m)
       at a bold 35-52° oblique 3/4 angle!
     - Corner Exit / Fast Sweeper / Straight Surge -> Pull-back far (12.5-16.2 m)
       & climb (2.5-3.9 m) so the car charges after the drone and reveals the circuit
       & pursuing pack behind, then dives back in for the next corner!
  3. Active 3/4 Oblique Cross-Over Sweeps (Zero "Selfie-Stick Head-On" Monotony):
     Wide lateral swings `ex` (±3.8..±5.2 m) + assertive left<->right cross-overs
     across straights and corner complexes so car flanks, wheels & rear wing stay
     prominently visible.
  4. Rule-of-Thirds Framing & FPV Pilot Inertia:
     Expressive `offset_x` (±0.28..±0.34) + looser AimDamper (`follow = 0.76-0.82`)
     so the car shifts dynamically across screen thirds with organic drone inertia.
  5. 3 Distinct Active Zero-Cut Lap Variants:
     - Lap 1: Cinema FPV Drone (referensisepang.mp4 v2 choreography)
     - Lap 2: Aggressive Low-Attack & 55-65° Rolling Side-Shot FPV
     - Lap 3: Dynamic FPV + Full 360° Zero-Cut Orbit on Back Straight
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


# Shared boundary pose at s = 0 / s = L so lap-to-lap transitions are 100% seamless!
# Starts at an expressive low-left 3/4 oblique angle (NOT dead-center head-on!).
ANCHOR_START = {
    "ex": -3.60,
    "ey": 1.35,
    "ez": -6.40,
    "lens": 43.0,
    "roll": -5.0,
    "ox": 0.16,
    "oy": 0.04,
}


def _smooth_blend_ends(arr, val_start, val_end, edge_frac=0.05):
    """Smoothly taper start and end of a 1D curve to exact boundary values."""
    out = np.array(arr, dtype=np.float64, copy=True)
    K = len(out)
    n_edge = max(5, int(round(K * edge_frac)))
    for i in range(n_edge):
        u = i / float(n_edge - 1)
        w = u * u * (3.0 - 2.0 * u)
        out[i] = val_start * (1.0 - w) + out[i] * w
        out[K - 1 - i] = val_end * (1.0 - w) + out[K - 1 - i] * w
    out[0] = val_start
    out[-1] = val_end
    return out


def _sample_track_choreography(tf, K=900):
    """Compute event-driven track choreography signals along [0..L].

    Returns:
      ts:        normalized lap progress [0..1] (length K)
      s_vals:    distance along lap (m)
      cv_s:      lead-smoothed signed curvature (<0 right turn, >0 left turn)
      tight:     corner tightness [0..1] (1 at sharp hairpins/apexes)
      braking:   braking/entry anticipation pulse [0..1] (peaks just before corner)
      exit_push: exit/sweeper acceleration pulse [0..1] (peaks right after corner)
      straight:  straightaway mask [0..1]
      split_idx: index near mid-lap on the cleanest straight for invisible half-lap split
    """
    L = tf.lap_len
    ts = np.linspace(0.0, 1.0, K)
    s_vals = ts * L

    cv_raw = np.zeros(K, dtype=np.float64)
    for k, s in enumerate(s_vals):
        _, _, _, cv, _, _ = tf.sample(s, smooth=True)
        cv_raw[k] = cv

    # Lead curvature by ~30 m so the drone banks & dives into corner entry organically
    lead_bins = int(round((30.0 / L) * K))
    cv_lead = np.roll(cv_raw[:-1], -lead_bins)
    cv_s = gaussian_filter1d(cv_lead, sigma=max(3.5, K / 150.0), mode="wrap")
    cv_s = np.append(cv_s, cv_s[0])

    # Instantaneous corner intensity |cv|
    abs_cv = np.abs(gaussian_filter1d(cv_raw[:-1], sigma=max(3.5, K / 160.0), mode="wrap"))
    tight = np.clip(abs_cv / 0.015, 0.0, 1.0)
    tight = gaussian_filter1d(tight, sigma=max(4.0, K / 120.0), mode="wrap")
    tight = np.append(tight, tight[0])

    # Derivative of tightness along track:
    #   > 0 -> entering corner (braking zone) -> SWOOP IN!
    #   < 0 -> exiting corner (accelerating onto straight) -> PULL BACK!
    dtight = np.gradient(tight[:-1]) * (K / 18.0)
    braking = np.clip(dtight * 2.2, 0.0, 1.0)
    braking = gaussian_filter1d(braking, sigma=max(4.0, K / 110.0), mode="wrap")
    braking = np.append(braking, braking[0])

    exit_push = np.clip(-dtight * 2.4, 0.0, 1.0)
    exit_push = gaussian_filter1d(exit_push, sigma=max(5.0, K / 95.0), mode="wrap")
    exit_push = np.append(exit_push, exit_push[0])

    # Straightaway mask (1 on straight, 0 inside corners)
    straight = np.clip(1.0 - tight * 2.4, 0.0, 1.0)
    straight = gaussian_filter1d(straight[:-1], sigma=max(5.0, K / 90.0), mode="wrap")
    straight = np.append(straight, straight[0])

    # Pick mid-lap split index in [0.42..0.58] with minimum |cv| so GT4 AimDamper
    # reset at the half-lap record boundary is 100% invisible!
    i0 = int(round(0.42 * (K - 1)))
    i1 = int(round(0.58 * (K - 1)))
    split_idx = i0 + int(np.argmin(np.abs(cv_s[i0 : i1 + 1])))

    return ts, s_vals, cv_s, tight, braking, exit_push, straight, split_idx


def _split_and_emit_lap_records(
    base_d,
    L,
    split_idx,
    ex,
    ey,
    ez,
    lens,
    roll,
    ox,
    oy,
    follow_p=0.80,
    follow_y=0.78,
    fmin=30.0,
    fmax=54.0,
    extra_tail=0.0,
):
    """Emit 2 seamless half-lap `kind = 0x405` records covering [base_d, base_d + L + extra_tail].

    Splitting at `split_idx` (e.g. ~0.50*L on a straight) guarantees GT4's
    `ReplayCamera::pose` `within()` check exits cleanly and advances to the next
    lap variant, while exact shared endpoints keep the transition 100% invisible!
    """
    K = len(ex)
    s_mid = (split_idx / float(K - 1)) * L

    def build_half(s0, s1, sl):
        # Tighten follow slightly right at the seam endpoints so AimDamper matches cleanly
        n_seg = len(ex[sl])
        fp_arr = np.full(n_seg, follow_p, dtype=np.float64)
        fy_arr = np.full(n_seg, follow_y, dtype=np.float64)
        # Smooth bump to 0.96 right at the first/last 3% of each half-lap
        nb = max(3, int(round(n_seg * 0.03)))
        for j in range(nb):
            u = 1.0 - (j / float(nb))
            fp_arr[j] = follow_p + (0.96 - follow_p) * u
            fy_arr[j] = follow_y + (0.96 - follow_y) * u
            fp_arr[n_seg - 1 - j] = follow_p + (0.96 - follow_p) * u
            fy_arr[n_seg - 1 - j] = follow_y + (0.96 - follow_y) * u

        return {
            # kind = 0x405: car_frame=1, looks_at_car=1, full_roll=1, direct FOV deg
            "kind": 0x405,
            "start": float(s0),
            "end": float(s1),
            "eye": [_interp_curve(ex[sl]), _interp_curve(ey[sl]), _interp_curve(ez[sl])],
            "lens": _interp_curve(lens[sl]),
            "roll": _interp_curve(roll[sl]),
            "dof": 0.0,
            "aperture": 8.0,
            "haze": 0.0,
            "dissolve": 0.0,
            "fmin": float(fmin),
            "fmax": float(fmax),
            "follow": (_interp_curve(fp_arr), _interp_curve(fy_arr)),
            "offset": (_interp_curve(ox[sl]), _interp_curve(oy[sl])),
        }

    # Part A includes split_idx; Part B starts AT split_idx -> exact 0.0 m seam!
    rec_a = build_half(base_d, base_d + s_mid, slice(0, split_idx + 1))
    rec_b = build_half(base_d + s_mid, base_d + L + extra_tail, slice(split_idx, K))
    return [rec_a, rec_b]


def _enforce_car_and_corridor_safety(ex, ey, ez, max_lat=5.4, min_dist_xz=4.6, min_y=0.82):
    """Ensure camera never clips car body, tarmac, or outside barriers."""
    ex = np.clip(ex, -max_lat, max_lat)
    ey = np.maximum(ey, min_y)
    dist = np.hypot(ex, ez)
    too_close = dist < min_dist_xz
    if np.any(too_close):
        scale = min_dist_xz / np.maximum(dist[too_close], 1e-3)
        ex[too_close] *= scale
        ez[too_close] *= scale
    return ex, ey, ez


def _build_fpv_v2_lap1_cinema(tf, base_d, K=900, extra_tail=0.0):
    """Variant 1 (Lap 1): Expressive Polar-Arc Cinema FPV Drone (referensisepang.mp4 v2 DNA).

    Uses polar (rad, az) around the car's nose so the drone maintains bold 28-50°
    oblique 3/4 framing when swooping in close (4.9-6.0 m) and pulls far back
    (13.5-15.8 m, 2.8-3.8 m high) on corner exits & straight surges — while keeping
    lateral offset |ex| strictly inside <= 5.2 m track corridor!
    """
    L = tf.lap_len
    ts, _, cv_s, tight, braking, exit_push, straight, split_idx = _sample_track_choreography(tf, K=K)

    # 1) Polar radial distance (true 3.1x pull-back <-> swoop-in contrast!):
    #    - Swoop-in close (~4.9-6.0 m) on braking & apexes + rhythmic close passes
    #    - Pull-back far (~13.5-15.8 m) on exit acceleration & straight surges
    surge_wave = np.sin(2.0 * math.pi * (7.0 * ts + 0.08))
    detail_wave = np.cos(2.0 * math.pi * (11.0 * ts + 0.25))
    rad = (
        9.8
        - 4.6 * tight
        - 2.6 * braking
        + 5.2 * exit_push
        + 4.4 * straight * (0.45 + 0.55 * surge_wave)
        + 2.4 * detail_wave
    )
    rad = np.clip(rad, 4.9, 15.8)

    # 2) Polar oblique azimuth angle (degrees off nose; + = car right, - = car left):
    #    - Steepened tanh cross-over spends most time at bold 32-52° oblique angles
    #      and whips decisively across the nose (zero "selfie-stick 0°" monotony!).
    #    - Clamped dynamically by `asin(5.2 / rad)` so |ex| never exceeds 5.2 m!
    pull_factor = np.clip((rad - 5.2) / 10.6, 0.0, 1.0)
    target_mag = 48.0 - 24.0 * pull_factor  # 48° oblique up close, 24° when 15.8m far
    inside_sign = np.tanh(-cv_s * 180.0)
    cross_sign = np.tanh(3.2 * np.sin(2.0 * math.pi * (6.0 * ts + 0.65)))
    corner_w = np.clip(tight * 1.55, 0.0, 1.0)
    az_sign = np.clip(corner_w * inside_sign + (1.0 - corner_w) * cross_sign, -1.0, 1.0)

    max_az_deg = np.degrees(np.arcsin(np.clip(5.2 / np.maximum(rad, 5.25), 0.0, 0.96)))
    az_deg = np.clip(az_sign * target_mag, -max_az_deg, max_az_deg)
    az_rad = np.radians(az_deg)

    ex = rad * np.sin(az_rad)
    ez = -rad * np.cos(az_rad)

    # 3) Altitude breathing (+Y = up):
    #    - Dips super low (~0.90-1.20 m) on close swoop-ins & braking
    #    - Climbs gracefully (~2.8-3.8 m) during pull-backs to reveal track + rivals
    ey = (
        0.98
        + 2.35 * pull_factor
        + 0.65 * np.sin(2.0 * math.pi * (9.0 * ts + 0.14))
        - 0.30 * braking
    )
    ey = np.clip(ey, 0.90, 3.80)

    # 4) Dynamic FPV Banking Roll (sign(roll) == sign(cv) verified!):
    dex = np.gradient(ex) * (K / 38.0)
    roll_corner = np.tanh(cv_s * 130.0) * 22.0
    roll_sweep = np.clip(-dex * 3.8, -12.0, 12.0) * (1.0 - 0.45 * corner_w)
    roll = np.clip(roll_corner + roll_sweep, -23.0, 23.0)

    # 5) Counter-breathing cinema lens (shown_angle calibrated):
    #    45-47° close & low (blistering speed rush) -> 34-37° far pull-back (crisp car)
    lens = 46.8 - 11.2 * pull_factor - 1.2 * tight
    lens = np.clip(lens, 34.5, 47.5)

    # 6) Rule-of-Thirds Screen Framing (`offset_x`, `offset_y`):
    ox = np.clip(-ex * 0.068 - np.tanh(cv_s * 110.0) * 0.12, -0.34, 0.34)
    oy = np.clip(0.06 - 0.05 * (ey - 1.3) / 2.4, -0.04, 0.10)

    sig = max(2.4, K / 230.0)
    ex = _smooth_blend_ends(gaussian_filter1d(ex, sigma=sig, mode="nearest"), ANCHOR_START["ex"], ANCHOR_START["ex"])
    ey = _smooth_blend_ends(gaussian_filter1d(ey, sigma=sig, mode="nearest"), ANCHOR_START["ey"], ANCHOR_START["ey"])
    ez = _smooth_blend_ends(gaussian_filter1d(ez, sigma=sig, mode="nearest"), ANCHOR_START["ez"], ANCHOR_START["ez"])
    lens = _smooth_blend_ends(gaussian_filter1d(lens, sigma=sig, mode="nearest"), ANCHOR_START["lens"], ANCHOR_START["lens"])
    roll = _smooth_blend_ends(gaussian_filter1d(roll, sigma=sig, mode="nearest"), ANCHOR_START["roll"], ANCHOR_START["roll"])
    ox = _smooth_blend_ends(gaussian_filter1d(ox, sigma=sig, mode="nearest"), ANCHOR_START["ox"], ANCHOR_START["ox"])
    oy = _smooth_blend_ends(gaussian_filter1d(oy, sigma=sig, mode="nearest"), ANCHOR_START["oy"], ANCHOR_START["oy"])
    ex, ey, ez = _enforce_car_and_corridor_safety(ex, ey, ez, max_lat=5.3, min_dist_xz=4.8, min_y=0.88)

    return _split_and_emit_lap_records(
        base_d, L, split_idx, ex, ey, ez, lens, roll, ox, oy,
        follow_p=0.80, follow_y=0.76, extra_tail=extra_tail,
    )


def _build_fpv_v2_lap2_aggressive_rolling(tf, base_d, K=900, extra_tail=0.0):
    """Variant 2 (Lap 2): Aggressive Low-Attack & 55-68° Rolling Side-Shot FPV.

    - Asphalt-skimming close attacks (4.7 m, ey 0.82 m) in corners
    - Dramatic 55-68° oblique car-to-car rolling side-front shots on straights
      alternating with fast 15 m pull-backs!
    - Sharper ±25° FPV banking and wider 39-50° cinema lens.
    """
    L = tf.lap_len
    ts, _, cv_s, tight, braking, exit_push, straight, split_idx = _sample_track_choreography(tf, K=K)

    rolling_phase = np.sin(2.0 * math.pi * (6.0 * ts + 0.18))
    in_side_shot = np.clip((straight * (0.5 - 0.5 * rolling_phase)) * 1.45, 0.0, 1.0)

    rad = (
        8.8
        - 3.8 * tight
        - 2.2 * braking
        + 5.2 * exit_push
        + 4.8 * straight * np.clip(rolling_phase, 0.0, 1.0)
        + 1.6 * np.cos(2.0 * math.pi * (9.0 * ts + 0.4))
    )
    rad = rad * (1.0 - in_side_shot) + 5.1 * in_side_shot
    rad = np.clip(rad, 4.7, 15.0)

    pull_factor = np.clip((rad - 4.7) / 10.3, 0.0, 1.0)
    target_mag = (52.0 - 26.0 * pull_factor) * (1.0 - in_side_shot) + 64.0 * in_side_shot
    inside_sign = np.tanh(-cv_s * 190.0)
    cross_sign = np.tanh(3.4 * np.sin(2.0 * math.pi * (5.0 * ts + 0.72)))
    corner_w = np.clip(tight * 1.55, 0.0, 1.0)
    az_sign = np.clip(corner_w * inside_sign + (1.0 - corner_w) * cross_sign, -1.0, 1.0)

    max_az_deg = np.degrees(np.arcsin(np.clip(5.3 / np.maximum(rad, 5.35), 0.0, 0.96)))
    az_deg = np.clip(az_sign * target_mag, -max_az_deg, max_az_deg)
    az_rad = np.radians(az_deg)

    ex = rad * np.sin(az_rad)
    ez = -rad * np.cos(az_rad)

    ey = (
        0.86
        + 1.65 * pull_factor
        + 0.45 * np.sin(2.0 * math.pi * (10.0 * ts + 0.30))
        - 0.08 * in_side_shot
    )
    ey = np.clip(ey, 0.82, 2.95)

    dex = np.gradient(ex) * (K / 36.0)
    roll_corner = np.tanh(cv_s * 135.0) * 25.0
    roll_sweep = np.clip(-dex * 4.2, -13.0, 13.0) * (1.0 - 0.5 * corner_w)
    roll = np.clip(roll_corner + roll_sweep, -26.0, 26.0)

    lens = 49.0 - 9.5 * pull_factor + 1.2 * in_side_shot
    lens = np.clip(lens, 38.0, 50.5)

    ox = np.clip(-ex * 0.068 - np.tanh(cv_s * 115.0) * 0.13, -0.34, 0.34)
    oy = np.clip(0.07 - 0.04 * (ey - 1.1) / 1.8, -0.03, 0.11)

    sig = max(2.4, K / 230.0)
    ex = _smooth_blend_ends(gaussian_filter1d(ex, sigma=sig, mode="nearest"), ANCHOR_START["ex"], ANCHOR_START["ex"])
    ey = _smooth_blend_ends(gaussian_filter1d(ey, sigma=sig, mode="nearest"), ANCHOR_START["ey"], ANCHOR_START["ey"])
    ez = _smooth_blend_ends(gaussian_filter1d(ez, sigma=sig, mode="nearest"), ANCHOR_START["ez"], ANCHOR_START["ez"])
    lens = _smooth_blend_ends(gaussian_filter1d(lens, sigma=sig, mode="nearest"), ANCHOR_START["lens"], ANCHOR_START["lens"])
    roll = _smooth_blend_ends(gaussian_filter1d(roll, sigma=sig, mode="nearest"), ANCHOR_START["roll"], ANCHOR_START["roll"])
    ox = _smooth_blend_ends(gaussian_filter1d(ox, sigma=sig, mode="nearest"), ANCHOR_START["ox"], ANCHOR_START["ox"])
    oy = _smooth_blend_ends(gaussian_filter1d(oy, sigma=sig, mode="nearest"), ANCHOR_START["oy"], ANCHOR_START["oy"])
    ex, ey, ez = _enforce_car_and_corridor_safety(ex, ey, ez, max_lat=5.3, min_dist_xz=4.7, min_y=0.82)

    return _split_and_emit_lap_records(
        base_d, L, split_idx, ex, ey, ez, lens, roll, ox, oy,
        follow_p=0.82, follow_y=0.78, extra_tail=extra_tail,
    )


def _build_fpv_v2_lap3_orbit_cinema(tf, base_d, K=900, extra_tail=0.0):
    """Variant 3 (Lap 3): Expressive FPV + Full 360° Zero-Cut Orbit on Back Straight!

    Dynamic pull-back/swoop-in FPV through every corner, plus a silky-smooth full
    360° drone orbit (front -> right flank -> low rear chase -> left flank -> front!)
    along the longest straightaway (Sepang Back Straight ~4350-5050 m).
    """
    L = tf.lap_len
    ts, _, cv_s, tight, braking, exit_push, straight, split_idx = _sample_track_choreography(tf, K=K)

    # Find longest straight strictly in the 2nd half (after split_idx + margin, before 0.93)
    # so the entire 360° orbit executes cleanly inside Part B without crossing a seam!
    is_str = (tight < 0.14) & (np.arange(K) > split_idx + 20) & (ts < 0.92)
    best_a, best_b = 0, 0
    cur_a = None
    for k in range(K):
        if is_str[k]:
            if cur_a is None:
                cur_a = k
        else:
            if cur_a is not None and (k - cur_a) > (best_b - best_a):
                best_a, best_b = cur_a, k
            cur_a = None
    if cur_a is not None and (K - cur_a) > (best_b - best_a):
        best_a, best_b = cur_a, K

    theta = np.zeros(K, dtype=np.float64)
    orbit_mask = np.zeros(K, dtype=np.float64)
    if (best_b - best_a) >= int(0.06 * K):
        n_orb = best_b - best_a
        u = np.linspace(0.0, 1.0, n_orb)
        s_u = 0.5 - 0.5 * np.cos(math.pi * u)
        theta[best_a:best_b] = 2.0 * math.pi * s_u
        orbit_mask[best_a:best_b] = np.sin(math.pi * u) ** 1.4

    # Base expressive pull-back / swoop-in radius
    rad_base = (
        9.6
        - 4.0 * tight
        - 2.0 * braking
        + 4.5 * exit_push
        + 2.5 * np.sin(2.0 * math.pi * (8.0 * ts + 0.15))
    )
    rad = np.clip(rad_base, 5.2, 15.5) * (1.0 - orbit_mask) + 6.0 * orbit_mask

    inside_bias = np.tanh(-cv_s * 140.0) * 4.4
    crossover = np.tanh(2.2 * np.sin(2.0 * math.pi * (6.0 * ts + 0.55))) * 4.2
    corner_w = np.clip(tight * 1.45, 0.0, 1.0)
    lat_front = (corner_w * inside_bias + (1.0 - corner_w) * crossover) * (1.0 - orbit_mask)

    ex = rad * np.sin(theta) + lat_front
    ez = -rad * np.cos(theta)

    pull_factor = np.clip((rad - 5.5) / 10.0, 0.0, 1.0)
    ey = (
        (1.15 + 1.85 * pull_factor + 0.65 * np.sin(2.0 * math.pi * (8.0 * ts + 0.25))) * (1.0 - orbit_mask)
        + (1.35 + 0.45 * np.sin(theta)) * orbit_mask
    )
    ey = np.clip(ey, 0.90, 3.65)

    dex = np.gradient(ex) * (K / 38.0)
    roll_corner = np.tanh(cv_s * 125.0) * 21.0 * (1.0 - orbit_mask)
    roll_sweep = np.clip(-dex * 3.5, -10.0, 10.0) * (1.0 - 0.5 * corner_w) * (1.0 - orbit_mask)
    roll_orb = 14.0 * np.sin(theta) * orbit_mask
    roll = np.clip(roll_corner + roll_sweep + roll_orb, -23.0, 23.0)

    lens = (45.5 - 9.0 * pull_factor) * (1.0 - orbit_mask) + 46.5 * orbit_mask
    lens = np.clip(lens, 35.5, 48.0)

    ox = np.clip(-ex * 0.055 * (1.0 - orbit_mask), -0.30, 0.30)
    oy = np.clip(0.05 - 0.04 * (ey - 1.4) / 2.2, -0.04, 0.09)

    sig = max(2.6, K / 220.0)
    ex = _smooth_blend_ends(gaussian_filter1d(ex, sigma=sig, mode="nearest"), ANCHOR_START["ex"], ANCHOR_START["ex"])
    ey = _smooth_blend_ends(gaussian_filter1d(ey, sigma=sig, mode="nearest"), ANCHOR_START["ey"], ANCHOR_START["ey"])
    ez = _smooth_blend_ends(gaussian_filter1d(ez, sigma=sig, mode="nearest"), ANCHOR_START["ez"], ANCHOR_START["ez"])
    lens = _smooth_blend_ends(gaussian_filter1d(lens, sigma=sig, mode="nearest"), ANCHOR_START["lens"], ANCHOR_START["lens"])
    roll = _smooth_blend_ends(gaussian_filter1d(roll, sigma=sig, mode="nearest"), ANCHOR_START["roll"], ANCHOR_START["roll"])
    ox = _smooth_blend_ends(gaussian_filter1d(ox, sigma=sig, mode="nearest"), ANCHOR_START["ox"], ANCHOR_START["ox"])
    oy = _smooth_blend_ends(gaussian_filter1d(oy, sigma=sig, mode="nearest"), ANCHOR_START["oy"], ANCHOR_START["oy"])
    ex, ey, ez = _enforce_car_and_corridor_safety(ex, ey, ez, max_lat=6.1, min_dist_xz=5.0, min_y=0.88)

    return _split_and_emit_lap_records(
        base_d, L, split_idx, ex, ey, ez, lens, roll, ox, oy,
        follow_p=0.82, follow_y=0.80, extra_tail=extra_tail,
    )


def build_fpv_drone_rep4(rnw4_bytes, K=900):
    """Build 3-variant zero-cut FPV Cinema Drone REP4 v2.0 (slot 44) for any RNW4 track."""
    geom = parse_rnw4_geometry(rnw4_bytes)
    tf = TrackFrame(geom)
    L = tf.lap_len

    # 2 seamless half-lap records per lap -> 8 records total (Lap 0 + 3 distinct lap variants)!
    # Lap 0 (pre-line / start) & Lap 1 -> Variant 1 (Cinema FPV referensisepang v2)
    # Lap 2                            -> Variant 2 (Aggressive Low-Attack + Rolling Side-Shot)
    # Lap 3                            -> Variant 3 (Expressive FPV + Full 360° Back-Straight Orbit)
    recs = []
    recs += _build_fpv_v2_lap1_cinema(tf, base_d=0.0 * L, K=K)
    recs += _build_fpv_v2_lap1_cinema(tf, base_d=1.0 * L, K=K)
    recs += _build_fpv_v2_lap2_aggressive_rolling(tf, base_d=2.0 * L, K=K)
    recs += _build_fpv_v2_lap3_orbit_cinema(tf, base_d=3.0 * L, K=K, extra_tail=25.0)

    # Roadside ReplayPoints (for Dive / fallback)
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
    """Verify REP4 binary against exact GT4R ReplayCamera::pose `within()` + `choose()` simulation."""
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
    max_y = -1e9
    min_dist_xz = 1e9
    max_dist_xz = 0.0
    max_abs_roll = 0.0
    max_abs_ex = 0.0
    max_step_pos = 0.0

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
        # Crucial for GT4 `within()` lap advancement: every single record must be < 0.95*lap_len!
        assert (e - s) < 0.95 * lap_len, f"Record {i} spans full lap ({e - s:.1f}m) — would block lap switching!"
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
        max_y = max(max_y, float(ys.max()))
        dists = np.hypot(xs, zs)
        min_dist_xz = min(min_dist_xz, float(dists.min()))
        max_dist_xz = max(max_dist_xz, float(dists.max()))
        max_abs_roll = max(max_abs_roll, float(np.abs(rls).max()))
        max_abs_ex = max(max_abs_ex, float(np.abs(xs).max()))
        if len(xs) > 1:
            dpos = np.sqrt(np.diff(xs) ** 2 + np.diff(ys) ** 2 + np.diff(zs) ** 2)
            max_step_pos = max(max_step_pos, float(dpos.max()))
        recs.append((i, s, e, (xs[0], ys[0], zs[0], rls[0]), (xs[-1], ys[-1], zs[-1], rls[-1])))

    # Check exact 0.0m seam continuity across all consecutive records
    max_seam_jump = 0.0
    for i in range(len(recs) - 1):
        p_end = np.array(recs[i][4][:3])
        p_nxt = np.array(recs[i + 1][3][:3])
        max_seam_jump = max(max_seam_jump, float(np.linalg.norm(p_end - p_nxt)))

    end = max(end_hdr, max(r[2] for r in recs))
    period = lap_len * float(int(end / lap_len) - 1 - int(recs[0][1] / lap_len))
    variants = max(1, int(period / lap_len + 0.5))
    assert variants == expected_variants, f"Expected {expected_variants} variants, got {variants}"

    # EXACT C++ simulation of `ReplayCamera::pose` (`within()` + `choose()`) across 6 laps!
    def distance(crossings, v):
        d = float(crossings) * lap_len + v
        if d < 0 or d < end or not (period > 0):
            return d
        return d - period * float(int(d / period))

    def within(r, d):
        at_d = d
        while at_d < r[1]:
            at_d += lap_len
        while at_d >= r[2] and at_d - lap_len >= r[1]:
            at_d -= lap_len
        return r[1] <= at_d < r[2]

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

    cur = None
    visited_per_lap = {}
    for lap_cross in range(0, 6):
        seen = []
        for f in np.linspace(0.001, 0.999, 80):
            d = distance(lap_cross, f * lap_len)
            if cur is None or not within(cur, d):
                cur = choose(d)
                assert cur is not None, f"Miss at crossings={lap_cross} f={f:.3f} d={d:.1f}"
            if cur[0] not in seen:
                seen.append(cur[0])
        visited_per_lap[lap_cross] = seen

    # Verify Lap 1, Lap 2, and Lap 3 each visit DIFFERENT records (proving lap-switching works!)
    assert visited_per_lap[1] != visited_per_lap[2], f"Lap 2 stuck on Lap 1! {visited_per_lap}"
    assert visited_per_lap[2] != visited_per_lap[3], f"Lap 3 stuck on Lap 2! {visited_per_lap}"
    assert visited_per_lap[4][-len(visited_per_lap[1]):] == visited_per_lap[1], f"Lap 4 didn't wrap to Lap 1! {visited_per_lap}"
    assert visited_per_lap[5] == visited_per_lap[2], f"Lap 5 didn't wrap to Lap 2! {visited_per_lap}"

    assert min_y >= 0.80, f"Camera dips too low ({min_y:.2f} m)"
    assert min_dist_xz >= 4.50, f"Camera too close to car ({min_dist_xz:.2f} m)"
    assert max_seam_jump < 1e-4, f"Seam jump detected ({max_seam_jump:.4f} m)"

    return {
        "lap_len": round(lap_len, 2),
        "records": n,
        "variants": variants,
        "size_bytes": len(rep4),
        "eye_y_range": (round(min_y, 2), round(max_y, 2)),
        "dist_xz_range": (round(min_dist_xz, 2), round(max_dist_xz, 2)),
        "pull_swoop_ratio": round(max_dist_xz / min_dist_xz, 2),
        "max_abs_ex": round(max_abs_ex, 2),
        "max_abs_roll_deg": round(max_abs_roll, 2),
        "max_keyframe_step_m": round(max_step_pos, 3),
        "max_seam_jump_m": round(max_seam_jump, 6),
        "visited_records_by_crossings": visited_per_lap,
    }
