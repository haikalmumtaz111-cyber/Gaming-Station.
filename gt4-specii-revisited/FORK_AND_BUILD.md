# Panduan Fork & Compile APK — `GT4 R-Spec Offline`

Catatan teknis pembuatan **fork Android side-by-side** (`GT4-SpecII-Revisited-Offline`), asal-usul modifikasi **AI `+20%` tire grip**, ekstensi **Custom HUD F1 2026**, serta alur **compile APK otomatis via GitHub Actions** (`offline-android.yml`).

---

## 1. Latar Belakang & Identitas Fork

Fork ini awalnya dibuat untuk mengatasi **bonus cheat grip `+20%`** yang di-*hardcode* pada AI di mode Arcade GT4, sekaligus agar APK hasil modifikasi bisa terpasang **berdampingan (*side-by-side*)** tanpa menimpa maupun bentrok dengan **GT4 R-Spec** resmi di Galaxy Z Fold 6. Setelah berhasil, fork ini juga dipakai sebagai basis eksperimen **Custom HUD F1 2026**.

| Komponen | Nilai |
|---|---|
| **Repo Fork** | `haikalmumtaz111-cyber/GT4-SpecII-Revisited-Offline` |
| **Package ID** | `org.gt4revisited.gt4r.specii.offline` |
| **Nama Launcher** | **GT4 R-Spec Offline** |
| **ABI Target** | `arm64-v8a` |
| **Release Tag** | `offline-latest` (`GT4-R-Spec-Offline-arm64.apk`, Drive ID `1AEMi8aPFq1BXaUyznDLvrgNwMxgy10Rb`) |
| **Commit Engine Terbaru** | `f59f6ff` |

---

## 2. Riwayat Commit Utama pada Fork

| Commit | Perubahan Utama |
|---|---|
| **`57ae933`** | **Awal mula fork:** menambahkan kontrol **`AI tire grip`** (default **`0% Fair`** untuk mematikan bonus `+20%` grip AI Arcade; bisa diatur `-20%` s/d `+15%` atau vanilla `+20%`) dan **`AI pace`** (`75%`–`110%`) di **Quick race** & **Settings → Disc & saves**, plus identitas *side-by-side* **GT4 R-Spec Offline** dan workflow `.github/workflows/offline-android.yml`. |
| **`1cebb4c`** | `f1_style` leaderboard (relative gap, badge ban, Fastest Lap ungu) & 3-sektor real-time (Opsi B). |
| **`43fdefe`** | Tower kaca 2-kolom F1 26, ikon ban Pirelli HD, `throttle_pct`, badge `S1/S2/S3` di minimap. |
| **`1ad523c`** | Fix urutan deklarasi `sector_dots` setelah `HudState::Dot`. |
| **`f1e830a`** | Dukungan **Custom HD PNG Font Atlas** (`font_<slot>.{png,txt}`) & auto-zoom minimap statis. |
| **`4330161`** | Fix pembacaan piksel `Tex1::Image::rgba` sebagai `u32` untuk `map_trim`. |
| **`f59f6ff`** | Telemetri visual F1 2026 (`ers_batt`, `ers_state` 6-state, `s_mode`, `s_mode_dist`, `overtake_dist`), **minimap pita trek berputar dinamis** (`dynamic = yes`), tab stopwatch Fastest Lap, dan fix dash kosong ASCII `0x7F` (`-'--.---` di Lap 1). |

### File Kunci yang Diubah di Commit Awal (`57ae933`)
- **Identitas aplikasi (side-by-side):** `android/app/build.gradle`, `android/app/src/main/AndroidManifest.xml`, `android/app/src/main/res/values/strings.xml`, `android/app/src/debug/res/values/strings.xml`, `src/gt4r/app/app_identity.h`
- **Logika AI grip & pace:** `src/gt4r/app/offline_ai.h`, `src/gt4r/app/race_world.cpp`, `src/gt4r/app/screen_race.cpp`
- **UI pengaturan di game:** `src/gt4r/app/screen_quick_race.cpp`, `src/gt4r/app/screen_settings.cpp`
- **CI/CD Android APK:** `.github/workflows/offline-android.yml`

---

## 3. Alur Compile APK di GitHub Actions (`offline-android.yml`)

