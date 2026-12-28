# Panduan GT4 SpecII Revisited (Android / Samsung Galaxy Z Fold 6)

Panduan lengkap instalasi, optimasi grafik & baterai, kontrol layar sentuh, tips gameplay, hingga workaround bug dikenal pada **GT4 SpecII Revisited `v1.1.1`**.

---

## 1. Instalasi di Samsung Galaxy Z Fold 6

1. Nonaktifkan sementara Samsung **Auto Blocker** (di *Settings → Security and privacy → Auto Blocker*) sebelum memasang APK resmi `gt4r-specii-android.apk` (`v1.1.1`) dari repositori [sxdot/GT4-SpecII-Revisited](https://github.com/sxdot/GT4-SpecII-Revisited).
2. Setelah terpasang, buka aplikasi dan pilih disc image legal *Gran Turismo 4 Spec II v1.10* (`SCUS-97436`) di menu **`Disc & saves`** sampai status verifikasi terbaca **`complete`**.
3. Game berjalan secara native menggunakan **Vulkan** di Android — tidak membutuhkan emulator PS2 maupun file BIOS.

---

## 2. Konfigurasi Grafik & Baterai (`Settings → Display`)

### Profil Harian / Hemat Baterai (Adem & 60 FPS)

Cocok untuk balapan siang/sunset atau sesi bermain panjang tanpa bikin HP cepat panas:

- **`Frame rate`**: **`60 fps`** *(jangan biarkan jalan di 120Hz karena menguras baterai hampir 2× lipat)*
- **`VSync`**: **`Lowest input delay`**
- **`Lighting & shading`**: **`Original`** atau **`HDR & bloom`**
- **`Ray tracing`**: **`Off`**
- **`3D resolution`**: sekitar **`720p`–`1080p`** (hindari native penuh)
- **`Dynamic resolution`**: **`On`** *(diaktifkan)*
- **`Anti-aliasing`**: **`Off`** atau **`2x`**
- **`Anisotropic filtering`**: **`16x`**
- **`Texture compression`**: **`On`**
- **`Generate LODs for mod cars`**: **`On`**
- **`Tire spray & dust`**: **`Original`**
- **`Car detail in races`**: **`Original`**
- **`Draw distance in races`**: **`Original`**
- Di **`Custom race`**, disarankan **`Opponents`**: **11–15 mobil** agar beban CPU/GPU lebih ringan dibanding 32 mobil.

### Profil Balap Malam / Sinematik

Gunakan profil ini saat balapan malam agar sorotan lampu depan mobil benar-benar menyinari aspal (~50 meter) dan memunculkan bayangan dinamis:

- **`Lighting & shading`**: **`Full`** *(wajib nyala agar lampu depan/rem dinamis aktif dan opsi `Ray tracing` terbuka)*
- **`Ray tracing`**: **`Shadows only`** *(paling ringan di HP tetapi sudah memberikan sorotan lampu jarak jauh + bayangan ray-traced; naikkan ke **`Standard`** jika FPS masih stabil untuk pantulan ray-traced)*
- **`Weather effects`**: **`Full`** *(memastikan efek gelap malam, hujan, dan petir dari mod sirkuit tampil maksimal)*

### Tips Khusus Samsung Galaxy Z Fold 6

- Saat bermain sambil mengisi daya (terutama dengan profil **`Full` + `Ray tracing`**), aktifkan fitur **Jeda Pengiriman Daya USB (*Pause USB Power Delivery*)** di **Samsung Game Booster** (menggunakan charger PD/PPS 25W+). Daya listrik akan langsung mengalir ke mesin tanpa membebani baterai sehingga suhu lebih adem dan baterai lebih awet.

---

## 3. Konfigurasi Kontrol Touchscreen & Handling

### `Settings → Controls → Touch screen`

- **`Layout`**: bebas **geser (drag)**, **ubah ukuran** (*pinch* atau `-` / `+`), dan **sembunyikan** tombol yang tidak dipakai (cocok untuk setup 3–4 jari).
- **`Steering`**: **`Drag on the left half`** dengan **`Steering drag for full lock`**: **`18%`–`22%`** *(hindari nilai terlalu kecil seperti 10% bila mobil sering full lock mendadak dan ban mudah berdecit)*.
- **`Pedals`**:
  - **`Higher on the pedal, harder`**: memungkinkan modulasi gas/rem bertahap (pastikan menekan bagian **paling atas** kotak **`BRAKE`** untuk *hard braking* penuh).
  - **`Always all the way`**: sekali sentuh langsung 100% (simpel untuk rem, tetapi wajib menyalakan **`TCS`** agar tidak mudah spin saat menekan **`GAS`**).
- **`Look around`**:
  - **`Drag sideways on the open screen`**: bisa geser kamera kiri/kanan dengan menyeret area kosong layar saat *chase* / *in-car view*.
  - **`Off`**: jika tidak ingin kamera tergeser tidak sengaja saat balapan.

### `Settings → Controls → Player 1's controls`

- **`Steering dead zone`**: **`0%`**
- **`Steering response`**: **`0.75`–`1.00`** *(turunkan ke `0.75–0.85` jika belok terasa terlalu menyentak)*
- **`Active steering`**: **`Helps against spins`** *(sangat membantu menstabilkan mobil RWD bertenaga besar seperti GT3/Hypercar maupun Porsche `RR`)*

---

## 4. Gameplay: AI, Ban, Pit Stop, Rem, Kamera, Suspend, & Online

### Menyeimbangkan AI di `Quick race → Custom race` (hingga 32 mobil)

- Pada mode Arcade / `Custom race`, AI bawaan GT4 otomatis mendapatkan **bonus grip ban +20%**, menggunakan ban **`Racing: Hard (RH)`**, dan tidak memiliki slider skill AI (`Fill the grid like Arcade` `-10..+10` hanya menentukan jenis mobil lawan, bukan kemampuan nyetirnya).
- **Cara mengimbangi di `Quick Tune-up` (sebelum start balapan):**
  - Naikkan **`Power`** ke **`+10%`–`+20%`**
  - Turunkan **`Weight`** ke **`-10%`**
  - Ubah **`Your place`** ke **`1st (pole)`** atau posisi depan.
- **Alternatif dengan slider skill AI:** gunakan **`Event creator`** (maksimal **6 mobil** / 5 lawan). Di dalam **`Race 1`**, atur **`Skill`** ke **`Easy`**, **`Normal`**, atau **`Hard`**, lalu pilih mobil mod bebas di menu **`Opponents`**.

### Ban & Pit Stop

- Untuk balapan panjang dengan `Tire Wear` aktif, gunakan **`Racing: Medium (RM)`** atau **`Racing: Hard (RH)`** agar keausannya seimbang dengan AI. Hindari **`Racing: Super Soft (RSS)`** karena cepat habis dalam 2–3 lap.
- **Agar AI ikut masuk pit di `Custom race`:**
  1. Buka **`Play`** → **`Options`** → **`Arcade`** (menu bawaan GT4, bukan Settings GT4R).
  2. Ubah **`Tire Wear`** menjadi **`Strong`** (atau `Mild`).
  3. Mainkan balapan cukup panjang: sekitar **15–20 lap** di sirkuit standar (Suzuka/Fuji/Laguna Seca) atau **3–6 lap** di sirkuit panjang (Nürburgring/Le Mans).
  *(Catatan: `Circuit de Valencia` / `tt_valencia` tidak memiliki jalur pit.)*
- **Perbedaan kelas mobil (`Normal` vs `Race`):** mobil jalan raya kelas **`Normal`** (contoh: `911 GT3 RS Weissach '23`) di `Custom race` maksimal hanya membuka ban **`Sports: Soft (SS)`**. Mobil kelas **`Race`** (contoh: `911 GT3 R`, `296 GT3`, Hypercar) otomatis membuka ban **`Racing`** (`RSH` sampai `RSS`).

### Titik Rem (Tanpa Racing Line)

- GT4 tidak menyediakan garis *Racing Line* di balapan biasa (garis tersebut hanya muncul di **License Test B & A**).
- Gunakan **angka gigi merah berkedip** (*Suggested Gear* di sebelah kiri indikator gigi): begitu angka mulai berkedip, langsung lakukan *hard braking* selagi mobil lurus.
- Manfaatkan papan jarak **`200m / 150m / 100m`** di pinggir lintasan (untuk GT3/Hypercar, patokan aman biasanya di `150m` untuk tikungan tajam atau `100m` untuk tikungan sedang), serta lampu rem mobil AI di depan sebagai panduan saat menghafal sirkuit baru.

### Suspend & Resume Race (`v1.1.1`)

- **Menyimpan di tengah balapan:** tekan **Pause (`||` / `START`)** → **`EXIT`** → pilih **`Suspend & Exit`**. *(Disarankan menunggu animasi pit stop selesai terlebih dahulu.)*
- **Melanjutkan:** buka kembali game → di GT4R menu utama akan muncul **`Resume race`** (di atas `Quick race`) → pilih balapan → **`Resume`**.
- Jangan menghapus atau mengubah daftar mod sebelum balapan yang di-suspend selesai dimainkan.

### Online Battle

- Masuk lewat **`GT4R menu → Online battle`** (otomatis terhubung ke relay **`relay.gtmods.site`**, tanpa perlu port forwarding).
- Mendukung **auto-download mobil mod** antar pemain di dalam lobby.
- Membutuhkan minimal **2 pemain manusia** untuk mulai balapan dan versi disc yang sama.
- Opsi yang tersedia di lobby: **`Internet Lobbies`** (room publik), **`Create a Session`** (dapatkan kode room), **`Join with a Code`**, dan **`Local Network`** (LAN/Wi-Fi).

### Kamera & Replay

- Kamera custom (**`Settings → Views & replays → New camera`**) hanya berfungsi saat mengemudi sendiri (**A-Spec**), tidak aktif di Replay maupun B-Spec.
- **Saat menonton Replay:**
  - Tekan **`□`** (*Square*) untuk mengganti style tampilan (mode normal / tanpa HUD / *Dive*).
  - Tekan **`✕`** (*Cross*) untuk beralih antara kamera TV pinggir trek dan kamera *Ride-On* di mobil.
  - Saat di *Ride-On*: **`R1`** mengganti 5 sudut kamera, **`L1`** membalik arah depan/belakang, **`L2`/`R2`** kamera samping kabin, tahan Kiri/Kanan untuk menengok samping.
  - Tahan **`△`** (*Triangle*) saat kamera TV pinggir trek untuk zoom-in.
- Aktifkan **`Settings → Views & replays → Views: All`** bila ingin kamera TV pinggir trek ikut tersedia lewat tombol **`CAM`** saat B-Spec / balapan.

---

## 5. Bug Dikenal di `v1.1.1` & Workaround

### 1. Freeze / Tidak Merespons Saat Tap `Search` di `Find a car`
- **Penyebab:** bug input sentuh Android pada `car_picker.cpp` di `v1.1.1` (keyboard internal menerima daftar pointer kosong sehingga input sentuh terkunci).
- **Workaround:** jangan tap kolom **`Search`**. Cari mobil lewat tab **`Makers`**, nyalakan filter **`Race cars only: On`**, atau gunakan tab **`Favorites`**.

### 2. Overlay `darkness` Kepotong di Sisi Kanan / Portrait Saat `SAVE` di Photo Mode
- **Penyebab:** bug koordinat pada `weather.cpp` — lapisan gelap digambar dari `x = 0` selebar bingkai foto alih-alih mengikuti tepi bingkai yang terpusat di tengah layar letterbox (layar luar Z Fold 6 rasio `22:9` vs bingkai `16:9` / portrait).
- **Workaround:**
  - Untuk foto `16:9`: geser mobil agak ke kiri saat memotret, lalu **crop ~20% sisi kanan** di Galeri.
  - Untuk hasil `SAVE` bersih tanpa crop: buka game dalam mode **Jendela Mengambang (*Pop-up View*)** Samsung dan atur ukurannya pas rasio **`16:9`** (tanpa garis hitam) sebelum menekan **`SAVE`**.
  - Atau gunakan resep sirkuit **Sunset / Golden Hour** (tidak memakai `[weather] darkness`, sehingga foto 100% bersih di semua rasio).

### 3. Melihat Hasil Foto Free Photo Mode di Android
- Foto tersimpan sebagai PNG di folder **`GT4 SpecII Revisited > screenshots`**. Gunakan aplikasi *Files* shortcut atau *Material Files* (melalui Storage Access Framework) untuk membukanya.
