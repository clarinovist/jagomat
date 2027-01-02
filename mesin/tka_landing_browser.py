"""Skrip `/tka`: buka layar kuis/hasil di halaman yang sama dan nilai 5 soal.

Konstanta statis tanpa interpolasi (hash CSP dihitung dari isi `<script>` di respons). Semua soal, gambar, langkah,
dan tautan sudah dirender server (`tka_landing_pages`); skrip hanya membuka-tutup elemen, memberi tanda, dan
memasang teks pendek lewat `textContent`. Tautan tryout dan daftar tidak disentuh. Jawaban hanya di memori halaman:
tanpa jaringan dan tanpa penyimpanan.
"""
from __future__ import annotations

SKRIP_TKA = """
(function () {
  'use strict';
  const halaman = document.querySelector('.tka-halaman');
  if (!halaman) return;
  const semua = (akar, pemilih) => Array.from(akar.querySelectorAll(pemilih));
  const satu = (pemilih, akar) => (akar || halaman).querySelector(pemilih);
  const bagian = nama => document.getElementById('tka-' + nama);
  const kartu = semua(halaman, '[data-tka-soal]');
  const lembar = semua(halaman, '[data-tka-lembar]');
  const kunci = kartu.map(k => k.getAttribute('data-kunci').split(',').map(Number));
  const jumlah = kartu.length;
  const awal = () => ({ke: 0, pilih: kartu.map(() => []), nilai: []});
  let keadaan = awal();
  let layar = 'depan';
  const JARAK_LEMBAR = 12; /* px antara pilihan anak dan lembar pembahasan */

  const sudah = () => keadaan.nilai.length > keadaan.ke;
  const selesai = () => keadaan.ke >= jumlah;
  const jenis = i => kartu[i].getAttribute('data-jenis');

  function lengkap(i) {
    const pilih = keadaan.pilih[i];
    if (jenis(i) !== 'bs') return pilih.length > 0;
    return kunci[i].every((_, n) => pilih[n] === 0 || pilih[n] === 1);
  }

  function tepat(i) {
    const pilih = keadaan.pilih[i];
    if (jenis(i) === 'bs') return kunci[i].every((v, n) => pilih[n] === v);
    return pilih.length === kunci[i].length && kunci[i].every(v => pilih.includes(v));
  }

  function pilihanBaru(i, n, nilai) {
    const lama = keadaan.pilih[i];
    if (jenis(i) === 'pg') return [n];
    if (jenis(i) === 'bs') return kunci[i].map((_, m) => (m === n ? nilai : lama[m]));
    return lama.includes(n) ? lama.filter(v => v !== n) : lama.concat(n);
  }

  function tandai(tombol, i) {
    const n = Number(tombol.getAttribute('data-tka-pilih'));
    const nilai = Number(tombol.getAttribute('data-nilai'));
    const bs = jenis(i) === 'bs';
    const dipilih = bs ? keadaan.pilih[i][n] === nilai : keadaan.pilih[i].includes(n);
    const benar = bs ? kunci[i][n] === nilai : kunci[i].includes(n);
    const dinilai = sudah();
    tombol.setAttribute('aria-pressed', String(dipilih));
    tombol.disabled = dinilai;
    tombol.classList.toggle('tka-benar', dinilai && benar);
    tombol.classList.toggle('tka-keliru', dinilai && dipilih && !benar);
    tombol.classList.toggle('tka-samar', dinilai && !dipilih && !benar);
    satu('[data-tka-tanda]', tombol).textContent = dinilai ? keterangan(dipilih, benar, jenis(i)) : '';
  }

  /* Beda "kamu pilih" dan "terlewat" disebut dengan kata, bukan warna saja. */
  function keterangan(dipilih, benar, bentuk) {
    if (dipilih) return benar ? 'Kamu pilih, benar' : 'Kamu pilih, belum tepat';
    if (!benar || bentuk === 'pg') return '';
    return bentuk === 'bs' ? 'Yang tepat' : 'Terlewat';
  }

  /* Lembar pembahasan menempel di bawah; halaman digulir supaya pilihan anak tidak tertutup. */
  function perlihatkanPilihan(i) {
    const dipilih = semua(kartu[i], '[data-tka-pilih]').filter(t => t.getAttribute('aria-pressed') === 'true');
    if (!dipilih.length) return;
    const bawah = dipilih[dipilih.length - 1].getBoundingClientRect().bottom;
    const lebih = bawah + JARAK_LEMBAR - (window.innerHeight - lembar[i].offsetHeight);
    if (lebih > 0) window.scrollBy(0, lebih);
  }

  function pasangRupa(akar, nama) {
    semua(akar, '[data-tka-rupa]').forEach(g => { g.hidden = g.getAttribute('data-tka-rupa') !== nama; });
  }

  function gambarRuas() {
    semua(halaman, '[data-tka-ruas]').forEach((ruas, i) => {
      const dinilai = i < keadaan.nilai.length;
      ruas.classList.toggle('tka-r-tepat', dinilai && keadaan.nilai[i]);
      ruas.classList.toggle('tka-r-belum', dinilai && !keadaan.nilai[i]);
      ruas.classList.toggle('tka-r-kini', !dinilai && i === keadaan.ke);
    });
    satu('[data-tka-kemajuan]').setAttribute('aria-label', 'Soal ' + (keadaan.ke + 1) + ' dari ' + jumlah);
  }

  function reaksi(i) {
    const dinilai = sudah();
    const benar = dinilai && keadaan.nilai[i];
    pasangRupa(bagian('kuis'), dinilai ? (benar ? 'hore' : 'ayo') : 'pikir');
    satu('[data-tka-balon]').textContent = !dinilai ? kartu[i].getAttribute('data-kata')
      : benar ? 'Mantap!' : 'Tidak apa-apa, kita lihat caranya.';
    if (!dinilai) return;
    lembar[i].classList.toggle('tka-keliru', !benar);
    satu('[data-tka-kabar]', lembar[i]).textContent = benar ? 'Tepat!' : lembar[i].getAttribute('data-salah');
  }

  function gambarSoal() {
    const i = keadaan.ke;
    kartu.forEach((k, n) => { k.hidden = n !== i; });
    lembar.forEach((l, n) => { l.hidden = n !== i || !sudah(); });
    semua(kartu[i], '[data-tka-pilih]').forEach(t => tandai(t, i));
    const periksaTombol = satu('[data-tka-periksa]', kartu[i]);
    if (periksaTombol) {
      periksaTombol.hidden = sudah();
      periksaTombol.disabled = !lengkap(i);
    }
    gambarRuas();
    reaksi(i);
  }

  function gambarHasil() {
    const nilai = keadaan.nilai;
    const skor = nilai.filter(Boolean).length;
    const bagus = skor * 2 > jumlah;
    const latih = kartu.filter((_, i) => !nilai[i]).slice(0, 2).map(k => k.getAttribute('data-materi'));
    satu('[data-tka-skor]').textContent = skor + ' dari ' + jumlah;
    satu('[data-tka-pujian]').textContent = skor === jumlah ? 'Semua tepat!'
      : bagus ? 'Awal yang bagus!' : 'Sudah berani mencoba!';
    satu('[data-tka-saran-label]').textContent = latih.length ? 'Bisa dilatih dulu' : 'Siap untuk';
    satu('[data-tka-saran]').textContent = latih.length ? latih.join(' dan ') : 'tryout 30 soal';
    semua(halaman, '[data-tka-cap]').forEach((cap, i) => {
      cap.textContent = nilai[i] ? 'Tepat' : 'Belum tepat';
      cap.classList.toggle('tka-belum', !nilai[i]);
    });
    pasangRupa(bagian('hasil'), bagus ? 'medali' : 'ayo');
    satu('[data-tka-kertas]').hidden = !bagus;
  }

  function fokusJudul() {
    const akar = layar === 'kuis' ? kartu[keadaan.ke] : bagian(layar);
    window.scrollTo(0, 0);
    satu('[data-tka-judul]', akar).focus({preventScroll: true});
  }

  function tampilkan(nama) {
    layar = nama;
    halaman.setAttribute('data-layar', nama);
    ['depan', 'kuis', 'hasil'].forEach(n => { bagian(n).hidden = n !== nama; });
    fokusJudul();
  }

  function periksa() {
    const i = keadaan.ke;
    if (sudah() || !lengkap(i)) return;
    keadaan = {...keadaan, nilai: keadaan.nilai.concat(tepat(i))};
    gambarSoal();
    satu('[data-tka-lanjut]', lembar[i]).focus({preventScroll: true});
    perlihatkanPilihan(i);
  }

  function pilih(n, nilai) {
    if (sudah()) return;
    const i = keadaan.ke;
    const baru = pilihanBaru(i, n, nilai);
    keadaan = {...keadaan, pilih: keadaan.pilih.map((p, m) => (m === i ? baru : p))};
    if (jenis(i) === 'pg') periksa(); else gambarSoal();
  }

  function mulai() {
    const cara = history.state && history.state.tka ? 'replaceState' : 'pushState';
    history[cara]({tka: 'kuis'}, '', '#kuis');
    keadaan = awal();
    gambarSoal();
    tampilkan('kuis');
  }

  function lanjut() {
    if (!sudah()) return;
    keadaan = {...keadaan, ke: keadaan.ke + 1};
    if (!selesai()) {
      gambarSoal();
      fokusJudul();
      return;
    }
    history.replaceState({tka: 'hasil'}, '', '#hasil');
    gambarHasil();
    tampilkan('hasil');
  }

  function keluar() {
    if (history.state && history.state.tka) history.back();
    else tampilkan('depan');
  }

  function pindahRiwayat(peristiwa) {
    const diKuis = peristiwa.state && peristiwa.state.tka;
    const tujuan = !diKuis ? 'depan' : selesai() ? 'hasil' : 'kuis';
    if (tujuan === layar) return;
    if (tujuan === 'kuis') gambarSoal();
    tampilkan(tujuan);
  }

  function saatDitekan(pemilih, aksi) {
    semua(halaman, pemilih).forEach(el => el.addEventListener('click', () => aksi(el)));
  }

  saatDitekan('[data-tka-pilih]', el =>
    pilih(Number(el.getAttribute('data-tka-pilih')), Number(el.getAttribute('data-nilai'))));
  /* Contoh hasil di halaman depan: menekan materi menampilkan bahan ringkasannya. */
  function lihatBahan(el) {
    const n = el.getAttribute('data-tka-kelompok');
    semua(halaman, '[data-tka-kelompok]').forEach(b => b.setAttribute('aria-pressed', String(b === el)));
    semua(halaman, '[data-tka-bahan]').forEach(b => { b.hidden = b.getAttribute('data-tka-bahan') !== n; });
  }

  saatDitekan('[data-tka-kelompok]', lihatBahan);
  saatDitekan('[data-tka-coba]', mulai);
  saatDitekan('[data-tka-ulang]', mulai);
  saatDitekan('[data-tka-periksa]', periksa);
  saatDitekan('[data-tka-lanjut]', lanjut);
  saatDitekan('[data-tka-keluar]', keluar);
  if ('scrollRestoration' in history) history.scrollRestoration = 'manual';
  window.addEventListener('popstate', pindahRiwayat);
  if (window.location.hash === '#kuis') mulai(); /* tautan WhatsApp untuk anak, atau halaman dimuat ulang saat kuis */
}());
"""
