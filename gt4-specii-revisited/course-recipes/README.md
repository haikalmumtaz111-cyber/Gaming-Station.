# Course Recipes — AllWeatherTracksPack (24 Sirkuit)

Koleksi **24 resep mod sirkuit (`.ini`)** untuk **GT4 SpecII Revisited** — menggabungkan 6 sirkuit ikonik dengan 4 variasi waktu & cuaca (*Sunset*, *Golden Hour*, *Night*, dan *Night Rain*).

## Cara Kerja Course Recipes

**Course Recipes** adalah fitur bawaan engine **GT4 SpecII Revisited** yang meracik ulang aset sirkuit yang **sudah ada di dalam disc GT4** (tanpa Blender atau unduhan besar):

- Bagian lintasan & hutan diambil dari `[course] base`.
- Langit, warna pencahayaan, dan pemicu lampu mobil otomatis diambil dari `[parts] sky` & `environment`.
- Kondisi aspal basah diambil dari `[conditions] road = wet` + `like = tsukuba_wet`.
- Efek hujan, petir, suara hujan/guntur, serta filter gelap malam diatur di `[weather]`.

---

## Daftar Kode Internal GT4 (Terverifikasi)

### Base Sirkuit (`[course] base = ...`)

| Sirkuit | Kode Internal | Keterangan |
|---|---|---|
| Nürburgring Nordschleife | `nurburgring` | Layout penuh Nordschleife |
| Circuit de la Sarthe 24H (Le Mans Modern) | `sarthe24` | Ada 2 chicane di Mulsanne Straight (dipakai WEC modern) |
| Circuit de la Sarthe 24H Klasik (No Chicane) | `sarthe_old24` | Lurus pol 6 km tanpa chicane (era pra-1990) |
| Laguna Seca Raceway | `laguna` | — |
| Fuji Speedway 2005 F | `new_fisco` | Layout modern (dipakai di pack ini) |
| Fuji Speedway 2005 GT | `new_fisco_gt` | Alternatif layout GT dengan chicane tambahan |
| Suzuka Circuit | `suzuka` | Layout full GP |
| Circuit de Valencia (Ricardo Tormo) | `tt_valencia` | Khusus disc Spec II (*catatan: tidak memiliki jalur pit*) |

### Langit, Pencahayaan, & Aspal Basah

| Kode | Efek | Catatan |
|---|---|---|
| `seattle` | Sunset / Senja oranye pekat | Lampu mobil otomatis nyala, **tanpa** `[weather] darkness` (aman untuk Photo Mode) |
| `motegi` | Golden Hour / Sore keemasan | Matahari rendah cerah, lampu mobil otomatis nyala |
| `route5` | Malam hari | Langit malam + pemicu lampu depan & belakang mobil |
| `tsukuba_wet` | Setting aspal basah & refleksi | Digunakan pada `like = tsukuba_wet` bersama `road = wet` |

---

## Isi Pack `AllWeatherTracksPack` (6 Sirkuit × 4 Kondisi = 24 File)

1. **Nürburgring** (`nurburgring`) — Sunset, Golden Hour, Night, Night Rain
2. **Le Mans 24h** (`sarthe24`) — Sunset, Golden Hour, Night, Night Rain
3. **Laguna Seca** (`laguna`) — Sunset, Golden Hour, Night, Night Rain
4. **Fuji Speedway** (`new_fisco`) — Sunset, Golden Hour, Night, Night Rain
5. **Suzuka Circuit** (`suzuka`) — Sunset, Golden Hour, Night, Night Rain
6. **Circuit de Valencia** (`tt_valencia`) — Sunset, Golden Hour, Night, Night Rain

---

## Cara Build `.zip` & Memasang di GT4

### Opsi 1 — Otomatis via Termux (Android)

Jika baru pertama kali memakai Termux untuk mengakses penyimpanan HP, jalankan dulu:

```bash
termux-setup-storage
```

Lalu jalankan skrip builder dari folder ini:

```bash
chmod +x build_pack_termux.sh
./build_pack_termux.sh
```

File output otomatis dibuat di `Download/AllWeatherTracksPack.zip` (di Termux) atau di folder saat ini jika dijalankan di Linux/desktop.

### Opsi 2 — Manual via ZArchiver

1. Salin folder `AllWeatherTracksPack` ke folder `Download` di HP.
2. Buka **ZArchiver → Download**, tahan folder **`AllWeatherTracksPack`**.
3. Pilih **Kompres ke `.zip`** (`AllWeatherTracksPack.zip`).

### Cara Pasang di Game

1. Buka **GT4 SpecII Revisited → `Mods` → `Install a mod`**.
2. Pilih **`AllWeatherTracksPack.zip`**.
3. Pastikan **`Settings → Display → Weather effects`** di-set ke **`Full`**.
4. Semua 24 sirkuit langsung muncul di bagian paling bawah daftar **`Quick race → Custom race → Course`**.

---

## Tips Penyesuaian

- **Mengatur tingkat gelap malam (`darkness`):** rentang `0.0` (terang) hingga `1.0` (gelap pekat). Nilai bawaan di pack ini `0.65`. Turunkan ke `0.50–0.55` jika tikungan terasa terlalu gelap, atau naikkan ke `0.70–0.72` untuk suasana malam lebih pekat bersama `Lighting & shading: Full` + `Ray tracing: Shadows only`.
- **Menjaga pantulan lampu di aspal basah:** pastikan nama file `.ini` untuk varian hujan tetap mengandung kata **`_rain`** atau **`_wet`** (contoh: `lemans_night_rain.ini`), karena shader engine mengecek nama kursus untuk mengaktifkan refleksi jalan basah.
- **Photo Mode tanpa terpotong:** varian **Sunset** dan **Golden Hour** tidak menggunakan `[weather] darkness`, sehingga aman difoto di rasio `16:9` maupun portrait tanpa bug potongan tepi kanan.
