# Panduan Fork & Compile APK — `GT4 D-Spec 7` *(ex-`GT4 R-Spec Offline`)*

Catatan teknis pembuatan **fork Android side-by-side** (`GT4-SpecII-Revisited-Offline`), asal-usul modifikasi **AI `+20%` tire grip**, ekstensi **Custom HUD F1 2026**, rombakan UI **GT7 Dark Glass + bilingual EN/ID**, serta alur **compile & release signing APK otomatis via GitHub Actions** (`offline-android.yml`).

---

## 1. Latar Belakang & Identitas Fork

Fork ini awalnya dibuat untuk mengatasi **bonus cheat grip `+20%`** yang di-*hardcode* pada AI di mode Arcade GT4, sekaligus agar APK hasil modifikasi bisa terpasang **berdampingan (*side-by-side*)** tanpa menimpa maupun bentrok dengan **GT4 R-Spec** resmi di Galaxy Z Fold 6. Di commit `6741c90`, fork ini di-rebrand menjadi **`GT4 D-Spec 7`** (mengikuti tradisi penamaan *A-Spec / B-Spec / R-Spec* — **D** = Decol, **7** = gaya UI modern ala GT7) lengkap dengan *permanent release signing*.

| Komponen | Nilai |
|---|---|
| **Repo Fork** | `haikalmumtaz111-cyber/GT4-SpecII-Revisited-Offline` |
| **Package ID** | `org.gt4revisited.gt4r.specii.offline` *(side-by-side aman bareng `GT4 R-Spec` resmi)* |
| **Nama Launcher** | **GT4 D-Spec 7** |
| **ABI Target** | `arm64-v8a` (signed Release APK) |
| **Release Tag** | `offline-latest` (`GT4-D-Spec-7-arm64.apk`, GitHub Releases + Drive ID arsip `151ddfgXEDnzETrIukzhfe3j54KkxrSiL`) |
| **Backup Keystore (Drive Privat)** | `gt4-dspec7-release.jks` (`1Ka6-zEqQMMVBISiJ0cgKxFTYK80EsELe`) & `gt4-dspec7-signing-backup.txt` (`1iejkN_04IEi9Y2oFiEJZJAzfLKetQWfK`) |
| **Commit Engine Terbaru** | `a512729` |

---

## 2. Riwayat Commit Utama pada Fork

