# GT7 Dark Edition In-Game UI Mod & Hub Overhaul (`GT4 D-Spec 7`)

Dokumentasi teknis modifikasi **menu asli di dalam game Gran Turismo 4 Spec II v1.10** (*Title Screen*, *Gran Turismo Mode World Map*, *Arcade Mode*, *Garasi*, *Header*, & *Kursor*) menjadi gaya **GT7 Dark Edition**, sekaligus perombakan penuh layar **Hub `[SELECT] GT4 D-Spec 7`** agar *full-screen widescreen*, monokrom kaca gelap minimalis, dan bebas kesan *"AI slop"*.

---

## 1. File Rilis & Lokasi Unduh

| Komponen | Nama File | Ukuran | Google Drive ID (`Project Mod GT4 R by Decol`) | Keterangan |
|---|---|---|---|---|
| **APK Fork (Signed Release)** | `GT4-D-Spec-7-arm64.apk` | `42.1 MiB` | GitHub Releases `offline-latest` *(arsip Drive v1.0: `151ddfgXEDnzETrIukzhfe3j54KkxrSiL`)* | Commit `bd63ba8` (`offline-latest`), memuat **Native HD Menu UI v5** (12 layar lengkap + 5 fix UI v4) & **FPV Cinema Drone Camera** embedded permanen; langsung timpa/update tanpa uninstall |
| **Mod Tekstur In-Game UI** | `GT7_Dark_UI_Decol_v1.0.zip` | `10.1 MiB` | `1Em8tT91h1NL4-JJ6q8N3W10AQy7wMof_` | 45 tekstur HD (`textures/*-<16hex>.png`) + latar Title 1080p (`files/mpeg/main/start_game.png`) + `mod.ini` *(untuk World Map 2880×2160, Garasi, & kursor GT7)* |
| **Skrip Builder Python** | [`tools/build_gt7_dark_ui_mod.py`](tools/build_gt7_dark_ui_mod.py) | `29 KB` | *(Tersimpan di repo ini)* | Mempaketkan aset ke format *native texture pack* GT4R (canvas full `fw×fh × scale` + 4px *edge-clamp*) |

> **Catatan Hak Cipta:** Aset tekstur hasil ekstraksi/modifikasi dan `.zip` mod tidak disimpan di Git `Gaming-Station.`; hanya kode skrip builder dan dokumentasi yang ada di repo ini. Aset HD kustom untuk Native Menu UI (`packaging/dspec_ui/`) tersemat langsung di APK `GT4-SpecII-Revisited-Offline`.

---

## 2. Apa Saja yang Berubah di Dalam Game?

### A. Native HD Menu UI v5 — Embedded Permanen di APK (`34e0694` / `bd63ba8`, `dspec_menu_ui.h/.cpp` + `dspec_menu_ui_v5.cpp`)
Mulai commit `67d11f2` → `85533cd` → `4288ab7` → `41579fd` → **`bd63ba8` (UI v5)**, **12 layar menu utama & pendukung GT4** dirender langsung secara **native HD full-widescreen** di dalam APK dengan **sudut lengkung *anti-aliased* SDF 9-slice mulus**, **transisi *fade-to-black* anti-kedip** *(fix `Arcade → Main Menu` double-flash)*, dukungan tap layar sentuh + D-Pad/gamepad, suara asli GT4, dan switch bahasa **EN / ID**:

