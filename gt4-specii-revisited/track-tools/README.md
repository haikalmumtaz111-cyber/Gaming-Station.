# Track Conversion Reference Tools (AC → GT4 R-Spec)

Folder ini menyimpan skrip referensi Python dari pipeline konversi sirkuit 3D **Assetto Corsa (`.kn5`) → GT4 SpecII Revisited (`v1.2.0-rc1`)** yang sudah teruji 100% di game.

> **Catatan:** Repo ini hanya menyimpan kode skrip teks — **tidak berisi file `.kn5`, `.glb`, `.crs`, tekstur, maupun arsip `.zip` mod**.

## File Referensi

- [`build_rbr_v1_2.py`](build_rbr_v1_2.py) — Skrip produksi final **Red Bull Ring 2021 (`v1.2`)**, mencakup seluruh komponen pipeline teruji:
  - Loader `.kn5` + ekstraksi 3-loop barrier walls presisi (`outer`, `inner+garages`, `pitwall island`) + verifikasi `0` wall crossing & `signed_area` pada `RNW4` terkompilasi.
  - Watertight smooth heightfield road (`STEP 3.0m`, tanpa kerb elevation bounce) + isolasi geometris `surface tarmac pit` (`0` bocor ke trek utama).
  - Polyphony-style sparse AI lines dengan *recursive tarmac-safe straight splitting* (`0 drops`, `0` off-tarmac straight) + patch tangen awal busur & `+15%` brake margin.
  - Full working pit stops (`ai line 3` `kPitLane`, 12-titik `ai line 4` `kPitStop`, 6 pit box `AC_PIT_*`).
  - Strip otomatis hidden AC spawn/timing helper cubes (`AC_START_*`, `AC_PIT_*`, `AC_TIME_*`, `AC_HOTLAP_*`, `AC_AB_*`).
  - Injeksi **Slot 33 (`GTCM` HUD minimap)**, **Slot 44 (`REP4` elevated F1 TV broadcast cameras)**, dan **Slot 48 (`REP4` scenic menu shots)**.
  - Optimasi frustum-culled tile (`250m`) & kompresi tekstur PNG sehingga stabil 60 FPS di HP dan ukuran `.zip < 32 MB`.

## Prasyarat Jalankan di Lingkungan Baru

- Python 3.12+ dengan `numpy`, `scipy`, `Pillow`
- Binary `gt4tool` dari rilis [`sxdot/GT4-SpecII-Revisited`](https://github.com/sxdot/GT4-SpecII-Revisited/releases) (`v1.2.0-rc1`)
- File mod Assetto Corsa terekstrak dari Google Drive folder `Circuit` (lihat [`../TRACK_MODDING.md`](../TRACK_MODDING.md) untuk daftar ID folder Drive & antrean sirkuit).
