# Catatan 3 Cara Bikin Mod Mobil — GT4 SpecII Revisited (`v1.1.1`)

Di **GT4 SpecII Revisited (`v1.1.1`)**, 1 mod mobil pada dasarnya hanya terdiri dari **2 komponen**:

1. **Model 3D bodi (`.glb`)** — bodi mobil dalam format *binary glTF* (opsional jika meminjam bodi bawaan disc).
2. **File teks spesifikasi (`.ini`)** — berisi mobil `donor` dari GT4, dimensi, berat, tenaga/kurva torsi, rasio gigi, ukuran ban, titik lampu (`[lamps]`), api knalpot (`[model] exhaust`), material/refleksi, hingga warna cat (`[paints]`).

Peran AI/skrip otomatisasi (Python/Blender/Termux) bukan menggambar mobil 3D dari nol, melainkan **menulis file `.ini`**, **merapikan orientasi/skala & membersihkan roda di `.glb`**, **mengompres tekstur PNG** agar enteng di HP, lalu **membungkusnya jadi `.zip`** siap pasang di **`Settings → Mods → Choose ZIP`**.

---

## Ringkasan 3 Cara Bikin Mod Mobil

| Cara | Tingkat | Butuh File 3D? | Hasil & Kegunaan |
|---|---|---|---|
| **Cara 1** | **Mudah** | Ya (`.glb` / `.gltf` / `.obj` / `.fbx`) | Mobil baru 3D lengkap + livery tajam (mis. dari Sketchfab) |
| **Cara 2** | **Lebih Mudah** | Pakai mod yang sudah ada | Gabung modpack rapi, kompres tekstur biar adem, atur BoP |
| **Cara 3** | **Sangat Mudah** | Tidak (100% teks `.ini`) | Modifikasi spek mobil GT4 menggunakan bodi donor bawaan disc |

---

## Cara 1 (Mudah): Bikin Mod Mobil 3D Baru dari Sketchfab (`.glb` → `.zip`)

Cocok jika ingin menambahkan mobil modern atau livery spesifik yang belum ada di game dengan hasil tajam setara mod komunitas.

### Alur Langkah

