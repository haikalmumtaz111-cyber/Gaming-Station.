# GT7 Dark Edition In-Game UI Mod & Hub Overhaul (`GT4 D-Spec 7`)

Dokumentasi teknis modifikasi **menu asli di dalam game Gran Turismo 4 Spec II v1.10** (*Title Screen*, *Gran Turismo Mode World Map*, *Arcade Mode*, *Garasi*, *Header*, & *Kursor*) menjadi gaya **GT7 Dark Edition**, sekaligus perombakan penuh layar **Hub `[SELECT] GT4 D-Spec 7`** agar *full-screen widescreen*, monokrom kaca gelap minimalis, dan bebas kesan *"AI slop"*.

---

## 1. File Rilis & Lokasi Unduh

| Komponen | Nama File | Ukuran | Google Drive ID (`Project Mod GT4 R by Decol`) | Keterangan |
|---|---|---|---|---|
| **APK Fork (Signed Release)** | `GT4-D-Spec-7-arm64.apk` | `arm64-v8a` | GitHub Releases `offline-latest` *(arsip Drive v1.0: `151ddfgXEDnzETrIukzhfe3j54KkxrSiL`)* | Commit `a512729` (`offline-latest`), memuat **Native HD Menu UI v5** (**11/14 halaman game** + **`D-Spec 7 Settings` Opsi 2 GT7 Dark Glass Split-Deck** terverifikasi di HP) & **Universal FPV Cinema Drone Camera** embedded permanen; langsung timpa/update tanpa uninstall |
| **Mod Tekstur In-Game UI** | `GT7_Dark_UI_Decol_v1.0.zip` | `10.1 MiB` | `1Em8tT91h1NL4-JJ6q8N3W10AQy7wMof_` | 45 tekstur HD (`textures/*-<16hex>.png`) + latar Title 1080p (`files/mpeg/main/start_game.png`) + `mod.ini` *(untuk World Map 2880×2160, Garasi, & kursor GT7)* |
| **Skrip Builder Python** | [`tools/build_gt7_dark_ui_mod.py`](tools/build_gt7_dark_ui_mod.py) | `29 KB` | *(Tersimpan di repo ini)* | Mempaketkan aset ke format *native texture pack* GT4R (canvas full `fw×fh × scale` + 4px *edge-clamp*) |

> **Catatan Hak Cipta:** Aset tekstur hasil ekstraksi/modifikasi dan `.zip` mod tidak disimpan di Git `Gaming-Station.`; hanya kode skrip builder dan dokumentasi yang ada di repo ini. Aset HD kustom untuk Native Menu UI (`packaging/dspec_ui/`) tersemat langsung di APK `GT4-SpecII-Revisited-Offline`.

---

## 2. Apa Saja yang Berubah di Dalam Game?

### A. Native HD Menu UI v5 — Embedded Permanen di APK (`34e0694` → `a512729`, `dspec_menu_ui.h/.cpp`, `dspec_menu_ui_v5.cpp`, `screen_settings.cpp`)
Mulai commit `67d11f2` → `85533cd` → `4288ab7` → `41579fd` → `bd63ba8` → `0e3d71d` → **`a512729`**, **11 / 14 halaman menu utama & pendukung GT4** ditambah **`D-Spec 7 Settings` (`SettingsScreen`)** sudah selesai & terverifikasi di HP Android secara **native HD full-widescreen** dengan **sudut lengkung *anti-aliased* SDF 9-slice mulus**, tipografi HiDPI Barlow (UTF-8 Latin-1), **14 aset PNG 4× supersampled embedded** (`packaging/dspec_ui/`), **touch safe-zone engine**, transisi *fade-to-black* anti-kedip, audio asli GT4, dan switch bahasa **EN / ID** penuh:

#### Bab A — Alur Balapan Utama (9 / 9 Selesai & Terverifikasi ✅)
1. **Main Menu (`TopRoot` — Opsi B Asimetris Kiri, ✅):** latar Porsche 911 GT3 RS sunset, panel kaca kiri aman dari D-Pad, pil putih-perak aktif mulus, deskripsi *auto-wrap*, dan logo **GT4 + `D-Spec 7` italic**.
2. **Arcade / Mode Selection (`GameRoot` — Forza 5 Kartu, ✅):** latar Porsche klasik bokeh, 5 kartu aman dari D-Pad & `△ ○ × □`, lompatan **`GARAGE`** & **`ONLINE BATTLE`** aman balik ke `Arcade Mode`.
3. **Category Select (`CategoryRoot` — Ide 3 Asimetris, ✅):** panel kategori kaca kiri + backdrop *full-bleed* ganti per kategori + kartu *Featured Category* kanan atas, judul mode dinamis akurat.
4. **Pilih Sirkuit (`CourseRoot` — GT7 Hero + Peta Sektor `S1/S2/S3`, ✅):** foto *full-bleed* asli tiap sirkuit nol *mirror*, logo resmi bersih, nama sirkuit resmi tanpa `_`, panjang lintasan seragam, pill **`NORMAL / REVERSE`**, **peta vektor `RNW4` 3 sektor (`S1/S2/S3`)**, dan carousel 5 kartu bawah.
5. **Pilih Pabrikan / Dealer (`MakerRoot` — GT7 Brand Central, ✅ `f1d04a9`):** peta dunia flat dark, atlas bendera bulat & mini **4× SS** (`brand_central_icons.png`), data negara & jumlah mobil langsung dari VM `ArcadeProject::MakerData`/`CarData`, dan kartu fokus *corner-bracket glowing*.
6. **Showroom Pilih Mobil & Warna (`CarRoot` — AC EVO Paddock 3D, ✅ `c6b0aab` → `7971f8f`):** **true 3D `y=0` spinning turntable** 72-segmen + cincin LED + bayangan kontak AO langsung dari matriks kamera GT4 + **refleksi lantai 3D real-time**, paralaks latar sinkron `yaw`, kurva dyno & warna cat asli **`SpecDb`** (`CAR_VARIATION_*`/`VARIATION*` + filter hidden-paint), badge motorsport **`GT4 D-SPEC 7`** 4× SS, dan header kaca transparan.
7. **Popup `Driving Options` (`SettingPopup` — Frosted Glass Modal, ✅ `7971f8f`):** modal kaca gelap *frosted* melayang di atas showroom 3D bersih, **fix input `OptionMenu`/`SliderBar`** (Kiri/Kanan/`X`/Tap via `cycle_popup_widget`), dan ikon opsi 4× SS.
8. **Pre-Race / Starting Grid (`QuickGrid` — F1 Broadcast Grid, ✅ `7d5fea2`, `a6836a9`):** banner miring **`GT4 D-SPEC 7`** + bendera negara sirkuit, tabel HiDPI Barlow + `HP`/`KG` asli `SpecDb`, *corner slash* `01..06`, cincin ban F1 smooth 32-segmen (**Hard/Super Hard `RSH`/`RH` = Putih Pirelli**, Medium = Kuning, Soft = Merah), dan dock aksi bawah *crimson glass*.
9. **Quick Tune-up (`QuickTunePopup` — F1 Pit Wall Opsi 2, ✅ `89f87a0`, `a6836a9`):** banner miring **`GT4 D-SPEC 7`** + sub-banner mobil, **slider zero-center** interaktif (Power/Weight/Top Speed + Driving Aids/Transmission), **Live Telemetry** delta `HP`/`KG`/`KG:HP` real-time, **Tire Strategy + skematik sasis 4-roda live**, dan dock *crimson glass* (`APPLY SETUP / RESET / CANCEL`) dengan dukungan D-Pad, `X`/`△`, dan tap/drag sentuh.

