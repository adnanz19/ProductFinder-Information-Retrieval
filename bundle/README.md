# ProductFinder — paket eksperimen dan integrasi Flask

Paket ini bukan website jadi. Gradio dan Streamlit tidak disertakan.
Gunakan Python yang kompatibel dengan versi pada manifest.json. Instal dependensi inti:

    python -m pip install -r requirements.txt

Contoh integrasi Python (dari root paket):

    import pandas as pd
    from ir_core import SearchEngine
    products = pd.read_csv('data/koleksi_produk.csv', dtype={'id':str, 'doc_id':str}, keep_default_na=False)
    engine = SearchEngine(products)
    print(engine.search('kopi bubuk', 'VSM', 5)[['rank','doc_id','name','score']])
    print(engine.search('kopi AND bubuk', 'Boolean', 10)[['rank','doc_id','name','match']])

Bangun engine sekali saat backend dimulai; panggil engine.search(query, method, k)
untuk tiap request. Top-k hanya 5/10. Boolean memakai match=1, urutan ID,
bukan similarity. Thumbnail menggunakan path relatif thumbnail_local.
Flask, Gunicorn, template HTML, CSS, JS dan konfigurasi hosting ditambahkan
pada tahap pengembangan website; requirements.txt saat ini hanya dependensi inti.

Folder evaluation: queries, runs, label sumber GitHub, label tervalidasi,
metrics, summary, perbandingan, analisis kesalahan dan grafik. Folder results:
statistik dataset, preprocessing, pengujian dan perhitungan manual.
requirements-experiment.txt mencatat versi eksperimen yang benar-benar digunakan.
Untuk reproduksi terdekat, instal versi tersebut sebelum mengulang notebook
pada Python yang kompatibel. Notebook ipynb disimpan terpisah melalui File > Download.

Cantumkan sumber dataset, algoritma, library dan penggunaan AI secara jujur.
Verifikasi label dan izin distribusi dataset/gambar sebelum publikasi website.