| Commit | Perubahan Utama |
|---|---|
| **`57ae933`** | **Awal mula fork:** menambahkan kontrol **`AI tire grip`** (default **`0% Fair`** untuk mematikan bonus `+20%` grip AI Arcade; bisa diatur `-20%` s/d `+15%` atau vanilla `+20%`) dan **`AI pace`** (`75%`–`110%`) di **Quick race** & **Settings → Disc & saves**, plus identitas *side-by-side* dan workflow `.github/workflows/offline-android.yml`. |
| **`1cebb4c`** | `f1_style` leaderboard (relative gap, badge ban, Fastest Lap ungu) & 3-sektor real-time (Opsi B). |
| **`43fdefe`** | Tower kaca 2-kolom F1 26, ikon ban Pirelli HD, `throttle_pct`, badge `S1/S2/S3` di minimap. |
| **`1ad523c`** | Fix urutan deklarasi `sector_dots` setelah `HudState::Dot`. |
| **`f1e830a`** | Dukungan **Custom HD PNG Font Atlas** (`font_<slot>.{png,txt}`) & auto-zoom minimap statis. |
| **`4330161`** | Fix pembacaan piksel `Tex1::Image::rgba` sebagai `u32` untuk `map_trim`. |
| **`f59f6ff`** | Telemetri visual F1 2026 (`ers_batt`, `ers_state` 6-state, `s_mode`, `s_mode_dist`, `overtake_dist`), **minimap pita trek berputar dinamis** (`dynamic = yes`), tab stopwatch Fastest Lap, dan fix dash kosong ASCII `0x7F` (`-'--.---` di Lap 1). |
| **`6741c90`** | **Upgrade penuh `GT4 D-Spec 7` (Paket 1 + 2 + 3):** ikon launcher baru (5 ukuran `mipmap-*`) + hero GT3 gelap embedded (`packaging/hero_gt7.png`), engine tema **`GT7 Dark Glass`** (`dspec_ui.h/.cpp` — toggleable ke `Classic GT4` di Settings), Top Header Bar persisten (jam lokal + badge jumlah mod aktif), Hub GT7 (*primary oval pills* + grid kartu *pavilion*), Quick Race dengan **grid kartu foto + minimap `GTCM` sirkuit** & **panel spek mobil (`PS/kg/drivetrain`) + status AI Grip/Pace**, Settings **tab pill horizontal**, switch bahasa **English ↔ Bahasa Indonesia** (di Settings & tombol cepat Hub), dan **permanent Release signing keystore** via GitHub Secrets. |
| **`2cfc492`** | **In-Game GT7 Dark UI Hooks & Minimalist Hub Overhaul:** dukungan latar PNG still 1080p di *Title Screen* (`menu_movies.h/.cpp` → `mpeg/main/start_game.png`), hook kontras otomatis *mod-aware* untuk menu asli GT4 (`menu_page_drawer.h` — label putih + pil gelap pada World Map, obsidian NoticeBase/DateUS, Title veil, Arcade white labels & quadrant boost), subjudul Title & badge menu **`D-Spec 7`**, serta perombakan penuh Hub menjadi **full-screen widescreen monokrom kaca gelap minimalis** + *6-tile dock* & laci melayang **`Tools & Utilities`** (anti *"AI slop"*). |
| **`60a2472`** | **In-Game GT7 Dark UI Polish (`v1.1`):** terangkan item menu *Title Screen* yang belum dipilih + `Version`, ubah label **`R-Spec Settings` → `D-Spec 7 Settings`** (`app_words.h` semua bahasa), putihkan judul tengah **`Mode Selection`** di Arcade (`GameRoot`), dan haluskan kotak frame `hidemovie0..3` di pemilihan sirkuit Arcade (`CourseRoot`). |
| **`67d11f2`** / **`e5d064e`** | **Native HD Menu UI Overhaul (`DspecMenuUi`):** merombak total 3 layar utama `ArcadeProject` langsung di C++ (`dspec_menu_ui.h/.cpp` + `screen_menu_viewer.cpp`) dengan aset HD embedded di APK (`gt4r_dspec_art`): **Main Menu (`TopRoot`)** berlatar 2 Porsche 911 GT3 RS sunset + list kaca bernomor `01`–`09` + live `DAY`/`CR:`, **Mode Arcade (`GameRoot`)** layout **Forza 5 kartu** (+ kartu vertikal kiri **`GARAGE`** dengan lompatan otomatis `Arcade ↔ GT Mode GarageRoot`), dan **Category Select (`CategoryRoot`)** 4 sayap trapesium frame chrome + lingkaran carbon-fiber tengah dengan jumlah sirkuit *live*. |
| **`85533cd`** | **Native HD Menu UI v2 (Zero AI Slop & Z Fold 6 Ultrawide Polish):** ganti background Mode Arcade ke **Porsche klasik bokeh** (`arcade_bg.png`), pisahkan **4 sayap chrome + lingkaran carbon ke PNG transparan** (`category_wings.png`) melayang di atas latar **sirkuit F1 Albert Park full-bleed** (`category_bg.png`, beres total bug kartu dobel di layar `22:9`), gabungkan logo **GT4 + `D-Spec 7` italic** (`gt4_logo.png`), hapus seluruh *AI slop* (kotak `M`, badge warna, garis accent, tanda `//`, tombol `< Kembali` dobel, garis poligon kaku), fix `04 REPLAYTHEATER` → `TEATER REPLAY` & deskripsi non-clipping, tambah *safe margin* D-Pad/L1/R1, serta rapikan judul & subjudul duplikat di Hub (`screen_hub.cpp`). |
| **`4288ab7`** | **Native HD Menu UI v3 (Asymmetric Main Menu Opsi B, Smooth Fade Transitions & Bug Fixes):** ubah **Main Menu (`TopRoot`)** menjadi layout asimetris kiri (*Opsi B*) dengan tinggi baris seragam (nol *accordion jump*), pil aktif putih-perak terang + chevron vektor bersih, strip deskripsi rata pas di bawah panel, dan logo GT4/`D-Spec 7` melayang di langit kanan tepat di atas Porsche 911 GT3 RS; tambahkan **transisi pudar hitam (*dip-to-black* ~105ms + *smooth reveal* ~215ms)** untuk seluruh perpindahan menu tanpa transisi bawaan (`TopRoot` ↔ `GameRoot` ↔ `CategoryRoot` ↔ `CourseRoot` / `Leaderboards`); perbaiki judul tengah `CategoryRoot` dengan membaca `ArcadeProject::GameRoot::current_game` (`SINGLE RACE` / `TIME TRIAL` / `2-PLAYER BATTLE` + EN/ID); arahkan keluar **`Online Battle`** balik langsung ke **`Arcade Mode`** tanpa kedip `TopRoot`; pertahankan fokus kartu terakhir Arcade; samakan prompt Back ke `{Triangle}` (+ dukung `Circle`); dan perlebar margin aman sentuh Z Fold 6 di semua layar. |
| **`41579fd`** | **Native HD Menu UI v4 (SDF Anti-Aliased Curves, Ide 3 CategoryRoot, GT7 CourseRoot + Real RNW4 `S1/S2/S3` Map & 5 Bug Fixes):** tambahkan renderer sudut melengkung **SDF 9-slice *anti-aliased*** (nol sudut bergerigi/pecah di seluruh layar); rebuild **`CategoryRoot`** ke **Ide 3 (list kaca kiri asimetris + backdrop *full-bleed* dinamis per kategori + kartu *Featured Category*, bebas total chrome AI slop)**; rombak penuh **`CourseRoot` (Pilih Sirkuit)** ke **gaya Gran Turismo 7 Hero** (*background* foto asli tiap sirkuit *full-bleed* `22:9` nol *mirror*, logo resmi sirkuit, strip spek `LENGTH`/`ELEVATION`/`BEST A-SPEC`, pill interaktif **`NORMAL / REVERSE`**, **peta vektor 3-sektor real-time `S1` merah / `S2` cyan / `S3` emas + badge & titik Start/Finish dari `RNW4`**, serta carousel 5 kartu bawah); plus 5 perbaikan bug `Aplikasi2.mp4` (`GarageHop` aman untuk garasi kosong `0 cars` & selalu balik ke Arcade, deskripsi Main Menu *auto-wrap* tanpa `...`, geser panel kiri Main Menu bebas D-Pad, transisi *fade* tahan hitam sampai halaman berganti agar nol *double-flash* + *fade-in* balik dari Leaderboards/Saves/Hub, dan konsistensi fokus kartu `GameRoot`). |
| **`4a368d6`** | **Universal Real-Time FPV Cinema Drone Replay Camera (Hybrid Stage 2):** porting penuh resep terverifikasi `v3.0` (`referensisepang.mp4` / `sepangdrone3`) ke engine C++ (`fpv_drone_camera.h/.cpp` + `screen_race.cpp`) sehingga bekerja **real-time di seluruh sirkuit GT4** (vanilla & mod 3D) tanpa perlu file `.crs` khusus. Dilengkapi *outside-of-corner drift*, jarak nyaman `7.6–14.5 m`, roll halus `≤ ±11.5°`, *car-relative smoothing* nol lag di `360+ km/h`, *live ground clearance* (`road().height_at()`), dan *3D occluder pull-in* untuk terowongan/tembok sempit. Kontrol di Replay TV view: **`R1`** siklus `Cinema → Low Rolling → 360 Orbit → Track TV` (banner status EN/ID), **`L1`** balik instan ke Track TV, **`△`** zoom in, **`↑/↓`** ganti mobil. |
| **`34e0694`** / **`bd63ba8`** | **Native HD Menu UI v5 (Fondasi 12 Layar Bab A & B + 5 Fix UI v4):** kerangka awal 8 layar GT4 tambahan di `dspec_menu_ui_v5.cpp`, `screen_menu_viewer.cpp`, & `screen_race.cpp` (`MakerRoot`, `CarRoot`, `SettingPopup`, `QuickGrid`, `OptionRoot`, `ReplayTheaterRoot`, `LobbyRoot`, `HomeRoot`) + 5 perbaikan bug UI v4. |
| **`efca775`** | **UI v5 Tahap 1:** pembersihan aset anti-AI-slop, tipografi HiDPI Barlow, sistem `TouchSafeZone`, dan **`ConfirmDialog` native global**. |
| **`f1d04a9`** | **`MakerRoot` Brand Central Overhaul:** peta dunia dark flat, atlas bendera bulat & mini 4× SS (`brand_central_icons.png`), data negara & jumlah mobil dari VM `ArcadeProject::MakerData`/`CarData`, kartu fokus *corner-bracket glowing*. |
| **`c6b0aab`** / **`c00fc47`** / **`76e8f07`** | **`CarRoot` AC EVO Paddock 3D Overhaul:** garasi paddock HD, telemetri dyno real dari `db::car_parts`, refleksi lantai 3D real-time (`set_paddock_reflection`), paralaks latar sinkron `yaw`, dan **true 3D `y=0` spinning turntable** 72-segmen + bayangan kontak AO langsung dari matriks kamera GT4. |
| **`7971f8f`** | **`CarRoot` 5-Point Polish & `SettingPopup` Fix/Redesign:** badge motorsport `GT4 D-SPEC 7` 4× SS, header kaca transparan, warna asli `SpecDb` (`CAR_VARIATION_*`/`VARIATION*`), plus **fix input `OptionMenu`/`SliderBar`** di `SettingPopup` (`cycle_popup_widget`) & modal *frosted glass*. |
| **`25e952b`** | **Dokumentasi Fork:** menambah `docs/DSPEC7_PROGRESS.md`, `docs/DSPEC7_ARCHITECTURE.md`, dan ringkasan fork di `README.md`. |
| **`7d5fea2`** / **`a6836a9`** | **`QuickGrid` F1 Broadcast Overhaul & Tire Badge Fix:** banner miring `GT4 D-SPEC 7` + bendera sirkuit, tabel HiDPI Barlow + `HP`/`KG` asli `SpecDb`, *corner slash* `01..06`, cincin ban F1 smooth 32-segmen, dukungan UTF-8 Latin-1 (`NÜRBURGRING`), dan perbaikan warna ban Hard/Super Hard (`RSH`/`RH`) ke **Putih Pirelli F1**. |
| **`89f87a0`** | **`QuickTunePopup` F1 Pit Wall Overhaul (Opsi 2):** banner miring `GT4 D-SPEC 7`, slider *zero-center* interaktif Power/Weight/Top Speed + Driving Aids/Transmission, Live Telemetry delta `HP`/`KG`/`KG:HP`, Tire Strategy + skematik sasis 4-roda live, dan dock *crimson glass*. |
| **`cb6429e`** / **`0e3d71d`** / **`f44f311`** | **`OptionRoot` Opsi 2 F1 Pit Wall 3-Column + Progress Log (`11/14`):** rombak `OptionRoot` (`GAME OPTIONS // SYSTEM`) menjadi 3 kolom (`CATEGORIES` \| `SETTINGS` \| `MODULE DETAIL`) dengan **smooth auto-scroll + touch drag + `SDL_SetRenderClipRect`**, **16 ikon sistem 4× SS** (Row 3 `brand_central_icons.png`), deskripsi EN/ID, dock *crimson glass*, dan sinkronisasi progres multi-aspek (`docs/DSPEC7_PROGRESS.md`). |
| **`f4180f5`** / **`a512729`** | **`D-Spec 7 Settings` (`SettingsScreen`) Opsi 2 GT7 Dark Glass Split-Deck (✅ Terverifikasi di HP):** rombak penuh `screen_settings.cpp` ke full-widescreen 22:9 (`follows_aspect`) dengan **true translucent frosted glass** di atas garasi paddock gelap, lockup 4× SS baru `gt4_dspec_settings_badge.png`, pill interaktif `EN / ID` & `N MOD`, rail tab horizontal `[L1]..[R1]` bergaris merah, list kartu kaca smooth-scroll + soft edge fade + slider thumb merah, `INSPEKTOR KONTEKS` 100% Bahasa Indonesia (`settings_help.cpp`, 110 entri) + 4 kartu profil live 2×2 per tab, dan dock footer dengan ikon PS *outlined ring* 4× SS (Row 4 `brand_central_icons.png`). |

