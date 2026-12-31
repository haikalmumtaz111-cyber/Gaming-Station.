# GT7 Dark Edition In-Game UI Mod & Hub Overhaul (`GT4 D-Spec 7`)

Dokumentasi teknis modifikasi **menu asli di dalam game Gran Turismo 4 Spec II v1.10** (*Title Screen*, *Gran Turismo Mode World Map*, *Arcade Mode*, *Garasi*, *Header*, & *Kursor*) menjadi gaya **GT7 Dark Edition**, sekaligus perombakan penuh layar **Hub `[SELECT] GT4 D-Spec 7`** agar *full-screen widescreen*, monokrom kaca gelap minimalis, dan bebas kesan *"AI slop"*.

---

## 1. File Rilis & Lokasi Unduh

| Komponen | Nama File | Ukuran | Google Drive ID (`Project Mod GT4 R by Decol`) | Keterangan |
|---|---|---|---|---|
| **APK Fork (Signed Release)** | `GT4-D-Spec-7-arm64.apk` | `41.9 MiB` | GitHub Releases `offline-latest` *(arsip Drive v1.0: `151ddfgXEDnzETrIukzhfe3j54KkxrSiL`)* | Commit `41579fd` (`offline-latest`), memuat **Native HD Menu UI v4** embedded permanen; langsung timpa/update tanpa uninstall dari versi signed `GT4 D-Spec 7` sebelumnya |
| **Mod Tekstur In-Game UI** | `GT7_Dark_UI_Decol_v1.0.zip` | `10.1 MiB` | `1Em8tT91h1NL4-JJ6q8N3W10AQy7wMof_` | 45 tekstur HD (`textures/*-<16hex>.png`) + latar Title 1080p (`files/mpeg/main/start_game.png`) + `mod.ini` *(untuk World Map 2880×2160, Garasi, & kursor GT7)* |
| **Skrip Builder Python** | [`tools/build_gt7_dark_ui_mod.py`](tools/build_gt7_dark_ui_mod.py) | `29 KB` | *(Tersimpan di repo ini)* | Mempaketkan aset ke format *native texture pack* GT4R (canvas full `fw×fh × scale` + 4px *edge-clamp*) |

> **Catatan Hak Cipta:** Aset tekstur hasil ekstraksi/modifikasi dan `.zip` mod tidak disimpan di Git `Gaming-Station.`; hanya kode skrip builder dan dokumentasi yang ada di repo ini. Aset HD kustom untuk Native Menu UI (`packaging/dspec_ui/`) tersemat langsung di APK `GT4-SpecII-Revisited-Offline`.

---

## 2. Apa Saja yang Berubah di Dalam Game?

### A. Native HD Menu UI v4 — Embedded Permanen di APK (`41579fd`, `dspec_menu_ui.h/.cpp`)
Mulai commit `67d11f2` → `85533cd` → `4288ab7` → `41579fd`, **4 layar utama `ArcadeProject`** dirender langsung secara **native HD full-widescreen** di dalam APK dengan **sudut lengkung *anti-aliased* SDF 9-slice mulus** (nol tepi bergerigi), **transisi *fade-to-black* anti-kedip**, dukungan tap layar sentuh + D-Pad/gamepad, suara asli GT4, dan switch bahasa **EN / ID**:

1. **Main Menu (`TopRoot` — Layout Asimetris Kiri Opsi B):**
   - Latar penuh **2 Porsche 911 GT3 RS** sunset (`title_bg.png`) dengan Porsche kanan tampil utuh di bawah logo **GRAN TURISMO 4 + `D-Spec 7` italic**.
   - Panel kaca kiri digeser aman dari D-Pad (`x ≈ 152`), tinggi baris seragam, pil putih-perak aktif mulus (*anti-aliased*), serta **strip deskripsi *auto-wrap* bebas `...`** di bawah panel.
2. **Arcade / Mode Selection (`GameRoot` — Layout Forza 5 Kartu):**
   - Latar **Porsche klasik bokeh** (`arcade_bg.png`) + 5 kartu aman dari D-Pad & `△ ○ × □`, header tombol emas **`MENU UTAMA`**, dan toggle `EN/ID`.
   - **Kartu `GARAGE`:** aman untuk garasi kosong (`0 cars`) maupun berisi mobil, dan menekan Back dari `HomeRoot`/`GarageRoot` **selalu kembali ke `Arcade Mode`** (tidak pernah nyasar ke GT Mode World Map).
   - **Kartu `ONLINE BATTLE`:** keluar dari lobi otomatis kembali ke **`Arcade Mode`** tanpa kedip `TopRoot`, dengan fokus konsisten.
