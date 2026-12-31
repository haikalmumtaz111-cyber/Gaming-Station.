# GT7 Dark Edition In-Game UI Mod & Hub Overhaul (`GT4 D-Spec 7`)

Dokumentasi teknis modifikasi **menu asli di dalam game Gran Turismo 4 Spec II v1.10** (*Title Screen*, *Gran Turismo Mode World Map*, *Arcade Mode*, *Garasi*, *Header*, & *Kursor*) menjadi gaya **GT7 Dark Edition**, sekaligus perombakan penuh layar **Hub `[SELECT] GT4 D-Spec 7`** agar *full-screen widescreen*, monokrom kaca gelap minimalis, dan bebas kesan *"AI slop"*.

---

## 1. File Rilis & Lokasi Unduh

| Komponen | Nama File | Ukuran | Google Drive ID (`Project Mod GT4 R by Decol`) | Keterangan |
|---|---|---|---|---|
| **APK Fork (Signed Release)** | `GT4-D-Spec-7-arm64.apk` | `37.2 MiB` | `151ddfgXEDnzETrIukzhfe3j54KkxrSiL` | Commit `60a2472` (`offline-latest`), langsung timpa/update tanpa uninstall dari versi signed `GT4 D-Spec 7` sebelumnya |
| **Mod Tekstur In-Game UI** | `GT7_Dark_UI_Decol_v1.0.zip` | `10.1 MiB` | `1Em8tT91h1NL4-JJ6q8N3W10AQy7wMof_` | 45 tekstur HD (`textures/*-<16hex>.png`) + latar Title 1080p (`files/mpeg/main/start_game.png`) + `mod.ini` |
| **Skrip Builder Python** | [`tools/build_gt7_dark_ui_mod.py`](tools/build_gt7_dark_ui_mod.py) | `29 KB` | *(Tersimpan di repo ini)* | Mempaketkan aset ke format *native texture pack* GT4R (canvas full `fw×fh × scale` + 4px *edge-clamp*) |

> **Catatan Hak Cipta:** Aset tekstur hasil ekstraksi/modifikasi dan `.zip` mod tidak disimpan di Git; hanya kode skrip builder dan dokumentasi yang ada di repo ini.

---

## 2. Apa Saja yang Berubah di Dalam Game?

### A. Mod Tekstur `GT7_Dark_UI_Decol_v1.0.zip` (45 Tekstur HD + 1080p Still)
1. **Title Screen (`title.gpb` + `mpeg/main/start_game.png`):**
   - Latar video putih/cerah diganti studio gelap 1080p (*obsidian + sorotan biru-merah halus*).
   - Logo GT4 utama & kecil diubah menjadi putih bersih bercahaya (*luminous white emblem* ala GT7) dengan bayangan halus, panah navigasi putih tajam, serta subjudul **`D-Spec 7`**.
2. **Gran Turismo Mode — World Map (`gtmode.gpb`):**
   - Peta dunia **2880×2160** (*16 tile HD 4×4*, 2× resolusi native `1440×1080`) bertema **Midnight Resort** — peta malam gelap elegan dengan tata letak 39 ikon/landmark tetap 100% sejajar koordinat asli GT4.
   - Panel *Header*, *DateUS*, dan *NoticeBase* gelap bergaya obsidian, koin kredit `Cr.` emas metalik, serta kursor pointer putih-perak presisi ala GT7.
3. **Arcade Mode (`arcade.gpb`):**
   - Dial roda kategori **Obsidian Dark Glass** (`mask_mesh` + kuadran & arc tajam), ikon 2P/Multi bersih, sementara klip video 4 sudut asli (`category.pss`) tetap berjalan hidup.
4. **Home Garage (`home.gpb`):**
   - Latar garasi gelap (`home_garage_bg0/1`) agar mobil dan teks spesifikasi tampil kontras.

### B. Hook Engine C++ Mod-Aware (`GT4-SpecII-Revisited-Offline`, commit `2cfc492`)
Agar teks gelap bawaan GT4 tidak tenggelam di latar gelap, engine secara otomatis mendeteksi apakah mod tekstur aktif (`texture_pack::current_pack()->contains(...)` dan `vfs_->exists("mpeg/main/start_game.png")`):
- **Latar Still Title Screen (`src/gt4r/app/menu_movies.h/.cpp`):** memuat `mpeg/<root>/<name>.png` dari VFS mod dengan *aspect-fill* sebelum memutar `.pss`.
- **Kontras Otomatis Menu Asli (`src/gt4r/app/menu_page_drawer.h`):**
  - Label tempat di World Map otomatis berubah jadi teks putih dengan pil gelap tipis.
  - Kotak info *NoticeBase* berubah menjadi obsidian gelap, *DateUS* menjadi kaca gelap, dan *Title veil* dipergelap.
  - Teks *SpecII* & *Category GameName* di Arcade berubah putih, warna kuadran ditingkatkan (`×1.45`) agar hidup di dial gelap.
