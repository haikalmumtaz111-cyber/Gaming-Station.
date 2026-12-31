# GT7 Dark Edition In-Game UI Mod & Hub Overhaul (`GT4 D-Spec 7`)

Dokumentasi teknis modifikasi **menu asli di dalam game Gran Turismo 4 Spec II v1.10** (*Title Screen*, *Gran Turismo Mode World Map*, *Arcade Mode*, *Garasi*, *Header*, & *Kursor*) menjadi gaya **GT7 Dark Edition**, sekaligus perombakan penuh layar **Hub `[SELECT] GT4 D-Spec 7`** agar *full-screen widescreen*, monokrom kaca gelap minimalis, dan bebas kesan *"AI slop"*.

---

## 1. File Rilis & Lokasi Unduh

| Komponen | Nama File | Ukuran | Google Drive ID (`Project Mod GT4 R by Decol`) | Keterangan |
|---|---|---|---|---|
| **APK Fork (Signed Release)** | `GT4-D-Spec-7-arm64.apk` | `41.9 MiB` | GitHub Releases `offline-latest` *(arsip Drive v1.0: `151ddfgXEDnzETrIukzhfe3j54KkxrSiL`)* | Commit `4288ab7` (`offline-latest`), memuat **Native HD Menu UI v3** embedded permanen; langsung timpa/update tanpa uninstall dari versi signed `GT4 D-Spec 7` sebelumnya |
| **Mod Tekstur In-Game UI** | `GT7_Dark_UI_Decol_v1.0.zip` | `10.1 MiB` | `1Em8tT91h1NL4-JJ6q8N3W10AQy7wMof_` | 45 tekstur HD (`textures/*-<16hex>.png`) + latar Title 1080p (`files/mpeg/main/start_game.png`) + `mod.ini` *(untuk World Map 2880×2160, Garasi, & kursor GT7)* |
| **Skrip Builder Python** | [`tools/build_gt7_dark_ui_mod.py`](tools/build_gt7_dark_ui_mod.py) | `29 KB` | *(Tersimpan di repo ini)* | Mempaketkan aset ke format *native texture pack* GT4R (canvas full `fw×fh × scale` + 4px *edge-clamp*) |

> **Catatan Hak Cipta:** Aset tekstur hasil ekstraksi/modifikasi dan `.zip` mod tidak disimpan di Git `Gaming-Station.`; hanya kode skrip builder dan dokumentasi yang ada di repo ini. Aset HD kustom untuk 3 layar Native Menu UI (`packaging/dspec_ui/`) tersemat langsung di APK `GT4-SpecII-Revisited-Offline`.

---

## 2. Apa Saja yang Berubah di Dalam Game?

### A. Native HD Menu UI v3 — Embedded Permanen di APK (`4288ab7`, `dspec_menu_ui.h/.cpp`)
Mulai commit `67d11f2` → `85533cd` → `4288ab7`, 3 layar utama `ArcadeProject` dirender langsung secara **native HD full-widescreen** di dalam APK (aktif saat `Menu style = GT7 Dark Glass`, balik ke GT4 PS2 asli jika memilih `Classic GT4`), mendukung **tap layar sentuh + D-Pad/gamepad**, **transisi *fade-to-black* halus antar-menu**, suara asli GT4, dan switch bahasa **EN / ID**:

1. **Main Menu (`TopRoot` — Layout Asimetris Kiri Opsi B):**
   - Latar penuh **2 Porsche 911 GT3 RS** di tepi pantai sunset (`title_bg.png`) dengan *wash* tipis sisi kiri sehingga **Porsche kanan tampil utuh 100%**.
   - Logo putih terpadu **GRAN TURISMO 4 + `D-Spec 7` italic** (`gt4_logo.png`) melayang di langit sunset kanan tepat di atas Porsche kanan.
   - Panel kaca kiri aman dari D-Pad (`x ≈ 134`) dengan **tinggi baris seragam** (bebas loncat/*accordion jump*), item terpilih **pil putih-perak terang (*frosted white pill*) + chevron vektor bersih**, serta **strip deskripsi 1 baris rata pas** di bawah panel.
   - Top bar bersih (`HUB` kiri, `MAIN MENU` tengah, **`DAY <n> | CR: <kredit>`** *live* kanan) dan footer sentuh terpusat (`{Cross} ENTER  {Triangle} BACK  {Up/Down} NAVIGATE`) bebas tombol virtual.
2. **Arcade / Mode Selection (`GameRoot` — Layout Forza 5 Kartu):**
   - Latar **Porsche klasik bokeh** (`arcade_bg.png`) dengan *dark atmospheric wash* halus dan margin samping ekstra lega agar kartu tidak bersentuhan dengan D-Pad maupun tombol `△ ○ × □`.
   - **Kartu Vertikal Kiri (`GARASI` / `GARAGE`):** lompatan otomatis **`Arcade ↔ GT Mode GarageRoot`** bebas kedip `TopRoot`.
   - **Grid 2×2 Kanan:** **`BALAP TUNGGAL`**, **`UJI WAKTU`**, **`DUEL 2 PEMAIN`**, dan **`BALAP ONLINE`** (keluar dari Online Battle kini otomatis kembali langsung ke **`Arcade Mode`** dengan fokus tetap di kartu terakhir).
   - Header gaya Forza minimalis: badge kiri `MODE ARCADE`, tombol berbingkai emas **`MENU UTAMA`**, dan toggle cepat **`EN/ID`**.
3. **Single Race / Time Trial / 2-Player Battle (`CategoryRoot` — 4 Sayap Chrome):**
   - Latar **sirkuit F1 Albert Park** (*full-bleed* ujung-ke-ujung layar `22:9` Z Fold 6, `category_bg.png`) + layer **4 sayap trapesium frame chrome + lingkaran carbon-fiber transparan** (`category_wings.png`) aman dari D-Pad & tombol aksi.
   - Angka jumlah sirkuit *live* (`20 / 20`, `13 / 13`, `12 / 12`, `7 / 7`) & judul tengah membaca langsung variabel VM **`ArcadeProject::GameRoot::current_game`** sehingga otomatis akurat untuk **`SINGLE RACE` / `BALAP TUNGGAL`**, **`TIME TRIAL` / `UJI WAKTU`**, dan **`2-PLAYER BATTLE` / `DUEL 2 PEMAIN`**.
4. **Transisi Halus Antar-Menu (`tick_transition` / `render_fade`):**
   - Setiap perpindahan menu yang sebelumnya *hard cut* (`TopRoot` ↔ `GameRoot` ↔ `CategoryRoot` ↔ `CourseRoot` / `Leaderboards`) kini memakai kurva *smoothstep dip-to-black* (~105 ms *fade-out* + ~215 ms *reveal*) tanpa tumpang tindih dengan `MColorTransition` bawaan GT4 (GT Mode / Replay Theater / Online).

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
   - Unduh **`GT4-D-Spec-7-arm64.apk`** terbaru (`41.9 MiB`, commit `4288ab7`) dari GitHub Releases (`offline-latest`).
   - Tap file APK lalu pilih **Update** *(tanda tangan keystore sama persis dengan versi signed `GT4 D-Spec 7` sebelumnya; save & mod lama aman)*.
2. **Pasang Mod Tekstur In-Game (opsional untuk GT Mode World Map & Garasi gelap):**
   - Unduh **`GT7_Dark_UI_Decol_v1.0.zip`** dari Google Drive (`Project Mod GT4 R by Decol`).
   - Buka **GT4 D-Spec 7 → `Mods` → `Install a mod`** → pilih `GT7_Dark_UI_Decol_v1.0.zip` dan pastikan **tercentang/aktif**.
3. **Verifikasi 2 Pengaturan Penting:**
   - Masuk **`Settings → Mod` (tab `Mod`)** → pastikan **`Texture packs`** = **`The mods' textures`** *(jika memasang mod GT Mode)*.
   - Masuk **`Settings → Display`** → pastikan **`Menu style`** = **`GT7 Dark Glass`**.
4. **Restart game** sekali agar seluruh perubahan termuat penuh.

---

## 4. Checklist Pengujian Visual di HP (Samsung Galaxy Z Fold 6 `22:9`)

- [ ] **Main Menu (`TopRoot` v3 — Opsi B):** panel kaca kiri aman dari D-Pad, baris seragam tanpa loncat, pil putih-perak aktif tajam + chevron bersih, strip deskripsi rata pas di bawah panel, logo GT4/`D-Spec 7` + Porsche kanan tampil utuh, footer terpusat bebas tombol sentuh.
- [ ] **Transisi Fade Halus:** masuk/keluar Arcade Mode, Single Race/Time Trial/2P Battle, Course Select, & Leaderboards memudar hitam mulus tanpa *hard cut* dan tanpa *double-fade* di GT Mode / Replay Theater.
- [ ] **Category Select (`CategoryRoot` v3):** judul tengah berubah akurat antara **`SINGLE RACE`**, **`TIME TRIAL`**, dan **`2-PLAYER BATTLE`** (serta versi Bahasa Indonesia), 4 sayap & footer aman dari D-Pad/tombol aksi.
- [ ] **Arcade Mode (`GameRoot` v3):** keluar dari **`Online Battle`** otomatis balik ke **`Arcade Mode`** (bukan Main Menu), fokus kartu terakhir terjaga, margin 5 kartu aman dari D-Pad & `△ ○ × □`, tombol Back `△` & `○` responsif.
- [x] **GT Mode World Map & Hub `[SELECT] D-Spec 7`:** terverifikasi mulus di Z Fold 6.

### Rilis Terbaru
- **APK (`GT4-D-Spec-7-arm64.apk`, commit `4288ab7`):** `41.9 MiB` — [GitHub Releases `offline-latest`](https://github.com/haikalmumtaz111-cyber/GT4-SpecII-Revisited-Offline/releases/tag/offline-latest)
- **Mod Tekstur GT Mode (`GT7_Dark_UI_Decol_v1.0.zip`):** `c46bb48e514fd86ff29ae6695988c3ea7b9d21239e1f866a7a851b17f2a2d472`

### Catatan Opsional (Tahap Berikutnya)
- Merombak layar berikutnya agar senada dengan UI v3: **Pilih Sirkuit (`CourseRoot`)** (sekaligus hilangkan garis *mirror* samping pada layar ultrawide), **Pilih Mobil (`MakerRoot` / `CarRoot`)**, dan latar menu **`Options`** in-game.
