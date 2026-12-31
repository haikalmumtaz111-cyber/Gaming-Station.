"""Zero-Cut FPV Cinema Drone / Front-Leading Chase REP4 Generator for GT4 R-Spec (v3.0).

Inspired by continuous front-leading FPV / Russian-Arm cinema drone footage
(reference: referensisepang.mp4 — 61s zero-cut dynamic front-chase at Sepang).

v3.0 Refinements (from Sepangdrone2 v2.0 + 7 user-selected reference frames):
  1. FIXED Corner Side Sign -> OUTSIDE-OF-CORNER SWING (exact match to 00:04, 00:09,
     00:15, 00:27, 00:36, 00:42, 00:46 of referensisepang.mp4!):
     - Turning RIGHT (`cv < 0`) -> camera swings to CAR'S LEFT / OUTSIDE (`ex < 0`),
       framing the car's left flank + nose against the right-side inside apex kerb!
     - Turning LEFT  (`cv > 0`) -> camera swings to CAR'S RIGHT / OUTSIDE (`ex > 0`),
       framing the car's right flank + nose against the left-side inside apex kerb!
     Matches natural centrifugal drone drift & opens up the view of pursuing cars!
  2. Comfortable Cinema Distance (`7.6 m <-> 15.2 m` — ZERO cramped close-ups!):
     Raised minimum distance from 4.7 m -> 7.6 m so the hero car + kerbs + rivals
     behind always have clean cinematic breathing room (matching all 7 reference frames).
  3. Subtle, Tasteful Horizon Banking (`±0..±11.5°` — ZERO dizzying 25° tilt!):
     Dialed roll down by >50% to match referensisepang.mp4 (~2° almost level on low
     exits like 00:42, ~5-9° on medium sweeps, max ~11-12° on sharpest corners).
  4. Refined Altitude Sweet-Spot (`0.95 m <-> 2.85 m`) + Smooth Half-Lap Switching:
     Preserves v2.0's verified 2-half-lap seamless switching (0.0 m seam jump) so
     Lap 1 (faithful referensisepang), Lap 2 (low oblique rolling side-shots), and
     Lap 3 (dynamic FPV + smooth 8.0 m radius 360° Back-Straight orbit) all cycle.
"""

import math
import struct
import numpy as np
from scipy.ndimage import gaussian_filter1d

from rep4_cinematic import (
    TrackFrame,
    _interp_curve,
    _rd32,
    _rdf,
    pack_rep4_binary,
    parse_rnw4_geometry,
)


