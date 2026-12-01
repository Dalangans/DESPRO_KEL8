#include<iostream>
#include<algorithm>
#include<fstream>
#include<chrono>
#include<csignal>
#include<opencv2/core/core.hpp>
#include<opencv2/video/video.hpp>
#include<opencv2/videoio/videoio.hpp>
#include<opencv2/highgui/highgui.hpp>
#include<System.h>

using namespace std;

// Ctrl+C hanya menyalakan flag ini, supaya loop berhenti dengan rapi
// dan file video ditutup sempurna (tidak rusak).
static volatile sig_atomic_t g_stop = 0;
void handleSigint(int) { g_stop = 1; }

int main(int argc, char **argv)
{
    if(argc != 3)
    {
        cerr << endl << "Usage: ./mono_webcam path_to_vocabulary path_to_settings" << endl;
        return 1;
    }

    // Buka kamera USB (index 0) dengan resolusi 320x240
    cv::VideoCapture cap(0, cv::CAP_V4L2);
    cap.set(cv::CAP_PROP_FOURCC, cv::VideoWriter::fourcc('M','J','P','G'));
    cap.set(cv::CAP_PROP_FRAME_WIDTH, 320);
    cap.set(cv::CAP_PROP_FRAME_HEIGHT, 240);
    cap.set(cv::CAP_PROP_FPS, 30);
    cap.set(cv::CAP_PROP_BUFFERSIZE, 1);

    if(!cap.isOpened())
    {
        cerr << "ERROR: Tidak dapat membuka kamera (index 0)." << endl;
        return 1;
    }

    // Inisialisasi ORB-SLAM3 System (Vocabulary, Settings, Monocular mode, Viewer aktif = true)
    ORB_SLAM3::System SLAM(argv[1], argv[2], ORB_SLAM3::System::MONOCULAR, true);

    cv::Mat im;
    cap >> im;
    if(im.empty())
    {
        cerr << "ERROR: Gagal menangkap frame pertama dari kamera." << endl;
        SLAM.Shutdown();
        return 1;
    }

    // Nama tetap: rekaman baru menimpa rekaman lama agar penyimpanan tidak penuh.
    // Salin rekaman ke laptop sebelum menjalankan program lagi.
    string videoName = "orb_slam_record.avi";

    // Rekam frame mentah (tanpa overlay) untuk COLMAP: MJPG, 30 FPS, ukuran sama dengan kamera
    cv::VideoWriter video_out(videoName, cv::VideoWriter::fourcc('M','J','P','G'),
                              30.0, im.size());
    if(video_out.isOpened())
        cout << "Merekam video ke " << videoName << " (" << im.cols << "x" << im.rows << ")" << endl;
    else
        cerr << "PERINGATAN: Video tidak bisa dibuat; SLAM tetap berjalan tanpa rekaman." << endl;

    signal(SIGINT, handleSigint);

    cout << endl << "======== ORB-SLAM3 WEBCAM DIMULAI (Ctrl+C untuk berhenti) ========" << endl;

    auto t_start = chrono::steady_clock::now();
    long frameCount = 0;

    while(!g_stop)
    {
        if(frameCount > 0)
            cap >> im;
        if(im.empty())
        {
            cerr << "ERROR: Gagal menangkap frame dari kamera." << endl;
            break;
        }

        // Simpan frame ke video sebelum diproses SLAM
        if(video_out.isOpened())
            video_out.write(im);
        frameCount++;

        auto t_now = chrono::steady_clock::now();
        double timestamp = chrono::duration_cast<chrono::duration<double>>(t_now - t_start).count();

        // Proses frame ke ORB-SLAM3 untuk melacak posisi dan memetakan 3D
        SLAM.TrackMonocular(im, timestamp);
    }

    // Tutup video dulu agar file tersimpan utuh, baru matikan SLAM
    double elapsed = chrono::duration_cast<chrono::duration<double>>(
        chrono::steady_clock::now() - t_start).count();
    video_out.release();
    cap.release();
    cout << endl << "Rekaman selesai: " << videoName << ", " << frameCount << " frame, "
         << elapsed << " detik" << endl;

    SLAM.Shutdown();
    SLAM.SaveKeyFrameTrajectoryTUM("KeyFrameTrajectory.txt");
    return 0;
}