#### Bab B — Menu Pendukung & Dialog Global (2 / 5 Selesai & Terverifikasi)
10. **Modal Konfirmasi Native (`ConfirmDialog` — Global, ✅ `efca775`):** menggantikan dialog mentah GT4 secara global dengan modal HiDPI gelap konsisten.
11. **Opsi Game (`OptionRoot` — F1 Pit Wall 3-Column Opsi 2, ✅ `0e3d71d`):** 3 kolom (`KATEGORI` | `PENGATURAN` | `DETAIL MODUL`) untuk seluruh 6 kategori Spec II, latar paddock gelap + banner miring `GT4 D-SPEC 7`, **smooth auto-scroll + touch drag + `SDL_SetRenderClipRect` + scrollbar**, **16 ikon sistem 4× SS** (Row 3 `brand_central_icons.png`), navigasi `L1`/`R1` & D-Pad, deskripsi EN/ID, dan dock *crimson glass*.
12. **Teater Replay (`ReplayTheaterRoot` — Implementasi Awal, ⏳):** `34e0694` — antrean audit & rombak preview.
13. **Balap Online (`LobbyRoot` — Implementasi Awal, ⏳):** `34e0694` — antrean audit & rombak preview.
14. **Garasi / Rumah (`HomeRoot` — Implementasi Awal, ⏳):** `34e0694` — antrean audit & rombak preview.

#### Layar Aplikasi `GT4 D-Spec 7`
- **`D-Spec 7 Settings` (`SettingsScreen` — Opsi 2 GT7 Dark Glass Split-Deck, ✅ `f4180f5` → `a512729`):** full-widescreen 22:9 (`follows_aspect`) dengan **true translucent frosted glass** di atas garasi paddock gelap (lampu LED langit-langit, lantai beton, dan rak ban terlihat lembut di balik kaca), header lockup 4× SS **`GT4 D-SPEC 7 / SPEC II REVISITED`** (`gt4_dspec_settings_badge.png`) + pill interaktif **`EN / ID`** & **`N MOD`**, rail tab horizontal `[L1]..[R1]` bergaris bawah merah crimson, panel kiri 67.5% kartu kaca smooth-scroll + soft edge fade + strip fokus merah kiri + slider thumb merah + tag `ANDROID`, panel kanan **`INSPEKTOR KONTEKS`** dengan 100% terjemahan Bahasa Indonesia (`settings_help.cpp`, 110 entri) + **4 kartu profil live 2×2 per tab**, dan dock footer penuh berikon tombol PlayStation *outlined dark-glass ring* 4× SS.

### B. Mod Tekstur `GT7_Dark_UI_Decol_v1.0.zip` (45 Tekstur HD untuk GT Mode & Menu Lain)
1. **Gran Turismo Mode — World Map (`gtmode.gpb`):**
   - Peta dunia **2880×2160** (*16 tile HD 4×4*, 2× resolusi native `1440×1080`) bertema **Midnight Resort** — peta malam gelap elegan dengan tata letak 39 ikon/landmark tetap 100% sejajar koordinat asli GT4.
   - Panel *Header*, *DateUS*, dan *NoticeBase* gelap bergaya obsidian, koin kredit `Cr.` emas metalik, serta kursor pointer putih-perak presisi ala GT7.
2. **Home Garage (`home.gpb`):**
   - Latar garasi gelap (`home_garage_bg0/1`) agar mobil dan teks spesifikasi tampil kontras.

### C. Hook Engine C++ Mod-Aware & Perombakan Hub (`screen_hub.cpp`, `dspec_ui.cpp`, `menu_page_drawer.h`)
- **Kontras Otomatis Menu Asli (`menu_page_drawer.h`):** label World Map putih dengan pil gelap tipis, *NoticeBase* obsidian gelap, *DateUS* kaca gelap, serta pelunakan frame `hidemovie0..3`.
- **Hub `[SELECT] GT4 D-Spec 7` (`screen_hub.cpp`):** *full-screen widescreen* monokrom kaca gelap minimalis dengan top bar **`BERANDA` / `HUB`**, hero `GT4 D-SPEC 7` tunggal tanpa duplikasi, *6-tile dock* ringkas, dan laci melayang **`Tools & Utilities`**.

