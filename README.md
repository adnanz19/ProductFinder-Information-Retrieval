# ProductFinder — Website Information Retrieval (lokal)

Website Flask dengan HTML/Jinja, CSS dan JavaScript vanilla. Backend memakai `ir_core.py` yang disalin dari sel modul notebook `Tokopedia_IR_Colab_Final_Flask_(1).ipynb` tanpa perubahan algoritma. Website belum di-deploy. Tidak perlu Node.js, database SQL, atau Google Colab yang aktif saat website berjalan.

## Prasyarat

- Python yang kompatibel dengan dependensi pada `manifest.json` hasil Colab (lihat `python_colab`).
- VS Code dan browser.
- ZIP **`tokopedia_ir_flask_bundle.zip`** yang diunduh pada tahap 12 notebook final. ZIP berisi koleksi produk final, gambar, hasil eksperimen, dan versi library; tidak disertakan dalam paket source website ini karena belum diberikan. Jangan gunakan `products.csv` mentah sebagai pengganti koleksi terproses.

## Menjalankan di Windows (PowerShell)

1. Ekstrak ZIP source website. Buka folder `ProductFinder_Flask` di VS Code.
2. Salin `tokopedia_ir_flask_bundle.zip` ke folder tersebut, sejajar `app.py` dan `setup_data.py`. Tidak perlu mengekstraknya manual.
3. Jalankan perintah berikut satu per satu dari terminal PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe setup_data.py
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe verify.py
.\.venv\Scripts\python.exe app.py
```

Buka http://127.0.0.1:5000 di browser. Tekan Ctrl+C di terminal untuk berhenti. Tidak perlu mengaktifkan venv secara manual. Jika perintah `python` tidak ditemukan, gunakan `py` saat membuat venv. Jika port 5000 dipakai aplikasi lain, gunakan `.\.venv\Scripts\python.exe -m flask --app app:create_app run --port 5001` lalu buka URL yang ditampilkan.

Untuk macOS/Linux ganti `.\.venv\Scripts\python.exe` menjadi `.venv/bin/python` dan gunakan `python3 -m venv .venv` jika perlu.

## Struktur

```
ProductFinder_Flask/
  app.py                        # Routing Flask + API JSON
  ir_core.py                    # Modul persis dari notebook final
  setup_data.py                 # Impor & validasi ZIP Colab
  verify.py                     # Uji halaman/API + kesamaan hasil dengan Colab
  requirements.txt              # Flask + requirements inti dari bundle
  README.md
  .gitignore
  templates/
    base.html
    index.html
    product.html
    preprocessing.html
    evaluation.html
    about.html
    error.html
  static/
    css/style.css
    js/main.js
    placeholder.svg
  bundle/                       # Dibuat oleh setup_data.py
    data/koleksi_produk.csv
    assets/thumbnails/
    evaluation/                 # CSV + figures
    results/                    # Statistik + pengujian + manual calculation
    manifest.json
    requirements.txt
    requirements-experiment.txt
    ir_core.py
    README.md
```

## Cara integrasi

Browser menerima HTML dari Flask. JavaScript mengirim JSON ke `POST /api/search` (query, method, top_k). Flask memanggil `SearchEngine.search(query, method, k)` dan mengembalikan hasil terurut. Engine dibangun sekali ketika server mulai, menggunakan kolom `processed` dari koleksi ekspor. Tipe ID dipertahankan sebagai string. Thumbnail asli dilayani melalui `/media/thumbnails/` berdasarkan `thumbnail_local`. Produk tanpa gambar menampilkan placeholder. Galeri penuh tidak disertakan dalam ZIP Colab, sehingga tidak dibuat-buat di website. Metadata adalah snapshot dataset, bukan data live.

### Endpoint

| Metode | Path | Fungsi |
| --- | --- | --- |
| GET | `/` | Pencarian |
| POST | `/api/search` | Boolean/VSM; Top-5 atau Top-10 |
| GET | `/product/<doc_id>` | Detail produk |
| GET | `/preprocessing` | Demo pemrosesan teks |
| POST | `/api/preprocessing` | Hasil preprocessing aktual |
| GET | `/evaluation` | Evaluasi dan ablation dari file Colab |
| GET | `/about` | Dataset, metode, perhitungan manual, pengujian Colab |

Contoh body API: `{"query":"kopi bubuk","method":"VSM","top_k":5}`. Untuk Boolean: `{"query":"kopi AND bubuk","method":"Boolean","top_k":10}`. VSM menampilkan cosine similarity; Boolean memakai indikator match 1 dan urutan ID, bukan skor similarity.

Evaluasi adalah snapshot eksperimen Colab, bukan dihitung otomatis untuk query pengguna baru. `verify.py` membandingkan ranking/score API terhadap `runs.csv` untuk 10 query dan dua metode utama pada Top-5/10, serta menghitung kembali metrik empat konfigurasi berdasarkan run dan label yang diekspor. Skenario ablation hanya ada di evaluasi, bukan pilihan metode pencarian utama. Jika hasil beda, periksa versi library dan Python (lihat manifest), jangan mengubah label untuk menutupi perbedaan. Hasil verifikasi belum tersedia sampai ZIP asli diimpor dan skrip dijalankan lokal.

## Catatan

- Jika `bundle` sudah ada dan ingin memperbarui hasil Colab, pindahkan folder lama sebagai cadangan, lalu jalankan `setup_data.py` lagi. Skrip memvalidasi checksum koleksi, kelengkapan ZIP, dan kesamaan modul IR.
- `requirements.txt` mengacu pada versi library yang diekspor dari Colab. Jika instalasi paket gagal, gunakan versi Python kompatibel dengan paket tersebut; jangan mengganti semua versi tanpa memeriksa hasil `verify.py`.
- Label relevansi berbantuan AI perlu diverifikasi anggota kelompok. Evaluasi menggunakan pooled judgment; Recall@10 tidak dihitung karena penilaian koleksi tidak menyeluruh.
- Flask server lokal ini bukan konfigurasi production. Deployment belum dilakukan. Folder `bundle` sengaja diabaikan oleh Git karena data/gambar perlu ditinjau izin distribusinya sebelum dipublikasikan. Nantinya strategi hosting dan pemuatan aset dibahas terpisah.
