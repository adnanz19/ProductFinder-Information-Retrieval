'use strict';

const $ = id => document.getElementById(id);

function el(tag, cls, text) {
    const n = document.createElement(tag);

    if (cls) n.className = cls;
    if (text !== undefined) n.textContent = String(text);

    return n;
}

async function post(url, body) {
    const res = await fetch(url, {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json'
        },
        body: JSON.stringify(body)
    });

    let data;

    try {
        data = await res.json();
    } catch {
        throw new Error('Server tidak mengembalikan respons JSON.');
    }

    if (!res.ok) {
        throw new Error(data.error || 'Permintaan gagal.');
    }

    return data;
}

function fallback(img, path = '/static/placeholder.svg') {
    img.addEventListener('error', () => {
        img.src = path;
    }, { once: true });
}

// ==================================================
// PRODUCT CARD
// ==================================================

function card(p, method) {
    const article = el('article', 'product-card');

    const photo = el('a', 'product-image');
    photo.href = p.detail_url;

    const img = el('img');

    img.src = p.thumbnail;
    img.alt = p.name;
    img.loading = 'lazy';

    fallback(img);

    photo.append(
        img,
        el('span', 'rank', `#${p.rank}`)
    );

    const content = el('div', 'product-content');

    content.append(
        el('span', 'category', p.category_name || 'Produk')
    );

    const link = el('a', 'product-title', p.name);
    link.href = p.detail_url;

    content.append(
        link,
        el('div', 'price', p.price_text || 'Harga tidak tersedia')
    );

    const meta = [
        p.shop_name,
        p.rating ? `★ ${p.rating}` : '',
        p.sold_count_text ? `${p.sold_count_text} terjual` : ''
    ].filter(Boolean).join(' · ');

    content.append(
        el('p', 'product-meta', meta)
    );

    const score = el('div', 'score');

    score.append(
        el(
            'span',
            '',
            method === 'VSM'
                ? 'Cosine similarity'
                : 'Boolean match'
        ),
        el(
            'strong',
            '',
            method === 'VSM'
                ? p.score.toFixed(6)
                : String(p.match)
        )
    );

    content.append(score);

    const more = el('a', 'detail-link', 'Lihat detail →');
    more.href = p.detail_url;

    content.append(more);

    article.append(photo, content);

    return article;
}

// ==================================================
// SEARCH FORM
// ==================================================

const search = $('search-form');

if (search) {

    const method = $('method');

    const exampleButtons = document.querySelectorAll(
        'button[data-vsm][data-boolean]'
    );

    // ==============================================
    // CONTOH QUERY DINAMIS
    // ==============================================

    function hint() {

        const isBoolean = method.value === 'Boolean';

        // Mengubah keterangan metode pencarian
        $('method-hint').textContent = isBoolean
            ? 'Gunakan operator eksplisit: kopi AND bubuk, kopi OR susu, kopi AND NOT sachet. Urutan berdasarkan ID, bukan similarity.'
            : 'VSM mengurutkan hasil berdasarkan cosine similarity.';

        // Mengubah placeholder kolom pencarian
        $('query').placeholder = isBoolean
            ? 'Contoh: kopi AND bubuk'
            : 'Contoh: kopi bubuk';

        // Mengubah judul contoh query
        const exampleLabel = $('example-label');

        if (exampleLabel) {
            exampleLabel.textContent = isBoolean
                ? 'Contoh query Boolean:'
                : 'Contoh query VSM:';
        }

        // Mengubah tulisan pada tombol contoh query
        exampleButtons.forEach(btn => {
            btn.textContent = isBoolean
                ? btn.dataset.boolean
                : btn.dataset.vsm;
        });
    }

    // Menjalankan perubahan ketika metode diganti
    method.addEventListener('change', hint);

    // Menampilkan contoh sesuai metode awal
    hint();

    // Menjalankan pencarian ketika contoh query diklik
    exampleButtons.forEach(btn => {

        btn.addEventListener('click', () => {

            $('query').value = method.value === 'Boolean'
                ? btn.dataset.boolean
                : btn.dataset.vsm;

            search.requestSubmit();

        });

    });

    // ==============================================
    // PROSES PENCARIAN PRODUK
    // ==============================================

    search.addEventListener('submit', async e => {

        e.preventDefault();

        const button = search.querySelector('button[type=submit]');
        const status = $('search-status');
        const section = $('result-section');

        button.disabled = true;

        section.setAttribute('aria-busy', 'true');

        status.className = 'notice';
        status.textContent = 'Mencari dokumen…';

        $('results').replaceChildren();
        $('result-count').textContent = '';

        try {

            const data = await post(
                search.dataset.endpoint,
                {
                    query: $('query').value,
                    method: method.value,
                    top_k: Number($('top-k').value)
                }
            );

            $('result-count').textContent =
                `${data.count} hasil · ${data.method} · Top-${data.top_k}`;

            status.textContent = data.count
                ? `Hasil untuk “${data.query}”`
                : 'Tidak ditemukan dokumen yang cocok. Coba query lain.';

            data.results.forEach(p => {
                $('results').append(card(p, data.method));
            });

        } catch (err) {

            status.className = 'notice error';
            status.textContent = err.message;

        } finally {

            button.disabled = false;
            section.setAttribute('aria-busy', 'false');

        }

    });

}

// ==================================================
// TEXT PREPROCESSING
// ==================================================

const pre = $('preprocess-form');

if (pre) {

    pre.addEventListener('submit', async e => {

        e.preventDefault();

        const button = pre.querySelector('button');

        button.disabled = true;

        $('preprocess-results').replaceChildren();
        $('preprocess-status').textContent = 'Memproses…';

        try {

            const { steps } = await post(
                pre.dataset.endpoint,
                {
                    text: $('input-text').value
                }
            );

            const titles = {
                normalisasi: 'Normalisasi',
                case_folding: 'Case folding',
                tokenisasi: 'Tokenization',
                stopword_removal: 'Stopword removal',
                stemming: 'Stemming',
                hasil: 'Hasil akhir'
            };

            Object.entries(titles).forEach(([key, title], i) => {

                const node = el('article', 'panel step');

                node.append(
                    el(
                        'span',
                        'step-index',
                        String(i + 1).padStart(2, '0')
                    ),
                    el('h3', '', title),
                    el(
                        'p',
                        'step-text',
                        Array.isArray(steps[key])
                            ? steps[key].join(' · ')
                            : steps[key]
                    )
                );

                $('preprocess-results').append(node);

            });

            $('preprocess-status').textContent = 'Selesai.';

        } catch (err) {

            $('preprocess-status').textContent = err.message;

        } finally {

            button.disabled = false;

        }

    });

}

// ==================================================
// IMAGE FALLBACK
// ==================================================

document.querySelectorAll('img[data-fallback]').forEach(img => {

    fallback(img, img.dataset.fallback);

    if (img.complete && img.naturalWidth === 0) {
        img.src = img.dataset.fallback;
    }

});