#### Bab A — Alur Balapan Utama (8 Layar)
1. **Main Menu (`TopRoot` — Opsi B Asimetris Kiri):** latar Porsche 911 GT3 RS sunset, panel kaca kiri aman dari D-Pad, pil putih-perak aktif mulus, deskripsi *auto-wrap* bebas `...`, dan logo **GT4 + `D-Spec 7` italic**.
2. **Arcade / Mode Selection (`GameRoot` — Forza 5 Kartu):** latar Porsche klasik bokeh, 5 kartu aman dari D-Pad & `△ ○ × □`, tombol **`MENU UTAMA`** & toggle `EN/ID`, lompatan **`GARAGE`** & **`ONLINE BATTLE`** yang selalu kembali rapi ke `Arcade Mode`.
3. **Category Select (`CategoryRoot` — Ide 3 Asimetris):** panel kategori kaca kiri + backdrop *full-bleed* `22:9` ganti per kategori + kartu *Featured Category* kanan atas, judul mode akurat (`SINGLE RACE` / `TIME TRIAL` / `2-PLAYER BATTLE`).
4. **Pilih Sirkuit (`CourseRoot` — GT7 Hero + Peta Sektor `S1/S2/S3` + Fix v5):** foto *full-bleed* asli tiap sirkuit nol *mirror*, **posisi logo resmi bersih tidak menabrak teks kategori**, **nama sirkuit resmi bersih tanpa `_`**, **panjang lintasan Hero & kartu bawah 100% seragam**, pill **`NORMAL / REVERSE`**, **peta vektor `RNW4` 3 sektor dengan badge `S1/S2/S3` menjauh dari titik Start/Finish** *(fix Nürburgring)*, dan carousel 5 kartu bawah.
5. **Pilih Pabrikan / Dealer (`MakerRoot` — Baru! Opsi 1 GT7 Brand Central):** studio carbon gelap + tab pill **`BY MAKE` / `BY ERA` / `FAVORITES`**, **rail vertikal bendera negara** di kiri (`ALL | USA | JPN | FRA | GER | ITA | GBR`, bisa juga `L1/R1`), grid 5×4 kartu kaca gelap berisi **logo pabrikan resmi & mod** dengan bingkai aktif putih-perak, dan info chip jumlah mobil di kanan atas.
6. **Showroom Pilih Mobil & Warna (`CarRoot` — Baru! Opsi 3 AC EVO / ACC Paddock Telemetry):** panggung paddock gelap + **mobil 3D berputar asli (`CarFace` via `MenuCars`)** *full-widescreen*, header teknis beraksen garis merah motorsport + badge kelas (`RACING` / `NORMAL`), **kartu *Telemetry Sheet* kanan** (`POWER`, `TORQUE`, `WEIGHT`, `DRIVETRAIN` + bar perbandingan + strip warna livery), dan **filmstrip thumbnail mobil bawah** *(otomatis beralih ke **Color Swatch Picker** modern saat memilih warna cat)*.
7. **Popup `Driving Options` (`SettingPopup` — Baru! Opsi A Modal Kaca Gelap Tengah):** modal kaca gelap *frosted* melayang di atas showroom 3D `CarRoot` yang meredup halus, baris opsi dengan pil aktif putih-perak + panah `< nilai >` (sentuh & D-Pad), dan tombol utama putih **`MULAI BALAPAN / OK`**.
8. **Pre-Race / Starting Grid (`QuickGrid` — Baru! Opsi B F1 Broadcast Grid di `screen_race.cpp`):** tampil langsung di atas kamera sirkuit 3D *live*, **banner broadcast kiri atas** beraksen merah *(100% aman dari tombol virtual atas)*, tabel *Starting Grid* bergaya F1 TV (nomor posisi tebal, garis warna pabrikan, HP/KG, badge ban bulat berwarna, baris **`PLAYER`** emas), dan **dock aksi telemetri bawah** dengan tombol utama merah **`MULAI A-SPEC`**.

#### Bab B — Menu Pendukung (4 Layar)
9. **Opsi Game (`OptionRoot` — Baru! Opsi A Grid Kartu Kaca Gelap, aktif di Main Menu & Pre-Race):** menggantikan latar abu-abu terang PS2 dengan latar obsidian gelap, 3 grup kategori (`UMUM`, `MODE ARCADE`, `MODE FOTO`) dalam 1 layar berikon vektor minimalis bersih + kartu aktif putih + strip deskripsi bawah *(tetap terhubung ke dialog `Display` & `Controls` asli via `OptionsTiles`)*.
10. **Teater Replay (`ReplayTheaterRoot` — Baru! Opsi A GT7 Showcase / Media Library):** latar sinematik gelap penuh nol *mirror*, panel tab kiri (`DEMO`, `REPLAY`, `PLAYLIST`) + tips **`R1 FPV Drone Cam`**, kartu media replay di tengah dengan thumbnail sirkuit, dan rail tombol aksi kanan (`PUTAR`, `INFO`, `HAPUS`, `KELUAR`).
11. **Balap Online (`LobbyRoot` — Baru! Opsi A Modern Lobby Hub):** latar motorsport gelap penuh nol *mirror*, daftar 5 mode koneksi kaca kiri bergaya `Main Menu` Opsi B + kartu **`PROFIL PEMBALAP`** & **`SERVER RELAY`** kanan + tombol **`KELUAR KE ARCADE`**.
12. **Garasi / Rumah (`HomeRoot` — Baru! Opsi B Minimalist Glass Sidebar & Full Garage Hero):** latar arsitektur garasi gelap penuh, panel menu kaca kiri bernomor `01–07` aman dari D-Pad, kartu **`STATISTIK SINGKAT`** (`MOBIL | A-SPEC | B-SPEC`) kanan atas, serta status `HARI` & `Cr.` emas di top bar.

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
   - Unduh **`GT4-D-Spec-7-arm64.apk`** terbaru (`42.1 MiB`, commit `bd63ba8`) dari GitHub Releases (`offline-latest`).
   - Tap file APK lalu pilih **Update** *(tanda tangan keystore sama persis dengan versi signed `GT4 D-Spec 7` sebelumnya; save & mod lama aman)*.
