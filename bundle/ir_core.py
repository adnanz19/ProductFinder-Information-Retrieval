"""Shared preprocessing, Boolean retrieval, VSM, and evaluation helpers."""
import html
import re
import unicodedata
from collections import defaultdict
from functools import lru_cache
import numpy as np
import pandas as pd
from Sastrawi.Stemmer.StemmerFactory import StemmerFactory
from Sastrawi.StopWordRemover.StopWordRemoverFactory import StopWordRemoverFactory
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

_stemmer = StemmerFactory().create_stemmer()
STOPWORDS = set(StopWordRemoverFactory().get_stop_words()) - {"tanpa", "tidak", "bukan"}

@lru_cache(maxsize=100_000)
def stem_token(token):
    return token if any(c.isdigit() for c in token) else _stemmer.stem(token)

def preprocessing_steps(text):
    clean = unicodedata.normalize("NFKC", html.unescape(str(text)))
    clean = clean.replace("\\n", " ").replace("\\r", " ")
    clean = re.sub(r"<[^>]+>", " ", clean)
    clean = re.sub(r"https?://\S+|www\.\S+", " ", clean)
    clean = re.sub(r"\s+", " ", clean).strip()
    lower = clean.lower()
    tokens = re.findall(r"[a-z0-9]+", lower)
    filtered = [t for t in tokens if t not in STOPWORDS]
    stems = [stem_token(t) for t in filtered]
    return {"normalisasi": clean, "case_folding": lower,
            "tokenisasi": tokens, "stopword_removal": filtered,
            "stemming": stems, "hasil": " ".join(stems)}

def preprocess(text):
    return preprocessing_steps(text)["hasil"]

def make_vectorizer():
    return TfidfVectorizer(tokenizer=str.split, token_pattern=None,
                           lowercase=False, norm="l2", smooth_idf=True,
                           sublinear_tf=False)

def prepare_products(raw, steps_by_text=None):
    required = {"id", "name", "description", "thumbnail"}
    if required - set(raw.columns):
        raise ValueError(f"Kolom tidak ditemukan: {required - set(raw.columns)}")
    p = raw.copy()
    audit = {"baris_awal": len(p)}
    for col in ["name", "description"]:
        p[col] = p[col].fillna("").astype(str).str.strip()
    audit["nama_kosong"] = int(p["name"].eq("").sum())
    audit["deskripsi_kosong"] = int(p["description"].eq("").sum())
    p = p[p["name"].ne("") & p["description"].ne("")].copy()
    audit["setelah_filter_kosong"] = len(p)
    p["id"] = p["id"].astype("string").str.strip()
    if p["id"].isna().any() or p["id"].eq("").any():
        raise ValueError("Ada ID kosong; periksa data sebelum melanjutkan.")
    before = len(p)
    p = p.drop_duplicates()
    audit["duplikat_baris_dibuang"] = before - len(p)
    audit["setelah_duplikat_baris"] = len(p)
    if p["id"].duplicated().any():
        raise ValueError("ID berulang dengan data berbeda; periksa konflik.")
    p = p.sort_values("id")
    before = len(p)
    p = p.drop_duplicates(subset=["name", "description"])
    audit["duplikat_konten_dibuang"] = before - len(p)
    audit["setelah_duplikat_konten"] = len(p)
    p["doc_id"] = p["id"]
    p["text"] = p["name"] + " " + p["description"]
    # Simpan hasil seluruh tahap sekali untuk statistik dan ablation.
    if steps_by_text is None:
        steps_by_text = {}
    for text in p["text"].unique():
        if text not in steps_by_text:
            steps_by_text[text] = preprocessing_steps(text)
    p["processed"] = p["text"].map(lambda text: steps_by_text[text]["hasil"])
    audit["kosong_setelah_preprocessing"] = int(p["processed"].eq("").sum())
    p = p[p["processed"].ne("")].reset_index(drop=True)
    audit["dokumen_final"] = len(p)
    if len(p) < 100:
        raise ValueError("Dokumen final kurang dari 100; periksa kebijakan seleksi.")
    return p, audit

