import cv2
import os
import argparse

def extract_step5_frames(video_path, output_dir="Uji_Webcam1/images", step=5):
    if not os.path.exists(video_path):
        print(f"[ERROR] File video tidak ditemukan: {video_path}")
        return

    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        print(f"[ERROR] Gagal membuka video: {video_path}")
        return

    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    fps = cap.get(cv2.CAP_PROP_FPS)
    duration_sec = total_frames / fps if fps > 0 else 0

    print("==================================================")
    print(f"Informasi Video: {os.path.basename(video_path)}")
    print(f"Total Frame    : {total_frames}")
    print(f"FPS Asli       : {fps:.2f}")
    print(f"Durasi         : {duration_sec:.2f} detik")
    print(f"Interval Step  : Setiap {step} frame (Step {step})")
    print(f"Folder Simpan  : {output_dir}")
    print("==================================================")

    # Buat direktori output jika belum ada
    os.makedirs(output_dir, exist_ok=True)

    frame_idx = 0
    saved_count = 0

    print("\n[PROSES] Memulai ekstraksi frame Step 5...")
    while True:
        ret, frame = cap.read()
        if not ret:
            break

        # Simpan frame setiap kelipatan 'step' (Step 5)
        if frame_idx % step == 0:
            filename = f"frame_{frame_idx:05d}.png"
            save_path = os.path.join(output_dir, filename)
            cv2.imwrite(save_path, frame)
            saved_count += 1

        frame_idx += 1
        if frame_idx % 100 == 0 or frame_idx == total_frames:
            print(f"Memproses frame: {frame_idx}/{total_frames} (Tersimpan: {saved_count})...")

    cap.release()
    print("\n[SELESAI] Ekstraksi berhasil!")
    print("--------------------------------------------------")
    print(f"Total {saved_count} frame tersimpan di: '{output_dir}'")
    print("Folder tersebut bisa langsung kamu pilih sebagai 'image_path' di COLMAP.")
    print("--------------------------------------------------")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Script Ekstraksi Frame Step 5 untuk COLMAP")
    parser.add_argument("--video", type=str, required=True, help="Path file video input (misal: video4.mp4)")
    parser.add_argument("--output", type=str, default="Uji_Webcam1/images", help="Folder tujuan frame (default: Uji_Webcam1/images)")
    parser.add_argument("--step", type=int, default=5, help="Interval frame subsampling (default: 5)")
    args = parser.parse_args()

    extract_step5_frames(args.video, args.output, args.step)