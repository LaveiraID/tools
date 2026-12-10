# LAVEIRA STUDIO — GitHub-only Edition

Dashboard statis (GitHub Pages) + GitHub Actions untuk auto-post Threads. Tanpa PHP, server tambahan, database eksternal, atau paket hosting berbayar.

## Peringatan keamanan utama

- Repository **PUBLIC** berarti konten, media, jadwal, dan histori yang di-commit bisa dilihat semua orang. Jangan letakkan data pribadi atau komersial rahasia di sana.
- GitHub Pages **tidak menyediakan login server-side**. Siapa pun bisa membuka halaman dashboard, tetapi hanya pemegang GitHub token berizin yang bisa mengubah repository melalui API.
- Token GitHub dimasukkan di tab browser ketika mengedit konten dan **hanya disimpan di memori**, bukan localStorage/cookie atau repository. Jangan gunakan perangkat bersama. Gunakan fine-grained PAT dengan akses hanya repository ini, Contents Read/Write dan masa berlaku singkat.
- **Threads token dan Threads User ID wajib disimpan di GitHub Actions Secrets**, tidak di `index.html` / `app.js` / file JSON.
- Untuk kontrol akses dashboard sesungguhnya dengan akun dan password, diperlukan autentikasi backend. GitHub-only tidak dapat menyediakan ini dengan aman.
- GitHub Pages dan repo bukan penyimpanan video tanpa batas. Paket ini membatasi upload UI hingga 15 MB/file; hindari media berat. Perubahan media sering membuat histori Git bertambah.

## Instalasi (upload dari UI GitHub)

1. Extract ZIP di komputer lokal. Upload **semua isi folder** ke root repository `laveira-studio`, termasuk folder tersembunyi `.github`, file `.nojekyll`, dan `data/`. **Jangan** unggah file ZIP saja.
2. Repository → Settings → Pages → Deploy from a branch → `main` / `/(root)` → Save. Tunggu sampai URL `https://USERNAME.github.io/laveira-studio/` aktif.
3. Repository → Settings → Secrets and variables → Actions → New repository secret. Buat `THREADS_ACCESS_TOKEN` (token user Threads dengan izin publish) dan `THREADS_USER_ID` (ID user Threads yang cocok dengan token). **Jangan bagikan nilai keduanya**.
4. Pastikan Settings → Actions → General → Workflow permissions → Read and write permissions, atau workflow memiliki izin `contents: write`. Jika organisasi memblokir izin tulis, hubungi admin organisasi.
5. Buka situs GitHub Pages, masuk menu Connection & Setup. Isi GitHub username, repository, branch `main`, dan **fine-grained Personal Access Token** yang khusus untuk repo ini dengan izin Contents Read and Write.
6. Tekan Connect & Verify, lalu buat konten di Content Library, isi jadwal di Schedule, dan nyalakan otomatisasi.
7. GitHub Actions → LAVEIRA Auto Post menampilkan log. Workflow dapat dijalankan manual untuk menguji apakah slot sedang jatuh tempo (tanpa memaksa posting). Buat jadwal beberapa menit ke depan agar bisa menguji cepat.

## Keterbatasan yang perlu diketahui

- GitHub Actions `schedule` tidak menjamin menit tepat dan bisa ditunda terutama saat layanan sibuk. Script mengecek 15 menit sekali dan menerima keterlambatan hingga 89 menit per slot. Jika lewat batas, slot dilewati.
- Pada repo publik, workflow yang tidak aktif 60 hari dapat dinonaktifkan oleh GitHub, sehingga perlu diperiksa.
- Posting menggunakan API Threads dengan proses container. Khusus video dan gambar, script memeriksa status pemrosesan sebelum publish.
- Sistem sengaja mencatat `review` jika publikasi tidak bisa dipastikan, **bukan** langsung retry yang bisa menciptakan posting duplikat. Cek akun Threads dan histori GitHub Actions.
- Media harus dapat diakses Meta melalui GitHub Pages; lakukan tes foto/video nyata. Perubahan GitHub Pages bisa memerlukan waktu untuk ter-publish sebelum siap dipakai API Threads.
- Token Threads yang kedaluwarsa perlu diganti secara manual di GitHub Secrets. Ini belum fitur auto-refresh.
- Folder `media/` muncul setelah upload pertama. GitHub API upload lewat browser hanya dimaksudkan untuk media berukuran kecil.
- Pengaturan UI dan credential GitHub token tidak disimpan saat refresh; isi token kembali bila ingin mengedit.
- Data histori saat ini menyimpan paling banyak 150 entri dan file `data/state.json` bisa dilihat publik.

## Menambahkan platform lain

Arsitektur frontend sekarang modular di tingkat menu dan data. Integrasi Instagram/Pinterest perlu worker publishing, perizinan, jenis media dan rahasia API tersendiri; bukan otomatis tersedia.

## Troubleshooting

- **403 saat Connect:** fine-grained PAT harus memiliki akses ke repo ini dan `Contents: Read and write`; cek expiry.
- **Actions gagal membuat state:** periksa Workflow permissions, branch protection, dan akses menulis `data/state.json`.
- **Gambar/video tidak tampil:** pastikan GitHub Pages aktif dan media sudah muncul pada situs GitHub Pages (bukan cuma di repo).
- **Gagal publish:** periksa izin Threads `threads_content_publish`, token yang valid, status user ID dan media URL publik.
- **Dashboard kosong:** koneksikan token GitHub lagi; dashboard statis tetap bisa dibuka tanpa token.
