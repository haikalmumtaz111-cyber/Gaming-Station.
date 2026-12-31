# Track Conversion Reference Tools (AC → GT4 R-Spec)

Folder ini menyimpan skrip referensi Python dari pipeline konversi sirkuit 3D **Assetto Corsa (`.kn5`) → GT4 SpecII Revisited (`v1.2.0-rc1`)** yang sudah teruji 100% di game.

> **Catatan:** Repo ini hanya menyimpan kode skrip teks — **tidak berisi file `.kn5`, `.glb`, `.crs`, tekstur, maupun arsip `.zip` mod**.

## File Referensi

- [`build_rbr_v1_2.py`](build_rbr_v1_2.py) — Skrip produksi final **Red Bull Ring 2021 (`v1.2`)**, mencakup seluruh komponen pipeline teruji:
  - Loader `.kn5` + ekstraksi 3-loop barrier walls presisi (`outer`, `inner+garages`, `pitwall island`) + verifikasi `0` wall crossing & `signed_area` pada `RNW4` terkompilasi.
  - Watertight smooth heightfield road (`STEP 3.0m`, tanpa kerb elevation bounce) + isolasi geometris `surface tarmac pit` (`0` bocor ke trek utama).
  - Polyphony-style sparse AI lines dengan *recursive tarmac-safe straight splitting* (`0 drops`, `0` off-tarmac straight) + patch tangen awal busur & `+15%` brake margin.
  - Full working pit stops (`ai line 3` `kPitLane`, 12-titik `ai line 4` `kPitStop`, 6 pit box `AC_PIT_*`).
  - Strip otomatis hidden AC spawn/timing helper cubes (`AC_START_*`, `AC_PIT_*`, `AC_TIME_*`, `AC_HOTLAP_*`, `AC_AB_*`).
  - Injeksi **Slot 33 (`GTCM` HUD minimap)**, **Slot 44 (`REP4` elevated F1 TV broadcast cameras)**, dan **Slot 48 (`REP4` scenic menu shots)**.
  - Optimasi frustum-culled tile (`250m`) & kompresi tekstur PNG sehingga stabil 60 FPS di HP dan ukuran `.zip < 32 MB`.
- [`build_monaco_v1_1.py`](build_monaco_v1_1.py) — Skrip produksi **Circuit de Monaco 2022 (`v1.1`)** untuk *street circuit* sempit dengan terowongan:
  - Ekstraksi 3-loop tembok presisi dari `monacophysics.kn5` (menutup otomatis 1 celah `2,51 m` di tembok dalam) + verifikasi `0` wall crossing pada semua 4 jalur AI terkompilasi (`line 6, 1, 2, 3`).
  - Road heightfield rapat (`STEP 1.6m`, `43.718` tris) ketat dari permukaan jalan (`TARMAC/GRIP/MEDIOG/PITLANE/OFFTRACK`) tanpa gangguan kerb maupun atap Fairmont Tunnel.
  - **Global all-pairs checkpoint de-crosser & smooth pit-entry fan (`cp[288..291]`):** terverifikasi `0` all-pairs checkpoint crossings & `0` multi-hits sepanjang `fast_lane.ai` (anti bow-tie di Anthony Noghes & anti overlap ke Swimming Pool) serta `0 drops` di seluruh 5 jalur AI (`6, 1, 2, 3, 4`).
  - Hairpin-tuned AI (`step_fine 3.0m`, `minR 9.5m`, `brake_adjust +20` untuk tikungan `< 28m` seperti Loews & Rascasse), 208 sponsor lama disembunyikan sesuai `ext_config` Pyyer agar `sponsors2022.kn5` bersih, *culling* `KSLAYER4/5` + 35 tile `250m`, `category = circuit` (World Circuits), dan 21 kamera TV F1 resmi (mempertahankan tinggi asli 2 kamera Fairmont Tunnel).
- [`build_monza_v1_0.py`](build_monza_v1_0.py) — Skrip produksi **Autodromo Nazionale Monza 2025 Raceday (`v1.0`)** untuk sirkuit *high-speed* dengan banyak segmen tembok & shader `ksMultilayer`:
  - Ekstraksi 3-loop tembok solid (`outer`, `inner`, `pitwall island`) via *flood-fill* + *marching-squares* sub-piksel + *Douglas-Peucker* dari `2_2025.kn5` (`0` wall crossing pada seluruh 4 jalur AI terkompilasi & `signed_area` terverifikasi).
  - Road heightfield `STEP 2.6m` (`56.940` tris) memakai `cKDTree` cepat untuk `402k` tris laser-scanned `MONZA-ASPH` + *barycentric hash* area runoff/pit (tanpa kerb bounce, `fast_lane_on_pit = 0`).
  - Baking tekstur `ksMultilayer_fresnel_nm` (`grass-shader`: `txDiffuse × txMask × txDetailR/G/B`) agar rumput taman Monza tampil hijau realistis (bukan putih), strip otomatis `AC_CREW` (`421k` tris) & `ksGrass` (`1,04M` tris), override skin `Raceday`, `102` tile `250m`, dan kompresi `768/384px` (`16.7 MB` `.zip`).
  - High-speed chicane-tuned AI (`0 drops`, `0` off-tarmac straight, `0` wall crossing termasuk sub-divisi arc apex Lesmo 1, `brake_adjust +20` untuk tikungan `< 32m`), `0` all-pairs crossings & `0` multi-hits pada `360` checkpoint, 6 pit box aktif, `GTCM` minimap, 17 kamera TV F1 elevated + 4 scenic cams.