### File Kunci yang Diubah pada Fork
- **Identitas & Aset:** `android/app/build.gradle`, `android/app/src/main/res/mipmap-*/ic_launcher.png`, `android/app/src/*/res/values/strings.xml`, `packaging/icon.png`, `packaging/hero_gt7.png`, `packaging/dspec_ui/*.png` (aset HD embedded via `gt4r_dspec_art`), `CMakeLists.txt`, `src/gt4r/app/app_identity.h`
- **Tema GT7 Dark Glass, Native HD Menu UI v5, In-Game UI Hooks & Bahasa EN/ID:** `src/gt4r/app/dspec_ui.h`, `src/gt4r/app/dspec_ui.cpp`, `src/gt4r/app/dspec_menu_ui.h`, `src/gt4r/app/dspec_menu_ui.cpp`, `src/gt4r/app/dspec_menu_ui_v5.cpp`, `src/gt4r/app/menu_movies.h`, `src/gt4r/app/menu_movies.cpp`, `src/gt4r/app/menu_page_drawer.h`, `src/gt4r/menu/title_page.cpp`, `src/gt4r/app/screen_menu_viewer.cpp`, `src/gt4r/app/rspec_face.cpp`, `src/gt4r/app/page.cpp`, `src/gt4r/app/screen_hub.cpp`, `src/gt4r/app/screen_quick_race.cpp`, `src/gt4r/app/screen_settings.cpp`, `src/gt4r/app/settings_help.cpp`
- **AI Balance, Telemetri HUD F1, Pre-Race UI v5 & Universal FPV Cinema Drone Camera:** `src/gt4r/app/offline_ai.h`, `src/gt4r/app/race_world.cpp`, `src/gt4r/app/race_hud.cpp`, `src/gt4r/race/mod_hud.cpp`, `src/gt4r/race/fpv_drone_camera.h`, `src/gt4r/race/fpv_drone_camera.cpp`, `src/gt4r/app/screen_race.cpp`, `tests/test_fpv_drone_camera.cpp`
- **CI/CD Android APK:** `.github/workflows/offline-android.yml`

