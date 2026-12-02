# ProductFinder — Website Information Retrieval (Lokal & Render Deployment)

Website Flask dengan HTML/Jinja, CSS, dan JavaScript vanilla untuk Information Retrieval produk Tokopedia. Backend menggunakan `ir_core.py` dari notebook Google Colab final.

## Anggota Kelompok 7

- **Pandu Nugraha Saputra** (2310511029)
- **Bima Adnandita** (2310511039)
- **Muhammad Iqbal Abdurrahman** (2310511044)
- **Vincentius Gerd** (2310511146)

---

## Sumber Dataset

Dataset yang digunakan dalam proyek ini bersumber dari Kaggle:

- **Nama Dataset**: Tokopedia Products 2025
- **URL**: [https://www.kaggle.com/datasets/nsmlehq/tokopedia-products-2025](https://www.kaggle.com/datasets/nsmlehq/tokopedia-products-2025)
- **Deskripsi**: Kumpulan data produk Tokopedia yang mencakup informasi nama produk, harga, kategori, deskripsi, toko, dan gambar thumbnail untuk keperluan eksperimen Information Retrieval (Boolean Model dan Vector Space Model / VSM).

---

## Google Colab & Source Code

Seluruh proses preprocessing, eksperimen IR, perhitungan metrik, dan ekstraksi bundel dijalankan melalui Google Colab:

- **Colab Notebook**: [Google Colab Link](https://colab.research.google.com/drive/1_RagaUQMOQhb9ah_h5zTgIl5J5UXXBz4?usp=sharing)
- **Folder Colab**: `@Code_Collab/` (`Tokopedia_IR_Colab.ipynb`) menghasilkan bundel data terstruktur, indeks, dan hasil evaluasi yang diintegrasikan ke dalam aplikasi web Flask ini.

---

## Prasyarat Menjalankan Lokal

- Python 3.10+ (atau Python 3.11/3.12)
- VS Code / terminal

---

## Cara Menjalankan di Windows (PowerShell)

> **PENTING**: Pastikan Anda berpindah ke dalam folder `ProductFinder-Information-Retrieval` terlebih dahulu di PowerShell sebelum menjalankan perintah-perintah di bawah ini.

```powershell
# 1. Pindah ke folder proyek
cd ProductFinder-Information-Retrieval

# 2. Buat virtual environment
python -m venv .venv

# 3. Instal dependensi Python (kompatibel dengan Python 3.10+)
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt

# 4. Jalankan setup data (jika folder bundle belum ada / ingin impor ulang)
# Catatan: Jika folder bundle sudah ada dan lengkap, lewati langkah setup_data.py ini.
# Jika ingin re-import ZIP: Rename-Item .\bundle .\bundle.backup lalu jalankan setup_data.py
# .\.venv\Scripts\python.exe setup_data.py

# Lewati langkah setup_data.py jika folder bundle sudah ada dan lengkap.

# 5. Jalankan verifikasi pengujian
.\.venv\Scripts\python.exe verify.py

# 6. Jalankan aplikasi web Flask
.\.venv\Scripts\python.exe app.py
```

Buka `http://127.0.0.1:5000` di browser. Tekan `Ctrl+C` di terminal untuk menghentikan server.

---

## Struktur Direktori

```
ProductFinder-Information-Retrieval/
  app.py                        # Routing Flask + API JSON
  ir_core.py                    # Modul Information Retrieval
  setup_data.py                 # Validasi dan setup bundel data
  verify.py                     # Skrip verifikasi hasil dan API
  requirements.txt              # Dependensi Python
  README.md                     # Dokumentasi proyek
  templates/                    # Template HTML (Jinja2)
  static/                       # Aset statis (CSS, JS, placeholder)
  bundle/                       # Data koleksi, aset, dan hasil eksperimen
```

---

## Deployment di Render

Aplikasi ini telah di-deploy secara online dan dapat diakses melalui tautan berikut:

- **Live Website**: [https://productfinder-information-retrieval.onrender.com/](https://productfinder-information-retrieval.onrender.com/)

### Langkah-langkah Deployment di Render:

1. Hubungkan repository GitHub yang berisi kode sumber `ProductFinder-Information-Retrieval` ke layanan Render.
2. Buat **Web Service** baru di dashboard Render.
3. Konfigurasi build dan start command:
   - **Environment**: Python 3
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `python app.py`
4. Pastikan file data bundle atau direktori yang diperlukan ikut terunggah atau dikonfigurasi dengan benar agar engine IR dapat memuat indeks saat server startup.