3. **Single Race / Time Trial / 2-Player Battle (`CategoryRoot` — Rebuild Ide 3 Asimetris):**
   - Menghapus total 4 sayap chrome AI lama; diganti **panel kategori kaca kiri asimetris** (senada Main Menu Opsi B) dengan **pil aktif putih-perak**, **backdrop *full-bleed* `22:9` otomatis berganti foto per kategori**, kartu *Featured Category* di kanan atas, dan judul mode akurat (`SINGLE RACE` / `TIME TRIAL` / `2-PLAYER BATTLE`).
4. **Pilih Sirkuit (`CourseRoot` — Baru! Gaya Gran Turismo 7 Hero + Peta Sektor `S1 / S2 / S3`):**
   - **Background *full-bleed* `22:9` asli tiap sirkuit** (dari `TrackPreview` disc & mod — nol garis *mirror* samping!).
   - **Hero Kiri:** logo resmi sirkuit (jika tersedia) + nama sirkuit besar + panel spek kaca (`LENGTH` | `ELEVATION` | `BEST A-SPEC`) + **pilihan `NORMAL / REVERSE` interaktif gaya pill modern**.
   - **Peta Layout Sirkuit Kanan (`RNW4` Real-Time):** garis lintasan vektor berwarna **3 sektor asli (`S1` merah, `S2` cyan, `S3` emas)** lengkap dengan **badge anti-tumpuk `S1 / S2 / S3`**, titik Start/Finish, dan legenda bawah *(fallback otomatis ke peta `GTCM` bila sirkuit tidak punya `RNW4`)*.
   - **Carousel 5 Kartu Bawah:** thumbnail asli tiap sirkuit (bawaan & mod), nama + panjang lintasan, aman di antara D-Pad & tombol `△ ○ × □`.
5. **Transisi Fade Anti-Kedip (`tick_transition` / `render_fade`):**
   - Menahan layar hitam setelah tombol diklik hingga halaman GT4 benar-benar berpindah (`waiting_change`), lalu membuka halaman baru satu tarikan mulus (*zero double-flash*), termasuk *fade-in* halus saat kembali dari `Leaderboards`, `Saved Games`, dan `Hub`.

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
   - Unduh **`GT4-D-Spec-7-arm64.apk`** terbaru (`41.9 MiB`, commit `41579fd`) dari GitHub Releases (`offline-latest`).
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

> **Status terakhir (31 Des 2026):** APK **`41579fd`** (**UI v4**) sudah terbit di `offline-latest` dan lulus **uji coba singkat di Z Fold 6**. Siap dilanjutkan evaluasi detail (rekam video tes bila ada polesan kecil) pada sesi berikutnya.

- [ ] **Sudut Lengkung SDF Anti-Aliased:** verifikasi dekat di seluruh panel, pil aktif putih, tombol `HUB`, dan kartu melengkung (nol bergerigi).
- [ ] **Main Menu (`TopRoot` v4):** panel kiri 100% bebas dari D-Pad, deskripsi bawah bebas `...`, transisi fade halus anti-kedip.
- [ ] **Arcade Mode (`GameRoot` v4):** klik **`GARAGE`** lalu Back tidak nyasar ke GT Mode World Map; keluar **`Online Battle`** balik ke Arcade; fokus konsisten.
- [ ] **Category Select (`CategoryRoot` v4 — Ide 3):** list kaca kiri + backdrop berubah hidup per kategori, nol chrome AI slop, judul mode akurat.
- [ ] **Pilih Sirkuit (`CourseRoot` v4 — GT7 Hero):** background foto asli tiap sirkuit *full-bleed* `22:9` nol *mirror*, peta vektor **3 sektor `S1 / S2 / S3`** + Start/Finish akurat, pill **`NORMAL / REVERSE`** responsif, carousel 5 kartu bawah mulus.
- [x] **GT Mode World Map & Hub `[SELECT] D-Spec 7`:** terverifikasi mulus di Z Fold 6.

### Rilis Terbaru
- **APK (`GT4-D-Spec-7-arm64.apk`, commit `41579fd`):** `41.9 MiB` — [GitHub Releases `offline-latest`](https://github.com/haikalmumtaz111-cyber/GT4-SpecII-Revisited-Offline/releases/tag/offline-latest)
- **Mod Tekstur GT Mode (`GT7_Dark_UI_Decol_v1.0.zip`):** `c46bb48e514fd86ff29ae6695988c3ea7b9d21239e1f866a7a851b17f2a2d472`

### Rencana Tahap Berikutnya (**UI v5**)
1. **Evaluasi & polesan UI v4** hasil pemakaian penuh di Z Fold 6 *(termasuk opsional mengganti 4 foto latar kategori `World`/`Original`/`City`/`Dirt & Snow` jika ingin foto khusus)*.
2. **Rombak Pilih Mobil (`MakerRoot` / `CarRoot`)** agar senada dengan bahasa desain GT7 Dark Glass & font Barlow.
3. **Gelapkan latar menu `Options` in-game** dan pertimbangkan perapian **Pre-Race / Quick Tune** agar seluruh alur dari Main Menu → Balapan 100% modern & konsisten.