---

## 3. Cara Pasang & Aktivasi di HP (Samsung Galaxy Z Fold 6)

1. **Update APK (`in-place`, tanpa uninstall):**
   - Unduh **`GT4-D-Spec-7-arm64.apk`** terbaru (`a512729`) dari GitHub Releases (`offline-latest`).
   - Tap file APK lalu pilih **Update** *(tanda tangan keystore sama persis dengan versi signed `GT4 D-Spec 7` sebelumnya; save & mod lama aman)*.
2. **Pasang Mod Tekstur In-Game (opsional untuk GT Mode World Map & Garasi gelap):**
   - Unduh **`GT7_Dark_UI_Decol_v1.0.zip`** dari Google Drive (`Project Mod GT4 R by Decol`).
   - Buka **GT4 D-Spec 7 → `Mods` → `Install a mod`** → pilih `GT7_Dark_UI_Decol_v1.0.zip` dan pastikan **tercentang/aktif**.
3. **Verifikasi 2 Pengaturan Penting:**
   - Masuk **`Settings → Mod` (tab `Mod`)** → pastikan **`Texture packs`** = **`The mods' textures`** *(jika memasang mod GT Mode)*.
   - Masuk **`Settings → Display`** → pastikan **`Menu style`** = **`GT7 Dark Glass`**.
4. **Restart game** sekali agar seluruh perubahan termuat penuh.

---

## 4. Status Pengujian & Rencana Berikutnya

> **Status terakhir (`a512729`):** **11 / 14 halaman game + `D-Spec 7 Settings` Opsi 2 Split-Deck selesai & terverifikasi di HP Android** (Bab A **9/9 = 100%**, Bab B **2/5**, `SettingsScreen` **✅**). Rilis permanen **`v1.0`** sengaja ditunda sampai seluruh halaman tersisa selesai digarap & dites.

- [x] **Bab A — Core Racing Flow (9/9):** `TopRoot`, `GameRoot`, `CategoryRoot`, `CourseRoot`, `MakerRoot`, `CarRoot` (true 3D turntable + refleksi lantai), `SettingPopup` (fix input + frosted glass), `QuickGrid` (F1 Broadcast + Pirelli White Hard), dan `QuickTunePopup` (F1 Pit Wall Opsi 2) — seluruhnya terverifikasi di HP.
- [x] **Bab B — Dialog Global & Opsi Game:** `ConfirmDialog` (`efca775`) dan `OptionRoot` Opsi 2 F1 Pit Wall 3-kolom (`0e3d71d`) — terverifikasi di HP.
- [x] **Layar Aplikasi `D-Spec 7 Settings` (`SettingsScreen`):** Opsi 2 GT7 Dark Glass Split-Deck *true translucent frosted glass* + full Bahasa Indonesia (`f4180f5` → `a512729`) — terverifikasi di HP.
- [ ] **Rombak layar menu aplikasi `GT4 D-Spec 7` (`Hub` / lainnya) & sisa Bab B:** `ReplayTheaterRoot`, `LobbyRoot`, dan `HomeRoot` (satu per satu dari screenshot HP + preview), lalu kunci rilis permanen **`v1.0`** terpisah dari `offline-latest`.

### Rilis Terbaru
- **APK (`GT4-D-Spec-7-arm64.apk`, commit `a512729`):** [GitHub Releases `offline-latest`](https://github.com/haikalmumtaz111-cyber/GT4-SpecII-Revisited-Offline/releases/tag/offline-latest)
- **Mod Tekstur GT Mode (`GT7_Dark_UI_Decol_v1.0.zip`):** `c46bb48e514fd86ff29ae6695988c3ea7b9d21239e1f866a7a851b17f2a2d472`