- **Badge & Identitas (`src/gt4r/menu/title_page.cpp`, `src/gt4r/app/screen_menu_viewer.cpp`):** subjudul Title menjadi **`D-Spec 7`** dan tombol pojok menu menjadi pil kaca gelap **`D-Spec 7`**.

### C. Perombakan Hub `[SELECT] GT4 D-Spec 7` (`screen_hub.cpp` & `dspec_ui.cpp`)
- **Full-screen Widescreen:** `follows_aspect()` diaktifkan khusus tema GT7 sehingga tidak ada lagi bingkai hitam di kanan-kiri pada layar lebar Galaxy Z Fold 6.
- **Bebas "AI Slop":** seluruh garis biru/merah mencolok dan grid 11 kotak warna-warni dihapus; diganti gaya **monokrom kaca gelap minimalis** dengan hero 1280×720 terbuka bersih (`packaging/hero_gt7.png`).
- **Tata Letak Baru:** brand di kiri atas, tombol bahasa **`EN | ID`** di kanan atas, tombol utama di tengah, *6-tile dock* ringkas di bawah (`Mods`, `Settings`, `Controls`, `Saves`, `Create Event`, `More...`), dan laci melayang **`Tools & Utilities`** saat menekan `More...`.

---

## 3. Cara Pasang & Aktivasi di HP (Samsung Galaxy Z Fold 6)

1. **Update APK (`in-place`, tanpa uninstall):**
   - Unduh **`GT4-D-Spec-7-arm64.apk`** terbaru dari Google Drive (`Project Mod GT4 R by Decol`) atau GitHub Releases (`offline-latest`).
   - Tap file APK lalu pilih **Update** *(tanda tangan keystore sama persis dengan versi `6741c90`, save & mod lama aman)*.
2. **Pasang Mod Tekstur In-Game:**
   - Unduh **`GT7_Dark_UI_Decol_v1.0.zip`** dari Google Drive (`Project Mod GT4 R by Decol`).
   - Buka **GT4 D-Spec 7 → `Mods` → `Install a mod`** → pilih `GT7_Dark_UI_Decol_v1.0.zip` dan pastikan **tercentang/aktif**.
3. **Verifikasi 2 Pengaturan Penting:**
   - Masuk **`Settings → Mod` (tab `Mod`)** → pastikan **`Texture packs`** = **`The mods' textures`** *(dan baris mod menampilkan `Used 1 file, 45 textures`)*.
   - Masuk **`Settings → Display`** → pastikan **`Menu style`** = **`GT7 Dark Glass`**.
4. **Restart game** sekali agar seluruh tekstur menu dan latar Title 1080p termuat penuh.

---

## 4. Checklist Pengujian Visual di HP (Final — Samsung Galaxy Z Fold 6)

- [x] **Title Screen:** latar studio gelap 1080p tampil penuh, logo GT4 putih terang, subjudul `D-Spec 7`, versi `v1.10` jelas, & label **`D-Spec 7 Settings`** sudah terpasang.
- [x] **GT Mode World Map:** peta malam **2880×2160** tajam, seluruh 39 label tempat putih terbaca jelas di atas pil gelap, kursor GT7 tajam, *NoticeBase* obsidian, & koin `Cr.` emas.
- [x] **Arcade Mode (`Mode Selection`):** judul tengah **`Mode Selection`** putih bersih dengan bayangan halus, 4 kartu kaca gelap + ikon putih di atas latar studio gelap.
- [x] **Arcade Mode (`Single Race`):** dial kategori obsidian gelap, teks putih jelas, 4 warna kuadran hidup, & 4 klip video sudut tetap berjalan.
- [x] **Arcade Mode (`Course Select`):** kotak frame kaku `hidemovie0..3` sudah hilang, preview sirkuit tampil *full-screen widescreen* bersih.
- [x] **Hub `[SELECT] D-Spec 7`:** *full-screen widescreen* tanpa *black bar* samping, monokrom kaca gelap bersih (bebas *"AI slop"*), *6-tile dock* + laci `More...` (`Tools & Utilities`).

### Checksum File Final
- **`GT4-D-Spec-7-arm64.apk`** (commit `60a2472`): `75a477c2e90a7d92d6cd93c0448f6bde5f4022bd2b0195b98a624b7e10e7f35b`
- **`GT7_Dark_UI_Decol_v1.0.zip`**: `c46bb48e514fd86ff29ae6695988c3ea7b9d21239e1f866a7a851b17f2a2d472`

### Catatan Opsional (Jika Suatu Saat Mau Revisi `v1.1`)
- Menggelapkan latar kotak-kotak abu di menu **`Options`** in-game agar senada dengan **`Online Leaderboard`**.
- Menghaluskan *halo* abu-abu tipis di luar lingkaran roda **`Single Race`**.
