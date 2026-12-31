"""Skrip tryout TKA: satu soal per layar, simpanan di HP, hasil setelah kunci diambil.

Konstanta statis tanpa interpolasi (hash CSP dihitung dari isi `<script>` di respons). Soal dibaca dari blok
JSON di halaman; teks soal hanya lewat `textContent`, dan satu-satunya `innerHTML` ialah SVG tepercaya dari
`tka_gambar`. Jawaban hanya di `localStorage`; satu-satunya permintaan jaringan ialah GET kunci sesudah anak
menekan Selesai. Waktu yang dihitung hanya saat halaman pengerjaan terbuka dan terlihat.
"""
from __future__ import annotations

SKRIP_TRYOUT = """
(function () {
  'use strict';
  const akar = document.querySelector('.tka-tryout');
  const blok = document.getElementById('tka-data');
  if (!akar || !blok) return;
  const data = JSON.parse(blok.textContent);
  const butir = data.butir;
  const DETIK_UJIAN = Number(akar.dataset.menit) * 60;
  const LONCAT_MAKS_MS = 5000;
  const SIMPAN_TIAP_DETIK = 5;
  const TUNGGU_KUNCI_MS = 15000;
  const PETUNJUK = {
    pg: 'Pilih satu jawaban',
    banyak: 'Pilih semua yang benar',
    bs: 'Tandai Benar atau Salah tiap pernyataan'
  };
  const LAYAR_BERWAKTU = ['kerja', 'daftar', 'yakin'];

  let keadaan = kosong();
  let layar = 'buka';
  let kunci = null;
  let terakhir = null;
  let detakKe = 0;
  let mengambil = false;
  let bisaSimpan = true;

  function el(id) { return document.getElementById(id); }

  function buat(tag, kelas, teks) {
    const x = document.createElement(tag);
    if (kelas) x.className = kelas;
    if (teks !== undefined) x.textContent = teks;
    return x;
  }

  function isi(induk, anak) {
    anak.forEach(a => { if (a) induk.appendChild(a); });
    return induk;
  }

  function ganti(induk, anak) {
    induk.textContent = '';
    return isi(induk, anak);
  }

  function kosong() {
    return {jawab: butir.map(() => null), ragu: butir.map(() => false), detik: 0, posisi: 0, selesai: false};
  }

  function ubah(bagian) { keadaan = Object.assign({}, keadaan, bagian); }

  function diganti(daftar, i, nilai) { return daftar.map((v, n) => n === i ? nilai : v); }

  /* ---- simpanan di HP ---- */
  function jawabSah(s, j) {
    if (j === null) return true;
    if (!Array.isArray(j)) return false;
    if (s.bentuk === 'bs') return j.length === s.opsi.length && j.every(v => v === null || v === 0 || v === 1);
    const unik = new Set(j);
    return unik.size === j.length && j.length <= (s.bentuk === 'pg' ? 1 : s.opsi.length)
      && j.every(v => Number.isInteger(v) && v >= 0 && v < s.opsi.length);
  }

  function sahkan(d) {
    const n = butir.length;
    const sah = d && Array.isArray(d.jawab) && d.jawab.length === n && d.jawab.every((j, i) => jawabSah(butir[i], j))
      && Array.isArray(d.ragu) && d.ragu.length === n && d.ragu.every(r => typeof r === 'boolean')
      && Number.isFinite(d.detik) && d.detik >= 0
      && Number.isInteger(d.posisi) && d.posisi >= 0 && d.posisi < n && typeof d.selesai === 'boolean';
    return sah ? {jawab: d.jawab, ragu: d.ragu, detik: d.detik, posisi: d.posisi, selesai: d.selesai} : null;
  }

  function cobaSimpanan() {
    try {
      const uji = akar.dataset.simpan + '_uji';
      window.localStorage.setItem(uji, '1');
      window.localStorage.removeItem(uji);
      return true;
    } catch (e) {
      return false;
    }
  }

  function baca() {
    try {
      const mentah = window.localStorage.getItem(akar.dataset.simpan);
      return mentah ? sahkan(JSON.parse(mentah)) : null;
    } catch (e) {
      return null;
    }
  }

  function tandaiTakTersimpan() {
    bisaSimpan = false;
    el('tka-simpan-ket').hidden = true;
    el('tka-kabar').textContent =
      'Jawaban tidak tersimpan di HP ini. Selesaikan tanpa menutup atau memuat ulang halaman.';
  }

  function simpan() {
    if (!bisaSimpan) return;
    try {
      window.localStorage.setItem(akar.dataset.simpan, JSON.stringify(keadaan));
    } catch (e) {
      tandaiTakTersimpan();
    }
  }

  function hapusSimpanan() {
    try {
      window.localStorage.removeItem(akar.dataset.simpan);
    } catch (e) {
      tandaiTakTersimpan();
    }
  }

  /* ---- waktu ---- */
  function berjalan() {
    return LAYAR_BERWAKTU.indexOf(layar) >= 0 && document.visibilityState === 'visible';
  }

  function hitung() {
    const kini = Date.now();
    if (terakhir !== null) ubah({detik: keadaan.detik + Math.min(kini - terakhir, LONCAT_MAKS_MS) / 1000});
    terakhir = berjalan() ? kini : null;
    tampilSisa();
  }

  function tampilSisa() {
    const menit = Math.max(0, Math.ceil((DETIK_UJIAN - keadaan.detik) / 60));
    el('tka-sisa').textContent = menit ? 'Sisa ' + menit + ' menit' : 'Waktu habis';
    const pesan = menit ? '' : 'Waktu ' + akar.dataset.menit
      + ' menit sudah habis. Tidak apa-apa, kamu tetap boleh melanjutkan sampai selesai.';
    if (el('tka-habis').textContent !== pesan) el('tka-habis').textContent = pesan;
  }

  function detak() {
    hitung();
    detakKe += 1;
    if (berjalan() && detakKe % SIMPAN_TIAP_DETIK === 0) simpan();
  }

  /* ---- layar ---- */
  function tampilkan(nama) {
    hitung();
    layar = nama;
    akar.querySelectorAll('[data-layar]').forEach(s => { s.hidden = s.dataset.layar !== nama; });
    terakhir = berjalan() ? Date.now() : null;
    const judul = akar.querySelector('[data-layar="' + nama + '"] [tabindex="-1"]');
    if (judul) judul.focus({preventScroll: true});
    window.scrollTo(0, 0);
  }

  function terjawab(i) {
    const j = keadaan.jawab[i];
    if (j === null) return false;
    return butir[i].bentuk === 'bs' ? j.every(v => v === 0 || v === 1) : j.length > 0;
  }

  /* Benar/salah yang baru terisi sebagian: tetap tidak dapat skor, hanya disebut terpisah. */
  function sebagian(i) {
    const j = keadaan.jawab[i];
    if (j === null || butir[i].bentuk !== 'bs') return false;
    return !terjawab(i) && j.some(v => v === 0 || v === 1);
  }

  function belumDijawab() { return butir.filter((_, i) => !terjawab(i) && !sebagian(i)).length; }

  function belumLengkap() { return butir.filter((_, i) => sebagian(i)).length; }

  function kalimatSisa(belum, separuh) {
    return [belum ? belum + ' soal belum dijawab.' : '', separuh ? separuh + ' soal belum lengkap.' : '']
      .filter(Boolean).join(' ');
  }

  /* ---- soal ---- */
  function catatJawaban(i, nilai) {
    ubah({jawab: diganti(keadaan.jawab, i, nilai)});
    simpan();
  }

  function masukan(tipe, nama, nilai, dipilih) {
    const x = buat('input');
    x.type = tipe;
    x.name = nama;
    x.value = String(nilai);
    x.checked = dipilih;
    return x;
  }

  function kotakPilihan(judul) {
    const kotak = isi(buat('fieldset', 'tka-t-kelompok'), [buat('legend', '', judul)]);
    kotak.setAttribute('aria-describedby', 'tka-tanya');
    return kotak;
  }

  function pilihan(i) {
    const s = butir[i];
    const kotak = kotakPilihan(PETUNJUK[s.bentuk]);
    s.opsi.forEach((teks, n) => {
      const x = masukan(s.bentuk === 'pg' ? 'radio' : 'checkbox', 'tka-opsi', n,
        (keadaan.jawab[i] || []).indexOf(n) >= 0);
      x.addEventListener('change', () => {
        const lama = keadaan.jawab[i] || [];
        if (s.bentuk === 'pg') return catatJawaban(i, [n]);
        catatJawaban(i, x.checked ? lama.concat(n).sort() : lama.filter(v => v !== n));
      });
      kotak.appendChild(isi(buat('label', 'tka-t-opsi'), [x, buat('span', '', teks)]));
    });
    return [kotak];
  }

  function pernyataan(i) {
    const s = butir[i];
    const daftar = s.opsi.map((teks, n) => {
      const kotak = buat('fieldset', 'tka-t-nyata');
      kotak.appendChild(buat('legend', '', teks));
      [['Benar', 1], ['Salah', 0]].forEach(v => {
        const x = masukan('radio', 'tka-nyata-' + n, v[1], (keadaan.jawab[i] || [])[n] === v[1]);
        x.addEventListener('change', () =>
          catatJawaban(i, diganti(keadaan.jawab[i] || s.opsi.map(() => null), n, v[1])));
        kotak.appendChild(isi(buat('label', 'tka-t-opsi'), [x, buat('span', '', v[0])]));
      });
      return kotak;
    });
    return [buat('p', 'tka-t-petunjuk', PETUNJUK.bs)].concat(daftar);
  }

  function tampilSoal() {
    const i = keadaan.posisi;
    const s = butir[i];
    el('tka-posisi').textContent = 'Soal ' + (i + 1) + ' dari ' + butir.length;
    el('tka-judul-soal').textContent = 'Soal ' + (i + 1);
    el('tka-tanya').textContent = s.tanya;
    el('tka-gambar').innerHTML = s.gambar; /* SVG statis tepercaya dari tka_gambar */
    ganti(el('tka-jawab'), s.bentuk === 'bs' ? pernyataan(i) : pilihan(i));
    el('tka-ragu').checked = keadaan.ragu[i];
    el('tka-mundur').disabled = i === 0;
    el('tka-maju').textContent = i === butir.length - 1 ? 'Selesai' : 'Berikutnya';
  }

  function keSoal(i) {
    ubah({posisi: i});
    tampilSoal();
    tampilkan('kerja');
    simpan();
  }

  /* ---- daftar nomor dan konfirmasi ---- */
  function tombolNomor(i) {
    const ragu = keadaan.ragu[i];
    const separuh = sebagian(i);
    const kelas = 'tka-t-nomor' + (terjawab(i) ? ' tka-t-terisi' : '') + (separuh ? ' tka-t-separuh' : '')
      + (ragu ? ' tka-t-diragukan' : '');
    const x = buat('button', kelas, String(i + 1));
    x.type = 'button';
    const isian = terjawab(i) ? ', terjawab' : separuh ? ', belum lengkap' : ', belum dijawab';
    x.setAttribute('aria-label', 'Soal ' + (i + 1) + isian + (ragu ? ', ragu-ragu' : ''));
    if (i === keadaan.posisi) x.setAttribute('aria-current', 'step');
    x.addEventListener('click', () => keSoal(i));
    return isi(buat('li'), [x]);
  }

  function bukaDaftar() {
    ganti(el('tka-kisi'), butir.map((_, i) => tombolNomor(i)));
    tampilkan('daftar');
  }

  function tanyaSelesai() {
    const sisa = kalimatSisa(belumDijawab(), belumLengkap());
    const ragu = keadaan.ragu.filter(Boolean).length;
    el('tka-sisa-soal').textContent =
      (sisa ? 'Masih ada ' + sisa : 'Semua soal sudah dijawab.')
      + (ragu ? ' ' + ragu + ' soal masih ditandai ragu-ragu.' : '');
    tampilkan('yakin');
  }

  /* ---- mengambil kunci ---- */
  function kunciSah(k) {
    return !!k && Array.isArray(k.kunci) && Array.isArray(k.bahas)
      && k.kunci.length === butir.length && k.bahas.length === butir.length
      && k.kunci.every(a => Array.isArray(a) && a.every(Number.isInteger))
      && k.bahas.every(b => typeof b === 'string');
  }

  function alamatKunci(ulang) {
    const dasar = akar.dataset.kunci;
    return ulang ? dasar + (dasar.indexOf('?') >= 0 ? '&' : '?') + 'ulang=1' : dasar;
  }

  async function unduhKunci(ulang) {
    const kendali = window.AbortController ? new AbortController() : null;
    const batas = setTimeout(() => { if (kendali) kendali.abort(); }, TUNGGU_KUNCI_MS);
    try {
      const r = await fetch(alamatKunci(ulang),
        {cache: 'no-store', credentials: 'same-origin', signal: kendali ? kendali.signal : undefined});
      if (r.redirected) return {sesiHabis: true};
      if (!r.ok || (r.headers.get('content-type') || '').indexOf('application/json') < 0) return {};
      const isiKunci = await r.json();
      return kunciSah(isiKunci) ? {kunci: isiKunci} : {};
    } catch (e) {
      return {};
    } finally {
      clearTimeout(batas);
    }
  }

  function tampilMuat(judul, pesan, bolehCoba) {
    el('tka-muat-judul').textContent = judul;
    el('tka-muat-pesan').textContent = pesan;
    el('tka-coba').hidden = !bolehCoba;
    el('tka-muat-kembali').hidden = !bolehCoba || keadaan.selesai;
    tampilkan('muat');
  }

  function pesanMacet(sesiHabis) {
    const aman = bisaSimpan ? 'Jawabanmu masih aman di HP ini. ' : 'Jawabanmu masih ada selama halaman ini dibuka. ';
    const saran = sesiHabis
      ? 'Sesi akun sudah habis. Minta Ayah atau Bunda masuk lagi, lalu buka tryout ini kembali.'
      : 'Periksa internet, lalu coba lagi.';
    return aman + saran;
  }

  async function ambilHasil() {
    if (mengambil) return;
    mengambil = true;
    tampilMuat('Menyiapkan hasil', 'Sebentar ya.', false);
    const jawaban = await unduhKunci(keadaan.selesai);
    mengambil = false;
    if (!jawaban.kunci) {
      tampilMuat('Hasil belum bisa diambil', pesanMacet(jawaban.sesiHabis), true);
      return;
    }
    kunci = jawaban.kunci;
    ubah({selesai: true});
    simpan();
    tampilHasil();
  }

  /* ---- hasil ---- */
  function nilai(i) {
    if (!terjawab(i)) return 'kosong';
    const j = keadaan.jawab[i];
    const k = kunci.kunci[i];
    const tepat = butir[i].bentuk === 'bs'
      ? j.every((v, n) => v === (k.indexOf(n) >= 0 ? 1 : 0))
      : j.length === k.length && k.every(v => j.indexOf(v) >= 0);
    return tepat ? 'benar' : 'keliru';
  }

  function batangKelompok(nama, status) {
    const milik = status.filter((_, i) => butir[i].kelompok === nama);
    if (!milik.length) return null;
    const benar = milik.filter(s => s === 'benar').length;
    const rel = isi(buat('div', 'tka-t-rel'), [buat('i')]);
    rel.setAttribute('aria-hidden', 'true');
    rel.firstChild.style.width = (benar / milik.length * 100) + '%';
    const teks = isi(buat('div', 'tka-t-baris'),
      [buat('span', '', nama), buat('span', '', benar + ' dari ' + milik.length)]);
    return isi(buat('div', 'tka-t-batang'), [teks, rel]);
  }

  function materiDidahulukan(status) {
    const hitungan = status.reduce((peta, s, i) => {
      if (s !== 'keliru') return peta;
      const m = butir[i].materi;
      const lama = peta.get(m) || {materi: m, jumlah: 0, pertama: i};
      return new Map(peta).set(m, Object.assign({}, lama, {jumlah: lama.jumlah + 1}));
    }, new Map());
    return Array.from(hitungan.values())
      .sort((a, b) => b.jumlah - a.jumlah || a.pertama - b.pertama).slice(0, 2);
  }

  function pesanTanpaSaran(status) {
    const kosongnya = status.filter(s => s === 'kosong').length;
    if (!kosongnya) return 'Semua benar. Coba ceritakan caramu menghitung ke Ayah atau Bunda.';
    if (kosongnya === status.length) return 'Belum ada soal yang selesai dijawab, jadi belum ada materi yang bisa disarankan.';
    return 'Semua yang selesai kamu jawab sudah benar. Soal sisanya bisa dicoba lagi.';
  }

  function tampilSaran(status) {
    const saran = materiDidahulukan(status);
    el('tka-saran-judul').hidden = !saran.length;
    el('tka-saran-judul').textContent = saran.length === 1 ? 'Mulai dari materi ini' : 'Mulai dari dua materi ini';
    ganti(el('tka-saran'), saran.map(m => isi(buat('li'),
      [buat('b', '', m.materi), buat('span', '', m.jumlah + ' soal belum tepat')])));
    el('tka-saran-pesan').textContent = saran.length ? '' : pesanTanpaSaran(status);
  }

  function tampilKosong(status) {
    const peta = status.reduce((p, s, i) => {
      if (s !== 'kosong') return p;
      const m = butir[i].materi;
      const nomor = sebagian(i) ? (i + 1) + ' (belum lengkap)' : i + 1;
      return new Map(p).set(m, (p.get(m) || []).concat(nomor));
    }, new Map());
    el('tka-kosong').hidden = !peta.size;
    ganti(el('tka-kosong-daftar'), Array.from(peta).map(p =>
      buat('li', '', p[0] + ': soal ' + p[1].join(', '))));
  }

  function teksPilihan(s, daftar) {
    if (!daftar || !daftar.length) return [buat('p', '', 'belum dijawab')];
    return [isi(buat('ul'), daftar.map(n => buat('li', '', s.opsi[n])))];
  }

  function rincianPernyataan(i) {
    const s = butir[i];
    const kata = v => v === 1 ? 'Benar' : v === 0 ? 'Salah' : 'belum dijawab';
    return [isi(buat('ul', 'tka-t-rincian'), s.opsi.map((teks, n) => isi(buat('li'), [
      buat('span', '', teks),
      buat('small', '', 'Jawabanmu: ' + kata((keadaan.jawab[i] || [])[n])
        + '. Yang tepat: ' + kata(kunci.kunci[i].indexOf(n) >= 0 ? 1 : 0) + '.')
    ])))];
  }

  function rincianPilihan(i) {
    const s = butir[i];
    return [buat('h4', '', 'Jawabanmu')].concat(teksPilihan(s, keadaan.jawab[i]),
      [buat('h4', '', 'Jawaban benar')], teksPilihan(s, kunci.kunci[i]));
  }

  function pembahasan(i, status) {
    const s = butir[i];
    const label = sebagian(i) ? 'Belum lengkap'
      : {benar: 'Benar', keliru: 'Belum tepat', kosong: 'Belum dijawab'}[status];
    const gambar = buat('div', 'tka-t-gambar');
    gambar.innerHTML = s.gambar; /* SVG statis tepercaya dari tka_gambar */
    const tanda = buat('span', 'tka-t-tanda tka-t-' + status, label);
    const sisi = keadaan.ragu[i]
      ? isi(buat('span', 'tka-t-tandaan'), [buat('span', 'tka-t-tanda tka-t-tadi-ragu', 'Tadi ragu-ragu'), tanda])
      : tanda;
    const ringkas = isi(buat('summary'), [buat('span', '', 'Soal ' + (i + 1)), sisi]);
    const badan = isi(buat('div', 'tka-t-isi'), [buat('p', 'tka-t-tanya', s.tanya), s.gambar ? gambar : null]
      .concat(s.bentuk === 'bs' ? rincianPernyataan(i) : rincianPilihan(i))
      .concat([buat('h4', '', 'Langkah'), buat('p', 'tka-t-langkah', kunci.bahas[i])]));
    return isi(buat('details'), [ringkas, badan]);
  }

  function tampilHasil() {
    const status = butir.map((_, i) => nilai(i));
    el('tka-benar').textContent = String(status.filter(s => s === 'benar').length);
    el('tka-jumlah-kosong').textContent = kalimatSisa(belumDijawab(), belumLengkap());
    ganti(el('tka-kelompok'), data.kelompok.map(nama => batangKelompok(nama, status)));
    tampilSaran(status);
    tampilKosong(status);
    ganti(el('tka-bahas'), status.map((s, i) => pembahasan(i, s)));
    el('tka-ulangi-yakin').hidden = true;
    el('tka-ulangi').hidden = false;
    tampilkan('hasil');
  }

  /* ---- awal dan tombol ---- */
  function tampilBuka() {
    const sudah = keadaan.detik > 0 || keadaan.jawab.some(j => j !== null);
    el('tka-mulai').textContent = sudah ? 'Lanjutkan' : 'Mulai';
    el('tka-lanjutan').textContent =
      sudah ? 'Jawabanmu masih ada. Lanjut dari soal ' + (keadaan.posisi + 1) + '.' : '';
    tampilkan('buka');
  }

  function ulangi() {
    hapusSimpanan();
    keadaan = kosong();
    kunci = null;
    tampilBuka();
  }

  function mintaUlang(bertanya) {
    el('tka-ulangi-yakin').hidden = !bertanya;
    el('tka-ulangi').hidden = bertanya;
    el(bertanya ? 'tka-ulangi-batal' : 'tka-ulangi').focus();
  }

  function pasangTombol() {
    const klik = (id, fungsi) => el(id).addEventListener('click', fungsi);
    klik('tka-mulai', () => keSoal(keadaan.posisi));
    klik('tka-mundur', () => keSoal(Math.max(0, keadaan.posisi - 1)));
    klik('tka-maju', () => keadaan.posisi === butir.length - 1 ? tanyaSelesai() : keSoal(keadaan.posisi + 1));
    klik('tka-buka-daftar', bukaDaftar);
    klik('tka-kembali', () => keSoal(keadaan.posisi));
    klik('tka-selesai', tanyaSelesai);
    klik('tka-belum', () => keSoal(keadaan.posisi));
    klik('tka-ya', ambilHasil);
    klik('tka-coba', ambilHasil);
    klik('tka-muat-kembali', () => keSoal(keadaan.posisi));
    klik('tka-ulangi', () => mintaUlang(true));
    klik('tka-ulangi-batal', () => mintaUlang(false));
    klik('tka-ulangi-ya', ulangi);
    el('tka-ragu').addEventListener('change', e => {
      ubah({ragu: diganti(keadaan.ragu, keadaan.posisi, e.target.checked)});
      simpan();
    });
  }

  function mulai() {
    if (!cobaSimpanan()) tandaiTakTersimpan();
    keadaan = baca() || kosong();
    pasangTombol();
    document.addEventListener('visibilitychange', () => { hitung(); simpan(); });
    window.addEventListener('pagehide', () => { hitung(); simpan(); });
    window.setInterval(detak, 1000);
    el('tka-mulai').disabled = false;
    if (keadaan.selesai) ambilHasil();
    else if (keadaan.detik > 0 || keadaan.jawab.some(j => j !== null)) tampilBuka();
  }

  mulai();
}());
"""
