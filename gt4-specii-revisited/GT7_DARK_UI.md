# GT7 Dark Edition In-Game UI Mod & Hub Overhaul (`GT4 D-Spec 7`)

Dokumentasi teknis modifikasi **menu asli di dalam game Gran Turismo 4 Spec II v1.10** (*Title Screen*, *Gran Turismo Mode World Map*, *Arcade Mode*, *Garasi*, *Header*, & *Kursor*) menjadi gaya **GT7 Dark Edition**, sekaligus perombakan penuh layar **Hub `[SELECT] GT4 D-Spec 7`** agar *full-screen widescreen*, monokrom kaca gelap minimalis, dan bebas kesan *"AI slop"*.

---

## 1. File Rilis & Lokasi Unduh

| Komponen | Nama File | Ukuran | Google Drive ID (`Project Mod GT4 R by Decol`) | Keterangan |
|---|---|---|---|---|
| **APK Fork (Signed Release)** | `GT4-D-Spec-7-arm64.apk` | `41.9 MiB` | GitHub Releases `offline-latest` *(arsip Drive v1.0: `151ddfgXEDnzETrIukzhfe3j54KkxrSiL`)* | Commit `85533cd` (`offline-latest`), memuat **Native HD Menu UI v2** embedded permanen; langsung timpa/update tanpa uninstall dari versi signed `GT4 D-Spec 7` sebelumnya |
| **Mod Tekstur In-Game UI** | `GT7_Dark_UI_Decol_v1.0.zip` | `10.1 MiB` | `1Em8tT91h1NL4-JJ6q8N3W10AQy7wMof_` | 45 tekstur HD (`textures/*-<16hex>.png`) + latar Title 1080p (`files/mpeg/main/start_game.png`) + `mod.ini` *(untuk World Map 2880×2160, Garasi, & kursor GT7)* |
| **Skrip Builder Python** | [`tools/build_gt7_dark_ui_mod.py`](tools/build_gt7_dark_ui_mod.py) | `29 KB` | *(Tersimpan di repo ini)* | Mempaketkan aset ke format *native texture pack* GT4R (canvas full `fw×fh × scale` + 4px *edge-clamp*) |

> **Catatan Hak Cipta:** Aset tekstur hasil ekstraksi/modifikasi dan `.zip` mod tidak disimpan di Git `Gaming-Station.`; hanya kode skrip builder dan dokumentasi yang ada di repo ini. Aset HD kustom untuk 3 layar Native Menu UI v2 (`packaging/dspec_ui/`) tersemat langsung di APK `GT4-SpecII-Revisited-Offline`.

---

## 2. Apa Saja yang Berubah di Dalam Game?

### A. Native HD Menu UI v2 — Embedded Permanen di APK (`85533cd`, `dspec_menu_ui.h/.cpp`)
Mulai commit `67d11f2` → `85533cd`, 3 layar utama `ArcadeProject` tidak lagi dibatasi layout PS2 `640×480` melainkan di-render langsung secara **native HD full-widescreen** di dalam APK (aktif saat `Menu style = GT7 Dark Glass`, balik ke GT4 PS2 asli jika memilih `Classic GT4`), mendukung **tap layar sentuh + D-Pad/gamepad**, suara asli GT4, dan switch bahasa **EN / ID**:

1. **Main Menu (`TopRoot`):**
   - Latar penuh **2 Porsche 911 GT3 RS** di tepi pantai sunset (`title_bg.png`) bersih tanpa teks tumpuk.
   - Logo putih terpadu **GRAN TURISMO 4 + `D-Spec 7` italic** (`gt4_logo.png`).
   - Top bar bersih (`MENU UTAMA` / `MAIN MENU`, tombol cepat `HUB` kiri, **`HARI <n> | CR: <kredit>`** *live* kanan — aman dari tombol sentuh `L1`/`R1`).
   - Panel kaca tengah dengan daftar bernomor `01`–`09` dinamis (termasuk `04 TEATER REPLAY` & `RESUME RACE` bila ada balapan ter-suspend) dan deskripsi singkat non-clipping.