---

## 3. Alur Compile & Signing APK di GitHub Actions (`offline-android.yml`)

Setiap kali ada `push` ke branch `main` (atau dijalankan manual lewat **`workflow_dispatch`** di tab **Actions**), GitHub Actions otomatis membangun **Release APK bertanda tangan permanen (`arm64-v8a`)**:

1. **Runner & Cache:** `ubuntu-24.04` dengan **Java 21 (Zulu)**, cache **Gradle** (`gradle-offline-*`), dan cache **ccache** (`1G`, `ccache-offline-arm64-*`) (~3–4 menit build).
2. **Checkout rekursif:** `actions/checkout@v4` dengan `submodules: recursive`.
3. **Install Toolchain Native:** **Android NDK `27.0.12077973`**, **CMake `3.22.1`**, dan **SDL3** (`android/fetch-sdl.sh`).
4. **Build Signed Release Gradle:**
   - Mendekode secret `GT4R_KEYSTORE_B64` ke file sementara `${RUNNER_TEMP}/gt4-dspec7-release.jks`, lalu menjalankan:
   ```
   ./gradlew --no-daemon assembleRelease -PcompilerLauncher=ccache -Pabis=arm64-v8a
   ```
   - File sementara langsung dihapus setelah Gradle selesai.
5. **Verifikasi Otomatis (`apksigner` & `aapt2`):**
   - Memverifikasi tanda tangan dengan `apksigner verify --verbose --print-certs`.
   - Memastikan **`package: name='org.gt4revisited.gt4r.specii.offline'`** dan **`application-label:'GT4 D-Spec 7'`**.
   - Menyalin ke **`GT4-D-Spec-7-arm64.apk`** dan mencetak ukuran serta `sha256sum`.