2. **Pasang Mod Tekstur In-Game (opsional untuk GT Mode World Map & Garasi gelap):**
   - Unduh **`GT7_Dark_UI_Decol_v1.0.zip`** dari Google Drive (`Project Mod GT4 R by Decol`).
   - Buka **GT4 D-Spec 7 → `Mods` → `Install a mod`** → pilih `GT7_Dark_UI_Decol_v1.0.zip` dan pastikan **tercentang/aktif**.
3. **Verifikasi 2 Pengaturan Penting:**
   - Masuk **`Settings → Mod` (tab `Mod`)** → pastikan **`Texture packs`** = **`The mods' textures`** *(jika memasang mod GT Mode)*.
   - Masuk **`Settings → Display`** → pastikan **`Menu style`** = **`GT7 Dark Glass`**.
4. **Restart game** sekali agar seluruh perubahan termuat penuh.

---

## 4. Status Pengujian & Catatan Sesi Berikutnya (Samsung Galaxy Z Fold 6 `22:9`)

> **Status terakhir (1 Jan 2027):** APK **`bd63ba8`** (**UI v5 — 12 Layar Native HD**) sudah hijau di CI dan terbit di `offline-latest`. Siap uji coba penuh di Samsung Galaxy Z Fold 6 (`22:9`)!

- [x] **UI v4 (`TopRoot`, `GameRoot`, `CategoryRoot`, `CourseRoot`, Hub, World Map):** diverifikasi lewat rekaman `Aplikasi3` di Z Fold 6; **5 temuan bug v4** (transisi `Arcade → Main Menu`, logo vs kategori, `S3` Nürburgring, panjang lintasan seragam, nama sirkuit resmi) sudah diperbaiki di **`bd63ba8`**.
- [ ] **Verifikasi 5 Fix UI v4 (`bd63ba8`):** cek keluar `Arcade → Main Menu` nol *double-flash*, logo & nama resmi `CourseRoot`, dan badge `S3` Nürburgring bebas dari titik Start/Finish.
- [ ] **Bab A UI v5 (`MakerRoot` Opsi 1, `CarRoot` Opsi 3 3D, `SettingPopup` Opsi A, `QuickGrid` Opsi B):** verifikasi logo pabrikan + filter negara `L1/R1`, mobil 3D berputar + telemetry sheet + pilih warna cat, modal `Driving Options`, serta F1 Starting Grid + tombol `MULAI A-SPEC` di Suzuka/sirkuit lain.
- [ ] **Bab B UI v5 (`OptionRoot` Opsi A, `ReplayTheaterRoot` Opsi A, `LobbyRoot` Opsi A, `HomeRoot` Opsi B):** verifikasi seluruh menu pendukung gelap penuh bebas *mirror seam* dan navigasi sentuh/D-Pad aman.

### Rilis Terbaru
- **APK (`GT4-D-Spec-7-arm64.apk`, commit `bd63ba8`):** `42.1 MiB` — [GitHub Releases `offline-latest`](https://github.com/haikalmumtaz111-cyber/GT4-SpecII-Revisited-Offline/releases/tag/offline-latest)
- **Mod Tekstur GT Mode (`GT7_Dark_UI_Decol_v1.0.zip`):** `c46bb48e514fd86ff29ae6695988c3ea7b9d21239e1f866a7a851b17f2a2d472`
