# Setup Guide: ORB-SLAM3 (`mono_webcam`) Remote Visualizer via XLaunch

Panduan ini menjelaskan instalasi, kalibrasi kamera, kompilasi, dan eksekusi ORB-SLAM3 monokular di Jetson Nano (`dalangans-desktop`). Tampilan GUI diteruskan ke laptop Windows melalui *reverse SSH tunnel* dan XLaunch. Video (`orb_slam_record.avi`) direkam bersamaan untuk pipeline COLMAP pada proyek REVEAL.

---

## Catatan Cepat (Setiap Kali Menjalankan)

Pastikan XLaunch sudah aktif di Windows (lihat [5.1](#51-persiapan-di-laptop-windows)).

**1. CMD Windows** — buka tunnel dan biarkan jendela ini tetap terbuka:

```cmd
ssh -R 6020:127.0.0.1:6000 -o ServerAliveInterval=15 -o ExitOnForwardFailure=yes dalangans@192.168.55.1
```

**2. Terminal SSH (Jetson)** — atur display, uji, lalu jalankan:

```bash
export DISPLAY=localhost:20.0
export LIBGL_ALWAYS_INDIRECT=1
echo $DISPLAY        # harus: localhost:20.0
xeyes                # jendela mata muncul di Windows -> tutup

cd ~/SLAM/ORB_SLAM3
./Examples/RGB-D/mono_webcam Vocabulary/ORBvoc.txt cam_config.yaml
```

**3. Selesai merekam** — tekan `Ctrl+C` **sekali**, tunggu sampai muncul `Rekaman selesai: ...`.

**4. CMD Windows (jendela baru)** — ambil video:

```cmd
scp dalangans@192.168.55.1:~/SLAM/ORB_SLAM3/orb_slam_record.avi "D:\Univ\7th Semester\Despro\ORBSLAM"
```

> Ganti `192.168.55.1` dengan IP Wi-Fi Jetson (`hostname -I`) jika tidak memakai kabel USB. Setiap rekaman baru **menimpa** `orb_slam_record.avi`, jadi salin dulu sebelum menjalankan lagi.

---

## 1. Penyiapan SD Card dan Konfigurasi OS Jetson Nano

### 1.1 Burning image ke MicroSD Card

1. Unduh **NVIDIA JetPack SDK Image** resmi (JetPack 4.6.1 / Ubuntu 18.04 LTS) untuk Jetson Nano Developer Kit.
2. Gunakan **BalenaEtcher** atau **Raspberry Pi Imager** di laptop Windows.
3. Masukkan MicroSD Card (minimal 32 GB, Class 10 / UHS-I) ke *card reader*.
4. Pilih file *image* `.img` / `.zip`, pilih *drive* MicroSD sebagai target, lalu klik **Flash!**.

### 1.2 Booting dan setup sistem awal

1. Masukkan MicroSD Card ke slot di bagian bawah modul Jetson Nano.
2. Hubungkan monitor (HDMI/DisplayPort), keyboard, mouse, dan catu daya 5 V yang stabil melalui **jack DC (barrel jack) dengan jumper J48 terpasang**, misalnya *buck converter* 5 A dari baterai 7,4 V. Catu daya dari micro-USB laptop tidak cukup untuk menyalakan kamera USB.
3. Ikuti *wizard* penyetelan awal Ubuntu 18.04:
   - Terima EULA, pilih bahasa (*English*) dan *layout* keyboard, atur zona waktu (*Asia/Jakarta*).
   - Buat akun: **Username** `dalangans`, **Hostname** `dalangans-desktop`, **Password** sesuai konfigurasi Anda.
4. Selesaikan proses *boot* hingga masuk ke desktop Ubuntu (L4T).

---

## 2. Konfigurasi Jaringan dan Remote SSH

### 2.1 Identifikasi IP (USB Device Mode & Wi-Fi)

- **USB Device Mode** (kabel USB data langsung dari micro-USB Jetson ke laptop): IP Jetson adalah `192.168.55.1`.
- **Wi-Fi / LAN lokal:** cek IP di terminal Jetson:

  ```bash
  hostname -I
  ```

  Contoh: Jetson Nano `172.16.65.111`, laptop Windows `172.16.65.109`. Keduanya harus berada di jaringan yang sama.

### 2.2 Memastikan layanan SSH aktif

Di terminal Jetson Nano:

```bash
sudo apt update
sudo apt install openssh-server -y
sudo systemctl enable ssh
sudo systemctl start ssh
```

---

## 3. Instalasi Dependensi dan Build ORB-SLAM3

### 3.1 Instalasi library pendukung

```bash
sudo apt update && sudo apt install -y \
    build-essential cmake git pkg-config \
    libgtk2.0-dev libavcodec-dev libavformat-dev libswscale-dev \
    libeigen3-dev libboost-all-dev libssl-dev x11-apps
```

### 3.2 Build OpenCV dan Pangolin

Pastikan OpenCV (dengan modul videoio) dan Pangolin sudah terpasang, serta repositori ORB-SLAM3 berada di `~/SLAM/ORB_SLAM3`.

### 3.3 Kompilasi ORB-SLAM3

```bash
cd ~/SLAM/ORB_SLAM3
chmod +x build.sh
./build.sh
```

Untuk mengompilasi ulang `mono_webcam` saja (`-j2` agar memori Jetson Nano tetap aman):

```bash
cd ~/SLAM/ORB_SLAM3/build
make -j2 mono_webcam
```

| Berkas | Di repo | Lokasi di Jetson |
| --- | --- | --- |
| Source | [`Scripts/mono_webcam.cc`](Scripts/mono_webcam.cc) | `~/SLAM/ORB_SLAM3/Examples/Monocular/mono_webcam.cc` |
| Konfigurasi kamera | [`Scripts/cam_config.yaml`](Scripts/cam_config.yaml) | `~/SLAM/ORB_SLAM3/cam_config.yaml` |
| Binary hasil build | — | `~/SLAM/ORB_SLAM3/Examples/RGB-D/mono_webcam` |

Binary berada di folder `RGB-D` karena target `mono_webcam` didaftarkan di bagian RGB-D pada `CMakeLists.txt`. Ini normal.

Untuk memperbarui source di Jetson, kirim dari CMD laptop lalu build ulang:

```cmd
scp "D:\Univ\7th Semester\Despro\ORBSLAM\Scripts\mono_webcam.cc" dalangans@192.168.55.1:~/SLAM/ORB_SLAM3/Examples/Monocular/
```

---

## 4. Kalibrasi Kamera

Kamera yang dipakai: **Logitech C922 Pro Stream Webcam**, resolusi **320 × 240**. Kalibrasi boleh dilakukan di laptop, asalkan kamera yang dipakai **sama persis** dengan kamera di Jetson dan resolusinya tetap 320 × 240.

Skrip ada di `ORBSLAM/Scripts/` (repo) dan `~/Scripts/` (Jetson):

| Skrip | Fungsi |
| --- | --- |
| `calibrate.py` | Ambil sampel papan catur dan hitung parameter kamera → `calibration_data.npz` |
| `test_calibration.py` | Tampilkan video asli (kiri) dan hasil undistort (kanan) |
| `stream_kamera.py` | Streaming kamera MJPEG via Flask di port 5000 |

### 4.1 Papan catur

- 15 × 15 kotak (= **14 × 14 sudut dalam**), sisi kotak **1,325 cm** (`square_size = 0.01325`).
- Tempel di permukaan keras dan rata (misalnya dinding), kertas *matte*, pencahayaan merata, tanpa pantulan.

### 4.2 Mengambil sampel (di laptop)

1. Colok kamera ke laptop, lalu di CMD:

   ```cmd
   cd "D:\Univ\7th Semester\Despro\ORBSLAM\Scripts"
   python calibrate.py
   ```

   Jika yang terbuka webcam laptop atau kamera gagal dibuka, jalankan `python calibrate.py 1`.
2. Jarak kamera ke papan sekitar **25–35 cm**. Saat garis warna-warni muncul stabil di semua sudut, diamkan kamera sekitar 1 detik, lalu tekan **`s`**.
3. Kumpulkan sekitar **30 sampel** dengan variasi:
   - Posisi papan di layar: tengah, keempat pojok, dan keempat tepi.
   - Kemiringan kamera sekitar 20–35° ke kiri, kanan, atas, dan bawah.
   - Jarak: sebagian dekat, sebagian agak jauh.
4. Tekan **`q`**. Skrip menampilkan error per sampel, RMS, dan nilai siap salin untuk `cam_config.yaml`.

**Hasil dianggap bagus jika:** RMS < 1 px (error tiap sampel sekitar 0,2–0,6 px), dan fx ≈ fy.

### 4.3 Verifikasi di Jetson

1. Dari CMD laptop, kirim skrip dan hasil kalibrasi:

   ```cmd
   cd "D:\Univ\7th Semester\Despro\ORBSLAM\Scripts"
   scp calibrate.py test_calibration.py stream_kamera.py calibration_data.npz dalangans@192.168.55.1:~/Scripts/
   ```

2. Di terminal SSH Jetson (setelah `export DISPLAY=...` seperti di Catatan Cepat):

   ```bash
   cd ~/Scripts
   python3 test_calibration.py
   ```

   Garis lurus (kusen, tepi meja) harus terlihat lurus di sisi kanan. Tekan `q` untuk keluar.

### 4.4 Konfigurasi `cam_config.yaml`

Salin nilai hasil kalibrasi ke `~/SLAM/ORB_SLAM3/cam_config.yaml`. Gunakan format lama seperti di bawah, **tanpa** `File.version`, karena `File.version: "1.0"` mengharuskan nama parameter baru (`Camera1.fx`, dst.). Hasil kalibrasi terakhir (30 sampel, RMS 0,39 px, k3 dikunci 0):

```yaml
%YAML:1.0

Camera.type: "PinHole"
Camera.width: 320
Camera.height: 240

Camera.fx: 329.65
Camera.fy: 329.53
Camera.cx: 166.70
Camera.cy: 114.30

Camera.k1: 0.133918
Camera.k2: -0.333328
Camera.p1: -0.000935
Camera.p2: 0.004658

Camera.fps: 30.0
Camera.RGB: 0          # OpenCV mengirim frame BGR

ORBextractor.nFeatures: 1000
ORBextractor.scaleFactor: 1.2
ORBextractor.nLevels: 8
ORBextractor.iniThFAST: 15
ORBextractor.minThFAST: 5
```

Berkas lengkap (termasuk parameter Viewer): [`Scripts/cam_config.yaml`](Scripts/cam_config.yaml). Kirim ke Jetson dari CMD laptop:

```cmd
scp "D:\Univ\7th Semester\Despro\ORBSLAM\Scripts\cam_config.yaml" dalangans@192.168.55.1:~/SLAM/ORB_SLAM3/
```

Saat ORB-SLAM3 dijalankan, bagian `Camera Parameters` di terminal harus menampilkan `fx: 329.65`.

---

## 5. Eksekusi GUI via XLaunch

GUI Pangolin dari Jetson Nano diteruskan ke layar Windows melalui reverse SSH tunnel ke port X11 (`6000`).

### 5.1 Persiapan di laptop Windows

1. Tutup semua instance VcXsrv / XLaunch yang masih berjalan (Task Manager).
2. Buka XLaunch dari Start Menu dan atur:
   - **Display settings:** **Multiple windows**, **Display number** `0` → **Next**.
   - **Client startup:** **Start no client** → **Next**.
   - **Extra settings:** hapus centang **Native opengl** dan hapus centang **Disable access control** → **Next** → **Finish**.
3. Pastikan port `6000` berstatus `LISTENING`:

   ```cmd
   netstat -an | findstr 6000
   ```

### 5.2 Membuka reverse SSH tunnel dari CMD Windows

Biarkan jendela CMD ini tetap terbuka selama memakai Jetson:

```cmd
:: Kabel USB
ssh -R 6020:127.0.0.1:6000 -o ServerAliveInterval=15 -o ExitOnForwardFailure=yes dalangans@192.168.55.1

:: Wi-Fi (ganti dengan IP Jetson)
ssh -R 6020:127.0.0.1:6000 -o ServerAliveInterval=15 -o ExitOnForwardFailure=yes dalangans@172.16.65.111
```

Port `6020` di Jetson (display `:20.0`) dipetakan ke port `6000` XLaunch di Windows (display `:0.0`).

### 5.3 Pengujian X11 dan eksekusi `mono_webcam`

Di sesi SSH tersebut:

```bash
export DISPLAY=localhost:20.0
export LIBGL_ALWAYS_INDIRECT=1
xeyes
```

Jika jendela `xeyes` muncul di Windows, tutup lalu jalankan:

```bash
cd ~/SLAM/ORB_SLAM3
./Examples/RGB-D/mono_webcam Vocabulary/ORBvoc.txt cam_config.yaml
```

Tips agar tracking stabil: gerakkan kamera perlahan dengan **translasi nyata** (geser, bukan hanya berputar di tempat), di area bertekstur dengan pencahayaan cukup.

---

## 6. Perekaman Video untuk COLMAP

`mono_webcam` merekam video **bersamaan** dengan SLAM memakai satu kamera. Setiap frame ditulis ke video (`cv::VideoWriter`) **sebelum** `SLAM.TrackMonocular(...)`, sehingga isinya citra asli tanpa overlay fitur.

| Hal | Keterangan |
| --- | --- |
| File output | `~/SLAM/ORB_SLAM3/orb_slam_record.avi` (menimpa rekaman sebelumnya) |
| Format | MJPG, 30 FPS, ukuran sama dengan frame kamera (320 × 240) |
| Mulai merekam | Setelah vocabulary selesai dimuat; terminal menampilkan `Merekam video ke ...` |
| Berhenti | `Ctrl+C` **sekali**, tunggu `Rekaman selesai: <file>, <jumlah> frame, <durasi> detik` |
| Output tambahan | `KeyFrameTrajectory.txt` (lintasan keyframe) |

`Ctrl+C` hanya menghentikan loop, lalu video ditutup (`release()`) sebelum SLAM dimatikan, sehingga file tersimpan utuh. Jangan menekan `Ctrl+C` dua kali atau menutup terminal sebelum pesan `Rekaman selesai` muncul.

Ambil video dari CMD laptop (bisa laptop anggota tim lain yang terhubung ke Jetson):

```cmd
scp dalangans@192.168.55.1:~/SLAM/ORB_SLAM3/orb_slam_record.avi "D:\Univ\7th Semester\Despro\ORBSLAM"
```

Catatan:
- ORB-SLAM3 di Jetson memproses sekitar 28 fps, sehingga durasi putar video bisa sedikit berbeda dari durasi asli. Ini tidak berpengaruh untuk COLMAP.
- Langkah lanjutan (ekstraksi frame, COLMAP, MeshLab) ada di [`colmap/README_COLMAP.md`](../colmap/README_COLMAP.md).

### Memperbaiki rekaman lama yang rusak

Rekaman dari versi program sebelumnya (tanpa penanganan `Ctrl+C`) tidak tertutup sempurna: durasi terbaca 0 dan sebagian pemutar video gagal membukanya. Isinya masih bisa dipulihkan:

```cmd
ffmpeg -i orb_slam_record.avi -c copy orb_slam_record_fixed.avi
```

---

## 7. Troubleshooting

| Masalah / error | Penyebab | Solusi |
| --- | --- | --- |
| `Display localhost:20.0` menolak koneksi | XLaunch belum aktif, setting access control salah, atau tunnel terputus | Jalankan ulang XLaunch (5.1) dan perintah `ssh -R ...` (5.2) |
| Pangolin crash / framebuffer error | Rendering OpenGL langsung gagal | Jalankan `export LIBGL_ALWAYS_INDIRECT=1` sebelum program |
| `GLXBadFBConfig` / `GLXBadCurrentWindow` saat keluar | Keterbatasan OpenGL lewat X11 forwarding | Aman diabaikan selama `Rekaman selesai` sudah muncul |
| `ls: cannot access '/dev/video*'` | Kamera tidak terdeteksi | Colok ke port USB-A (bukan micro-USB), cek `lsusb`; pastikan Jetson dicatu dari barrel jack |
| `VIDIOC_QBUF: No such device` / kamera hilang di tengah jalan | USB autosuspend atau daya kurang | `echo -1 \| sudo tee /sys/module/usbcore/parameters/autosuspend`, lalu colok ulang kamera; cek `dmesg \| grep -v "NDP SIGN" \| tail` |
| `Tidak dapat membuka kamera (index 0)` | Kamera dipakai proses lain | `fuser -v /dev/video*`, tutup program lain (mis. `stream_kamera.py`) |
| `Segmentation fault` setelah `Shutdown` | ORB-SLAM3 dimatikan sebelum sempat tracking (biasanya karena kamera gagal) | Perbaiki kameranya dulu, lalu jalankan ulang |
| `Wrong NDP SIGN` memenuhi `dmesg` | Log koneksi USB Device Mode ke laptop | Tidak berbahaya; saring dengan `grep -v "NDP SIGN"` |
| `test_calibration.py` langsung keluar tanpa jendela | Kamera tidak terbuka | Pakai versi skrip terbaru (menampilkan pesan error), cek `/dev/video*` |
| `VideoCapture() takes at most 1 argument` | OpenCV Python 3.x di Jetson | Sudah ditangani di versi skrip terbaru |
| Tracking sering *lost* | Gerakan cepat / hanya rotasi / area polos | Gerak pelan dengan translasi, arahkan ke area bertekstur |
