# Panduan & Catatan Custom HUD Mod — GT4 SpecII Revisited / `GT4 R-Spec Offline`

Dokumentasi lengkap arsitektur, ekstensi engine C++, struktur file `.zip`, riwayat versi, dan *backlog* untuk **Custom HUD Mod Series (`Project Mod GT4 R by Decol`)** di Android Vulkan (**Samsung Galaxy Z Fold 6**, 60 FPS).

---

## 1. Gambaran Sistem & Persyaratan

GT4 R-Spec mendukung **Custom Mod HUDs** berbasis deklaratif (`huds/<nama>/hud.ini`) yang dipilih di **`Settings → Display → Race display`**.

Untuk fitur modern bergaya **F1 2026** (font HD kustom, leaderboard 2-kolom dengan logo ban & Fastest Lap ungu + tab stopwatch, 3-sektor real-time, simulasi baterai ERS 6-state, banner jarak `OVERTAKE` / `S MODE`, dan minimap pita trek berputar dinamis), digunakan fork Android side-by-side:

- **Repo fork:** `haikalmumtaz111-cyber/GT4-SpecII-Revisited-Offline`
- **Package ID:** `org.gt4revisited.gt4r.specii.offline` *(label **GT4 R-Spec Offline**, terpasang berdampingan tanpa bentrok dengan GT4 R-Spec resmi)*
- **Commit engine terbaru:** `f59f6ff` *(Build GitHub Actions `offline-latest`, `GT4-R-Spec-Offline-arm64.apk`, Drive ID `1AEMi8aPFq1BXaUyznDLvrgNwMxgy10Rb`)*

> **Catatan Instalasi APK:** Build CI saat ini memakai *debug keystore* baru setiap kali compile di GitHub Actions, sehingga update APK `GT4 R-Spec Offline` perlu **uninstall versi Offline lama terlebih dahulu** sebelum menginstal APK baru. Detail lengkap alur fork, AI grip `+20%`, compile `offline-android.yml`, dan rencana *fixed signing keystore* ada di [`FORK_AND_BUILD.md`](FORK_AND_BUILD.md).

---

## 2. Ekstensi Engine HUD (`GT4-SpecII-Revisited-Offline`)

File utama yang dimodifikasi pada commit `f59f6ff` (dan sebelumnya `4330161`):
- `src/gt4r/app/offline_ai.h` — `SectorTracker`, `team_color_rgb()`, dan `F1Telemetry`
- `src/gt4r/race/mod_hud.h` & `mod_hud.cpp` — token `hud.ini`, `when`, `{word}`, dan properti `f1_style`, `sectors`, `dynamic`
- `src/gt4r/app/race_hud.h` & `race_hud.cpp` — loader font HD atlas, ASCII `0x7F` dash fix, `mod_leaderboard`, dan `draw_dynamic_map`
- `src/gt4r/app/screen_race.cpp` — inisialisasi pita trek (`track_ribbon_`), pembaruan `f1_telemetry_`, dan `car_colors`

### A. Telemetri Real-Time Baru (`HudValue` & `HudWord`)

| Nama di `hud.ini` | Tipe | Sumber / Arti |
|---|---|---|
| `s1_state`, `s2_state`, `s3_state` | `when` / value | Status sektor `0` (kosong), `1` (kuning), `2` (hijau PB), `3` (ungu *overall best*) |
| `fastest_lap` | `when` / value | `1` jika pemain memegang lap tercepat keseluruhan balapan |
| `tire_kind` | `when` / value | Jenis ban depan GT4 (`0..12`, `-1` tidak diketahui) |
| `ers_batt` | value (`0..1`) | Level baterai ERS simulasi visual F1 2026 (`0%..100%`) |
| `ers_state` | `when` / value | `0` `DEPLOYING`, `1` `HARVESTING`, `2` `BOOST ACTIVE`, `3` `OVERTAKE MODE`, `4` `OVERTAKE BOOST`, `5` `BATTERY DEPLETED` |
| `s_mode` | `when` / value | `1` saat berada di zona trek lurus `S MODE` yang terdeteksi otomatis (`brake < 0.12 && speed >= 120 km/h`) |
| `s_mode_dist` | `when` / value | Jarak ke zona `S MODE` berikutnya (`1..250 m`, `-1` disembunyikan) |
| `overtake_dist` | `when` / value | Jarak ke mobil di depan saat mendekati zona overtake (`8..250 m`, `-1` disembunyikan) |
| `{s1_time}`, `{s2_time}`, `{s3_time}` | `{word}` | Timer sektor format F1 (`28.412` atau `1:02.310`) |
| `{throttle_pct}` | `{word}` | Persentase bukaan gas (`0..100`) |
| `{ers_pct}` | `{word}` | Persentase baterai ERS (`0..100`) |
| `{s_mode_m}` | `{word}` | Label hitung mundur aktif aero (contoh: `206M S MODE`) |
| `{overtake_m}` | `{word}` | Label hitung mundur overtake (contoh: `OVERTAKE 160M`) |

