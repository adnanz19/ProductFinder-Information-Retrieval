"""ProductFinder local web application. Uses the original Colab IR engine."""
import hashlib
import json
import math
import os
from pathlib import Path, PurePosixPath
from urllib.parse import urlsplit

import pandas as pd
from flask import Flask, abort, jsonify, render_template, request, send_from_directory, url_for
from ir_core import SearchEngine, preprocessing_steps

ROOT = Path(__file__).resolve().parent
METHOD_LABELS = {'VSM':'VSM lengkap', 'Boolean':'Boolean', 'VSM_Minimal':'VSM minimal', 'VSM_Stopword':'VSM + stopword'}
FIGURES = {'mean_precision.png':'Rata-rata precision', 'precision_at_5.png':'Precision@5 per query',
           'precision_at_10.png':'Precision@10 per query', 'relevance_distribution.png':'Distribusi relevansi hasil'}
DOWNLOADS = {'metrics.csv', 'summary_metrics.csv', 'queries.csv', 'runs.csv', 'judgments_labeled.csv',
             'error_analysis.csv', 'relevant_examples.csv', 'comparison_delta.csv'}

def read_csv(path):
    return pd.read_csv(path, dtype=str, keep_default_na=False)

def safe_external(value):
    try:
        u = urlsplit(str(value))
        return str(value) if u.scheme in ('http','https') and (u.hostname == 'tokopedia.com' or (u.hostname or '').endswith('.tokopedia.com')) else ''
    except ValueError:
        return ''

