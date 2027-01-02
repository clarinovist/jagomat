"""Skrip tryout TKA: satu soal per layar, simpanan di HP, hasil setelah kunci diambil.

Konstanta statis tanpa interpolasi (hash CSP dihitung dari isi `<script>` di respons). Soal dibaca dari blok
JSON di halaman; teks soal hanya lewat `textContent`, dan satu-satunya `innerHTML` ialah SVG tepercaya dari
`tka_gambar`. Jawaban hanya di `localStorage`; satu-satunya permintaan jaringan ialah GET kunci sesudah anak
menekan Selesai. Waktu yang dihitung hanya pada mode ujian, saat halaman pengerjaan terbuka dan terlihat. Alur bagian
dan layar pembuka ada di `tka_bagian_browser`; layar hasil dan pembahasan di `tka_hasil_browser`; bacaan (mapel yang
punya teks) di `tka_bacaan_browser`.
"""
from __future__ import annotations

from tka_bacaan_browser import FUNGSI_BACAAN
from tka_bagian_browser import FUNGSI_BAGIAN
from tka_hasil_browser import FUNGSI_HASIL
from tka_saran_browser import FUNGSI_SARAN

SKRIP_TRYOUT = """
(function () {
  'use strict';
""" + FUNGSI_SARAN + """
""" + FUNGSI_BAGIAN + """
""" + FUNGSI_BACAAN + """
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
  let detikTersimpan = 0;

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
    return {jawab: butir.map(() => null), ragu: butir.map(() => false), detik: 0, posisi: 0, selesai: false,
      mode: null, tuntas: 0};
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
    if (!sah) return null;
    const lama = {jawab: d.jawab, ragu: d.ragu, detik: d.detik, posisi: d.posisi, selesai: d.selesai};
    /* `pernah`: hasilnya pernah dibuka lalu soal kosong dikerjakan lagi. */
    return Object.assign(lama, medanBagian(d, sudahDimulai(lama)), d.pernah === true ? {pernah: true} : {});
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
      'Jawaban tidak tersimpan di perangkat ini. Selesaikan tanpa menutup atau memuat ulang halaman.';
  }

  function simpan() {
    if (!bisaSimpan) return;
    try {
      window.localStorage.setItem(akar.dataset.simpan, JSON.stringify(keadaan));
      detikTersimpan = keadaan.detik;
    } catch (e) {
      tandaiTakTersimpan();
    }
  }

  function hapusRingkas() {
    try {
      window.localStorage.removeItem(akar.dataset.simpan + '_hasil');
    } catch (e) {
      tandaiTakTersimpan();
    }
  }

  function hapusSimpanan() {
    try {
      window.localStorage.removeItem(akar.dataset.simpan);
      hapusRingkas();
    } catch (e) {
      tandaiTakTersimpan();
    }
  }

  /* ---- waktu ---- */
  function berjalan() {
    return keadaan.mode !== 'bagian' && LAYAR_BERWAKTU.indexOf(layar) >= 0 && document.visibilityState === 'visible';
  }

  function hitung() {
    const kini = Date.now();
    if (terakhir !== null) ubah({detik: keadaan.detik + Math.min(kini - terakhir, LONCAT_MAKS_MS) / 1000});
    terakhir = berjalan() ? kini : null;
    tampilSisa();
  }

  function tampilSisa() {
    /* Mode ujian: bilah menempel di atas supaya sisa waktu terlihat saat digulir. */
    el('tka-bilah').className = 'tka-t-bilah' + (keadaan.mode === 'ujian' ? ' tka-t-lekat' : '');
    el('tka-sisa').hidden = keadaan.mode === 'bagian';
    if (keadaan.mode === 'bagian') {
      el('tka-sisa').textContent = '';
      el('tka-habis').textContent = '';
      return;
    }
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

  function belumDijawab(nomor = semuaNomor()) { return nomor.filter(i => !terjawab(i) && !sebagian(i)).length; }

  function belumLengkap(nomor = semuaNomor()) { return nomor.filter(i => sebagian(i)).length; }

  function kalimatSisa(belum, separuh) {
    return [belum ? belum + ' soal belum dijawab.' : '', separuh ? separuh + ' soal belum lengkap.' : '']
      .filter(Boolean).join(' ');
  }

  /* ---- soal ---- */
  function catatJawaban(i, nilai) {
    ubah({jawab: diganti(keadaan.jawab, i, nilai)});
    simpan();
    tampilRuas();
    tampilSamping();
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
    const nomor = cakupan();
    const cicil = cicilAktif();
    el('tka-posisi').textContent =
      (cicil ? 'Bagian ' + (bagianKini() + 1) + ', soal ' : 'Soal ') + (i + 1) + ' dari ' + butir.length;
    tampilRuas();
    el('tka-judul-soal').textContent = 'Soal ' + (i + 1);
    tampilBacaan(i);
    el('tka-tanya').textContent = s.tanya;
    el('tka-gambar').innerHTML = s.gambar; /* SVG statis tepercaya dari tka_gambar */
    ganti(el('tka-jawab'), s.bentuk === 'bs' ? pernyataan(i) : pilihan(i));
    el('tka-ragu').checked = keadaan.ragu[i];
    el('tka-mundur').disabled = i === nomor[0];
    el('tka-maju').textContent = i !== nomor[nomor.length - 1] ? 'Berikutnya'
      : cicil ? 'Selesai bagian ' + (bagianKini() + 1) : 'Selesai';
    tampilSamping();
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

  function isiDaftar(kisi, tombol) {
    ganti(el(kisi), cakupan().map(i => tombolNomor(i)));
    el(tombol).textContent = cicilAktif() ? 'Selesai bagian ' + (bagianKini() + 1) : 'Selesai mengerjakan';
  }

  /* Daftar di sebelah soal; CSS menampilkannya hanya di layar lebar. */
  function tampilSamping() { isiDaftar('tka-kisi-samping', 'tka-selesai-samping'); }

  function bukaDaftar() {
    isiDaftar('tka-kisi', 'tka-selesai');
    tampilkan('daftar');
  }

  /* Nomor yang belum dijawab atau belum lengkap, masing-masing tombol menuju soalnya. */
  function tampilNomorKosong(nomor) {
    const kosongnya = nomor.filter(i => !terjawab(i));
    ganti(el('tka-kosong-nomor'), kosongnya.map(i => tombolNomor(i)));
    el('tka-kosong-nomor').hidden = !kosongnya.length;
    el('tka-kosong-ket').textContent =
      'Perkiraan nilai baru muncul kalau soal kosong paling banyak ' + KOSONG_MAKS + '.';
    /* Bagian terakhir langsung membuka hasil, jadi yang dihitung seluruh soal. */
    const penutup = cicilAktif() && bagianKini() === jumlahBagian() - 1;
    const dihitung = penutup ? semuaNomor().filter(i => !terjawab(i)) : kosongnya;
    el('tka-kosong-ket').hidden = dihitung.length <= KOSONG_MAKS;
  }

  function tanyaSelesai() {
    const nomor = cakupan();
    const cicil = cicilAktif();
    tampilNomorKosong(nomor);
    const sisa = kalimatSisa(belumDijawab(nomor), belumLengkap(nomor));
    const ragu = nomor.filter(i => keadaan.ragu[i]).length;
    el('tka-sisa-soal').textContent =
      (sisa ? 'Masih ada ' + sisa : cicil ? 'Semua soal di bagian ini sudah dijawab.' : 'Semua soal sudah dijawab.')
      + (ragu ? ' ' + ragu + ' soal masih ditandai ragu-ragu.' : '');
    el('tka-yakin-judul').textContent = cicil ? 'Selesai bagian ' + (bagianKini() + 1) + '?' : 'Selesai sekarang?';
    el('tka-ya').textContent = cicil ? 'Ya, selesai' : 'Ya, lihat hasil';
    tampilkan('yakin');
  }

  /* ---- mengambil kunci ---- */
  function kunciSah(k) {
    return !!k && Array.isArray(k.kunci) && Array.isArray(k.bahas)
      && k.kunci.length === butir.length && k.bahas.length === butir.length
      && k.kunci.every(a => Array.isArray(a) && a.every(Number.isInteger))
      && k.bahas.every(b => typeof b === 'string') && langkahSah(k.langkah);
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
      if (r.status === 409) return {soalBerubah: true};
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
    el('tka-muat-kembali').textContent = keadaan.mode === 'bagian' ? 'Kembali' : 'Kembali ke soal';
    tampilkan('muat');
  }

  function pesanMacet(sesiHabis) {
    const aman = bisaSimpan ? 'Jawabanmu masih aman di perangkat ini. ' : 'Jawabanmu masih ada selama halaman ini dibuka. ';
    const saran = sesiHabis
      ? 'Sesi akun sudah habis. Minta Ayah atau Bunda masuk lagi, lalu buka tryout ini kembali.'
      : 'Periksa internet, lalu coba lagi.';
    return aman + saran;
  }

  async function ambilHasil() {
    if (mengambil) return;
    mengambil = true;
    tampilMuat('Menyiapkan hasil', 'Sebentar ya.', false);
    const jawaban = await unduhKunci(keadaan.selesai || keadaan.pernah === true);
    mengambil = false;
    if (jawaban.soalBerubah) {
      tampilMuat('Soalnya baru diperbarui', 'Muat ulang halaman ini, lalu kerjakan soal yang baru. Jawaban untuk soal lama tidak bisa dinilai.', false);
      return;
    }
    if (!jawaban.kunci) {
      tampilMuat('Hasil belum bisa diambil', pesanMacet(jawaban.sesiHabis), true);
      return;
    }
    kunci = jawaban.kunci;
    ubah({selesai: true});
    simpan();
    tampilHasil();
  }

""" + FUNGSI_HASIL + """
  /* ---- awal dan tombol ---- */
  function ulangi() {
    hapusSimpanan();
    keadaan = kosong();
    detikTersimpan = 0;
    kunci = null;
    tampilBuka();
  }

  /* Hasil dibuka lagi tanpa membuang jawaban. Ringkasan lama dibuang supaya tryout lain tidak memakainya. */
  function kerjakanKosong() {
    const i = semuaNomor().find(n => !terjawab(n));
    if (i === undefined) return;
    hapusRingkas();
    ubah({selesai: false, pernah: true});
    keSoal(i);
  }

  function mintaUlang(bertanya) {
    el('tka-ulangi-yakin').hidden = !bertanya;
    el('tka-ulangi').hidden = bertanya;
    el(bertanya ? 'tka-ulangi-batal' : 'tka-ulangi').focus();
  }

  function pasangTombol() {
    const klik = (id, fungsi) => el(id).addEventListener('click', fungsi);
    klik('tka-mulai', mulaiAtauLanjut);
    klik('tka-ujian', mulaiUjian);
    klik('tka-cicil', jadikanCicil);
    data.bagian.forEach((_, k) => klik('tka-bagian-' + (k + 1), () => bukaBagian(k)));
    if (el('tka-bacaan-lipat')) klik('tka-bacaan-lipat', lipatBacaan);
    klik('tka-isi-kosong', kerjakanKosong);
    klik('tka-mundur', () => keSoal(Math.max(cakupan()[0], keadaan.posisi - 1)));
    klik('tka-maju', () =>
      keadaan.posisi === cakupan()[cakupan().length - 1] ? tanyaSelesai() : keSoal(keadaan.posisi + 1));
    klik('tka-buka-daftar', bukaDaftar);
    klik('tka-kembali', () => keSoal(keadaan.posisi));
    klik('tka-selesai', tanyaSelesai);
    klik('tka-selesai-samping', tanyaSelesai);
    klik('tka-belum', () => keSoal(keadaan.posisi));
    klik('tka-ya', () => cicilAktif() ? selesaikanBagian() : ambilHasil());
    klik('tka-coba', ambilHasil);
    klik('tka-muat-kembali', () => keadaan.mode === 'bagian' ? tampilBuka() : keSoal(keadaan.posisi));
    klik('tka-ulangi', () => mintaUlang(true));
    klik('tka-ulangi-batal', () => mintaUlang(false));
    klik('tka-ulangi-ya', ulangi);
    el('tka-ragu').addEventListener('change', e => {
      ubah({ragu: diganti(keadaan.ragu, keadaan.posisi, e.target.checked)});
      simpan();
      tampilSamping();
    });
  }

  /* Saat halaman disembunyikan atau ditutup, yang belum tersimpan hanya waktu berjalan. Menulis hanya bila itu ada,
     supaya halaman lama tidak menimpa kemajuan yang disimpan halaman lain. */
  function simpanSisaWaktu() {
    hitung();
    if (keadaan.detik !== detikTersimpan) simpan();
  }

  function mulai() {
    if (!cobaSimpanan()) tandaiTakTersimpan();
    keadaan = baca() || kosong();
    detikTersimpan = keadaan.detik;
    pasangTombol();
    document.addEventListener('visibilitychange', () => { simpanSisaWaktu(); segarkanBuka(); });
    window.addEventListener('pagehide', simpanSisaWaktu);
    window.setInterval(detak, 1000);
    el('tka-mulai').disabled = false;
    if (keadaan.selesai) ambilHasil();
    else if (keadaan.mode) tampilBuka();
    else isiBuka();
  }

  mulai();
}());
"""