### B. Fitur Render & Visual Baru
1. **Custom HD PNG Font Atlas (`font_<slot>.png` + `font_<slot>.txt`):**
   - Slot yang didukung: `text`, `times`, `digits`, `big_digits`, `title`.
   - Font `v2.2`: **4× supersampled** `Jura-Bold` (`text`, `times`) dan `SpaceGrotesk-Bold` (`digits`, `big_digits`) dengan angka *tabular*.
   - **Fix Lap-1 Blank Dash (`0x7F`):** `format_lap_time(-1)` milik GT4 memakai karakter ASCII `127` (`\x7F`). `mod_glyph()` memetakan `127` ke `-` sehingga Lap 1 tampil rapi `-'--.---` (bukan `' . `).
2. **Leaderboard F1 (`f1_style = yes`):**
   - Panel 2-kolom transparan bertingkat + garis aksen warna tim/pabrikan (`team_color_rgb()`).
   - Ikon ban bulat Pirelli HD otomatis (`tire_s.png`, `tire_m.png`, `tire_h.png`, `tire_i.png`, `tire_w.png`).
   - Gap relatif terhadap pemain (`-` di depan / `+` di belakang).
   - **Baris penuh ungu + tab stopwatch putih (`fl_stopwatch.png`)** di sisi kanan untuk pemegang Fastest Lap (pemain maupun AI).
3. **Minimap Pita Trek Berputar Dinamis (`dynamic = yes` pada `[map]`):**
   - *Heading-up* rotating ribbon (`SDL_RenderGeometry`) dengan *exponential moving average* (EMA `0.16`) agar rotasi halus.
   - Menggunakan koordinat XZ *right-handed*: unit kanan `(-fz, fx)`, titik pemain `62%` dari atas kotak agar lintasan di depan terlihat jauh lebih panjang.
   - 3 lapis pita GPU: aspal gelap transparan + rel putih paralel + **garis neon-pink `S MODE` paralel dengan T-cap** pada lurusan yang terdeteksi otomatis dari *checkpoints* semua sirkuit.
   - *Oval radial edge fade-out* halus, titik rival berwarna tim (`map_dot.png`), panah merah pemain (`map_player.png`), dan badge `S1 / S2 / S3` yang mengalir mengikuti trek.

---

## 3. Struktur Folder `.zip` Mod HUD

Skrip pembuat aset, validator (`0 warnings`), preview `1280×720`, dan packager disimpan di [`hud-tools/build_f1_hud_v2_2.py`](hud-tools/build_f1_hud_v2_2.py). *(Aset biner `.png`/`.zip` tidak di-commit ke Git dan disimpan di Google Drive folder `Project Mod GT4 R by Decol`.)*

```text
F1_TV_Broadcast_HUD_Decol/
├── mod.ini                        # Metadata bilingual [ID]/[EN], author Decol (decolgenz, Indonesia)
└── huds/
    └── f1-tv-broadcast/
        ├── hud.ini                # Layout deklaratif (73 parts, 0 warnings)
        ├── font_text.{png,txt}    # Atlas HD Jura-Bold
        ├── font_times.{png,txt}   # Atlas HD Jura-Bold tabular + mapping ASCII 127 -> '-'
        ├── font_digits.{png,txt}  # Atlas HD SpaceGrotesk-Bold
        ├── font_big_digits.{png,txt}
        ├── f1_header_glass.png    # Header resmi F1® RACE
        ├── f1_timing_glass.png    # Kartu timing garis biru elektrik F1 26
        ├── f1_twinpod_base.png    # Base Twin-Pod bersih (sirip S MODE mati / 0% alpha)
        ├── pod_smode_glow.png     # Sirip neon-pink S MODE aktif
        ├── pod_left_{cyan,yellow}.png
        ├── pod_{ovtk,smode}_banner.png
        ├── pod_{deploying,harvesting,boost_active,overtake_mode,overtake_boost,batt_depleted}.png
        ├── fl_stopwatch.png       # Tab ungu Fastest Lap + ikon stopwatch putih
        ├── tire_{s,m,h,i,w}.png   # Ikon ban bulat Pirelli HD
        ├── sec_{yellow,green,purple}.png
        └── map_{dot,player,s1,s2,s3}.png
```

---

## 4. Riwayat Versi — `F1 TV Broadcast HUD by Decol`