Setiap kali ada `push` ke branch `main` (atau dijalankan manual lewat **`workflow_dispatch`** di tab **Actions**), GitHub Actions akan otomatis membangun APK Android `arm64-v8a` dengan alur berikut:

1. **Runner & Cache:** `ubuntu-24.04` dengan **Java 21 (Zulu)**, cache **Gradle** (`gradle-offline-*`), dan cache **ccache** (`1G`, `ccache-offline-arm64-*`) agar build ulang jauh lebih cepat.
2. **Checkout rekursif:** `actions/checkout@v4` dengan `submodules: recursive`.
3. **Install Toolchain Native:** mengunduh **Android NDK `27.0.12077973`** dan **CMake `3.22.1`** via `sdkmanager`, lalu menjalankan `android/fetch-sdl.sh` untuk mengambil **SDL3**.
4. **Build Gradle:**
   ```bash
   ./gradlew --no-daemon assembleDebug -PcompilerLauncher=ccache -Pabis=arm64-v8a
   ```
5. **Verifikasi Otomatis (`apksigner` & `aapt2`):**
   - Mengecek file `android/app/build/outputs/apk/debug/app-debug.apk`.
   - Memverifikasi tanda tangan & mencetak sertifikat dengan `apksigner`.
   - Memastikan **`package: name='org.gt4revisited.gt4r.specii.offline'`** dan **`application-label:'GT4 R-Spec Offline'`** lewat `aapt2 dump badging`.
   - Menyalin ke `GT4-R-Spec-Offline-arm64.apk` dan mencetak ukuran serta `sha256sum`.
6. **Publikasi:**
   - Upload sebagai GitHub Actions **Artifact** (`GT4-R-Spec-Offline-arm64`, retensi `30 hari`).
   - Memperbarui (*clobber*) **GitHub Release** dengan tag **`offline-latest`** sebagai tautan unduh langsung.

---

## 4. Catatan Penting: *Signing Keystore* & Update APK

Saat ini workflow memakai **`assembleDebug`** tanpa keystore tetap, sehingga runner `ubuntu-24.04` membuat *debug keystore* baru setiap kali build dijalankan.

- **Dampaknya di HP:** jika mencoba menimpa APK lama dengan APK baru dari run CI berbeda, Android akan menolak (*signature mismatch*).
- **Solusi sementara:** **uninstall** dulu `GT4 R-Spec Offline` versi lama sebelum install APK baru *(pastikan backup file save/konfigurasi jika perlu; folder mod/data eksternal yang di luar sandbox aplikasi tidak terdampak)*.
- **Solusi permanen (backlog):** simpan 1 file `.jks` keystore tetap di **GitHub Secrets** (base64 + password + alias), decode ke file sementara saat job CI berjalan, dan konfigurasi `signingConfigs` di `android/app/build.gradle` supaya update APK berikutnya bisa langsung **Update / timpa** tanpa uninstall.

---

## 5. Cara Edit & Trigger Build Ulang

1. Ubah kode di repo `haikalmumtaz111-cyber/GT4-SpecII-Revisited-Offline` (branch `main`).
2. `git commit` dan `git push origin main` — workflow **`Build Offline Android APK`** akan otomatis berjalan (`concurrency` otomatis membatalkan run lama di branch yang sama agar hemat kuota menit Actions).
3. Setelah hijau, unduh `GT4-R-Spec-Offline-arm64.apk` dari halaman **Releases (`offline-latest`)** atau tab **Actions → Artifacts**.

---

## 6. Backlog Fork Berikutnya

- [ ] **Fixed signing keystore** di GitHub Actions Secrets agar APK bisa di-update langsung tanpa uninstall.
- [ ] **Lokalisasi Bahasa Indonesia** untuk seluruh menu `GT4 R-Spec` dengan toggle `Indonesia / English`.
- [ ] **Polish engine untuk HUD `v2.3`** (penyesuaian proporsi font agar tidak gepeng di layar lebar, alignment vertikal banner `OVERTAKE`/`S MODE`, dan dukungan indikator keausan ban kustom).
- [ ] **Opsional:** sinkronisasi perubahan dari repo upstream GT4 SpecII Revisited saat ada rilis besar baru.
