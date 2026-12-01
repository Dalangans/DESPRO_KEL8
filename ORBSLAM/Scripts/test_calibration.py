import sys
import numpy as np
import cv2

# Pakai: python3 test_calibration.py [index_kamera]   (default 0)
cam_index = int(sys.argv[1]) if len(sys.argv) > 1 else 0

# Memuat data kalibrasi yang sudah disimpan sebelumnya
with np.load('calibration_data.npz') as data:
    mtx = data['mtx']
    dist = data['dist']

# Buka kamera dengan cara yang sama seperti mono_webcam (V4L2 + MJPG di Linux)
if sys.platform.startswith("win"):
    cap = cv2.VideoCapture(cam_index, cv2.CAP_DSHOW)
else:
    try:
        cap = cv2.VideoCapture(cam_index, cv2.CAP_V4L2)
    except TypeError:
        # OpenCV 3.x: backend dipilih dengan menjumlahkan ke index kamera
        cap = cv2.VideoCapture(cam_index + cv2.CAP_V4L2)
    cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*'MJPG'))
cap.set(cv2.CAP_PROP_FRAME_WIDTH, 320)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 240)

if not cap.isOpened():
    print(f"[ERROR] Kamera index {cam_index} tidak bisa dibuka.")
    print("        Cek 'ls /dev/video*', coba index lain (python3 test_calibration.py 1),")
    print("        dan pastikan kamera tidak dipakai program lain (fuser -v /dev/video*).")
    sys.exit(1)

ok, frame = cap.read()
if not ok:
    print(f"[ERROR] Kamera index {cam_index} terbuka tetapi tidak mengirim gambar.")
    sys.exit(1)
if frame.shape[:2] != (240, 320):
    print(f"[PERINGATAN] Resolusi {frame.shape[1]}x{frame.shape[0]}, bukan 320x240. "
          "Kalibrasi hanya valid untuk 320x240.")

print("[INFO] Uji kalibrasi aktif. Arahkan kamera ke objek bergaris lurus.")
print("[INFO] Tekan 'q' di jendela video untuk keluar.")

while cap.isOpened():
    ret, frame = cap.read()
    if not ret:
        print("[ERROR] Gagal membaca frame dari kamera.")
        break

    h, w = frame.shape[:2]

    # Menghitung matriks kamera baru yang dioptimalkan untuk koreksi distorsi
    newcameramtx, roi = cv2.getOptimalNewCameraMatrix(mtx, dist, (w, h), 1, (w, h))

    # Melakukan proses undistort pada frame
    dst = cv2.undistort(frame, mtx, dist, None, newcameramtx)

    # Menggabungkan video asli (kiri) dan hasil undistort (kanan) dalam satu layar
    combined = np.hstack((frame, dst))

    cv2.imshow('Kiri: Asli | Kanan: Undistorted', combined)

    if cv2.waitKey(30) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()
