# Panduan & Catatan Mod Sirkuit 3D — GT4 SpecII Revisited (`v1.2.0-rc1`)

Dokumentasi lengkap alur kerja (*clean-room pipeline*) konversi sirkuit 3D **Assetto Corsa (`.kn5`) → GT4 SpecII Revisited / GT4 R-Spec (`v1.2.0-rc1`)** untuk Android Vulkan (**Samsung Galaxy Z Fold 6**, target **60 FPS** & ukuran `.zip < 32 MB` agar siap main online dan diunggah ke [`gtmods.site`](https://gtmods.site)).

---

## 1. Perbandingan 2 Metode Mod Sirkuit

| Metode | Sumber Aset | Kelebihan | Keterbatasan |
|---|---|---|---|
| **Metode 1 — Course Recipes (`.ini`)** | Sirkuit bawaan GT4 | Super cepat, ukuran KB, cocok untuk variasi waktu/cuaca (Sunset, Night, Rain) | Tidak mengubah layout/geometri trek (lihat [`course-recipes/`](course-recipes/)) |
| **Metode 2 — Full 3D Native Course (`.crs` + `.crs.ad`)** | **Mod Assetto Corsa (`.kn5`)** *(Direkomendasikan)* | Sudah punya `physics.kn5` (TARMAC/KERB/GRASS/WALL), `fast_lane.ai`, `pit_lane.ai`, `AC_START_*`, `AC_PIT_*`, & `cameras.ini` | Perlu konversi & verifikasi via Python + `gt4tool course-import` |

> **Kenapa Assetto Corsa jauh lebih cocok daripada model 3D Sketchfab mentah?**
> Dari uji coba **Austin COTA (Sketchfab `v1.2`)**, model 3D Sketchfab tidak punya mesh fisika terpisah, tidak punya racing line/pit lane AI, dan kerb 3D-nya punya lompatan vertikal ~23,5 cm yang bikin mobil *ngegodlak* saat menginjak kerb. Mod Assetto Corsa sudah menyediakan data fisika, tembok, pit box, garis AI, dan kamera TV resmi sehingga hasil konversinya bisa langsung setara sirkuit bawaan GT4.

---

## 2. Arsitektur Pipeline Clean-Room (`AC → GT4R`)

Pipeline ini 100% *clean-room* (tidak memakai aset disc PS2 berhak cipta): template minimal `MDLS` / `Env0` / `RNW4` / `ADLN` disintesis dari nol lalu dikompilasi memakai `gt4tool course-import` (`v1.2.0-rc1`).

Referensi skrip produksi terbaru: [`track-tools/build_rbr_v1_2.py`](track-tools/build_rbr_v1_2.py).

### A. Koordinat & Orientasi
- Assetto Corsa (`.kn5`, `.ai`, `cameras.ini`) menggunakan sistem koordinat *right-handed Y-up* (sama seperti glTF).
- `gt4tool course-import` memutar 180° mengelilingi sumbu Y: `RNW4 = (-x_glb, y_glb, -z_glb)`.
- Geser elevasi global (`SHIFT_Y`) agar titik terendah aspal berada di `Y = +5.0 m` (menghindari *clipping* / nilai negatif).

### B. Collision Road Watertight & Halus (Anti *Ngegodlak* & Anti Lubang)
- Batas mesh `RNW4` GT4 adalah **65.535 vertices & 65.535 triangles**.
- Sampling *heightfield grid* rapat (`STEP = 3.0–3.6 m`) ketat di dalam koridor tembok menggunakan `TARMAC / OFFTRACK / PITLANE / GRAVEL / GRASS`.
- **PENTING:** kecualikan mesh `KERB` saat sampling ketinggian `Y`, lalu tandai sel kerb sebagai `surface 1` (dan lakukan 1-pass Laplacian polish di luar aspal/pit). Hasilnya mobil tetap merasakan tekstur/getaran kerb tanpa pernah *mental* atau *ngegodlak*.

### C. Collision Walls Satu Sisi (Anti Tembok Ghaib & Anti Nembus)
- Normal sisi solid GT4 (`collide.cpp`) untuk segmen `P -> N` di koordinat `(X, Z)` adalah `(dz/L, -dx/L)` (sisi KIRI segmen).
- **Aturan `signed_area`:**
  - **Tembok luar (*outer boundary*):** `signed_area < 0` → 100% solid menghadap ke dalam trek.
  - **Pulau dalam (*inner infield* & *pit wall island*):** `signed_area > 0` → 100% solid menghadap ke luar (ke trek & pit lane).
- Selalu ekstrak loop tembok asli dari `physics.kn5` / `walls.kn5` (contoh di Red Bull Ring `snap = 0.25 m` menghasilkan **3 simple closed cycles** persis: `wall 0` outer, `wall 1` inner+garasi, `wall 2` pulau tembok pit BWT).
- **Wajib verifikasi:** `0` segmen tembok memotong `fast_lane.ai` maupun `pit_lane.ai`, dan cek `signed_area` hasil kompilasi `RNW4` (untuk memastikan `layout_walls()` tidak membalik arah tembok).

### D. AI Racing Lines Gaya Polyphony (Anti Bablas & Anti Potong Rumput)
- Di engine GT4 (`drivers.cpp`), `Field::braking()` **hanya mengecek 1 segmen ke depan (`pts[d.next]`)**. Jika lurusan dipecah terlalu rapat (mis. per 15 m), AI akan telat ngerem 150 m dan bablas di tikungan.
- **Solusi teruji (`build_polyphony_ai`):**
  1. Pertahankan segmen lurus (`kind = 0`) tetap panjang menuju zona pengereman berat (`160–375 m`), dan pecah tikungan (`|R| <= 260 m`) menjadi busur (`kind = 1`) dengan *heading* tangen awal geometris eksak (`h_start = c - half` di-patch di `.ad`) + `brake_adjust = +15` pada tikungan tajam (`|R| < 65 m`).
  2. Gunakan **recursive tarmac-safe Douglas-Peucker splitter** pada lurusan yang agak melengkung (seperti tanjakan Turn 2 bawah jembatan Heineken & backstretch Turn 5 Red Bull Ring): wajib pecah segmen jika *chord* keluar dari `m_tarm` atau deviasi `> 1.4–2.2 m`.
  3. Kunci garis salip (`ai line 1 & 2`) agar seluruh titik tetap di dalam `m_tarm` (`>= 1.5 m` dari tepi aspal).
  4. Pastikan `pt[n-1]` tidak jatuh di `cp[0]` (`dist = 0.0`) dan *de-cross* seluruh checkpoint di hairpin supaya **`CourseLines::prepare()` memiliki `0 drops`** di semua 5 jalur AI (`6, 1, 2, 3, 4`).

### E. Pit Stop Aktif (Mekanik, Ban, Bensin, Masuk-Keluar Mulus)
- Membutuhkan 4 komponen yang selaras:
  1. `ai line 3` (`kPitLane`): loop tertutup monoton mengikuti `pit_lane.ai`.
  2. `ai line 4` (`kPitStop`): rantai terbuka **12 titik (`0..11`)**:
     - `0` (`m0`): belok masuk dari trek utama sebelum mulut pit,
     - `1` (`m1`): tepat di mulut masuk pit (wajib di atas `surface tarmac pit`),
     - `2` (`m2`): garis *speed limit* sebelum pit box pertama,
     - `3..8` (`pit 1..6`): 6 pit box berjarak rapi sesuai arah laju `AC_PIT_*`,
     - `9` (`me3`): akhir *speed limit* setelah pit box terakhir,
     - `10` (`me2`): akhir jalur keluar pit sebelum ujung tembok pit (wajib di atas `surface tarmac pit`),
     - `11` (`me1`): *merge* kembali ke trek utama.
  3. `surface tarmac pit` (`flags & 1`): melapisi seluruh jalur pit antara tembok garasi (`wall 1`) dan pulau tembok pit (`wall 2`), dengan **0 piksel bocor** ke trek utama (uji geometris segmen ke `pit_lane.ai` tidak memotong `wall 2`).
  4. Lebarkan checkpoint kanan/kiri di zona pit agar semua titik `line 3` & `line 4` mendapat jarak lintasan monoton (`0 drops`).

### F. HUD Minimap (`Slot 33 GTCM`) & Kamera Replay TV (`Slot 44 & 48 REP4`)
- **Slot 33 (`GTCM`):** render minimap PNG 256×256 transparan dari `cp_mids` dalam koordinat RNW4 `(x, z)` → konversi ke `Tex1` lewat dummy 1-tri GLB di `gt4tool` → bungkus header 48 byte `GTCM`.
- **Slot 44 (`REP4` F1 Live TV Cameras):**
  - Deduplikasi kamera dengan `IN_POINT` sama (mis. `cam01`/`cam01b`) dan *wrap* kamera garis Start/Finish untuk `[0.0..in_0]` & `[in_last..1.0]`.
  - Dorong kamera yang terlalu mepet tepi trek (`d_fl < 15 m`) menjauh aman ke `>= 18 m`.
  - Hitung elevasi tanah lokal di posisi `(ax, az)` kamera itu sendiri (`sample_smooth_y(ax, az)`) + `max(gnd_y, rd_y) + 6.5..8.5 m` agar kamera tidak nyangkut di rumput/roda pada trek berbukit!
  - Emit **2 lap** + buffer `+25 m` di akhir lap 2 agar `ReplayScript::period()` berulang mulus di balapan multi-lap.
- **Slot 48 (`REP4` Scenic Menu):** 4 *flyover* sinematik (`kind = 0x10`, `dissolve = 1.0`) untuk layar pre-race menu.

### G. Optimasi 60 FPS Android & Ukuran `< 32 MB`
- **Scenery Frustum Culling:** bagi mesh lokal menjadi tile `250 m × 250 m`; gabungkan mesh horizon/gunung besar (`span > 900 m` atau nama `landscape/distant/mountain/terrain/horizon/sky`) ke 1 node `(9999, 9999)` agar jumlah draw call/tile tetap kecil (~40–60 tile).
- **Wajib Strip Hidden AC Marker Cubes:** beberapa track AC membiarkan kubus spawn/timing (`AC_START_*`, `AC_PIT_*`, `AC_TIME_*`, `AC_HOTLAP_*`, `AC_AB_*`) berstatus `visible = 1` dengan tekstur sponsor (mis. 63 balok biru Aramco di tengah grid Red Bull Ring). Selalu buang semua mesh dengan prefix tersebut saat packing scenery!
- **Kompresi Tekstur PNG:** `768 px` untuk aspal/kerb/rumput/gravel, `384 px` untuk properti/papan sponsor → tajam di layar HP dan ukuran `.zip` rata-rata `23–25 MB`.

---

## 3. Kontrol Kamera Replay GT4 R-Spec

Di mode Replay GT4 R-Spec (`replay_view.cpp`):
- **`×` (Cross):** pindah antara **Kamera Live TV (`REP4`)** ↔ **Kamera nempel mobil (Ride-on)** *(default mulai di kap/bumper)*.
- **`R1` *(saat di mode Ride-on)*:** memutar **5 sudut kamera mobil** (`0` bumper/kap → **`1` Chase belakang mobil** → **`20` High Chase** → `7` samping/roda → `5` low bumper). *Catatan: `R1` tidak aktif saat masih di mode Kamera TV.*
- **`L1` *(saat di mode Ride-on)*:** nengok ke belakang (*look-back*).
- **`△` *(tahan saat di Kamera TV)*:** zoom in kamera TV.
- **`↑ / ↓`:** ganti mobil yang disorot.
- **`□`:** ganti mode **Display / Plain / Music Dive**.

---

## 4. Struktur Folder `.zip` Mod Sirkuit & Checklist Upload (`gtmods.site`)

```text
Nama_Track_Decol_v1.x/
├── mod.ini                      # Nama mod, versi, author, credit AC asli, deskripsi
├── courses/
│   └── <track_id>.ini           # Nama sirkuit, kategori, cars=6, base=tsukuba, path .crs & pictures
├── data/
│   ├── <track_id>.crs           # Binary course (Slot 1 MDLS, 32 Env0, 33 GTCM, 44 & 48 REP4, 55 RNW4)
│   └── <track_id>.crs.ad        # AI driving & pit lines (ADLN)
└── pictures/
    ├── <id>_photo.png           # 640×360 preview foto sirkuit
    ├── <id>_thumb.png           # 320×180 thumbnail daftar sirkuit
    └── <id>_map.png             # 512×512 outline peta sirkuit transparan
```

### Checklist Wajib Sebelum Rilis / Upload
- [ ] `CourseLines::prepare()` = **`0 drops`** untuk semua 5 jalur (`line 6, 1, 2, 3, 4`).
- [ ] **`0` all-pairs checkpoint crossings** di seluruh pasangan checkpoint `RNW4` (termasuk antar-lintasan paralel seperti Pit Lane ↔ Swimming Pool) dan **`0 misses` / `0 multi-hits`** sepanjang `fast_lane.ai` (mencegah AI putar balik saat *rolling start*!).
- [ ] **`0` segmen lurus AI keluar `m_tarm`** untuk `line 6, 1, 2`.
- [ ] **`0` wall crossings** sepanjang `fast_lane.ai`, `pit_lane.ai`, & semua jalur AI terkompilasi (`line 6, 1, 2, 3`).
- [ ] Semua loop `RNW4 wall` terverifikasi `signed_area` (outer `< 0`, island/pitwall `> 0`).
- [ ] Seluruh marker pit `m1, m2, pit 1..6, me3, me2` berada di `surface tarmac pit`, `fast_lane_on_pit = 0`.
- [ ] Hidden AC cubes (`AC_START`, `AC_PIT`, `AC_TIME`, `AC_HOTLAP`, `AC_AB_`) sudah di-strip.
- [ ] Semua kamera TV (`Slot 44`) berada di posisi bersih tanpa ketutup barrier/gedung (pertahankan ketinggian asli kamera di dalam terowongan).
- [ ] Ukuran `.zip < 32 MB`, dites A-Spec + B-Spec + Pit Stop + Replay 60 FPS di HP.

### Template Standar `mod.ini` & Deskripsi Rilis (`Decol / decolgenz`)
Selalu gunakan format bilingual `[ID]` + `[EN]` dengan identitas kreator Indonesia & TikTok di setiap rilis baru (baik di dalam `mod.ini` maupun di halaman `gtmods.site`):

```ini
[mod]
name = <Nama Sirkuit>
version = <1.x>
author = Decol (decolgenz, Indonesia) - AC -> GT4 R-Spec conversion; original AC track: <nama_track_ac> (<author_ac>)
description = [ID] Mod sirkuit 3D <Nama Sirkuit> (<Negara>, <panjang> km, <n> tikungan) untuk GT4 SpecII Revisited / GT4 R-Spec: ... Dikonversi oleh kreator Indonesia: Decol (decolgenz) | TikTok: @rotiirebus_. [EN] Full 3D <Nama Sirkuit> (...) converted from Assetto Corsa: ... Original AC track: <nama_track_ac> (<author_ac>).
```

---

## 5. Status Project & Antrean Sirkuit (*Project Mod GT4 R by Decol*)

### Folder Google Drive (Sumber & Output Privat)
- **Root Project:** `Project Mod GT4 R by Decol` (ID: `193MeoWCDRXbCbZ162NLqo5Ee58ObCh_r`)
- **Bahan Mentah Sirkuit AC:** `Circuit` (ID: `1aCKKpelnZbZMnQPKSZToK7ZvaI-KgF_R`)
- **Video Rekaman Tes:** `Uji coba` (ID: `1gUCplgGTiOJmCJoNOjIpVYjWGR8hQEAf`)
- **Koleksi Mod Unduhan:** `Unduhan` (ID: `122l9lCw4IQ2CfTpV743jQAWa2FX2X3R7`)

### Sirkuit yang Sudah Digarap (*Built & Verified*)

> **Protokol Uji Coba Awal di HP (Standar 2 Lap):**
> Setiap sirkuit baru dites **2 lap** di HP terlebih dahulu — **Lap 1** untuk uji coba masuk/keluar **Pit Stop**, dan **Lap 2** untuk menyelesaikan balapan + mengecek beberapa sudut kamera di Race & Replay TV, lalu rekamannya diunggah ke folder Drive **`Uji coba`** untuk dianalisis sebelum revisi final.
>
> **Ringkasan Status Saat Ini:**
> - **Final / Lolos Penuh (2):** **Sepang 2026 `v1.3`** (live di `gtmods.site`), **Red Bull Ring 2021 `v1.2`** (siap upload `gtmods.site`).
> - **Tes Awal OK — Antre Analisis Video, Tes Multi-Lap, & Revisi (3):** **Monaco 2022 `v1.1`**, **Monza 2025 `v1.0`**, **Silverstone GP 2024 `v1.0`**.

| Sirkuit | File Final (Drive) | Ukuran | Sumber AC | Fitur Terverifikasi | Status |
|---|---|---|---|---|---|
| **Sepang International Circuit 2026** | `Sepang_2026_Decol_v1.5.zip` (`1Zk-QsSsmxTx8V-PJ_S0aGheNgsE-mMjG`, `24.7 MB`) *(arsip `v1.4`: `1q36xC31UWibgc8yDt4B7DHXw1ZP9PuZ8`, rilis live `v1.3`: `1uleODTGQ6pp4JyumGtfeFFHKXqjVkVun`)* | `24.7 MB` | `asw-sepang-2026-chiquifreaky.zip` | 60 FPS, smooth kerbs, Pro AI, full pit stop (6 box), GTCM HUD minimap, **penonton 2D di 5 tribun** (`4.983` strip / `9.966` tris), **5 Varian Lap Kamera Replay `REP4` v2** (`104` shot: **3D-raycasted terhadap `740.078` tris → `0/104` terhalang** + *Gaussian gimbal-smoothed* `max_dy = 0.168 m`, `max_kink = 0.198 m`) + 4 scenic cams | 🧪 **`v1.5` siap tes di HP** *(rilis `v1.3` sudah Final 10/10 & live di `gtmods.site`)* |
| **Sepang International Circuit 2026 Night** | `Sepang_2026_Night_Decol_v1.1.zip` (`1QXWeENNON0a4WPVPEvBGeRTUqXBLEVxo`, `25.9 MB`) *(arsip `v1.0`: `1zPXK-HKchoB1HfjnSBcaNb4WvTW4afFl`)* | `25.9 MB` | `asw-sepang-2026-chiquifreaky.zip` | **Mode Malam Native Velvety Midnight (`Env0` `0x1C00` flag `0x8941`):** langit/kabut midnight lebih pekat (`fog 0.013/0.019/0.040`, `A=280m`), kontras sorotan **313 lampu sorot stadion** vs bukit/rumput/gedung luar makin tajam, asap ban/debu malam gelap natural (`0.16/0.18/0.23`), lampu mobil + glow rem cakram (`0.70`) + `headlamp_pool` (`1.45`) otomatis nyala tanpa overlay `darkness`, skybox malam berbintang + bulan + refleksi lampu stadion (`slot 21/23/24`), menara/atap Lotus/pit/18 jumbotron emissive + corona halo, **penonton 2D malam di 5 tribun**, **5 Varian Lap `REP4` v2 (`0/104` terhalang, gimbal-smoothed)**, Pro AI, 6 pit box, GTCM minimap | 🧪 **`Night v1.1` siap tes di HP** *(revisi dari tes video `v1.0` + antre opsional varian Sunset)* |
| **Red Bull Ring 2021 (Spielberg)** | `Red_Bull_Ring_2021_Decol_v1.2.zip` (`1L6oRZxswaMY6fIqukEjcDKdRZ07TznnW`) | `24.4 MB` | `10005062a86207069726cc2ae737fcd0.zip` (`acu_spielberg`) | 60 FPS, 3-loop exact walls + pitwall island, 0 AC cubes, tarmac-locked AI (Turn 2/5 clean), full pit stop, GTCM HUD minimap, 12 elevated F1 TV cams, 4 scenic cams | ✅ **Final 10/10** (siap upload `gtmods.site`) |
| **Circuit de Monaco 2022 (Monte Carlo)** | `Monaco_2022_Decol_v1.1.zip` (`1eAUfby8CDT6hDCotsR3NDshP00tHfPHx`) | `23.9 MB` | `asw-2022-monaco-f1-grand-prix.zip` (`monaco_gp22` by Pyyer) | 60 FPS (35 tile `250m`), 1.6m watertight street road, exact 3-loop barrier walls (`0` crossing semua 4 jalur AI), `0` all-pairs checkpoint crossings & `0` multi-hits (fix rolling start Anthony Noghes + Swimming Pool), Loews (`R=9.5m`) & Rascasse hairpin-tuned AI (`0 drops`), 6 pit box aktif, sponsor F1 2022 bersih, `category = circuit` (World Circuits), GTCM minimap, 21 F1 TV cams (termasuk Fairmont Tunnel) + 4 scenic cams | 🧪 **Tes awal 1 lap OK** — belum final (antre tes lanjutan multi-lap, B-Spec, Replay TV, & revisi lengkap) |
| **Autodromo Nazionale Monza 2025** | `Monza_2025_Decol_v1.0.zip` (`1BsJyLxBRgBtPd3uLUDrb5vAeO10ABA2K`) | `16.7 MB` | `asw-monza-2025.7z` (`rj_monza` 2025 Raceday by Kunos & racinjoe013) | 5.79 km (`STEP 2.6m`, `56.940` tris), 3-loop contour barrier walls (`outer`, `inner`, `pitwall` solid; `0` crossing semua 4 jalur AI), `0` all-pairs checkpoint crossings & `0` multi-hits (`360` CP), high-speed chicane-tuned AI (`0 drops`, `0` off-tarmac straight, `brake_adjust +20` Rettifilo/Roggia/Ascari), 6 pit box aktif (`fast_lane_on_pit=0`), baked lush parkland grass (`ksMultilayer`), Raceday 2025 sponsors/displays, `102` tile `250m`, `768/384px` PNG, GTCM minimap, 17 elevated F1 TV cams + 4 scenic cams | 🧪 **Tes awal 2 lap OK** (pit stop, replay, & kamera aman) — belum final; **antre revisi `v1.1`:** cek video rekaman `Uji coba` & haluskan permukaan jalan bergelinjul (pakai *Gaussian low-pass* + *Laplacian smoothing* seperti Silverstone) + tes multi-lap |
| **Silverstone GP 2024** | `Silverstone_GP_2024_Decol_v1.0.zip` (`1Plv5ujroFwDPH1nD_u6FsCKRUxBBpeW5`) | `16.8 MB` | `asw-silverstone-2024-national.zip` (`ks_silverstone` layout `gp24` by O21 Modelling) | 5.89 km F1 GP penuh (`STEP 4.0m`, `60.062` tris), *anti-aliased* Gaussian low-pass + 2-pass Laplacian road (`rms 1.88 cm` *glass-smooth*, tanpa bergelinjul/kerb bounce), 4-loop contour walls (`outer`, `inner`, Wing GP pitwall, National pitwall; `0` crossing semua 4 jalur AI), `0` all-pairs checkpoint crossings & `0` multi-hits (`360` CP, mencakup *shortcut* pit Club), tarmac-locked AI (`0 drops`, `0` off-tarmac straight), 6 pit box aktif The Wing (`fast_lane_on_pit=0`), 4-channel split-RGBA baked grass/astroturf/gravel, arsitektur 2024 (Escapade, hotel, bridge), `74` tile `250m` (`max 67.8k` tris/tile), `768/384px` PNG, GTCM minimap, 17 elevated F1 TV cams + 4 scenic cams | 🧪 **Tes awal 2 lap OK** (Lap 1 pit stop, Lap 2 race & kamera/replay lumayan & aman) — belum final; **antre analisis video rekaman `Uji coba`, tes lanjutan beberapa lap, & revisi nanti** |

*(Arsip eksperimen: `Austin_COTA_Decol_v1.2.zip` dari Sketchfab — dijeda karena sumber non-AC.)*

### Antrean Mod Assetto Corsa di Folder `Circuit` (Siap Garap di Sesi Baru)

| File di Drive `Circuit` | Sirkuit | Ukuran | Prioritas / Catatan |
|---|---|---|---|
| `9115c0e7927e2a71574f2c2084c37615.7z.zip` | **Yas Marina Circuit** (`acu_yasmarina` — GP / Corkscrew / North) | `189.2 MB` | Sudah teridentifikasi, siap garap (terowongan pit exit perlu perhatian khusus) |
| `asw-autodromo-jose-carlos-pace-grande...` | **Interlagos (São Paulo)** | `395.1 MB` | Layout klasik F1/WEC, elevasi bagus |
| `asw-semanggi-interchange-street-circu...` | **Semanggi Interchange Street Circuit** | `324.5 MB` | Street circuit lokal Indonesia! |
| `asw-spa-francorchamps-endurance.zip` | **Spa-Francorchamps Endurance** | `545.5 MB` | Panjang 7 km, atur `STEP ~3.6 m` agar `< 65.535` tris |

---

## 6. Riset & Roadmap Upgrade Berikutnya (Temuan dari `Maps Pack 1`)

Hasil bedah arsip referensi **`Maps Pack 1.zip`** di Google Drive `Unduhan` (Spa, Bathurst, Road Atlanta + remake GT4 Le Mans/Nordschleife/Tsukuba) menghasilkan 3 peningkatan utama yang **100% bisa diterapkan** ke pipeline *clean-room* kita sebelum eksekusi:

### A. Mode Malam & Sunset Native (`Env0` + Skybox/Scenery, Tanpa Overlay Gelap)
- `Maps Pack 1` **tidak** memakai `[weather] darkness = 0.65` (overlay gelap rata), melainkan membuat file `.crs` terpisah per waktu (`Day`, `Sunset`, `Night`):
  - **Split `.crs`:** `scenery` ditaruh terpisah di `escenario.crs` (tekstur & lampu sorot/tribun *baked* malam), sementara `sky`, `environment`, `reflection_scenery`, `road`, dll. di `pista.crs` yang ringan (`~10–12 MB`).
  - **Slot 32 (`Env0`)** — diff `Road_Atlanta` hanya mengubah `~313–356 byte`:
    - **Day:** fog `(0.735, 0.800, 0.862)`, jarak `190.0 m`, densitas `0.66`.
    - **Night:** fog biru malam `(0.047, 0.061, 0.104)`, jarak `230.0 m`, densitas `0.60`, plus boost parameter di `0x4c` (`0.20 → 0.55`) & `0x58` (`0.00 → 1.25`).
    - **Sunset:** fog ungu-senja `(0.500, 0.270, 0.400)`, jarak `560.0 m`, densitas `0.80`, `0x58` (`0.00 → 0.80`).
  - **Slot 21 (`MDLS` skybox/backdrop), Slot 5 (reflection), & Slot 23:** diganti skybox malam/senja asli (bintang, bulan, matahari di horizon) sehingga refleksi mobil ikut realistis.
- **Implementasi kita (`build_sepang_v1_4.py` → `Night v1.1`):** 100% *clean-room* — `Env0` `0x1C00` dibangun dari spec `docs/formats/course.md` (`flags=0x8941`, *velvety midnight* fog `0.013/0.019/0.040`, asap ban/debu malam gelap `0.16/0.18/0.23`), sky dome malam berbintang + bulan + refleksi lampu stadion (`slot 21/23/24`), dan **313 lampu sorot stadion Sepang** di-*bake* kontras tinggi ke vertex color `COLOR_0` + emissive + corona halo dengan ukuran total hanya **`25.9 MB`** (`< 32 MB`, ~5.5× lebih kecil dari `Maps Pack 1`).

### B. Multi-Variant Procedural `REP4` Replay Camera (`slot 44`)
- `Maps Pack 1` membuat `REP4` prosedural unik per sirkuit (bukan copy dari `base = fisco`):
  - `variants = 3` (total `63` shot di Road Atlanta, `121` di Spa & Bathurst), tiap shot berjarak kelipatan `4 m` (`-0.1 m` gap).
  - Shot bergerak (heli/crane/dolly) memakai `eye_keys = 100` menyapu jalur trek (`~250–316 m`).
  - Shot statis TV memakai `eye_keys = 4`, `roll_keys = 4` (tilt halus), dan sebagian memakai **`DOF = 1.0`**.
- **Batas engine GT4R** (terverifikasi di `src/gt4r/race/replay_script.cpp`):
  - `variant_count()` **tidak di-hardcode** (otomatis dihitung dari `period() / lap_length`), jadi **bebas bikin `4`–`7` varian lap** (atau lebih).
  - Limit total `ReplayRecord` = **`4096` shot** per `REP4` (contoh 5–7 varian = ~100–140 shot / `~250–350 KB`, nol dampak FPS).
- **Implementasi kita (`rep4_cinematic.py` v2):** generator *reusable* **5 Varian Lap Sinematik** (`Lap 1` F1 Classic TV, `Lap 2` Aerial/Drone & Crane `eye_keys=100`, `Lap 3` GTWC Low-Kerb + `roll ±2.8°`, `Lap 4` WEC Telephoto `f/2.0` DOF Bokeh, `Lap 5` Apex Sniper & Chase Mix + `dissolve`) dengan **3D Möller-Trumbore `SceneRaycaster`** terhadap seluruh geometri solid trek (`740.078` tris atap/gedung/bukit/jembatan/pagar → **`0/104` shot terhalang**) + **Gaussian gimbal smoothing** (`max_dy = 0.168 m`, `max_kink = 0.198 m`, nol loncatan/ngegujlak) & terverifikasi 0 celah melintasi 7+ lap.

### C. Penonton / Crowd Ringan (`people*.kn5` & Billboard 2D)
- Di `Maps Pack 1`, trek terasa ramai (*"con focos y publico"*) karena mesh & tekstur penonton/kru dimasukkan ke `escenario.crs` (membuat file membengkak `132–143 MB`).
- **Implementasi kita (`build_sepang_v1_4.py`):** *strip* penonton 2D RGBA *alpha-tested* (`1024×256` PNG, shaded + bendera Malaysia & checkered) dipasang otomatis mengikuti baris bangku konkret ke-5 tribun Sepang (`4.983` strip = hanya `9.966` tris, nol drop FPS, ikut ter-bake lampu sorot di mode malam!).

### Checklist Antrean Eksperimen
- [x] Upgrade generator `REP4` v2 (**5 varian lap sinematik**, **3D Möller-Trumbore raycaster**, **Gaussian gimbal smoothing `max_dy=0.168m`**, `eye_keys=100`, `roll`, `DOF`) — diterapkan di **Sepang Day `v1.5`** & **Sepang Night `v1.1`** (`rep4_cinematic.py`).
- [x] Audit video tes **Sepang Day `v1.5`** (5 lap + wrap Lap 6, `06:28` di Drive `Uji coba`) — gimbal & 5-lap loop mulus, tetapi ditemukan 5 kategori bug kamera (pit wall `02:30`/`05:08`, catchfence/guardrail, gantry PETRONAS/Fly Emirates, tiang vertikal, crest rumput). Seluruh timestamp, akar masalah, & rancangan lengkap upgrade **`rep4_cinematic.py` v3** sudah dicatat permanen di [`REPLAY_CAMERA_MODDING.md`](REPLAY_CAMERA_MODDING.md).
- [x] Uji & poles profil **`Env0` + skybox Night native Velvety Midnight + 313-floodlight `COLOR_0` baking** (`25.9 MB < 32 MB`) — terverifikasi 60 FPS pada tes video `v1.0` & dipoles kontras malamnya di **Sepang Night `v1.1`**.
- [x] Uji **crowd/penonton 2D ringan** di ke-5 tribun utama Sepang (`9.966` tris) — terverifikasi ramai & 60 FPS di tes video Galaxy Z Fold 6 (**Day `v1.5`** & **Night `v1.1`**).
- [ ] **Blueprint tersimpan (`v3`):** Eksekusi upgrade **`rep4_cinematic.py` v3** (Strict `RNW4` wall-crossing ban, `n_checks=28` + 5-ray frustum bundle + `2.4 m` lens bubble, mid-ray terrain LOS, & tire-wall occluders) untuk Sepang Day `v1.6` / Night `v1.2` & adopsi ke sirkuit lain (lihat [`REPLAY_CAMERA_MODDING.md`](REPLAY_CAMERA_MODDING.md)).
- [ ] **Fokus aktif:** Buat preset `REP4` kustom baru dari video klip referensi nyata di **Sepang** (menunggu klip diunggah ke Google Drive).