2. **Arcade / Mode Selection (`GameRoot` — Layout Forza 5 Kartu):**
   - Latar **Porsche klasik bokeh** (`arcade_bg.png`) dengan *dark atmospheric wash* halus.
   - **Kartu Vertikal Kiri (`GARASI` / `GARAGE`):** foto garasi modern (`card_garage.png`), mengetuk kartu ini menjalankan *state machine* lompatan otomatis **`Arcade → GT Mode GarageRoot`**, dan menekan Back otomatis kembali ke layar Arcade.
   - **Grid 2×2 Kanan:** **`BALAP TUNGGAL`** (Cadillac Hypercar di Spa), **`UJI WAKTU`** (Escort #25 Time Attack), **`DUEL 2 PEMAIN`** (Ferrari F1 + Ferrari 499P), dan **`BALAP ONLINE`** (`http://`).
   - Header gaya Forza minimalis: badge kiri `MODE ARCADE`, tombol berbingkai emas **`MENU UTAMA`**, dan toggle cepat **`EN/ID`** — bebas *AI slop* (tanpa kotak `M`, tanpa badge warna mencolok, tanpa garis accent) serta margin aman dari D-Pad & tombol `X/O/□/△`.
3. **Single Race / Time Trial / 2-Player Battle (`CategoryRoot` — 4 Sayap Chrome):**
   - Latar **sirkuit F1 Albert Park** (*full-bleed* ujung-ke-ujung layar `22:9` Z Fold 6, nol duplikasi kartu di pinggir layar, `category_bg.png`).
   - Layer **4 sayap trapesium frame chrome + lingkaran carbon-fiber transparan** (`category_wings.png`) melayang dengan *drop shadow* halus.
   - Angka jumlah sirkuit *live* (`20 / 20`, `13 / 13`, `12 / 12`, `7 / 7`) & judul tengah otomatis mengikuti mode (`BALAP TUNGGAL` / `UJI WAKTU` / `DUEL 2 PEMAIN`), fokus elegan dengan kontras terang-gelap + garis bawah putih halus tanpa poligon kaku.

### B. Mod Tekstur `GT7_Dark_UI_Decol_v1.0.zip` (45 Tekstur HD untuk GT Mode & Menu Lain)
1. **Gran Turismo Mode — World Map (`gtmode.gpb`):**
   - Peta dunia **2880×2160** (*16 tile HD 4×4*, 2× resolusi native `1440×1080`) bertema **Midnight Resort** — peta malam gelap elegan dengan tata letak 39 ikon/landmark tetap 100% sejajar koordinat asli GT4.
   - Panel *Header*, *DateUS*, dan *NoticeBase* gelap bergaya obsidian, koin kredit `Cr.` emas metalik, serta kursor pointer putih-perak presisi ala GT7.
2. **Home Garage (`home.gpb`):**
   - Latar garasi gelap (`home_garage_bg0/1`) agar mobil dan teks spesifikasi tampil kontras.

### C. Hook Engine C++ Mod-Aware & Perombakan Hub (`screen_hub.cpp`, `dspec_ui.cpp`, `menu_page_drawer.h`)
- **Kontras Otomatis Menu Asli (`menu_page_drawer.h`):** label World Map putih dengan pil gelap tipis, *NoticeBase* obsidian gelap, *DateUS* kaca gelap, serta pelunakan frame `hidemovie0..3` pada `CourseRoot`.
- **Hub `[SELECT] GT4 D-Spec 7` (`screen_hub.cpp`):** *full-screen widescreen* monokrom kaca gelap minimalis dengan top bar **`BERANDA` / `HUB`**, hero `GT4 D-SPEC 7` tunggal tanpa duplikasi, *6-tile dock* ringkas (`Mod`, `Pengaturan`, `Kontrol`, `Data Save — Kartu memori`, `Buat Event — Balap kustom`, `Lainnya...`), dan laci melayang **`Tools & Utilities`**.

---

## 3. Cara Pasang & Aktivasi di HP (Samsung Galaxy Z Fold 6)

1. **Update APK (`in-place`, tanpa uninstall):**
   - Unduh **`GT4-D-Spec-7-arm64.apk`** terbaru (`41.9 MiB`, commit `85533cd`) dari GitHub Releases (`offline-latest`).
   - Tap file APK lalu pilih **Update** *(tanda tangan keystore sama persis dengan versi signed `GT4 D-Spec 7` sebelumnya; save & mod lama aman)*.
2. **Pasang Mod Tekstur In-Game (opsional untuk GT Mode World Map & Garasi gelap):**
   - Unduh **`GT7_Dark_UI_Decol_v1.0.zip`** dari Google Drive (`Project Mod GT4 R by Decol`).
   - Buka **GT4 D-Spec 7 → `Mods` → `Install a mod`** → pilih `GT7_Dark_UI_Decol_v1.0.zip` dan pastikan **tercentang/aktif**.
3. **Verifikasi 2 Pengaturan Penting:**
   - Masuk **`Settings → Mod` (tab `Mod`)** → pastikan **`Texture packs`** = **`The mods' textures`** *(jika memasang mod GT Mode)*.
   - Masuk **`Settings → Display`** → pastikan **`Menu style`** = **`GT7 Dark Glass`**.
4. **Restart game** sekali agar seluruh perubahan termuat penuh.

---

## 4. Checklist Pengujian Visual di HP (Terverifikasi — Samsung Galaxy Z Fold 6 `22:9`)

- [x] **Main Menu (`TopRoot` v2):** latar twin Porsche 911 GT3 RS sunset tajam, logo GT4 + `D-Spec 7` italic menyatu, top bar `HUB` + `HARI 1 | CR: 10,000` aman dari `L1`/`R1`, `04 TEATER REPLAY` rapi, semua deskripsi terbaca utuh tanpa terpotong.
- [x] **Mode Arcade (`GameRoot` v2 — Forza 5 Kartu):** latar Porsche klasik bokeh bersih, 5 kartu rapi tanpa kotak `M` / badge warna / garis atas, margin lega tidak bersentuhan dengan D-Pad maupun tombol `X/O/□/△`.
- [x] **Category Select (`CategoryRoot` v2 — 4 Sayap Chrome):** latar sirkuit Albert Park penuh ujung-ke-ujung tanpa kloning kartu di pinggir layar, 4 sayap chrome transparan + drop shadow tajam, fokus terang-gelap + garis bawah putih elegan, seluruh 4 kategori (`World`, `Original`, `City`, `Dirt & Snow`) berhasil masuk ke `CourseRoot`.
- [x] **GT Mode World Map:** peta malam **2880×2160** tajam, seluruh 39 label tempat putih terbaca jelas di atas pil gelap, kursor GT7 tajam, *NoticeBase* obsidian, & koin `Cr.` emas.
- [x] **Hub `[SELECT] D-Spec 7`:** *full-screen widescreen* monokrom kaca gelap bersih, top bar `BERANDA` tanpa judul dobel, subjudul `Kartu memori` & `Balap kustom` rapi.

### Rilis Terbaru
- **APK (`GT4-D-Spec-7-arm64.apk`, commit `85533cd`):** `41.9 MiB` — [GitHub Releases `offline-latest`](https://github.com/haikalmumtaz111-cyber/GT4-SpecII-Revisited-Offline/releases/tag/offline-latest)
- **Mod Tekstur GT Mode (`GT7_Dark_UI_Decol_v1.0.zip`):** `c46bb48e514fd86ff29ae6695988c3ea7b9d21239e1f866a7a851b17f2a2d472`

### Catatan Opsional (Tahap Berikutnya)
- Memperpendek deskripsi `09 KREDIT MOD` 1 kata agar pas 1 baris rapi (`"Kontributor mod GT4 Spec II."`).
- Merombak layar berikutnya agar senada dengan UI v2: **Pilih Sirkuit (`CourseRoot`)** (sekaligus hilangkan garis *mirror* samping pada layar ultrawide), **Pilih Mobil (`MakerRoot` / `CarRoot`)**, dan latar menu **`Options`** in-game.
