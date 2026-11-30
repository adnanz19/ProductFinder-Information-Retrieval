"""Import the exact Colab export. Run from anywhere: python setup_data.py [zip]."""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import shutil
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parent
REQUIRED = {'ir_core.py', 'data/koleksi_produk.csv', 'manifest.json', 'requirements.txt',
            'evaluation/queries.csv', 'evaluation/runs.csv', 'evaluation/metrics.csv',
            'evaluation/summary_metrics.csv', 'evaluation/judgments_labeled.csv',
            'results/functional_testing.csv'}

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def import_bundle(archive, target=ROOT/'bundle'):
    target = Path(target)
    if target.exists():
        raise ValueError(f'{target} sudah ada. Pindahkan folder lama sebagai cadangan sebelum mengimpor ulang.')
    with tempfile.TemporaryDirectory(dir=target.parent, prefix='bundle_import_') as temp:
        stage = Path(temp)/'bundle'
        stage.mkdir()
        with zipfile.ZipFile(archive) as z:
            if not REQUIRED.issubset(z.namelist()):
                raise ValueError('ZIP bukan hasil Tahap 12 notebook Flask yang lengkap.')
            if z.testzip() is not None:
                raise ValueError('ZIP rusak.')
            for member in z.infolist():
                p = PurePosixPath(member.filename)
                if p.is_absolute() or '..' in p.parts or '\\' in member.filename or ':' in member.filename:
                    raise ValueError('Path ZIP tidak aman.')
                dest = stage.joinpath(*p.parts)
                if member.is_dir():
                    dest.mkdir(parents=True, exist_ok=True)
                else:
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    with z.open(member) as src, dest.open('wb') as dst:
                        shutil.copyfileobj(src, dst)
        manifest = json.loads((stage/'manifest.json').read_text(encoding='utf-8'))
        if digest(stage/'data/koleksi_produk.csv') != manifest.get('collection_sha256'):
            raise ValueError('Checksum koleksi tidak sesuai manifest.')
        if (stage/'ir_core.py').read_text(encoding='utf-8').strip() != (ROOT/'ir_core.py').read_text(encoding='utf-8').strip():
            raise ValueError('Modul ir_core berbeda dengan notebook final yang menjadi dasar website. Jangan mencampur versi.')
        # Windows may deny renaming a recently extracted directory.
        # Create the destination exclusively, then copy the validated files.
        target.mkdir(exist_ok=False)
        try:
            shutil.copytree(stage, target, dirs_exist_ok=True)
            if digest(target/'data/koleksi_produk.csv') != manifest.get('collection_sha256'):
                raise ValueError('Checksum koleksi setelah penyalinan tidak sesuai.')
        except Exception:
            # Only remove the destination created by this import attempt.
            try:
                shutil.rmtree(target)
            except OSError:
                print(f'Folder impor parsial masih ada: {target}. Pindahkan sebelum mencoba lagi.')
            raise
    print(f'Paket berhasil diimpor ke {target}')
    print('Dataset dan modul IR cocok. Lanjutkan instalasi requirements.txt.')

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('zip', nargs='?', type=Path, default=ROOT/'tokopedia_ir_flask_bundle.zip')
    args = parser.parse_args()
    if not args.zip.is_file():
        parser.error(f'ZIP belum ditemukan: {args.zip}. Unduh dari Tahap 12 Colab, lalu letakkan di folder proyek.')
    try:
        import_bundle(args.zip)
    except (ValueError, OSError, zipfile.BadZipFile, KeyError) as exc:
        parser.exit(1, f'Impor gagal: {exc}\n')
