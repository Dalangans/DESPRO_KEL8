import sys
import numpy as np
import cv2

# Papan 15x15 kotak -> 14x14 sudut dalam, sisi kotak 1,325 cm
CHECKERBOARD = (14, 14)
square_size = 0.01325
WIDTH, HEIGHT = 320, 240

# Pakai: python calibrate.py [index_kamera]   (default 0; coba 1 kalau yang kebuka webcam laptop)
cam_index = int(sys.argv[1]) if len(sys.argv) > 1 else 0

criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 30, 0.001)

# Membuat titik objek yang aman
objp = np.zeros((CHECKERBOARD[0] * CHECKERBOARD[1], 3), np.float32)
for i in range(CHECKERBOARD[1]):
    for j in range(CHECKERBOARD[0]):
        objp[i * CHECKERBOARD[0] + j, :2] = np.array([j, i], np.float32) * square_size

objpoints = []
imgpoints = []


def corners_valid(c):
    """Tolak deteksi yang sudutnya bertumpuk (jarak antar-sudut bertetangga terlalu kecil)."""
    g = c.reshape(CHECKERBOARD[1], CHECKERBOARD[0], 2)
    steps = np.concatenate([
        np.linalg.norm(np.diff(g, axis=1), axis=2).ravel(),
        np.linalg.norm(np.diff(g, axis=0), axis=2).ravel(),
    ])
    return steps.min() > 0.4 * np.median(steps)

# Di Windows pakai DirectShow agar resolusi 320x240 benar-benar terpasang
if sys.platform.startswith("win"):
    cap = cv2.VideoCapture(cam_index, cv2.CAP_DSHOW)
else:
    # Sama seperti mono_webcam: V4L2 + MJPG
    try:
        cap = cv2.VideoCapture(cam_index, cv2.CAP_V4L2)
    except TypeError:
        # OpenCV 3.x: backend dipilih dengan menjumlahkan ke index kamera
        cap = cv2.VideoCapture(cam_index + cv2.CAP_V4L2)
    cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*'MJPG'))
cap.set(cv2.CAP_PROP_FRAME_WIDTH, WIDTH)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, HEIGHT)

ok, frame = cap.read()
if not ok:
    print(f"[ERROR] Kamera index {cam_index} tidak bisa dibuka. Coba: python calibrate.py 1")
    sys.exit(1)
if frame.shape[:2] != (HEIGHT, WIDTH):
    print(f"[ERROR] Resolusi kamera {frame.shape[1]}x{frame.shape[0]}, bukan {WIDTH}x{HEIGHT}.")
    print("        Hasil kalibrasi tidak akan cocok dengan ORB-SLAM3. Kalibrasi dibatalkan.")
    sys.exit(1)
print(f"[INFO] Kamera index {cam_index} terbuka di {WIDTH}x{HEIGHT}.")

print("[INFO] Jendela kamera dibuka. Tekan 's' untuk ambil sampel, 'q' untuk keluar.")
img_count = 0

while cap.isOpened():
    ret, frame = cap.read()
    if not ret:
        break

    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    ret_corners, corners = cv2.findChessboardCorners(gray, CHECKERBOARD, None)

    display = frame.copy()
    if ret_corners:
        # Jendela (5,5) = area 11x11 px, lebih kecil dari 1 kotak (~14 px di 320x240).
        # Jendela (11,11) sebelumnya terlalu besar sehingga sudut melompat ke sudut tetangga.
        corners2 = cv2.cornerSubPix(gray, corners, (5, 5), (-1, -1), criteria)
        if not corners_valid(corners2):
            ret_corners = False
    if ret_corners:
        cv2.drawChessboardCorners(display, CHECKERBOARD, corners2, ret_corners)
    cv2.putText(display, f"Sampel: {img_count}", (5, 15),
                cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 255, 255), 1)

    cv2.imshow('Kamera POV (Tekan s / q)', display)

    key = cv2.waitKey(30) & 0xFF
    if key == ord('s'):
        if ret_corners:
            objpoints.append(objp)
            imgpoints.append(corners2)
            img_count += 1
            print(f"Berhasil ambil sampel ke-{img_count}")
        else:
            print("Sudut papan belum terdeteksi, sampel tidak diambil.")
    elif key == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()

if len(objpoints) > 0:
    # k3 dikunci 0: di resolusi rendah k3 cenderung overfitting dan saling menutupi dengan k2
    flags = cv2.CALIB_FIX_K3
    ret, mtx, dist, rvecs, tvecs = cv2.calibrateCamera(
        objpoints, imgpoints, gray.shape[::-1], None, None, flags=flags)

    # Error per sampel: sampel dengan error jauh di atas rata-rata biasanya blur
    print("\nError per sampel (px):")
    for i in range(len(objpoints)):
        proj, _ = cv2.projectPoints(objpoints[i], rvecs[i], tvecs[i], mtx, dist)
        # reshape ke (N, 2): bentuk array titik berbeda antar-versi OpenCV
        diff = imgpoints[i].reshape(-1, 2) - proj.reshape(-1, 2)
        err = np.sqrt(np.mean(np.sum(diff ** 2, axis=1)))
        mark = "  <-- tinggi" if err > 1.5 * ret else ""
        print(f"  #{i + 1:2d}: {err:.3f}{mark}")

    np.savez("calibration_data.npz", mtx=mtx, dist=dist, rvecs=rvecs, tvecs=tvecs,
             objpoints=np.array(objpoints), imgpoints=np.array(imgpoints))
    print("\n[INFO] Kalibrasi selesai! Data tersimpan di calibration_data.npz")
    print(f"Jumlah sampel: {len(objpoints)}")
    print(f"RMS reprojection error: {ret:.4f} px  (target < 1 px, makin kecil makin bagus)")
    print("Matriks Kamera:\n", mtx)
    print("Distorsi (k1, k2, p1, p2, k3):", dist.ravel())

    d = dist.ravel()
    print("\n--- Salin ke cam_config.yaml ---")
    print(f"Camera.fx: {mtx[0, 0]:.2f}")
    print(f"Camera.fy: {mtx[1, 1]:.2f}")
    print(f"Camera.cx: {mtx[0, 2]:.2f}")
    print(f"Camera.cy: {mtx[1, 2]:.2f}")
    print(f"Camera.k1: {d[0]:.6f}")
    print(f"Camera.k2: {d[1]:.6f}")
    print(f"Camera.p1: {d[2]:.6f}")
    print(f"Camera.p2: {d[3]:.6f}")
else:
    print("\n[INFO] Tidak ada sampel, kalibrasi tidak dijalankan.")