1. **Cari model 3D di Sketchfab**
   - Cek **lisensi** (mis. CC BY / CC BY-NC-SA) supaya tahu apakah wajib mencantumkan *credit* pembuat & batas non-komersial.
   - Cek jumlah **`Triangles`**: mobil bawaan GT4 jauh lebih ringan; jika model > `100k` triangles (mis. `300k–500k`), model perlu dioptimasi/*decimate* agar tidak bikin HP berat atau drop FPS saat balapan ramai.
2. **Download format `glb Original format`**
   - **Paling disarankan:** pilih **`glb Original format`** karena struktur mesh/node masih utuh sehingga 4 roda bawaan jauh lebih mudah dipisahkan/dihapus.
   - Alternatif: **`GLB Converted (1k / 4k)`** jika butuh ukuran download lebih kecil.
3. **Upload file `.glb` ke Google Drive** (mis. folder `GT4-Mods`) untuk diproses otomatis via Python/Blender menjadi paket siap pasang.
4. **Sesuaikan `.glb` dengan syarat teknis GT4R `v1.1.1`:**
   - **Konvensi glTF:** satuan **meter**, sumbu **`+Y` atas**, mobil menghadap **`+Z`**, titik origin `(0, 0, 0)` di permukaan tanah tepat di tengah *wheelbase* (antara roda depan & belakang).
   - **Hapus 4 roda bawaan** dari `.glb` (roda digambar, diposisikan, dan diputar oleh engine GT4R).
   - **Tekstur wajib PNG (8-bit atau lebih) dan di-embed** di dalam `.glb`. Tekstur JPEG atau file eksternal akan tampil **putih polos**. Kompres ke resolusi **1K–2K** agar ringan di RAM/VRAM HP.
   - **Penamaan material** agar shader GT4R aktif otomatis:
     - `paint` / `body` → cat bodi (bisa ganti warna lewat `[paints]`)
     - `glass` / `window` → kaca (refleksi & transparan)
     - `chrome` / `metal` → logam / krom
     - `brake` / `tail` → lampu rem (menyala saat mengerem)
     - `head` / `lamp` / `light` → lampu utama
   - **LOD (Level of Detail):** opsional buat node `LOD 0`, `LOD 1`, `LOD 2` di `.glb`. Jika hanya punya 1 level (> `20.000` triangles), aktifkan **`Settings → Display → Generate LODs for mod cars: On`**.
5. **Tulis file konfigurasi `.ini` & aset gambar:**
   - `mod.ini` (nama mod, versi, author, deskripsi, **termasuk credit pembuat model** sesuai lisensi CC).
   - `cars/<label>.ini`:
     - `[car]`: `donor` (wajib, ID mobil GT4), `name`, `maker`, `year`, `price`, dan **`category = racing`** untuk mobil balap (agar ban *Racing* terbuka di `Custom race`).
     - `[body]`: dimensi (`length_mm`, `width_mm`, `height_mm`, `wheelbase_mm`, `front_track_mm`, `rear_track_mm`, `weight_kg`, dll.).
     - `[powertrain]`, `[drivetrain]`, `[tires]`: tenaga (`power_ps` atau kurva torsi `rpm:Nm`), penggerak, rasio gigi, ukuran ban, `sound_id`.
     - `[model]`: `file = models/<label>.glb`, opsional `wheel`, `exhaust`, `wing`, `driver = no`.
     - `[lamps]`, `[paints]`, `[material.*]`, `[dealer]`: titik cahaya lampu, daftar warna, refleksi material, dan info dealer/thumbnail/logo PNG.
   - Thumbnail, picture showroom, atau logo PNG (opsional).
6. **Bungkus menjadi `.zip`** lalu pasang di game lewat **`Settings → Mods → Choose ZIP`**.

---

## Cara 2 (Lebih Mudah): Repack Modpack Custom / BoP / Kompres Mod yang Sudah Ada

Cocok jika sudah punya beberapa file mod (mis. dari `gtmods.site` atau modpack komunitas) dan ingin merapikan atau meringankannya.

- **Gabung jadi 1 modpack rapi:** satukan beberapa mobil dalam 1 folder/ZIP, dan bila perlu buatkan **1 dealer/maker khusus** lewat `makers/<key>.ini` supaya mudah dicari tanpa mencampur ke banyak brand.
- **Kompres tekstur PNG di dalam `.glb`:** turunkan resolusi tekstur besar (mis. 4K → 1K/2K) dengan skrip otomatis agar hemat VRAM, HP lebih adem, dan irit baterai saat balapan **15–32 mobil**. *(Bisa juga didukung opsi in-game **`Settings → Display → Texture compression: On`**.)*
- **Balance of Performance (BoP):** edit `power_ps`, `weight_kg`, `grip_pct`, atau rasio gigi di `cars/*.ini` agar kecepatan antar mobil dalam satu kelas (GT2/GT3/GT4/Hypercar) seimbang saat balapan bareng AI.

---

## Cara 3 (Sangat Mudah): Mod Mobil 100% Teks `.ini` (Bodi Donor GT4)

Mirip seperti membuat **Course Recipes**, tanpa file 3D baru sama sekali. Cukup `mod.ini` dan `cars/<label>.ini`.

- Pinjam bodi mobil bawaan disc GT4 dengan `donor = <label_disc>` (opsional `model = <label_disc_lain>` dan `fit_body = yes` agar bodi otomatis ditarik mengikuti dimensi `[body]`).
- Ubah bebas tenaga (`power_ps` atau `curve`), berat (`weight_kg`), rasio gigi (`gears`, `final_drive`), ukuran & grip ban (`[tires]`), suara mesin (`sound_id`), sampai membuka opsi sayap belakang (`allow_wing = yes`).
- File sangat kecil (hitungan KB) dan bisa langsung dibuat lewat Termux atau teks editor.

---

## Struktur Folder `.zip` Mod Mobil GT4R (`v1.1.1`)

```text
nama_modpack/
├── mod.ini                 # Metadata mod (nama, versi, author, credit, deskripsi)
├── cars/
│   └── <label>.ini         # Spek mobil (1 file per mobil; label a-z, 0-9, _, maks 40 karakter)
├── models/
│   └── <label>.glb         # Model 3D bodi (binary glTF, tekstur PNG embedded, tanpa roda)
├── makers/
│   └── <key>.ini           # Opsional: dealer/brand kustom baru
└── images/
    ├── <label>_thumb.png   # Opsional: icon mobil di daftar/database
    ├── <label>_pic.png     # Opsional: gambar showroom
    └── <key>_logo.png      # Opsional: icon/logo maker kustom
```

---

## Pitfall Umum yang Harus Dihindari

- **Tekstur JPEG atau file eksternal → mobil tampil putih polos.** Semua tekstur di `.glb` wajib **PNG embedded** dan hindari **PNG 1-bit** (gunakan 8-bit atau lebih).
- **Lupa menghapus 4 roda bawaan di `.glb` → roda dobel atau tidak berputar.** Hapus mesh roda/ban/kaliper yang menyatu sebagai roda sebelum diekspor.
- **Posisi sopir donor meleset** di bodi custom → tambahkan **`driver = no`** di bagian `[model]` agar figur sopir tidak tampil melayang/tembus bodi.
- **Titik `[lamps]` terlalu banyak** → jaga daftar tetap pendek (maksimal sekitar **6–7 titik** per `head` / `tail` / `brake`), karena game akan mengabaikan (*drop*) daftar lampu yang terlalu panjang. Lampu yang hanya menyala saat malam masuk ke `head` / `tail`, bukan `brake`.
- **Salah kategori mobil balap:** jika memakai `category = normal`, di `Custom race` ban hanya terbuka sampai kelas *Sports*. Untuk mobil balap (GT3 / GT2 / Hypercar), wajib pakai **`category = racing`** agar ban *Racing* (`RSH`–`RSS`) terbuka.
- **Wajib hormati lisensi model 3D:** untuk model berlisensi seperti **CC BY-NC-SA** (*Attribution-NonCommercial-ShareAlike*), selalu cantumkan credit pembuat asli di `mod.ini` dan gunakan secara non-komersial.

---

## Pelajaran Teknis dari 4 Build Kustom (*Decol GT3 Series*)

Beberapa masalah nyata yang ditemui saat mengonversi model Sketchfab / ACC ke GT4R dan solusinya:

1. **Skala ekspor sentimeter (`0.01x`):** beberapa model (mis. `amg_evo_3.glb`) terekspor hanya sepanjang `4,8 cm`. Wajib *bake* `Scale(100.0)` lalu pusatkan origin ke tengah wheelbase.
2. **Tekstur eksternal / DirectX kebalik vertikal:** PNG dari Assetto Corsa Competizione (ACC) sering terpisah dari `.glb` dan terbalik vertikal terhadap UV glTF. Sambungkan ulang ke material lalu lakukan `FLIP_TOP_BOTTOM` sebelum di-embed.
3. **PNG `1`-bit atau paletted (`P`):** overlay layar LCD dashboard dari model ACC sering memakai PNG `1`-bit atau paletted `P` yang gagal dirender / error validasi. Hapus overlay duplikat dan konversi semua tekstur tersisa ke **8-bit RGB PNG**.
4. **Mesh kaca atau sayap belakang menyatu di material lain:**
   - Pada **Toyota GR GT3**, kaca jendela belakang (*translucent*) sempat menyatu di `Body-Body` — pisahkan polygon transparan ke material kaca (`BLEND`) agar bodi cat tetap `OPAQUE`.
   - Pada **AMG GT3 NASA**, sayap belakang & endplate berlivery `NASA` / `SPACEX` menyatu di material `EXT_Carbon` — pisahkan ke `body_paint` supaya livery sayap muncul tajam.
5. **Kaca dobel & lampu redup:** hapus `INT_Windows` / `INT_Windshield` duplikat bagian dalam agar kaca tidak keruh; set material `head_lights` & `tail_brake_lights` ke `OPAQUE` dengan `lights_glass` bening (`alpha ~0.16`).
6. **Karakter mobil donor & `ASM`:**
   - `storm_v12_race_99` punya torsi bawah kuat (cocok untuk FR V8/V12 seperti AMG GT3 & GR GT3).
   - `nsx_r_proto_lm_01` berkarakter NA RPM tinggi (cocok untuk MR seperti Audi R8), tarikan awal lebih kalem kecuali ditambah kurva torsi V10 kustom & `final_drive` lebih pendek.
   - Saat tes akselerasi start, pastikan **`ASM`** dimatikan di **Driving Aids** agar tenaga awal tidak ditahan sistem.