# Shared boundary pose at s = 0 / s = L so lap-to-lap transitions are 100% seamless!
# Comfortable 9.6 m left-front 3/4 oblique angle with almost level horizon (-2.5°).
ANCHOR_START = {
    "ex": -4.20,
    "ey": 1.45,
    "ez": -8.60,
    "lens": 42.0,
    "roll": -2.5,
    "ox": 0.14,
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
    """Compute event-driven track choreography signals along [0..L]."""
    L = tf.lap_len
    ts = np.linspace(0.0, 1.0, K)
    s_vals = ts * L

    cv_raw = np.zeros(K, dtype=np.float64)
    for k, s in enumerate(s_vals):
        _, _, _, cv, _, _ = tf.sample(s, smooth=True)
        cv_raw[k] = cv

    # Lead slightly (~25 m) so the drone drifts smoothly to the outside on corner entry
    lead_bins = int(round((25.0 / L) * K))
    cv_lead = np.roll(cv_raw[:-1], -lead_bins)
    cv_s = gaussian_filter1d(cv_lead, sigma=max(4.0, K / 135.0), mode="wrap")
    cv_s = np.append(cv_s, cv_s[0])

    # Instantaneous corner intensity |cv|
    abs_cv = np.abs(gaussian_filter1d(cv_raw[:-1], sigma=max(4.0, K / 145.0), mode="wrap"))
    tight = np.clip(abs_cv / 0.015, 0.0, 1.0)
    tight = gaussian_filter1d(tight, sigma=max(4.5, K / 110.0), mode="wrap")
    tight = np.append(tight, tight[0])

    # Derivative of tightness: >0 braking/entry, <0 exit acceleration
    dtight = np.gradient(tight[:-1]) * (K / 18.0)
    braking = np.clip(dtight * 2.0, 0.0, 1.0)
    braking = gaussian_filter1d(braking, sigma=max(4.5, K / 105.0), mode="wrap")
    braking = np.append(braking, braking[0])

    exit_push = np.clip(-dtight * 2.2, 0.0, 1.0)
    exit_push = gaussian_filter1d(exit_push, sigma=max(5.0, K / 95.0), mode="wrap")
    exit_push = np.append(exit_push, exit_push[0])

    straight = np.clip(1.0 - tight * 2.4, 0.0, 1.0)
    straight = gaussian_filter1d(straight[:-1], sigma=max(5.0, K / 90.0), mode="wrap")
    straight = np.append(straight, straight[0])

    # Mid-lap split on the cleanest straight in [0.42..0.58] for invisible lap-switching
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
    follow_p=0.84,
    follow_y=0.82,
    fmin=32.0,
    fmax=52.0,
    extra_tail=0.0,
):
    """Emit 2 seamless half-lap `kind = 0x405` records covering [base_d, base_d + L + extra_tail]."""
    K = len(ex)
    s_mid = (split_idx / float(K - 1)) * L

    def build_half(s0, s1, sl):
        n_seg = len(ex[sl])
        fp_arr = np.full(n_seg, follow_p, dtype=np.float64)
        fy_arr = np.full(n_seg, follow_y, dtype=np.float64)
        nb = max(3, int(round(n_seg * 0.03)))
        for j in range(nb):
            u = 1.0 - (j / float(nb))
            fp_arr[j] = follow_p + (0.96 - follow_p) * u
            fy_arr[j] = follow_y + (0.96 - follow_y) * u
            fp_arr[n_seg - 1 - j] = follow_p + (0.96 - follow_p) * u
            fy_arr[n_seg - 1 - j] = follow_y + (0.96 - follow_y) * u

        return {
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

    rec_a = build_half(base_d, base_d + s_mid, slice(0, split_idx + 1))
    rec_b = build_half(base_d + s_mid, base_d + L + extra_tail, slice(split_idx, K))
    return [rec_a, rec_b]


def _enforce_safety(ex, ey, ez, max_lat=6.0, min_dist_xz=7.4, min_y=0.90):
    """Guarantee comfortable cinema distance (>=7.4 m), safe tarmac clearance, and corridor width."""
    ex = np.clip(ex, -max_lat, max_lat)
    ey = np.maximum(ey, min_y)
    dist = np.hypot(ex, ez)
    too_close = dist < min_dist_xz
    if np.any(too_close):
        scale = min_dist_xz / np.maximum(dist[too_close], 1e-3)
        ex[too_close] *= scale
        ez[too_close] *= scale
    return ex, ey, ez


def _build_fpv_v3_lap1_cinema(tf, base_d, K=900, extra_tail=0.0):
    """Variant 1 (Lap 1): Faithful referensisepang.mp4 Cinema FPV Drone (v3.0).

    Exact match to all 7 user reference frames (00:04, 00:09, 00:15, 00:27, 00:36, 00:42, 00:46):
      - OUTSIDE-OF-CORNER swing: right turn (cv<0) -> ex<0 (left); left turn (cv>0) -> ex>0 (right)
      - Comfortable distance: 7.8 m (apex/close sweep) <-> 14.8 m (exit/straight pull-back)
      - Subtle banking roll: ±2..±11.5° max (never dizzying!)
      - Organic altitude breathing: 0.95 m (low heroic 00:42/00:09) <-> 2.80 m (elevated 00:04/00:46)
    """
    L = tf.lap_len
    ts, _, cv_s, tight, braking, exit_push, straight, split_idx = _sample_track_choreography(tf, K=K)

    # 1) Distance ahead of car: comfortable 7.8 m <-> 14.8 m (zero cramped close-ups!)
    #    - Gently swoops in to ~7.8-8.8 m through apexes & braking zones
    #    - Pulls back smoothly to ~12.5-14.8 m on corner exits & fast straightaways
    surge_wave = np.sin(2.0 * math.pi * (6.0 * ts + 0.08))
    rad = (
        10.4
        - 2.4 * tight
        - 1.2 * braking
        + 3.2 * exit_push
        + 2.6 * straight * (0.45 + 0.55 * surge_wave)
        + 1.2 * np.cos(2.0 * math.pi * (9.0 * ts + 0.25))
    )
    rad = np.clip(rad, 7.8, 14.8)

    # 2) OUTSIDE-OF-CORNER Polar Azimuth Angle (FIXED SIGN!):
    #    - Right turn (cv < 0) -> outside_sign < 0 -> ex < 0 (CAR'S LEFT / OUTSIDE!)
    #    - Left turn  (cv > 0) -> outside_sign > 0 -> ex > 0 (CAR'S RIGHT / OUTSIDE!)
    #    Matches all 7 user screenshots (00:04, 00:09, 00:15, 00:27, 00:36, 00:42, 00:46)!
    pull_factor = np.clip((rad - 7.8) / 7.0, 0.0, 1.0)
    target_mag = 36.0 - 14.0 * pull_factor  # ~34-36° oblique up close, ~22° when pulled back 14.8m
    outside_sign = np.tanh(cv_s * 185.0)    # +cv_s => RIGHT turn -> negative (LEFT), LEFT turn -> positive (RIGHT)
    cross_sign = np.tanh(2.4 * np.sin(2.0 * math.pi * (5.0 * ts + 0.62)))
    corner_w = np.clip(tight * 1.65, 0.0, 1.0)
    az_sign = np.clip(corner_w * outside_sign + (1.0 - corner_w) * cross_sign, -1.0, 1.0)

    # Cap lateral offset <= 5.6 m so camera stays well inside Sepang's track/runoff corridor
    max_az_deg = np.degrees(np.arcsin(np.clip(5.6 / np.maximum(rad, 5.65), 0.0, 0.92)))
    az_deg = np.clip(az_sign * target_mag, -max_az_deg, max_az_deg)
    az_rad = np.radians(az_deg)

    ex = rad * np.sin(az_rad)
    ez = -rad * np.cos(az_rad)

    # 3) Altitude breathing (+Y = up): 0.95 m (low heroic 00:42) <-> 2.80 m (apex view 00:04/00:46)
    ey = (
        1.25
        + 1.10 * pull_factor
        + 0.55 * np.sin(2.0 * math.pi * (7.0 * ts + 0.16))
        - 0.25 * exit_push  # dips low on sweeping exits like 00:09 & 00:42!
    )
    ey = np.clip(ey, 0.95, 2.85)

    # 4) Subtle, Tasteful FPV Horizon Banking Roll (MAX ±11.5° — matching screenshots!):
    #    - Almost level (0-4°) on straights & low sweeps (00:15, 00:42)
    #    - Gentle 8-11.5° banking in corners (00:04, 00:09, 00:27, 00:36, 00:46)
    dex = np.gradient(ex) * (K / 45.0)
    roll_corner = np.tanh(cv_s * 115.0) * 10.5
    roll_sweep = np.clip(-dex * 1.4, -3.5, 3.5) * (1.0 - 0.6 * corner_w)
    roll = np.clip(roll_corner + roll_sweep, -11.5, 11.5)

    # 5) Calibrated cinema lens (43° close -> 37° far pull-back, crisp & natural!)
    lens = 43.8 - 6.8 * pull_factor
    lens = np.clip(lens, 36.5, 44.5)

    # 6) Tasteful Rule-of-Thirds Screen Framing (matches car offset in 00:09, 00:15, 00:42):
    #    When camera is on car's LEFT (ex < 0, right turn), car sits slightly LEFT of center
    #    while road curves right -> ox slightly positive/negative balanced with camera aim.
    ox = np.clip(-ex * 0.045, -0.24, 0.24)
    oy = np.clip(0.05 - 0.04 * (ey - 1.2) / 1.6, -0.03, 0.08)

    sig = max(3.2, K / 185.0)
    ex = _smooth_blend_ends(gaussian_filter1d(ex, sigma=sig, mode="nearest"), ANCHOR_START["ex"], ANCHOR_START["ex"])
    ey = _smooth_blend_ends(gaussian_filter1d(ey, sigma=sig, mode="nearest"), ANCHOR_START["ey"], ANCHOR_START["ey"])
    ez = _smooth_blend_ends(gaussian_filter1d(ez, sigma=sig, mode="nearest"), ANCHOR_START["ez"], ANCHOR_START["ez"])
    lens = _smooth_blend_ends(gaussian_filter1d(lens, sigma=sig, mode="nearest"), ANCHOR_START["lens"], ANCHOR_START["lens"])
    roll = _smooth_blend_ends(gaussian_filter1d(roll, sigma=sig, mode="nearest"), ANCHOR_START["roll"], ANCHOR_START["roll"])
    ox = _smooth_blend_ends(gaussian_filter1d(ox, sigma=sig, mode="nearest"), ANCHOR_START["ox"], ANCHOR_START["ox"])
    oy = _smooth_blend_ends(gaussian_filter1d(oy, sigma=sig, mode="nearest"), ANCHOR_START["oy"], ANCHOR_START["oy"])
    ex, ey, ez = _enforce_safety(ex, ey, ez, max_lat=5.8, min_dist_xz=7.6, min_y=0.92)

    return _split_and_emit_lap_records(
        base_d, L, split_idx, ex, ey, ez, lens, roll, ox, oy,
        follow_p=0.84, follow_y=0.82, extra_tail=extra_tail,
    )


def _build_fpv_v3_lap2_low_rolling(tf, base_d, K=900, extra_tail=0.0):
    """Variant 2 (Lap 2): Low-Slung Outside-Sweep & 45-55° Rolling Side-Shot FPV.

    - Stays lower (0.92-2.05 m) like a real low Russian-Arm camera car
    - Same OUTSIDE-OF-CORNER sweep as Lap 1, plus smooth 45-55° oblique rolling
      side-front shots on straights (at safe 7.6-9.0 m distance, never cramped!)
    - Subtle banking capped at ±12.5°.
    """
    L = tf.lap_len
    ts, _, cv_s, tight, braking, exit_push, straight, split_idx = _sample_track_choreography(tf, K=K)

    rolling_phase = np.sin(2.0 * math.pi * (5.0 * ts + 0.20))
    in_side_shot = np.clip((straight * (0.5 - 0.5 * rolling_phase)) * 1.35, 0.0, 1.0)

    rad = (
        9.8
        - 2.0 * tight
        - 1.0 * braking
        + 3.4 * exit_push
        + 3.0 * straight * np.clip(rolling_phase, 0.0, 1.0)
    )
    rad = rad * (1.0 - in_side_shot) + 8.0 * in_side_shot
    rad = np.clip(rad, 7.6, 14.5)

    pull_factor = np.clip((rad - 7.6) / 6.9, 0.0, 1.0)
    target_mag = (38.0 - 15.0 * pull_factor) * (1.0 - in_side_shot) + 50.0 * in_side_shot
    outside_sign = np.tanh(cv_s * 190.0)  # OUTSIDE of turn!
    cross_sign = np.tanh(2.5 * np.sin(2.0 * math.pi * (4.0 * ts + 0.72)))
    corner_w = np.clip(tight * 1.65, 0.0, 1.0)
    az_sign = np.clip(corner_w * outside_sign + (1.0 - corner_w) * cross_sign, -1.0, 1.0)

    max_az_deg = np.degrees(np.arcsin(np.clip(6.0 / np.maximum(rad, 6.05), 0.0, 0.92)))
    az_deg = np.clip(az_sign * target_mag, -max_az_deg, max_az_deg)
    az_rad = np.radians(az_deg)

    ex = rad * np.sin(az_rad)
    ez = -rad * np.cos(az_rad)

    ey = (
        0.96
        + 0.85 * pull_factor
        + 0.35 * np.sin(2.0 * math.pi * (8.0 * ts + 0.25))
        - 0.05 * in_side_shot
    )
    ey = np.clip(ey, 0.92, 2.15)

    dex = np.gradient(ex) * (K / 45.0)
    roll_corner = np.tanh(cv_s * 120.0) * 11.5
    roll_sweep = np.clip(-dex * 1.5, -4.0, 4.0) * (1.0 - 0.6 * corner_w)
    roll = np.clip(roll_corner + roll_sweep, -12.5, 12.5)

    lens = 45.0 - 6.5 * pull_factor + 1.0 * in_side_shot
    lens = np.clip(lens, 38.0, 46.5)

    ox = np.clip(-ex * 0.045, -0.24, 0.24)
    oy = np.clip(0.06 - 0.03 * (ey - 1.0) / 1.1, -0.02, 0.09)

    sig = max(3.2, K / 185.0)
    ex = _smooth_blend_ends(gaussian_filter1d(ex, sigma=sig, mode="nearest"), ANCHOR_START["ex"], ANCHOR_START["ex"])
    ey = _smooth_blend_ends(gaussian_filter1d(ey, sigma=sig, mode="nearest"), ANCHOR_START["ey"], ANCHOR_START["ey"])
    ez = _smooth_blend_ends(gaussian_filter1d(ez, sigma=sig, mode="nearest"), ANCHOR_START["ez"], ANCHOR_START["ez"])
    lens = _smooth_blend_ends(gaussian_filter1d(lens, sigma=sig, mode="nearest"), ANCHOR_START["lens"], ANCHOR_START["lens"])
    roll = _smooth_blend_ends(gaussian_filter1d(roll, sigma=sig, mode="nearest"), ANCHOR_START["roll"], ANCHOR_START["roll"])
    ox = _smooth_blend_ends(gaussian_filter1d(ox, sigma=sig, mode="nearest"), ANCHOR_START["ox"], ANCHOR_START["ox"])
    oy = _smooth_blend_ends(gaussian_filter1d(oy, sigma=sig, mode="nearest"), ANCHOR_START["oy"], ANCHOR_START["oy"])
    ex, ey, ez = _enforce_safety(ex, ey, ez, max_lat=6.0, min_dist_xz=7.6, min_y=0.92)

    return _split_and_emit_lap_records(
        base_d, L, split_idx, ex, ey, ez, lens, roll, ox, oy,
        follow_p=0.84, follow_y=0.82, extra_tail=extra_tail,
    )


def _build_fpv_v3_lap3_orbit_cinema(tf, base_d, K=900, extra_tail=0.0):
    """Variant 3 (Lap 3): Outside-Sweep Cinema FPV + Smooth 8.0 m 360° Back-Straight Orbit."""
    L = tf.lap_len
    ts, _, cv_s, tight, braking, exit_push, straight, split_idx = _sample_track_choreography(tf, K=K)

    # Longest straight strictly inside Part B so full 360° orbit never crosses a seam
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

    rad_base = (
        10.4
        - 2.4 * tight
        - 1.2 * braking
        + 3.2 * exit_push
        + 1.6 * np.sin(2.0 * math.pi * (6.0 * ts + 0.15))
    )
    # Comfortable 8.0 m radius during 360° orbit (not cramped!)
    rad = np.clip(rad_base, 7.8, 14.6) * (1.0 - orbit_mask) + 8.0 * orbit_mask

    pull_factor = np.clip((rad - 7.8) / 6.8, 0.0, 1.0)
    target_mag = 35.0 - 13.0 * pull_factor
    outside_sign = np.tanh(cv_s * 185.0)  # OUTSIDE of turn!
    cross_sign = np.tanh(2.4 * np.sin(2.0 * math.pi * (5.0 * ts + 0.55)))
    corner_w = np.clip(tight * 1.65, 0.0, 1.0)
    az_sign = np.clip(corner_w * outside_sign + (1.0 - corner_w) * cross_sign, -1.0, 1.0)

    max_az_deg = np.degrees(np.arcsin(np.clip(5.6 / np.maximum(rad, 5.65), 0.0, 0.92)))
    az_front = np.radians(np.clip(az_sign * target_mag, -max_az_deg, max_az_deg))

    # Blend azimuth cleanly into full 0..2*pi orbit on Back Straight
    az_total = az_front * (1.0 - orbit_mask) + theta * orbit_mask
    ex = rad * np.sin(az_total)
    ez = -rad * np.cos(az_total)

    ey = (
        (1.25 + 1.10 * pull_factor + 0.50 * np.sin(2.0 * math.pi * (7.0 * ts + 0.2))) * (1.0 - orbit_mask)
        + (1.55 + 0.35 * np.sin(theta)) * orbit_mask
    )
    ey = np.clip(ey, 0.95, 2.85)

    dex = np.gradient(ex) * (K / 45.0)
    roll_corner = np.tanh(cv_s * 115.0) * 10.5 * (1.0 - orbit_mask)
    roll_sweep = np.clip(-dex * 1.4, -3.5, 3.5) * (1.0 - 0.6 * corner_w) * (1.0 - orbit_mask)
    roll_orb = 7.5 * np.sin(theta) * orbit_mask  # gentle 7.5° tilt during orbit!
    roll = np.clip(roll_corner + roll_sweep + roll_orb, -11.5, 11.5)

    lens = (43.5 - 6.5 * pull_factor) * (1.0 - orbit_mask) + 44.0 * orbit_mask
    lens = np.clip(lens, 36.5, 45.0)

    ox = np.clip(-ex * 0.042 * (1.0 - orbit_mask), -0.22, 0.22)
    oy = np.clip(0.05 - 0.04 * (ey - 1.2) / 1.6, -0.03, 0.08)

    sig = max(3.0, K / 190.0)
    ex = _smooth_blend_ends(gaussian_filter1d(ex, sigma=sig, mode="nearest"), ANCHOR_START["ex"], ANCHOR_START["ex"])
    ey = _smooth_blend_ends(gaussian_filter1d(ey, sigma=sig, mode="nearest"), ANCHOR_START["ey"], ANCHOR_START["ey"])
    ez = _smooth_blend_ends(gaussian_filter1d(ez, sigma=sig, mode="nearest"), ANCHOR_START["ez"], ANCHOR_START["ez"])
    lens = _smooth_blend_ends(gaussian_filter1d(lens, sigma=sig, mode="nearest"), ANCHOR_START["lens"], ANCHOR_START["lens"])
    roll = _smooth_blend_ends(gaussian_filter1d(roll, sigma=sig, mode="nearest"), ANCHOR_START["roll"], ANCHOR_START["roll"])
    ox = _smooth_blend_ends(gaussian_filter1d(ox, sigma=sig, mode="nearest"), ANCHOR_START["ox"], ANCHOR_START["ox"])
    oy = _smooth_blend_ends(gaussian_filter1d(oy, sigma=sig, mode="nearest"), ANCHOR_START["oy"], ANCHOR_START["oy"])
    ex, ey, ez = _enforce_safety(ex, ey, ez, max_lat=8.2, min_dist_xz=7.6, min_y=0.92)

    return _split_and_emit_lap_records(
        base_d, L, split_idx, ex, ey, ez, lens, roll, ox, oy,
        follow_p=0.84, follow_y=0.82, extra_tail=extra_tail,
    )


def build_fpv_drone_rep4(rnw4_bytes, K=900):
    """Build 3-variant zero-cut FPV Cinema Drone REP4 v3.0 (slot 44) for any RNW4 track."""
    geom = parse_rnw4_geometry(rnw4_bytes)
    tf = TrackFrame(geom)
    L = tf.lap_len

    recs = []
    recs += _build_fpv_v3_lap1_cinema(tf, base_d=0.0 * L, K=K)
    recs += _build_fpv_v3_lap1_cinema(tf, base_d=1.0 * L, K=K)
    recs += _build_fpv_v3_lap2_low_rolling(tf, base_d=2.0 * L, K=K)
    recs += _build_fpv_v3_lap3_orbit_cinema(tf, base_d=3.0 * L, K=K, extra_tail=25.0)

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
        assert (e - s) < 0.95 * lap_len, f"Record {i} spans full lap ({e - s:.1f}m)!"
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

    max_seam_jump = 0.0
    for i in range(len(recs) - 1):
        p_end = np.array(recs[i][4][:3])
        p_nxt = np.array(recs[i + 1][3][:3])
        max_seam_jump = max(max_seam_jump, float(np.linalg.norm(p_end - p_nxt)))

    end = max(end_hdr, max(r[2] for r in recs))
    period = lap_len * float(int(end / lap_len) - 1 - int(recs[0][1] / lap_len))
    variants = max(1, int(period / lap_len + 0.5))
    assert variants == expected_variants, f"Expected {expected_variants} variants, got {variants}"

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

    assert visited_per_lap[1] != visited_per_lap[2], f"Lap 2 stuck on Lap 1! {visited_per_lap}"
    assert visited_per_lap[2] != visited_per_lap[3], f"Lap 3 stuck on Lap 2! {visited_per_lap}"
    assert visited_per_lap[4][-len(visited_per_lap[1]):] == visited_per_lap[1], f"Lap 4 didn't wrap to Lap 1! {visited_per_lap}"
    assert visited_per_lap[5] == visited_per_lap[2], f"Lap 5 didn't wrap to Lap 2! {visited_per_lap}"

    assert min_y >= 0.88, f"Camera dips too low ({min_y:.2f} m)"
    assert min_dist_xz >= 7.40, f"Camera too close/cramped ({min_dist_xz:.2f} m)"
    assert max_abs_roll <= 13.0, f"Roll too tilted ({max_abs_roll:.2f} deg)"
    assert max_seam_jump < 1e-4, f"Seam jump detected ({max_seam_jump:.4f} m)"

    return {
        "lap_len": round(lap_len, 2),
        "records": n,
        "variants": variants,
        "size_bytes": len(rep4),
        "eye_y_range": (round(min_y, 2), round(max_y, 2)),
        "dist_xz_range": (round(min_dist_xz, 2), round(max_dist_xz, 2)),
        "max_abs_ex": round(max_abs_ex, 2),
        "max_abs_roll_deg": round(max_abs_roll, 2),
        "max_keyframe_step_m": round(max_step_pos, 3),
        "max_seam_jump_m": round(max_seam_jump, 6),
        "visited_records_by_crossings": visited_per_lap,
    }
