"""Skrip landing `/tka`: kuis 3 soal dan tombol lekat di HP. Peningkatan saja.

Konstanta statis tanpa interpolasi (hash CSP dihitung dari isi `<script>` di respons). Soal kuis dibaca dari
blok JSON di halaman; semua teks dipasang lewat `textContent`. Alamat tombol "Lanjut tryout" diambil dari
tombol utama supaya `?dari=` yang ditambahkan server ikut terbawa. Tanpa jaringan dan tanpa penyimpanan.
"""
from __future__ import annotations

SKRIP_TKA = """
(function () {
  'use strict';
  const halaman = document.querySelector('.tka-halaman');
  if (!halaman) return;

  function buat(tag, kelas, teks) {
    const el = document.createElement(tag);
    if (kelas) el.className = kelas;
    if (teks !== undefined) el.textContent = teks;
    return el;
  }

  function isi(induk, anak) {
    anak.forEach(a => { if (a) induk.appendChild(a); });
    return induk;
  }

  function lengkap(s, j) {
    return s.jenis === 'bs' ? s.opsi.every((_, n) => j[n] === 0 || j[n] === 1) : j.length > 0;
  }

  function benar(s, j) {
    if (s.jenis === 'bs') return s.kunci.every((v, n) => j[n] === v);
    return j.length === s.kunci.length && s.kunci.every(v => j.includes(v));
  }

  function kepala(teks, jumlah, terisi) {
    const titik = buat('span', 'tka-titik');
    titik.setAttribute('aria-hidden', 'true');
    for (let i = 0; i < jumlah; i++) titik.appendChild(buat('i', i < terisi ? 'tka-isi' : ''));
    return isi(buat('div', 'tka-kepala'), [buat('span', '', teks), titik]);
  }

  function diagram(data) {
    const kotak = buat('div', 'tka-diagram');
    const puncak = Math.max.apply(null, data.map(d => d[1]));
    kotak.setAttribute('role', 'img');
    kotak.setAttribute('aria-label', data.map(d => d[0] + ' ' + d[1]).join(', '));
    data.forEach(d => {
      const batang = isi(buat('div', '', String(d[1])), [buat('span', '', d[0])]);
      batang.style.height = (d[1] / puncak * 100) + '%';
      kotak.appendChild(batang);
    });
    return kotak;
  }

  function masukan(tipe, nama, nilai, dipilih, terkunci) {
    const input = buat('input');
    input.type = tipe;
    input.name = nama;
    input.value = String(nilai);
    input.checked = dipilih;
    input.disabled = terkunci;
    return input;
  }

  function pilihan(s, j, terkunci, ubah) {
    const kotak = buat('div', 'tka-pilih');
    s.opsi.forEach((teks, n) => {
      const input = masukan(s.jenis, 'tka-s', n, j.includes(n), terkunci);
      input.addEventListener('change', () => ubah(lama => {
        if (s.jenis === 'radio') return [n];
        return input.checked ? lama.concat(n) : lama.filter(v => v !== n);
      }));
      kotak.appendChild(isi(buat('label'), [input, buat('span', '', teks)]));
    });
    return kotak;
  }

  function pernyataan(s, j, terkunci, ubah) {
    const kotak = buat('div', 'tka-nyata');
    s.opsi.forEach((teks, n) => {
      const nyata = buat('span', '', teks);
      nyata.id = 'tka-p' + n;
      kotak.appendChild(nyata);
      [['Benar', 1], ['Salah', 0]].forEach(v => {
        const input = masukan('radio', 'tka-n' + n, v[1], j[n] === v[1], terkunci);
        input.setAttribute('aria-describedby', nyata.id);
        input.addEventListener('change', () =>
          ubah(lama => s.opsi.map((_, i) => i === n ? v[1] : lama[i])));
        kotak.appendChild(isi(buat('label'), [input, document.createTextNode(v[0])]));
      });
    });
    return kotak;
  }

  function kabar(s, tepat) {
    const p = buat('p', tepat ? 'tka-kabar' : 'tka-kabar tka-belum');
    p.appendChild(buat('b', '', tepat ? 'Tepat.' : 'Belum tepat, tidak apa-apa.'));
    p.appendChild(document.createTextNode(' ' + s.bahas));
    return p;
  }

  function tombolKuis(teks, kelas, saatKlik) {
    const tombol = buat('button', kelas, teks);
    tombol.type = 'button';
    tombol.addEventListener('click', saatKlik);
    return tombol;
  }

  function kartuSoal(soal, akses, ganti) {
    const k = akses.baca();
    const s = soal[k.ke];
    const jawab = () => akses.baca().jawab[k.ke];
    const label = k.cek ? (k.ke < soal.length - 1 ? 'Soal berikutnya' : 'Lihat hasil') : 'Periksa jawaban';
    const tombol = tombolKuis(label, 'tka-tombol', () => ganti(Object.assign({}, akses.baca(), k.cek
      ? {ke: k.ke + 1, cek: false}
      : {cek: true, nilai: k.nilai.concat(benar(s, jawab()))})));
    tombol.disabled = !k.cek && !lengkap(s, k.jawab[k.ke]);
    const ubah = fungsi => {
      const baru = fungsi(jawab());
      const lama = akses.baca();
      akses.tulis(Object.assign({}, lama, {jawab: lama.jawab.map((j, i) => i === k.ke ? baru : j)}));
      tombol.disabled = !lengkap(s, baru);
    };
    const susun = s.jenis === 'bs' ? pernyataan : pilihan;
    return [
      kepala('Coba bareng, soal ' + (k.ke + 1) + ' dari ' + soal.length, soal.length, k.ke + (k.cek ? 1 : 0)),
      buat('p', 'tka-soal', s.tanya),
      buat('p', 'tka-petunjuk', s.petunjuk),
      s.data ? diagram(s.data) : null,
      susun(s, k.jawab[k.ke], k.cek, ubah),
      k.cek ? kabar(s, benar(s, k.jawab[k.ke])) : null,
      isi(buat('div', 'tka-bawah'), [tombol])
    ];
  }

  function daftarHasil(soal, nilai) {
    const daftar = buat('ul', 'tka-ringkas');
    soal.forEach((s, i) => daftar.appendChild(isi(buat('li'), [
      buat('span', '', s.materi),
      buat('b', nilai[i] ? '' : 'tka-belum', nilai[i] ? 'Sudah tepat' : 'Perlu dilihat lagi')
    ])));
    return daftar;
  }

  function kartuHasil(soal, nilai, alamat, ulangi) {
    const dulu = soal.filter((_, i) => !nilai[i]).map(s => s.materi);
    const lanjut = buat('a', 'tka-tombol', 'Lanjut tryout');
    lanjut.setAttribute('href', alamat);
    return [
      kepala('Selesai', soal.length, soal.length),
      buat('p', 'tka-soal', dulu.length ? 'Nah, ketemu satu: ' + dulu[0].toLowerCase() + '.' : 'Tiga-tiganya tepat!'),
      daftarHasil(soal, nilai),
      buat('p', '', 'Ini baru tiga soal, jadi belum bisa menilai anak. Lanjutkan ke tryout 30 soal supaya materi lain ikut terlihat.'),
      isi(buat('div', 'tka-bawah tka-bawah-pisah'), [tombolKuis('Ulangi', 'tka-tombol tka-tombol-teks', ulangi), lanjut])
    ];
  }

  function jalankanKuis(wadah, soal, alamat) {
    const awal = () => ({ke: 0, jawab: soal.map(() => []), cek: false, nilai: []});
    let keadaan = awal();
    const akses = {baca: () => keadaan, tulis: baru => { keadaan = baru; }};
    const gambar = () => {
      wadah.textContent = '';
      isi(wadah, keadaan.ke >= soal.length
        ? kartuHasil(soal, keadaan.nilai, alamat, () => ganti(awal()))
        : kartuSoal(soal, akses, ganti));
    };
    function ganti(baru) {
      keadaan = baru;
      gambar();
      const fokus = wadah.querySelector('.tka-bawah .tka-tombol');
      if (fokus) fokus.focus({preventScroll: true});
    }
    gambar();
  }

  function lekatkan() {
    const buka = document.getElementById('tka-buka');
    const tutup = document.getElementById('tka-tutup');
    if (!window.IntersectionObserver || !buka || !tutup) return;
    let lihat = {};
    const pengamat = new IntersectionObserver(daftar => {
      daftar.forEach(x => { lihat = Object.assign({}, lihat, {[x.target.id]: x.isIntersecting}); });
      halaman.classList.toggle('tka-tampil', !lihat['tka-buka'] && !lihat['tka-tutup']);
    });
    pengamat.observe(buka);
    pengamat.observe(tutup);
  }

  const wadah = document.getElementById('tka-lembar');
  const data = document.getElementById('tka-kuis');
  const utama = document.querySelector('a[data-tka-tryout]');
  if (wadah && data && utama) jalankanKuis(wadah, JSON.parse(data.textContent), utama.getAttribute('href'));
  lekatkan();
}());
"""
