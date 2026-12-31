# Dokumentasi & Blueprint Proyek Kamera Replay (`REP4`) — GT4 SpecII Revisited

Catatan khusus pengembangan kamera replay **`REP4` (`slot 44` & `slot 48`)** untuk sirkuit mod 3D **GT4 SpecII Revisited / GT4 D-Spec 7 (`v1.2.0-rc1` / Offline)**. Dokumen ini mencatat hasil audit video uji coba secara rinci (beserta timestamp, akar masalah kode, dan rancangan upgrade **`v3`**) supaya pengerjaan bisa dilanjutkan kapan saja tanpa perlu menonton ulang video rekaman.

---

## 1. Spesifikasi Engine Kamera Replay (`GT4-SpecII-Revisited-Offline`)

Berdasarkan source engine [`src/gt4r/race/replay_script.cpp`](https://github.com/haikalmumtaz111-cyber/GT4-SpecII-Revisited-Offline/blob/main/src/gt4r/race/replay_script.cpp) & [`docs/formats/camera.md`](https://github.com/haikalmumtaz111-cyber/GT4-SpecII-Revisited-Offline/blob/main/docs/formats/camera.md):

- **Format biner:** Blok `REP4` di **Slot 44** (kamera Live TV balapan) dan **Slot 48** (kamera *scenic flyover* pre-race).
- **Batas engine:**
  - Maksimal **`4096` `ReplayRecord`** per blok `REP4`, `4096` keyframe per kurva (`eye[3]`, `look[3]`, `lens`, `offset[2]`, `follow[2]`, `roll`).
  - `ReplayScript::variant_count()` **dinamis** (dihitung dari `period() / lap_length`), bebas membuat `4`–`7+` varian lap tanpa modifikasi engine.
  - `kind = 0x104` (track car, roll acak per cut) / `kind = 0x504` (track car, **full dynamic roll** sesuai kurva `roll`).
  - Mendukung `dof` (`0.0`/`1.0`), `aperture` (mis. `2.0` untuk bokeh kuat, `8.0` tajam), `haze`, dan transisi `dissolve`.
- **Kontrol di mode Replay (`replay_view.cpp`):**
  - `×`: toggle Kamera Live TV (`REP4`) ↔ Ride-on (nempel mobil).
  - `R1` *(mode Ride-on)*: putar 5 mount (`0` bumper/kap → `1` Chase → `20` High Chase → `7` samping/roda → `5` low bumper).
  - `L1` *(mode Ride-on)*: *look-back*.
  - `△` *(tahan di Kamera TV)*: zoom in kamera TV.
  - `↑ / ↓`: ganti mobil yang disorot; `□`: ganti mode Display / Plain / Music Dive.

---

## 2. Status Generator Saat Ini (`rep4_cinematic.py` v2)

Modul *reusable*: [`track-tools/rep4_cinematic.py`](track-tools/rep4_cinematic.py) (`v2 — Raycast + Gimbal`).

| Lap | Varian | Karakteristik |
|---|---|---|
| **Lap 1** | F1 Classic TV Broadcast | Kamera tower elevated dari `cameras.ini` AC, zoom otomatis bersih |
| **Lap 2** | Aerial & Drone/Crane Flow | Sapuan heli & crane 100-keyframe *Gaussian gimbal-smoothed* + clearance lateral `>= 9.5 m` |
| **Lap 3** | GTWC Low-Kerb & Speed Rush | Kamera rendah kerbside (`1.15–1.40 m`) + `kind = 0x504` dynamic roll `±2.8°` |
| **Lap 4** | WEC Telephoto Bokeh | Long-lens drift lambat (`6.2–8.5°`) + `DOF = 1.0`, `aperture = 2.0`, `dissolve` |
| **Lap 5** | Apex Sniper & Chase Mix | Campuran braking 3/4 hero, oblique chicane, & low rear exit tracking |

### Status Adopsi per Sirkuit
- **Sepang 2026 (Day `v1.5` & Night `v1.1`):** ✅ Sudah memakai `rep4_cinematic.py` v2 (`104` shot) → hasil tes video Day `v1.5` diaudit di bawah, siap di-upgrade ke **`v3`**.
- **Red Bull Ring `v1.2`, Monaco `v1.1`, Monza `v1.0`, Silverstone `v1.0`:** ⏳ Masih memakai `pack_rep4` lokal (1 varian TV + 4 scenic); antre migrasi setelah `rep4_cinematic.py` v3 lolos 10/10.

---

## 3. Audit Lengkap Video Tes `Sepang` Day `v1.5` (Arsip Permanent — Tidak Perlu Tonton Ulang)

- **Sumber video:** Google Drive folder `Uji coba` (`1gUCplgGTiOJmCJoNOjIpVYjWGR8hQEAf`) → file **`Sepang`** (ID: `1ZBmV2MxUqO1Mi-vM9GDb5d1skExV3xEZ`, `391 MB`, `854×348`, durasi `06:28`, direkam di **Speed 2x**, mencakup **5 lap penuh + wrap ke Lap 6**).
- **Catatan folder `Uji coba`:** Saat audit dilakukan, baru video Sepang Day `v1.5` yang terunggah (video Sepang Night `v1.1` belum masuk).

### A. Yang Sudah Lolos & Terverifikasi Bagus
- **Siklus 5 Varian Lap & Wrap (`00:00` → `06:22`):** Transisi Lap 1 → 2 → 3 → 4 → 5 → balik ke Lap 1 di Lap 6 (`06:16`) berjalan 100% mulus tanpa celah (*0 misses*).
- **Gimbal Smoothing (Lap 2 Aerial/Crane, `01:18–02:30`):** Sapuan kamera udara & crane halus, **0 loncatan / 0 ngegujlak** dan **0 spin 90° straight-down**.
- **Lap 1 — F1 Classic TV (`00:00–01:18`):** Hampir 10/10, framing luas & jernih. Catatan sangat kecil hanya di `00:14–00:16` (akhir main straight T1 agak melewati belakang tiang rangka gantry TAG Heuer).
- **Penonton 2D & Performa:** 5 tribun terlihat ramai dan stabil.

### B. Daftar Lengkap Bug Kamera per Timestamp

| # | Kategori Bug | Lap / Varian | Timestamp di Video | Deskripsi Visual Tepat |
|---|---|---|---|---|
| **1** | **Terjebak di Pit Lane (terhalang tembok & pagar Pit Wall)** *(prioritas #1 — sempat di-rewind user)* | Lap 3 (GTWC Low-Kerb, shot 0 Main Straight) | **`02:30`** & rewind **`02:46–02:50`** | Kamera berada di dalam pit lane melihat ke arah main straight menembus beton pit wall + jeruji pagar kawat + boks race control. **Mobil tidak terlihat sama sekali.** |
| **1b** | **Terjebak di Pit Lane (kasus identik)** | Lap 5 (Apex Sniper, shot 0 Main Straight) | **`05:08`** | Persis sama dengan `02:30`/`02:48`: lensa di balik beton pit wall, boks pit, & pagar main straight. |
| **2** | **Di Belakang Catchfence / Guardrail / Mepet Tembok** | Lap 3 (GTWC Low-Kerb) | **`03:00`**, **`03:48`** | `03:00`: kamera di balik guardrail baja putih (bagian bawah mobil terpotong). `03:48`: tembok beton kiri menempel terlalu dekat dan menutup ~1/3 layar. |
| **2b** | **Di Belakang Catchfence** | Lap 4 (WEC Telephoto) | **`04:16`** | Kamera melihat mobil menembus pagar kawat catchfence & tiang-tiang pagar. |
| **2c** | **Di Belakang Catchfence / Guardrail (berulang)** | Lap 5 (Apex Sniper) | **`05:12`**, **`05:24`**, **`05:32`**, **`05:44`**, **`05:52`** | `05:12`, `05:24`, `05:32`, `05:44`: kamera berada di balik pagar kawat catchfence luar/dalam. `05:52`: kamera di balik guardrail/barrier merah-putih. |
| **3** | **Papan Gantry / Jembatan Sponsor Menutup Frame** | Lap 3 (GTWC Low-Kerb) | **`03:58`** | Papan hijau **PETRONAS** raksasa di garis start/finish tepat di depan lensa, menutup separuh layar dan menghalangi mobil. |
| **3b** | **Papan Gantry Sponsor Menutup Frame** | Lap 4 (WEC Telephoto) | **`04:52–04:58`** | Papan merah **Fly Emirates** raksasa di back straight menghalangi mobil saat melintas. |
| **3c** | **Papan Gantry Memotong Atas Frame** | Lap 5 (Apex Sniper) | **`06:02`** | Papan merah **Fly Emirates** memotong bagian atas frame terlalu dekat ke lensa. |
| **4** | **Tiang Lampu / Gantry Membelah Mobil** | Lap 2 (Aerial) & Lap 4 (Telephoto) | **`01:44`** (Lap 2), **`04:02–04:04`** (Lap 4) | Tiang vertikal abu-abu melintang persis di tengah frame membelah mobil. |
| **5** | **Ketutup Gundukan Rumput / Crest** | Lap 3 (GTWC Low-Kerb) | **`03:32`** | Kamera terlalu rendah (`~1.2 m`) di balik crest/bukit rumput, sehingga hanya atap mobil yang tampak menyembul. |

*(Catatan: garis gelap melengkung di luar kerb kanan pada `02:10–02:12` dan `04:50` adalah geometri tepi mesh track model Sepang AC itu sendiri, bukan bug kamera.)*

---

## 4. Akar Masalah Teknis di `rep4_cinematic.py` v2

Kenapa audit internal `rep4_cinematic.py` v2 melaporkan `0/104 blocked` padahal 5 kategori bug di atas terjadi?

1. **Tidak ada pengecekan tembok collision `RNW4` (`wall_v` / loop tembok solid):**
   - `parse_rnw4_geometry()` sudah membaca `wall_v`, tetapi `score_trajectory()` (`rep4_cinematic.py:382–410`) **tidak pernah mengecek apakah segmen `eye → car` memotong tembok collision `RNW4`** (outer wall, inner wall, pitwall island).
   - Akibatnya pada shot rendah (`h = 1.15–2.4 m`, `lat = 7.8–10.8 m`), sinar tunggal `eye → target (car.y + 1.15)` lolos melewati celah antar-jeruji pagar kawat (`vallas.kn5`) atau lewat tipis beberapa sentimeter di atas beton pit wall (`~1.1 m`), padahal kamera nyata-nyata berada **di luar tembok / di dalam pit lane**!
2. **Sampling terlalu jarang (`n_checks = 7`):**
   - Di `score_trajectory()`, satu shot sepanjang `250–350 m` hanya dites di `7` titik (`t = 0.06..0.94`), artinya celah antar-cek mencapai **`40–50 m`**. Tiang lampu (`01:44`, `04:04`) dan gantry sponsor (`03:58`, `04:56`) lolos di antara dua titik sampel.
3. **Single-ray tipis & radius badan kamera terlalu kecil (`1.10 m`):**
   - Hanya menembak 1 sinar ke 1 titik target `(car.x, car.y + 1.15, car.z)` dan hanya memeriksa bola `radius = 1.10 m` di sekitar mata kamera. Papan sponsor yang nempel di tepi frustum (`03:58`, `04:58`, `06:02`), tembok samping (`03:48`), maupun guardrail yang menutupi separuh bawah mobil (`03:00`, `05:52`) tidak tersaring.
4. **Terrain LOS & Tire Wall tidak ikut dicek:**
   - `extract_occluder_triangles()` (`rep4_cinematic.py:244–282`) men-skip material `grass_nm` / `ksGrass`, dan `ground_y()` hanya mengecek elevasi tanah di titik kamera (bukan di sepanjang sinar `eye → car`) → penyebab `03:32` ketutup crest rumput.
   - Di [`track-tools/build_sepang_v1_4.py`](track-tools/build_sepang_v1_4.py) (baris `1429`), `neumaticos.kn5` (tumpukan ban / tire wall) belum dimasukkan ke `occ_tris`.

---

## 5. Blueprint Siap Eksekusi: Upgrade `rep4_cinematic.py` v3

Saat melanjutkan pengerjaan generator 5-varian `rep4_cinematic.py` ke **`v3`**, terapkan 4 aturan wajib berikut:

### Rule #1 — Strict `RNW4` Wall-Crossing Ban & Wall Clearance (Anti Pit Wall & Catchfence)
- Ekstrak **seluruh segmen tembok solid `RNW4`** (bukan hanya titik `wall_v`, melainkan segmen `w_i → w_{i+1}` per loop outer / inner / pitwall dari header `RNW4`, atau bangun poliline segmen terurut).
- Aturan keras untuk setiap titik sampel `(eye, car)`:
  - **Jika kamera berada di bawah tinggi pagar/catchfence (`eye.y < max(car.y, wall_y) + 5.5 m`):**
    - Segmen XZ `eye → car` **HARAM memotong segmen tembok `RNW4` mana pun** (`penalty += 10`).
    - Jarak XZ kamera ke segmen tembok terdekat harus `>= 1.6 m` (anti nempel tembok beton seperti `03:48`), kecuali kamera memang ditaruh jauh di atas pagar (`>= +6.5 m`).
  - Konsekuensi positif:
    - Kamera **Low-Kerb (Lap 3)** dan **Low Rear/Braking (Lap 5)** otomatis terkunci **di sisi dalam koridor tembok (di depan pagar/pit wall, pinggir kerb/runoff bersih)**!
    - Bila koridor sempit (mis. Main Straight tepat di sebelah pit wall), kandidat low yang menyeberangi pit wall otomatis ditolak dan jatuh ke sisi seberang yang lega atau naik mulus ke posisi elevated bersih di atas pagar (`h >= 6.5 m`).

### Rule #2 — Dense Sampling (`n_checks = 28`) + 5-Ray Frustum Bundle + Wide Lens Bubble
- Naikkan `n_checks` dari `7` → **`28`** (tiap ~10–12 m sepanjang shot) untuk kandidat final / multi-stage filter (coarse `n=9` dulu untuk kecepatan, lalu verifikasi ketat `n=28` untuk kandidat yang lolos `score == 0`).
- Ganti single-ray menjadi **5-Ray Frustum Bundle** dari `eye` ke 5 titik sekitar mobil:
  1. Center `(car.x, car.y + 1.05, car.z)`
  2. Low/bumper `(car.x, car.y + 0.35, car.z)` *(menangkap guardrail/barrier yang menutupi bodi bawah)*
  3. High/roof+ `(car.x, car.y + 2.20, car.z)` *(menangkap gantry/jembatan di atas mobil)*
  4. Left `car - right * 1.6 + up * 1.0`
  5. Right `car + right * 1.6 + up * 1.0` *(menangkap tiang vertikal di depan/samping mobil)*
- Perbesar `camera_body_clear` ke **`radius = 2.4 m`** (plus cek arah depan sepanjang `4.5 m` menuju mobil) supaya papan sponsor seperti **PETRONAS (`03:58`)** dan **Fly Emirates (`04:52–04:58`, `06:02`)** tidak pernah muncul tepat di depan lensa.

### Rule #3 — Mid-Ray Terrain Line-of-Sight Clearance (Anti Ketutup Bukit/Crest Rumput)
- Di sepanjang setiap sinar `eye → car`, evaluasi `4` titik antara (`u = 0.2, 0.4, 0.6, 0.8`):
  - Hitung `ray_y = eye.y * (1 - u) + (car.y + 0.6) * u`.
  - Pastikan `ray_y >= ground_y(px, pz) + 0.65 m`. Jika tembus bukit/crest rumput → tolak (`penalty += 4`). Ini langsung menghilangkan kasus `03:32`.

### Rule #4 — Lengkapi Occluder Mesh di Track Builder
- Di [`build_sepang_v1_4.py`](track-tools/build_sepang_v1_4.py) (dan builder sirkuit lain), masukkan **`tires` (`neumaticos.kn5` yang sudah disimplify)** ke `extract_occluder_triangles()` (hapus `"tires"` dari daftar skip).
- Jangan men-skip mesh bukit/tanah non-aspal yang punya elevasi menonjol di sekitar trek, dan pastikan seluruh struktur `vallas.kn5` (termasuk tiang, gantry, jembatan, dan pagar) terindeks penuh.

### Checklist Verifikasi Setelah `v3` Selesai Dibuild
- [ ] Jalankan audit `v3` di Sepang Day `v1.6` & Night `v1.2`: `0` wall-crossings pada kamera `< 5.5 m`, `0` frustum-bundle hits pada `n_checks = 28`, `0` terrain-LOS hits, `max_dy < 0.20 m`, `max_kink < 0.25 m`.
- [ ] Uji cepat di HP fokus pada 5 titik rawan lama: Main Straight Lap 3 (`02:30`), Main Straight Lap 5 (`05:08`), Start/Finish Gantry Lap 3 (`03:58`), Back Straight Fly Emirates Lap 4 (`04:56`), dan Crest Lap 3 (`03:32`).
- [ ] Setelah Sepang lolos 10/10, migrasikan **`rep4_cinematic.py` v3** ke Red Bull Ring, Monaco, Monza, dan Silverstone.

---

## 6. Proyek Preset Kamera Replay Kustom — Zero-Cut FPV Cinema Drone (`referensisepang.mp4`)

> **Status:** ✅ **SELESAI — Hybrid Tahap 1 (`v3.0` terverifikasi di Z Fold 6) + Hybrid Tahap 2 (Native C++ Universal di APK `GT4 D-Spec 7` commit `4a368d6`)!**

### A. Sumber Referensi & Bedah Sinematografi
- **File referensi:** Drive folder `Referensi` (`1VH_cbWqk1blQHCd_PlLiR_KcMMdtI9aw`) → `referensisepang.mp4` (`1ZILQT1dF8XrGHz3qImkfWvu6gkVrd4jf`, `15.2 MB`, `1280×720`, `30 fps`, `61.2 detik`).
- **Karakteristik:** **1 *continuous shot* tanpa cut (0 *scene cut*)** bergaya **FPV Cinema Drone / Front-Leading Russian Arm** tepat di depan hidung mobil (Rexy & Roxy Porsche 911 GT3 R di Sepang Sunset, Turn 1–14):
  1. Terbang `7.6–14.5 m` di depan hidung mobil di atas koridor aspal → **0% pernah terhalang tembok/pagar/tiang**.
  2. **Outside-of-Corner Centrifugal Drift:** belok kanan → kamera mengayun ke sisi **KIRI/LUAR**; belok kiri → kamera mengayun ke sisi **KANAN/LUAR** (menyorot sisi mobil + kerb apex + rival di belakang).
  3. **Dynamic FPV Banking Roll halus (`≤ ±11.5°`)** tersinkron arah tikungan + **altitude breathing (`0.92–2.75 m`)** organik.
  4. **Lensa wide sinematik** (`16:9 H-FOV ~68°–78°` via program angle GT4 `36.5°–46.0°`).

### B. Hybrid Tahap 1 — Validasi Cepat via `.crs` `REP4` (`v1.0` → `v2.0` → `v3.0`)
- **Skrip reusable:** [`track-tools/rep4_fpv_drone.py`](track-tools/rep4_fpv_drone.py) (`v3.0 — Outside-Corner Drift + Comfortable Distance + Subtle Roll`)
- **Paket tes terverifikasi:** **`Sepang_2026_FPV_Drone_Test_v3.0.zip`** (`17CyvMPILvy-rKLRVT6Vp-3Gwgb1OCPt4`, `24.72 MB`, course ID `sepang_2026_fpv`).
- **Video verifikasi di Z Fold 6 (`sepangdrone3`, ID `1m2cw9I7Fp25Leb7rOvp9DHunTeluIY3R`):** Lolos **9.5/10** (0 glitch, 0 tembus tanah/tembok, jarak lega, roll halus, orbit 360° Lap 3 mulus).
  - *(Arsip iterasi sebelumnya: `v2.0` `10Btr8-IjS-0ADlSXWg7wJMQLE2gq0hWg` / `Sepangdrone2` `1w5G15o5rXsL1Aqh4NRpcBeDa3ECEjX0Y`; `v1.0` `1ytdkYMAC6k5KsYmqnMXrcxkmmk40jFah` / `Sepangdrone` `1LPwabLKOL9AoRWH7uQjTcCtpuOd7gk1x`.)*

### C. Hybrid Tahap 2 — Native Real-Time Universal FPV Cinema Drone di `GT4 D-Spec 7` (`4a368d6`)
- **Engine C++:**
  - `src/gt4r/race/fpv_drone_camera.h` & `src/gt4r/race/fpv_drone_camera.cpp` — kamera FPV drone real-time universal yang langsung membaca telemetri mobil (*speed, yaw rate/curvature, brake, throttle*) dan bekerja di **seluruh sirkuit GT4** (vanilla maupun mod 3D seperti Sepang, Monaco, Monza, Silverstone, RBR, Nürburgring, Tsukuba, dll.) tanpa perlu file `.crs` khusus.
  - `src/gt4r/app/screen_race.cpp` — integrasi penuh ke Replay TV view (`step_view()`, `step_tv()`, `current_pose()`, `fill()`, `GT4R_REPLAY_STATE(X)` untuk *rewind/keyframe*).
  - `tests/test_fpv_drone_camera.cpp` — unit test verifikasi *outside-corner drift*, batas jarak/roll, *ground clearance*, *orbit 360°*, & *zero high-speed lag* di `360 km/h` (3/3 PASS).
- **Fitur Pengaman Universal:**
  - **Car-relative offset smoothing (`eye_rel_smooth_`):** nol *velocity lag* meski mobil melaju `360+ km/h` (kamera tidak pernah mundur masuk ke bumper depan).
  - **Live Road Ground Clearance (`course.road().height_at()`):** anti tembus aspal di sirkuit naik-turun (Laguna Seca, El Capitan, Nürburgring, Sepang).
  - **Live 3D Occluder Pull-In (`course.occluder().segment_blocked()`):** otomatis menarik kamera sedikit ke dalam koridor aman saat melewati terowongan/tembok sempit (Monaco, Special Stage Route 5, Grand Valley).
- **Kontrol di Mode Replay (Touch Overlay Z Fold 6 / Gamepad — saat Kamera TV aktif):**
  - **`R1`** → siklus mode real-time (dengan banner status EN/ID):
    1. **`FPV Drone: Cinema`** (`Drone FPV: Sinematik`) — resep persis `referensisepang.mp4` (`v3.0`)
    2. **`FPV Drone: Low Rolling`** (`Drone FPV: Rendah`) — *Low Russian-Arm* + sapuan samping-depan `48°` di lurusan
    3. **`FPV Drone: 360 Orbit`** (`Drone FPV: Orbit 360`) — FPV Cinema di tikungan + otomatis orbit `360°` radius `8.2 m` saat lurus kencang (`> 108 km/h`)
    4. **`Replay TV Cameras`** (`Kamera TV Replay`) — kembali ke kamera TV standar / `REP4`
  - **`L1`** → langsung balik instan ke **Kamera TV Replay** standar.
  - **`△` (tahan)** → zoom in lensa FPV drone.
  - **`↑ / ↓`** → ganti mobil target secara mulus.
  - **`□`** → toggle Display / Plain (HUD bersih untuk rekam) / Music Dive.
  - **`×`** → toggle ke kamera *Ride-on* (bumper/chase/roda) seperti biasa.




