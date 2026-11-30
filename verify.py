"""Compare the real local website's API and evaluation to the Colab export."""
import math
import sys
from app import create_app, read_csv
from ir_core import evaluate_runs


def verify():
    app = create_app()
    base = app.extensions['ir_bundle']
    engine = app.extensions['ir_engine']
    queries = read_csv(base/'evaluation/queries.csv')
    runs = read_csv(base/'evaluation/runs.csv')
    labels = read_csv(base/'evaluation/judgments_labeled.csv')
    metrics = read_csv(base/'evaluation/metrics.csv')
    methods = list(metrics.method.unique())
    checks=[]
    def check(name, condition):
        checks.append((name,bool(condition)))
        print(('PASS' if condition else 'FAIL')+' | '+name)
    with app.test_client() as client:
        for route in ('/','/preprocessing','/evaluation','/about'):
            check(f'GET {route}', client.get(route).status_code == 200)
        for _, q in queries.iterrows():
            for method in ('Boolean','VSM'):
                text=q['query_boolean' if method=='Boolean' else 'query_vsm']
                expected=runs[(runs.query_id==q.query_id)&(runs.method==method)].copy()
                expected['rank']=expected['rank'].astype(int)
                expected=expected.sort_values('rank')
                for k in (5,10):
                    r=client.post('/api/search',json={'query':text,'method':method,'top_k':k})
                    actual=r.get_json() or {}
                    items=actual.get('results',[])
                    target=expected.head(k)
                    ok=r.status_code==200 and [x['doc_id'] for x in items]==target.doc_id.tolist() and [x['rank'] for x in items]==target['rank'].tolist()
                    if ok and method=='VSM':
                        ok=all(math.isclose(x['score'],float(y),rel_tol=1e-8,abs_tol=1e-10) for x,y in zip(items,target.score))
                    if ok and method=='Boolean': ok=all(x['match']==1 and x['score'] is None for x in items)
                    check(f'{q.query_id} {method} Top-{k}: ID, rank, score/match vs Colab',ok)
        for payload in ({'query':'','method':'VSM','top_k':5},{'query':'kopi AND','method':'Boolean','top_k':5},{'query':'kopi','method':'VSM','top_k':3},{'query':'kopi','method':'invalid','top_k':5}):
            check('Validasi input '+str(payload),client.post('/api/search',json=payload).status_code==400)
        r=client.post('/api/search',json={'query':'zzzxxyyq987654321','method':'VSM','top_k':5})
        check('Query di luar vocabulary',r.status_code==200 and r.json['count']==0)
        check('API preprocessing',client.post('/api/preprocessing',json={'text':'KOPI Bubuk 250gram'}).status_code==200)
        row=engine.products.iloc[0]; check('Halaman detail',client.get('/product/'+str(row.doc_id)).status_code==200)
        check('Produk tidak ditemukan',client.get('/product/id-tidak-ada').status_code==404)
        check('Placeholder gambar',client.get('/static/placeholder.svg').status_code==200)
        thumb=engine.products[engine.products.thumbnail_local.ne('')]
        if not thumb.empty:
            path=thumb.iloc[0].thumbnail_local.split('/')[-1]
            check('Thumbnail asli',client.get('/media/thumbnails/'+path).status_code==200)
        else:
            check('Thumbnail asli tersedia',False)
    runs['rank']=runs['rank'].astype(int)
    recalculated=evaluate_runs(queries,runs,labels,methods)
    merged=recalculated.merge(metrics,on=['query_id','method'],suffixes=('_calc','_saved'),validate='one_to_one')
    check('Seluruh metrik evaluasi cocok dengan label',len(merged)==len(metrics)==len(recalculated) and all(math.isclose(float(a),float(b),abs_tol=1e-10) for k in (5,10) for a,b in zip(merged[f'P@{k}_calc'],merged[f'P@{k}_saved'])))
    print(f'\n{sum(ok for _,ok in checks)}/{len(checks)} pengujian PASS.')
    return all(ok for _,ok in checks)

if __name__=='__main__':
    sys.exit(0 if verify() else 1)