def boolean_ids(query, index, universe):
    """Parser: NOT > AND > OR; operand diproses setelah operator dikenali."""
    tokens = re.findall(r"\(|\)|[^\s()]+", query)
    if len(tokens) > 200:
        raise ValueError("Query Boolean terlalu panjang (maksimum 200 token).")
    pos = 0

    def peek():
        return tokens[pos].upper() if pos < len(tokens) else None

    def atom():
        nonlocal pos
        if peek() is None:
            raise ValueError("Query belum lengkap.")
        if peek() == "(":
            pos += 1
            result = parse_or()
            if peek() != ")":
                raise ValueError("Kurung penutup tidak ditemukan.")
            pos += 1
            return result
        if peek() in {"AND", "OR", ")"}:
            raise ValueError("Posisi operator tidak valid.")
        word = tokens[pos]
        pos += 1
        terms = preprocess(word).split()
        if not terms:
            raise ValueError(f"Istilah '{word}' kosong setelah preprocessing.")
        result = set(universe)
        for term in terms:
            result &= index.get(term, set())
        return result

    def parse_not():
        nonlocal pos
        if peek() == "NOT":
            pos += 1
            return universe - parse_not()
        return atom()

    def parse_and():
        nonlocal pos
        result = parse_not()
        while peek() == "AND":
            pos += 1
            right = parse_not()
            result = result & right
        return result

    def parse_or():
        nonlocal pos
        result = parse_and()
        while peek() == "OR":
            pos += 1
            right = parse_and()
            result = result | right
        return result

    if not tokens:
        raise ValueError("Masukkan query.")
    result = parse_or()
    if pos != len(tokens):
        raise ValueError("Gunakan operator eksplisit, contoh: kopi AND bubuk.")
    return result

class SearchEngine:
    def __init__(self, products):
        from collections import defaultdict
        self.products = products.sort_values("doc_id").reset_index(drop=True).copy()
        if self.products.empty or self.products["doc_id"].duplicated().any():
            raise ValueError("Koleksi kosong atau ID dokumen berulang.")
        self.vectorizer = make_vectorizer()
        self.X = self.vectorizer.fit_transform(self.products["processed"])
        self.index = defaultdict(set)
        for i, text in enumerate(self.products["processed"]):
            for term in set(text.split()):
                self.index[term].add(i)
        self.universe = set(range(len(self.products)))

    def search(self, query, method="VSM", k=10):
        if k not in (5, 10):
            raise ValueError("Top-k harus 5 atau 10.")
        if not str(query).strip():
            raise ValueError("Masukkan query.")
        if method == "VSM":
            q = self.vectorizer.transform([preprocess(query)])
            scores = cosine_similarity(q, self.X).ravel()
            result = self.products.copy()
            result["score"] = scores
            result = result[result["score"] > 0].sort_values(
                ["score", "doc_id"], ascending=[False, True])
        elif method == "Boolean":
            ids = sorted(boolean_ids(query, self.index, self.universe))
            result = self.products.iloc[ids].copy().sort_values("doc_id")
            result["match"] = 1
        else:
            raise ValueError("Metode harus VSM atau Boolean.")
        result = result.head(int(k)).reset_index(drop=True)
        result.insert(0, "rank", range(1, len(result) + 1))
        return result

def evaluate_runs(queries, runs, judgments, methods=("VSM", "Boolean")):
    """P@k hanya dihitung bila hasil sampai posisi k sudah dinilai; penyebut tetap k."""
    labels = {}
    for (qid, did), group in judgments.groupby(["query_id", "doc_id"]):
        values = pd.to_numeric(group["relevant"], errors="coerce")
        if not values.isin([0, 1]).all() or values.nunique() != 1:
            raise ValueError(f"Label tidak valid/konflik: {qid}, {did}")
        labels[(str(qid), str(did))] = int(values.iloc[0])
    rows = []
    for qid in queries["query_id"].astype(str):
        for method in methods:
            run = runs[(runs["query_id"] == qid) &
                       (runs["method"] == method)].sort_values("rank")
            ids = run["doc_id"].astype(str).tolist()
            missing = [d for d in ids if (qid, d) not in labels]
            row = {"query_id": qid, "method": method,
                   "hasil_ditemukan": len(ids), "belum_dinilai": len(missing)}
            for k in [5, 10]:
                row[f"P@{k}"] = (
                    float("nan") if any((qid, d) not in labels for d in ids[:k]) else
                    sum(labels[(qid, d)] for d in ids[:k]) / k
                )
            rows.append(row)
    return pd.DataFrame(rows)
