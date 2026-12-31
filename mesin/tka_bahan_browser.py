"""Skrip `/tka/bahan`: jalur tryout, kartu hasil, dan tawaran Mini Class menurut ringkasan hasil di HP ini.

Konstanta statis tanpa interpolasi (hash CSP didaftarkan `web._kirim_privat`). Ringkasan ditulis layar hasil tryout
(`tka_hasil_browser.simpanRingkas`) ke `localStorage`; di sini hanya dibaca dan tidak pernah dikirim ke server. Tanpa
ringkasan, halaman tetap seperti yang ditulis server.

Tawaran hanya muncul bila dua tryout terakhir sama-sama banyak keliru di kelompok yang sama. Soal kosong tidak dihitung
keliru.
"""
from __future__ import annotations

SKRIP_BAHAN = """<script>(function () {
  'use strict';
  const akar = document.querySelector('.bm-halaman');
  if (!akar) return;
  const NOMOR = [1, 2, 3];
  const KELIRU_MIN = 3;
  const PORSI_KELIRU = 0.3;
  const SOAL_MAKS = 60;
  const JEDA_BULATAN_MS = 40;
  const JUDUL = {1: 'Satu tryout selesai!', 2: 'Tinggal satu lagi!', 3: 'Tiga tryout selesai!'};
  const ringkasan = JSON.parse(akar.dataset.ringkasan);

  const el = id => document.getElementById(id);
  const semua = sel => Array.from(akar.querySelectorAll(sel));

  function buat(tag, kelas, teks) {
    const x = document.createElement(tag);
    if (kelas) x.className = kelas;
    if (teks !== undefined) x.textContent = teks;
    return x;
  }

  function isi(induk, anak) {
    anak.forEach(a => induk.appendChild(a));
    return induk;
  }

  /* ---- ringkasan hasil di HP ---- */
  function barisSah(b) {
    return Array.isArray(b) && b.length === 4 && typeof b[0] === 'string'
      && b.slice(1).every(n => Number.isInteger(n) && n >= 0 && n <= SOAL_MAKS) && b[1] + b[2] <= b[3];
  }

  function baca(nomor) {
    try {
      const d = JSON.parse(window.localStorage.getItem(akar.dataset['simpan' + nomor]));
      const sah = d && Array.isArray(d.kelompok) && d.kelompok.length && d.kelompok.every(barisSah)
        && Array.isArray(d.saran) && d.saran.every(s => typeof s === 'string');
      return sah ? {nomor: nomor, kelompok: d.kelompok, saran: d.saran} : null;
    } catch (e) {
      return null; /* simpanan diblokir atau rusak: tampil seperti belum tryout */
    }
  }

  const jumlah = (h, kolom) => h.kelompok.reduce((n, b) => n + b[kolom], 0);
  const kecil = teks => teks.charAt(0).toLowerCase() + teks.slice(1);
  const cari = (h, nama) => h.kelompok.find(b => b[0] === nama);

  function banyakKeliru(h, nama) {
    const b = cari(h, nama);
    return Boolean(b) && b[2] >= KELIRU_MIN && b[2] / b[3] > PORSI_KELIRU;
  }

  /* ---- jalur tryout ---- */
  function tampilBatu(nomor, h, kini) {
    const batu = akar.querySelector('[data-batu="' + nomor + '"]');
    batu.className = 'bm-batu ' + (h ? 'bm-selesai' : nomor === kini ? 'bm-kini' : 'bm-nanti');
    batu.querySelector('img').hidden = nomor !== kini;
    const bulat = batu.querySelector('b');
    bulat.textContent = h ? '' : nomor === kini ? 'Mulai' : String(nomor);
    if (h) bulat.appendChild(isi(buat('span', '', String(jumlah(h, 1))), [buat('small', '', 'dari ' + jumlah(h, 3))]));
  }

  function tampilJalur(hasil) {
    const kini = NOMOR.find(n => !hasil.some(h => h.nomor === n));
    NOMOR.forEach(n => tampilBatu(n, hasil.find(h => h.nomor === n), kini));
    el('bm-judul').textContent = JUDUL[hasil.length];
  }

  /* ---- kartu hasil ---- */
  function deret(label, b) {
    const titik = Array.from({length: b[3]}, (_, n) => {
      const bulat = buat('i', n < b[1] ? 'bm-ya' : '');
      bulat.style.animationDelay = n * JEDA_BULATAN_MS + 'ms';
      return bulat;
    });
    const teks = isi(buat('p'), [buat('span', '', label), buat('span', '', b[1] + ' dari ' + b[3])]);
    const baris = isi(buat('div', 'bm-titik'), titik);
    baris.setAttribute('aria-hidden', 'true');
    return isi(buat('div', 'bm-deret'), [teks, baris]);
  }

  function pasangTujuan(akhir, bahan) {
    semua('[data-ke-ringkasan]').forEach(a => {
      a.hidden = !bahan;
      if (bahan) a.setAttribute('href', bahan[1]);
    });
    semua('[data-ke-bahas]').forEach(t => {
      t.hidden = Boolean(bahan) || !akar.querySelector('[data-batu]');
      t.addEventListener('click', () => akar.querySelector('[data-batu="' + akhir.nomor + '"]').click());
    });
  }

  function tampilKartu(hasil, sulit, bahan) {
    const akhir = hasil[hasil.length - 1];
    const nama = akhir.saran[0];
    const baris = sulit ? hasil.slice(-2).map(h => deret('Tryout ' + h.nomor, cari(h, nama)))
      : akhir.kelompok.filter(b => !nama || b[0] === nama).map(b => deret(b[0], b));
    el('bm-hasil-judul').textContent = sulit ? nama + ' masih bikin bingung'
      : nama ? 'Mulai dari ' + kecil(bahan ? bahan[0] : akhir.saran[1] || nama) : 'Semua yang dijawab sudah tepat';
    isi(el('bm-hasil-isi'), baris);
    el('bm-mulai').hidden = true;
    el('bm-hasil').hidden = false;
  }

  /* ---- tawaran ---- */
  function tekan(atribut, nilai) {
    semua('[data-' + atribut + ']').forEach(x => x.setAttribute('aria-pressed', String(x.dataset[atribut] === nilai)));
  }

  function temu(nilai) {
    tekan('temu', nilai);
    semua('[data-temu]').forEach(x => { x.className = Number(x.dataset.temu) < Number(nilai) ? 'bm-lewat' : ''; });
    semua('[data-catatan]').forEach(x => { x.hidden = x.dataset.catatan !== nilai; });
  }

  function pilih(nilai) {
    tekan('pilih', nilai);
    semua('[data-isi]').forEach(x => { x.hidden = x.dataset.isi !== nilai; });
  }

  function tampilTawaran(akhir, bahan) {
    el('bm-bunda-judul').textContent = bahan ? 'Malam ini satu ringkasan dulu' : 'Malam ini satu pembahasan dulu';
    el('bm-bunda-isi').textContent = bahan ? bahan[0] : akhir.saran[1] || akhir.saran[0];
    semua('[data-temu]').forEach(x => x.addEventListener('click', () => temu(x.dataset.temu)));
    semua('[data-pilih]').forEach(x => x.addEventListener('click', () => pilih(x.dataset.pilih)));
    temu('0');
    el('bm-hasil-aksi').hidden = true; /* pilihannya sudah ada tepat di bawah kartu */
    el('bm-tawaran').hidden = false;
  }

  const hasil = NOMOR.map(baca).filter(Boolean);
  if (!hasil.length) return;
  const akhir = hasil[hasil.length - 1];
  const sulit = hasil.length > 1 && Boolean(akhir.saran[0])
    && hasil.slice(-2).every(h => banyakKeliru(h, akhir.saran[0]));
  const kode = akhir.saran.slice(1).find(m => Object.prototype.hasOwnProperty.call(ringkasan, m));
  const bahan = kode === undefined ? null : ringkasan[kode];
  if (akar.querySelector('[data-batu]')) tampilJalur(hasil);
  tampilKartu(hasil, sulit, bahan);
  if (akhir.saran.length) pasangTujuan(akhir, bahan);
  if (sulit && el('bm-tawaran')) tampilTawaran(akhir, bahan);
})();</script>"""