- [`build_silverstone_v1_0.py`](build_silverstone_v1_0.py) — Skrip produksi **Silverstone GP 2024 (`v1.0`)** untuk layout F1 penuh `5.89 km` (dari paket `ks_silverstone` `gp24`):
  - Ekstraksi **4-loop tembok solid** (`outer`, `inner`, Wing GP pitwall island, old National pitwall island) dari gabungan `7_24.kn5 + 3_24.kn5 + 4_24.kn5` (`0` wall crossing di semua 4 jalur AI & `signed_area` terverifikasi).
  - **Anti-aliased glass-smooth road heightfield (`STEP 4.0m`, `60.062` tris):** Gaussian low-pass sampling (`k=20`, `sigma=2.2m`) pada `504k` tris laser-scanned `TARMSIL` + 2-pass Laplacian smoothing di seluruh permukaan jalan (`rms 1.88 cm` terhadap AC `fast_lane.ai`, nol bergelinjul & nol kerb bounce).
  - **4-channel split-RGBA `ksMultilayer` baking** untuk `grass`, `grass_NM`, dan `sand-bordini` (memisahkan kanal R/G/B/A sebelum resize agar PIL tidak *premultiply* alpha `0`) sehingga rumput bergaris Inggris, astroturf hijau, dan gravel trap tampil realistis; strip `AC_CREW` (`447k` tris) & `cars_HI*` (`140k` tris); `74` tile `250m` (`max 67.8k` tris/tile) dan ukuran `16.8 MB` `.zip`.
  - Checkpoints (`360` CP) menjangkau *shortcut* pit entry dalam tikungan Club (`115 m` ke kanan) dengan global all-pairs de-crosser (`0` crossings, `0` multi-hits), `0 drops` di seluruh 5 jalur AI (`6, 1, 2, 3, 4`), 6 pit box The Wing, `GTCM` minimap, 17 kamera TV F1 elevated (`cameras_1.ini`) + 4 scenic cams.
- [`rep4_cinematic.py`](rep4_cinematic.py) — Modul generator & verifier *reusable* **5 Varian Lap Kamera Replay `REP4` v2 (`slot 44`)** untuk semua sirkuit GT4 R-Spec:
  - Lap 1 **F1 Classic TV Broadcast**, Lap 2 **Aerial & Drone/Crane Flow** (`eye_keys = 100`), Lap 3 **GTWC Low-Kerb & Speed Rush** (`1.15–1.40 m`, `kind = 0x504` full `dynamic roll ±2.8°`), Lap 4 **WEC Telephoto Bokeh** (`f/2.0` `DOF = 1.0`, `dissolve`), Lap 5 **Apex Sniper & Chase Mix** (braking 3/4, oblique chicane, low rear exit tracking).
  - **2D-Grid 3D Möller-Trumbore `SceneRaycaster`** terhadap ratusan ribu segitiga solid (atap tribun, gedung pit, jembatan, bukit, pagar kawat → `0/104` shot terhalang) + **Gaussian gimbal smoothing** (`max_dy = 0.168 m`, `max_kink = 0.198 m`, nol loncatan) + verifikasi simulasi `ReplayScript::period()` / `variant_count() == 5` / `choose()` (`0 misses` melintasi 7+ lap) + `ReplayPoints` & `marks`.
- [`rep4_fpv_drone.py`](rep4_fpv_drone.py) — Modul generator & verifier *reusable* **Zero-Cut FPV Cinema Drone `REP4` (`kind = 0x405` `car_frame`, `800` keyframe/lap)** terinspirasi `referensisepang.mp4`: Lap 1 Front-Leading Cinema FPV Drone (`±22°` corner banking, `0.95–3.3 m` breathing, `shown_angle`-calibrated lens), Lap 2 Ultra-Low Russian-Arm FPV, Lap 3 Front-to-Flank 360° Orbit FPV di lurusan terpanjang (`0.0 m` seam jump).
- [`build_sepang_v1_4.py`](build_sepang_v1_4.py) — Skrip builder *clean-room* **Sepang 2026 Day `v1.5` (`24.7 MB`)** & **Sepang 2026 Night `v1.1` (`25.9 MB`)**:
  - Mempertahankan `RNW4`, `.crs.ad` Pro AI + 6 pit box, dan `GTCM` `v1.3` (`SHIFT_Y = 78.668 m`).
  - Menambahkan **penonton 2D ringan** (`4.983` strip / `9.966` tris) di seluruh 5 tribun utama Sepang + **5 Varian `REP4` v2** (`104` shot, `0/104` blocked terhadap `740.078` tris, gimbal-smoothed).
  - Untuk **Night `v1.1` (Velvety Midnight)**: sintetis **`Env0` malam native `0x1C00`** (`flags=0x8941`, fog `0.013/0.019/0.040`, asap ban/debu malam gelap `0.16/0.18/0.23`), sky dome malam berbintang pekat + bulan + refleksi lampu stadion (`slot 21/23/24`), **baking kontras tinggi per-vertex `COLOR_0` dari 313 lampu sorot Sepang** (`163` `ext_config` + `150` bank lampu), emissive menara/atap Lotus/pit/18 jumbotron + corona halo, dan thumbnail/foto malam khusus.

## Prasyarat Jalankan di Lingkungan Baru

- Python 3.12+ dengan `numpy`, `scipy`, `Pillow`
- Binary `gt4tool` dari rilis [`sxdot/GT4-SpecII-Revisited`](https://github.com/sxdot/GT4-SpecII-Revisited/releases) (`v1.2.0-rc1`)
- File mod Assetto Corsa terekstrak dari Google Drive folder `Circuit` (lihat [`../TRACK_MODDING.md`](../TRACK_MODDING.md) untuk daftar ID folder Drive & antrean sirkuit).