6. **Publikasi:**
   - Upload sebagai GitHub Actions **Artifact** (`GT4-D-Spec-7-arm64`, retensi `30 hari`).
   - Memperbarui (*clobber*) **GitHub Release** tag **`offline-latest`**.

---

## 4. Catatan *Permanent Release Signing Keystore*

- **Status:** ✅ **Aktif sejak commit `6741c90`!** Keystore 4096-bit RSA PKCS12 (`gt4-dspec7-release.jks`, berlaku 100 tahun) tersimpan aman di **GitHub Actions Secrets** (`GT4R_KEYSTORE_B64`, `GT4R_KEYSTORE_PASSWORD`, `GT4R_KEY_ALIAS`, `GT4R_KEY_PASSWORD`) dan tidak pernah di-commit ke Git.
- **Transisi 1× dari build lama:** saat pertama kali pindah dari `GT4 R-Spec Offline` (debug lama) ke **`GT4 D-Spec 7`** (signed release), lakukan **uninstall sekali saja** pada versi Offline lama.
- **Update seterusnya:** semua build **`GT4 D-Spec 7`** berikutnya memakai kunci yang sama persis, sehingga di HP tinggal langsung tap **Update / timpa** tanpa perlu uninstall lagi!

---

## 5. Cara Edit & Trigger Build Ulang

