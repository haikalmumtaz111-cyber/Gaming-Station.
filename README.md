# Gaming-Station.

Repositori pribadi sebagai hub dokumentasi untuk pasang-pasang dan optimasi game di HP Android — mencakup **port game PC/konsol ke mobile (native Android)** maupun **emulasi game PC lewat GameHub** — lengkap dengan catatan setting grafik/emulator, kontrol, mod, resep kustom, dan troubleshooting.

## Perangkat Utama

| Komponen | Detail |
|---|---|
| Perangkat | **Samsung Galaxy Z Fold 6** (Snapdragon 8 Gen 3 / Adreno 750, Android) |

## Daftar Game & Status Playability

| Game | Platform / Metode | Status | Dokumentasi |
|---|---|---|---|
| **GT4 SpecII Revisited (`v1.1.1` / `v1.2.0-rc1` / `Offline`)** | Native Android Port (Vulkan) | ✅ Playable (60 FPS + F1 26 HUD `v2.2` + Rotating Minimap + AI Balance + Mods) | [`gt4-specii-revisited/GUIDE.md`](gt4-specii-revisited/GUIDE.md) |
| **GTA V** | Port (PC-to-Mobile) | ✅ Lumayan Playable | *(Belum didokumentasikan)* |
| **F1 2021** | GameHub (PC Emulator) | ✅ Lumayan Playable | *(Belum didokumentasikan)* |
| **F1 2014** | GameHub (PC Emulator) | ✅ Lumayan Playable | *(Belum didokumentasikan)* |
| **Over The Hill** | GameHub (PC Emulator) | ✅ Lumayan Playable | *(Belum didokumentasikan)* |
| **Watch Dogs 2** | GameHub (PC Emulator) | ❌ Belum Playable | *(Perlu riset/setting lanjutan)* |

## Struktur Repositori & Konvensi Folder

Setiap game baru (baik port native maupun emulasi GameHub) disimpan rapi dalam satu folder tersendiri:

```text
<nama-game>/
├── GUIDE.md          # Cara pasang, setting grafik/emulator, kontrol, & troubleshooting
├── MODS.md           # Katalog mod pilihan / link sumber resmi (opsional)
└── configs/          # File konfigurasi, skrip, atau resep kustom (opsional, mis. course-recipes/)
```

### Folder yang Sudah Tersedia