| Versi | Drive ID | Perubahan Utama | Status |
|---|---|---|---|
| `v1.0` | `1ALVCnGHs6u3qHOR-oIXtd38KSU8PvYXl` | Prototipe awal ala F1 TV (halo onboard, leaderboard 10 baris) | Arsip |
| `v1.1` | `1aVL-5ibV3DoePh5ZLkl_I2edXHbzmKTK` | Opsi A: leaderboard 5 pembalap (pemain di tengah), ban, tabel 3 sektor, kapsul putih, tanpa map | Arsip |
| `v1.2` | `1-A2zlL8ESouFn2DOlKbK3Bmq8-dPgXYe` | Opsi B: logika warna sektor real-time & perbaikan gap | Arsip |
| `v2.0` | `1tgw3zKRyeKjw9QedzyywZA50PFBEfpLv` | Rombak aset HD dari referensi F1 26 + minimap di bawah tower (lolos tes Suzuka 54–60 FPS) | Arsip |
| `v2.1` | `1e_5-I7-XmTnTnBVFEi4TmXaFKjgng0z1` | Custom 4× HD PNG font atlases (`Jura-Bold` & `SpaceGrotesk-Bold`), auto-zoom minimap `178×128`, Twin-Pod `S MODE` utuh tanpa terpotong | Arsip |
| **`v2.2`** | **`127yrnbJ9uyREm1anO_hBU0BFOLW1YHAv`** | **Opsi 1 ERS `BATT 0–100%` 6-state live, sirip `S MODE` mati/nyala dinamis, banner `OVERTAKE XXXM` & `XXXM S MODE`, minimap pita trek berputar dinamis (`dynamic = yes`), header `F1® RACE` HD baru dengan `LAP` presisi di tengah, baris penuh ungu Fastest Lap + tab stopwatch putih, kartu timing kanan atas bersih tanpa Fuel, fix dash Lap 1 `-'--.---`** | **✅ Lolos tes Spa-Francorchamps** (`30-12-2026_16-48-33_2.mp4`, 1m55s @ 120 fps) |

---

## 5. Hasil Uji Coba `v2.2` (Spa-Francorchamps) & Backlog `v2.3`

### Yang Sudah Terverifikasi di Video Spa (`30-12-2026_16-48-33_2.mp4`)
- ✅ Minimap berputar dinamis presisi di hairpin Rivage & Bus Stop chicane, jalur pink `S MODE` + T-cap muncul di Kemmel Straight & trek lurus S/F, aman dari tombol stir sentuh kiri.
- ✅ Semua 6 state ERS (`DEPLOYING`, `HARVESTING`, `BOOST ACTIVE`, `OVERTAKE MODE`, `OVERTAKE BOOST`, `BATTERY DEPLETED 0%`) berganti natural sepanjang lap.
- ✅ Banner `OVERTAKE XXXM` & `XXXM S MODE` muncul bersamaan saat mendekati lawan & trek lurus; sirip `S MODE` mati bersih di tikungan dan menyala di trek lurus.
- ✅ Header `LAP 2 / 2` presisi di tengah, baris penuh ungu Fastest Lap + tab stopwatch putih tampil rapi.
- ✅ Kartu timing kanan atas bersih tanpa `FUEL` duplikat, indikator sektor `S1` ungu / `S2` kuning akurat.
- *(Catatan terpisah dari tes Spa)*: adegan pit stop yang terlewati saat uji coba di Spa bukan bug HUD (akan dicek terpisah bersama catatan sirkuit).

### Backlog Revisi Berikutnya (`v2.3` & Seri Baru)
- [ ] **Tipografi `v2.3` (Prioritas):** hilangkan `stretch_x` yang bikin teks agak gepeng/pipih di layar lebar (`1280×520` Z Fold 6), pakai proporsi lebih tinggi & bobot lebih tebal supaya tetap tajam di rekaman dan dari jauh.
- [ ] **Alignment vertikal banner & strip ERS:** naikkan posisi teks di dalam `OVERTAKE XXXM` / `XXXM S MODE` ~2 px ke tengah kapsul dan perbesar sedikit font pada strip status ERS.
- [ ] **Indikator keausan ban kustom ala F1** di kanan atas (menunggu referensi desain pilihan user).
- [ ] **Opsi 2 Fuel-pod** (cadangan alternatif bila suatu saat ingin mengganti pod kiri `BATT %` ke `FUEL %`).
- [ ] **Fixed signing keystore di GitHub Actions** agar update APK `GT4 R-Spec Offline` selanjutnya bisa langsung ditimpa (*Update*) tanpa uninstall.
- [ ] **Lokalisasi Bahasa Indonesia** untuk seluruh menu `GT4 R-Spec` (toggle `Indonesia / English`).
- [ ] **HUD Seri Berikutnya:** `GT3 ACC HUD by Decol` dan `WEC Endurance HUD by Decol`.