def create_app(bundle_dir=None):
    app = Flask(__name__)
    app.config['MAX_CONTENT_LENGTH'] = 32 * 1024
    base = Path(bundle_dir or os.getenv('PRODUCTFINDER_BUNDLE', ROOT/'bundle')).resolve()
    if not (base/'manifest.json').is_file():
        raise RuntimeError('Paket Colab belum tersedia. Jalankan python setup_data.py terlebih dahulu.')
    manifest = json.loads((base/'manifest.json').read_text(encoding='utf-8'))
    csv_path = base/'data/koleksi_produk.csv'
    if hashlib.sha256(csv_path.read_bytes()).hexdigest() != manifest.get('collection_sha256'):
        raise RuntimeError('Checksum dataset tidak sesuai. Impor ulang ZIP asli.')
    products = read_csv(csv_path)
    required = {'doc_id','name','description','processed','thumbnail_local'}
    if not required.issubset(products.columns) or len(products) < 100 or products.doc_id.eq('').any() or products.processed.eq('').any():
        raise RuntimeError('Koleksi produk tidak valid.')
    engine = SearchEngine(products)
    by_id = products.set_index('doc_id', drop=False)
    eval_dir = base/'evaluation'
    queries = read_csv(eval_dir/'queries.csv')
    summary = read_csv(eval_dir/'summary_metrics.csv')
    metrics = read_csv(eval_dir/'metrics.csv')
    app.extensions['ir_engine'] = engine
    app.extensions['ir_bundle'] = base

    def thumb(row):
        value = str(row.get('thumbnail_local',''))
        p = PurePosixPath(value)
        if len(p.parts) == 3 and p.parts[:2] == ('assets','thumbnails') and p.suffix.lower() in ('.webp','.png','.jpg','.jpeg') and (base/value).is_file():
            return url_for('thumbnail', filename=p.name)
        return url_for('static', filename='placeholder.svg')

    def product_dict(row):
        return {key:str(row.get(key,'')) for key in ('doc_id','name','description','price_text','category_name','shop_name','shop_city','rating','sold_count_text','review_count')} | {'thumbnail':thumb(row),'url':safe_external(row.get('url','')), 'detail_url':url_for('product_detail', doc_id=str(row['doc_id']))}

    @app.context_processor
    def context():
        return {'document_count':len(products), 'vocab_count':len(engine.vectorizer.vocabulary_), 'method_labels':METHOD_LABELS}

    @app.get('/')
    def home():
        examples = queries[['query_vsm','query_boolean']].to_dict('records')
        return render_template('index.html', examples=examples)

    @app.post('/api/search')
    def search():
        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            return jsonify(error='Kirim data JSON yang valid.'),400
        query, method, k = data.get('query'), data.get('method'), data.get('top_k')
        if not isinstance(query,str) or not query.strip() or len(query)>500:
            return jsonify(error='Query wajib diisi, maksimal 500 karakter.'),400
        if method not in ('VSM','Boolean') or type(k) is not int or k not in (5,10):
            return jsonify(error='Pilih Boolean atau VSM dan Top-5 atau Top-10.'),400
        try:
            frame = engine.search(query.strip(), method, k)
        except (ValueError, RecursionError) as exc:
            return jsonify(error=str(exc)),400
        results = []
        for _, row in frame.iterrows():
            item = product_dict(row)
            item['description'] = item['description'][:300]
            item['rank'] = int(row['rank'])
            item['score'] = float(row['score']) if method=='VSM' else None
            item['match'] = int(row['match']) if method=='Boolean' else None
            results.append(item)
        return jsonify(query=query.strip(), method=method, top_k=k, count=len(results), results=results)

    @app.get('/product/<doc_id>')
    def product_detail(doc_id):
        if doc_id not in by_id.index:
            abort(404)
        return render_template('product.html', product=product_dict(by_id.loc[doc_id]))

    @app.get('/media/thumbnails/<filename>')
    def thumbnail(filename):
        if Path(filename).suffix.lower() not in ('.webp','.jpg','.jpeg','.png'):
            abort(404)
        return send_from_directory(base/'assets/thumbnails', filename)

    @app.get('/preprocessing')
    def preprocessing():
        return render_template('preprocessing.html')

    @app.post('/api/preprocessing')
    def preprocess_api():
        data = request.get_json(silent=True)
        text = data.get('text') if isinstance(data,dict) else None
        if not isinstance(text,str) or not text.strip() or len(text)>2000:
            return jsonify(error='Isi teks, maksimal 2.000 karakter.'),400
        return jsonify(steps=preprocessing_steps(text))

    def percentage(value):
        try:
            x=float(value)
            return f'{100*x:.1f}%' if math.isfinite(x) else '—'
        except (ValueError,TypeError):
            return '—'
    app.jinja_env.filters['percentage']=percentage

    @app.get('/evaluation')
    def evaluation():
        rows = metrics.merge(queries[['query_id','query_vsm']],on='query_id',how='left').to_dict('records')
        examples = {}
        for name in ('relevant_examples','error_analysis'):
            path = eval_dir/f'{name}.csv'
            examples[name] = read_csv(path).head(6).to_dict('records') if path.is_file() else []
        figures=[(name,title) for name,title in FIGURES.items() if (eval_dir/'figures'/name).is_file()]
        return render_template('evaluation.html', summary=summary.to_dict('records'), metrics=rows,
                               examples=examples, figures=figures, manifest=manifest,
                               downloads=sorted(x for x in DOWNLOADS if (eval_dir/x).is_file()))

    @app.get('/evaluation/figure/<filename>')
    def figure(filename):
        if filename not in FIGURES: abort(404)
        return send_from_directory(eval_dir/'figures', filename)

    @app.get('/evaluation/download/<filename>')
    def download(filename):
        if filename not in DOWNLOADS: abort(404)
        return send_from_directory(eval_dir, filename, as_attachment=True)

    @app.get('/about')
    def about():
        p=base/'results/functional_testing.csv'
        tests=read_csv(p) if p.is_file() else pd.DataFrame()
        manual_path=base/'results/manual_calculation.csv'
        manual=read_csv(manual_path) if manual_path.is_file() else pd.DataFrame()
        return render_template('about.html', manifest=manifest, tests=tests.to_dict('records'), test_columns=list(tests.columns), manual=manual.to_dict('records'), manual_columns=list(manual.columns))

    @app.errorhandler(404)
    def not_found(_):
        return render_template('error.html', message='Halaman atau produk tidak ditemukan.'),404

    return app

if __name__=='__main__':
    create_app().run(host='127.0.0.1', port=5000, debug=False)