- [`gt4-specii-revisited/GUIDE.md`](gt4-specii-revisited/GUIDE.md) — Panduan setup, grafik (Hemat Baterai vs Malam/Ray Tracing), kontrol layar sentuh, AI/Pit Stop, Online Battle, Suspend/Resume, dan workaround bug `v1.1.1`.
- [`gt4-specii-revisited/MODS.md`](gt4-specii-revisited/MODS.md) — Katalog mod pilihan (Sirkuit baru, WEC Hypercar, GT3, Porsche 911/992), patch mobil terbaru, **Custom HUD Mod Series** (`F1 TV Broadcast HUD` `v1.0`→`v2.2`, antrean GT3 ACC & WEC), dan fork **`GT4 D-Spec 7`** (commit `a512729`: **Native HD Menu UI v5** **11/14 halaman** + **`D-Spec 7 Settings` Opsi 2 GT7 Dark Glass Split-Deck** terverifikasi di HP, **Universal Real-Time FPV Cinema Drone Replay Camera**, AI difficulty, Bahasa EN/ID penuh, dan F1 2026 ERS/S-Mode telemetry + rotating track ribbon minimap).
- [`gt4-specii-revisited/CAR_MODDING.md`](gt4-specii-revisited/CAR_MODDING.md) — Catatan 3 cara membuat mod mobil sendiri (dari full 3D Sketchfab `.glb`, repack/kompres modpack, hingga mod teks donor `.ini`) dan checklist teknis GT4R.
- [`gt4-specii-revisited/TRACK_MODDING.md`](gt4-specii-revisited/TRACK_MODDING.md) — Panduan pipeline *clean-room* konversi sirkuit 3D **Assetto Corsa → GT4 R-Spec (`v1.2.0-rc1`)** (collision road/walls, AI Polyphony, pit stop, GTCM HUD minimap, kamera TV F1), kontrol replay, status sirkuit (**Final:** Sepang 2026 & Red Bull Ring 2021; **Tes awal OK / antre revisi:** Monaco 2022 `v1.1`, Monza 2025 `v1.0`, & Silverstone GP 2024 `v1.0`), dan antrean sirkuit berikutnya.
- [`gt4-specii-revisited/REPLAY_CAMERA_MODDING.md`](gt4-specii-revisited/REPLAY_CAMERA_MODDING.md) — Dokumentasi proyek kamera replay **`REP4` (`slot 44`)** & **Universal FPV Cinema Drone (`4a368d6`)**: audit lengkap **Sepang Day `v1.5`** + blueprint `rep4_cinematic.py` **`v3`**, serta proyek **Zero-Cut FPV Cinema Drone** (`referensisepang.mp4` → `rep4_fpv_drone.py` `v3.0` terverifikasi → native C++ universal di APK dengan kontrol `R1`/`L1`).
- [`gt4-specii-revisited/track-tools/`](gt4-specii-revisited/track-tools/) — Skrip referensi Python builder sirkuit 3D & generator kamera (`build_rbr_v1_2.py`, `build_monaco_v1_1.py`, `build_monza_v1_0.py`, `build_silverstone_v1_0.py`, `build_sepang_v1_4.py`, `rep4_cinematic.py`, `rep4_fpv_drone.py`) untuk dipakai ulang di proyek sirkuit berikutnya.
- [`gt4-specii-revisited/HUD_MODDING.md`](gt4-specii-revisited/HUD_MODDING.md) — Dokumentasi lengkap **Custom HUD Mod Series** (`F1 TV Broadcast HUD by Decol` `v1.0`→`v2.2`), ekstensi engine C++ `GT4 R-Spec Offline` (`f59f6ff`: telemetri ERS 6-state, `S MODE`/`OVERTAKE` countdown, minimap pita trek berputar dinamis, font atlas HD + fix `0x7F`), hasil uji coba Spa-Francorchamps, dan *backlog* `v2.3`.
- [`gt4-specii-revisited/FORK_AND_BUILD.md`](gt4-specii-revisited/FORK_AND_BUILD.md) — Catatan lengkap fork **`GT4 D-Spec 7`** (asal-usul fix AI `+20%` tire grip & `AI pace`, side-by-side package ID, **Native HD Menu UI v5**, **`D-Spec 7 Settings` Opsi 2 Split-Deck**, **Universal Real-Time FPV Cinema Drone Replay Camera**, switch **English/Indonesia** penuh, riwayat commit `57ae933`→`a512729`, dan alur compile + *permanent release signing* APK di GitHub Actions `offline-android.yml`).
- [`gt4-specii-revisited/GT7_DARK_UI.md`](gt4-specii-revisited/GT7_DARK_UI.md) — Dokumentasi **Native HD Menu UI v5** + **`D-Spec 7 Settings` Opsi 2 GT7 Dark Glass Split-Deck** embedded di APK `a512729` (**11/14 halaman game + Settings aplikasi terverifikasi di HP**: Bab A **9/9**, Bab B **`ConfirmDialog`** + **`OptionRoot`**, plus **`SettingsScreen` Split-Deck translucent frosted glass**; sisa `ReplayTheaterRoot`, `LobbyRoot`, `HomeRoot`) + mod tekstur **GT7 Dark World Map (`GT7_Dark_UI_Decol_v1.0.zip`)** serta skrip builder [`tools/build_gt7_dark_ui_mod.py`](gt4-specii-revisited/tools/build_gt7_dark_ui_mod.py).
- [`gt4-specii-revisited/hud-tools/`](gt4-specii-revisited/hud-tools/) — Skrip referensi Python builder/validator/preview **Custom HUD F1 2026** (`build_f1_hud_v2_2.py`).
- [`gt4-specii-revisited/course-recipes/`](gt4-specii-revisited/course-recipes/) — 24 file `.ini` Course Recipes (6 sirkuit × 4 waktu/cuaca), panduan lengkap, dan skrip builder Termux (`build_pack_termux.sh`).

## Catatan / Disclaimer

Repo ini hanya berisi dokumentasi, konfigurasi, skrip, dan resep mod teks — **tidak berisi file game, ISO, ROM, atau aset berhak cipta**. Semua mod dan port ditautkan ke sumber resmi komunitas.