1. Ubah kode di repo `haikalmumtaz111-cyber/GT4-SpecII-Revisited-Offline` (branch `main`).
2. `git commit` dan `git push origin main` — workflow **`Build Offline Android APK`** berjalan otomatis.
3. Setelah hijau, unduh **`GT4-D-Spec-7-arm64.apk`** dari **Releases (`offline-latest`)** atau Google Drive folder **`Project Mod GT4 R by Decol`**.

---

## 6. Backlog Fork Berikutnya

- [x] **Fixed signing keystore** di GitHub Actions Secrets agar update APK bisa langsung ditimpa tanpa uninstall.
- [x] **UI GT7 Dark Glass** (Logo/Hero baru, Top Bar, Hub Pavilion, Quick Race course cards + car/AI sidebar, Settings pill tabs).
- [x] **In-Game GT7 Dark Edition UI & Minimalist Hub Overhaul** (`GT7_Dark_UI_Decol_v1.0.zip` + APK `60a2472`).
- [x] **Native HD Menu UI v2–v4 (`85533cd` → `41579fd`):** Main Menu Opsi B, Mode Arcade Forza 5 kartu, Category Select Ide 3, CourseRoot GT7 + peta vektor `S1/S2/S3`, sudut SDF *anti-aliased*, dan transisi fade.
- [x] **Universal Real-Time FPV Cinema Drone Replay Camera (`4a368d6`):** kamera FPV drone *real-time* di seluruh sirkuit GT4 (`R1` siklus mode, `L1` balik Track TV).
- [x] **Native HD Menu UI v5 — 11 / 14 halaman selesai & terverifikasi di HP (`34e0694` → `0e3d71d`, doc `f44f311`):** Bab A **9/9** (`TopRoot`, `GameRoot`, `CategoryRoot`, `CourseRoot`, `MakerRoot`, `CarRoot` true 3D turntable + refleksi lantai, `SettingPopup` fix input + frosted glass, `QuickGrid` F1 Broadcast + Pirelli White Hard, `QuickTunePopup` F1 Pit Wall Opsi 2) + Bab B **2/5** (`ConfirmDialog` global & `OptionRoot` Opsi 2 F1 Pit Wall 3-kolom).
- [x] **`D-Spec 7 Settings` (`SettingsScreen`) Opsi 2 GT7 Dark Glass Split-Deck (`f4180f5` → `a512729`):** full-widescreen *true translucent frosted glass*, `INSPEKTOR KONTEKS` 100% Bahasa Indonesia + 4 kartu profil live 2×2 — terverifikasi di HP.
- [x] **Lokalisasi Bahasa Indonesia ↔ English** untuk seluruh menu `GT4 D-Spec 7` (default English, tersimpan di `config.ini [dspec]`).
- [ ] **Rombak layar menu aplikasi `GT4 D-Spec 7` (`Hub` / lainnya) & sisa Bab B UI v5:** `ReplayTheaterRoot`, `LobbyRoot`, dan `HomeRoot` (satu per satu dari screenshot HP + preview), lalu kunci rilis permanen **`v1.0`** terpisah dari `offline-latest`.
- [ ] **Polish engine untuk HUD `v2.3`** (proporsi font tidak gepeng di layar lebar, alignment vertikal banner `OVERTAKE`/`S MODE`, dan dukungan indikator keausan ban kustom).
- [ ] **Opsional:** sinkronisasi perubahan dari repo upstream GT4 SpecII Revisited saat ada rilis besar baru.
