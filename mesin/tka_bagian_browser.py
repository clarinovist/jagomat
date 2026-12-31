"""Bagian JS Tryout TKA yang dicicil 3 bagian: migrasi simpanan lama, layar pembuka (jejak bagian), dan alur bagian.

Digabung ke `SKRIP_TRYOUT` sebagai teks statis (hash CSP dihitung dari isi `<script>` di respons), jadi memakai
keadaan dan pembantu DOM milik skrip itu (`butir`, `keadaan`, `el`, `ubah`, `simpan`, `keSoal`, `ambilHasil`).

Medan simpanan: `mode` (null belum dimulai, "bagian" dicicil tanpa batas waktu, "ujian" 30 soal berwaktu) dan `tuntas`
(banyaknya bagian awal yang selesai berurutan, 0..3). Simpanan versi lama tidak punya keduanya: yang sudah dimulai
dilanjutkan sebagai "ujian". Kunci baru diminta sesudah `tuntas` mencapai 3 (atau saat mode ujian diselesaikan).
"""
from __future__ import annotations

FUNGSI_BAGIAN = """
  const UKURAN_BAGIAN = 10;
  const JUMLAH_BAGIAN = 3;

  /* ---- medan simpanan ---- */
  function sudahDimulai(s) { return s.detik > 0 || s.jawab.some(j => j !== null); }

  /* Nilai yang tidak dikenal dianggap tidak ada; jawaban tidak pernah dibuang karenanya. */
  function medanBagian(d, dimulai) {
    const dikenal = d.mode === 'bagian' || d.mode === 'ujian';
    const tuntas = Number.isInteger(d.tuntas) && d.tuntas >= 0 && d.tuntas <= JUMLAH_BAGIAN ? d.tuntas : 0;
    if (dikenal) return {mode: d.mode, tuntas: tuntas};
    return {mode: dimulai ? 'ujian' : null, tuntas: 0};
  }

  /* ---- soal per bagian ---- */
  function semuaNomor() { return butir.map((_, i) => i); }

  function nomorBagian(k) { return semuaNomor().filter(i => Math.floor(i / UKURAN_BAGIAN) === k); }

  function bagianKini() { return Math.floor(keadaan.posisi / UKURAN_BAGIAN); }

  /* Soal yang sedang dikerjakan: 10 soal satu bagian saat dicicil, seluruhnya saat ujian. */
  function cakupan() { return keadaan.mode === 'bagian' ? nomorBagian(bagianKini()) : semuaNomor(); }

  function semuaTuntas() { return keadaan.tuntas >= JUMLAH_BAGIAN; }

  /* Tetap di soal terakhir yang dibuka bila masih di bagian itu; selain itu soal pertama yang belum diisi. */
  function soalLanjut(k) {
    const nomor = nomorBagian(k);
    if (nomor.indexOf(keadaan.posisi) >= 0) return keadaan.posisi;
    const kosongnya = nomor.find(i => keadaan.jawab[i] === null);
    return kosongnya === undefined ? nomor[0] : kosongnya;
  }

  function tampilRuas() {
    const cicil = keadaan.mode === 'bagian';
    el('tka-ruas').hidden = !cicil;
    if (!cicil) return;
    const nomor = cakupan();
    ganti(el('tka-ruas'), nomor.map(i => buat('i', [terjawab(i) ? 'tka-t-ruas-isi' : '',
      i === keadaan.posisi ? 'tka-t-ruas-kini' : ''].filter(Boolean).join(' '))));
    el('tka-ruas').setAttribute('aria-label',
      'Soal ' + (nomor.indexOf(keadaan.posisi) + 1) + ' dari ' + nomor.length + ' di bagian ini');
  }

  /* ---- layar pembuka ---- */
  function isiKartuBagian(k) {
    const selesai = k < keadaan.tuntas;
    const giliran = k === keadaan.tuntas;
    const nomor = nomorBagian(k);
    const tombol = el('tka-bagian-' + (k + 1));
    tombol.disabled = !(selesai || giliran);
    tombol.className = 'tka-t-jj' + (selesai ? ' tka-t-jj-usai' : giliran ? ' tka-t-jj-kini' : '');
    el('tka-bagian-n-' + (k + 1)).textContent = selesai ? '✓' : String(k + 1);
    el('tka-bagian-ket-' + (k + 1)).textContent = 'Soal ' + (nomor[0] + 1) + ' sampai ' + (nomor[nomor.length - 1] + 1)
      + ', ' + (selesai ? 'selesai' : 'sekitar ' + Math.round(DETIK_UJIAN / 60 / JUMLAH_BAGIAN) + ' menit');
  }

  function labelMulai() {
    if (keadaan.mode === 'ujian') return 'Lanjutkan';
    if (semuaTuntas()) return 'Lihat hasil lengkap';
    const k = keadaan.tuntas;
    if (nomorBagian(k).some(i => keadaan.jawab[i] !== null)) return 'Lanjutkan bagian ' + (k + 1);
    return (k ? 'Lanjut' : 'Mulai') + ' bagian ' + (k + 1);
  }

  function isiBuka() {
    const ujian = keadaan.mode === 'ujian';
    el('tka-jejak').hidden = ujian;
    el('tka-cicil-ket').hidden = ujian;
    for (let k = 0; k < JUMLAH_BAGIAN; k += 1) isiKartuBagian(k);
    el('tka-mulai').textContent = labelMulai();
    el('tka-lanjutan').textContent =
      ujian ? 'Jawabanmu masih ada. Lanjut dari soal ' + (keadaan.posisi + 1) + '.' : '';
    el('tka-ujian').hidden = ujian || keadaan.jawab.some(j => j !== null);
    el('tka-cicil').hidden = !ujian;
  }

  function tampilBuka(kabar) {
    isiBuka();
    tampilkan('buka');
    el('tka-kabar-bagian').textContent = kabar || '';
  }

  /* ---- alur ---- */
  function bukaBagian(k) {
    ubah({mode: 'bagian'});
    keSoal(k < keadaan.tuntas ? nomorBagian(k)[0] : soalLanjut(k));
  }

  function mulaiAtauLanjut() {
    if (keadaan.mode === 'ujian') return keSoal(keadaan.posisi);
    if (semuaTuntas()) return ambilHasil();
    return bukaBagian(keadaan.tuntas);
  }

  function mulaiUjian() {
    ubah({mode: 'ujian'});
    keSoal(keadaan.posisi);
  }

  /* Pindah dari ujian ke cicil: bagian awal yang semua soalnya sudah terjawab dianggap selesai. */
  function jadikanCicil() {
    let tuntas = 0;
    while (tuntas < JUMLAH_BAGIAN && nomorBagian(tuntas).every(terjawab)) tuntas += 1;
    ubah({mode: 'bagian', tuntas: tuntas});
    simpan();
    tampilBuka();
  }

  function selesaikanBagian() {
    const nomor = bagianKini() + 1;
    ubah({tuntas: Math.max(keadaan.tuntas, nomor)});
    simpan();
    tampilBuka(semuaTuntas() ? 'Ketiga bagian selesai! Hasilnya sudah siap.'
      : 'Bagian ' + nomor + ' selesai! Boleh istirahat, atau lanjut sekarang.');
  }

  /* Halaman yang ditinggal di pembuka membaca ulang simpanan, supaya kemajuan dari halaman lain tidak tertimpa. */
  function segarkanBuka() {
    if (layar !== 'buka' || document.visibilityState !== 'visible') return;
    const tersimpan = baca();
    if (!tersimpan) return;
    keadaan = tersimpan;
    detikTersimpan = keadaan.detik;
    isiBuka();
  }
"""
