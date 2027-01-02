"""Bagian JS bacaan Tryout TKA (mapel yang soalnya mengikuti teks, misalnya Bahasa Indonesia).

Digabung ke `SKRIP_TRYOUT` sebagai teks statis (hash CSP dihitung dari isi `<script>` di respons), jadi memakai
keadaan dan pembantu DOM milik skrip itu (`data`, `butir`, `el`, `buat`, `isi`, `ganti`, `semuaNomor`). Teks bacaan hanya
lewat `textContent`. Bacaan baru selalu tampil terbuka; pindah ke soal lain dari bacaan yang sama melipatnya, supaya di HP
soalnya langsung terlihat. Di layar lebar bacaan selalu tampil di sebelah soal (CSS).
"""
from __future__ import annotations

FUNGSI_BACAAN = """
  let bacaanKini = null;
  let bacaanTerlipat = false;
  let soalBacaan = null;

  function cariBacaan(kode) { return (data.bacaan || []).find(b => b.kode === kode) || null; }

  /* Puisi: satu paragraf per bait, baris barunya dipertahankan CSS. */
  function paragrafBacaan(b) {
    return b.isi.map(teks => buat('p', b.jenis === 'puisi' ? 'tka-t-bait' : '', teks));
  }

  function rentangBacaan(kode) {
    const nomor = semuaNomor().filter(i => butir[i].teks === kode).map(i => i + 1);
    const akhir = nomor[nomor.length - 1];
    return 'Bacaan untuk soal ' + nomor[0] + (akhir === nomor[0] ? '' : ' sampai ' + akhir);
  }

  function tampilLipatan() {
    const tombol = el('tka-bacaan-lipat');
    el('tka-bacaan').className = 'tka-t-kartu tka-t-bacaan' + (bacaanTerlipat ? ' tka-t-terlipat' : '');
    tombol.textContent = bacaanTerlipat ? 'Baca lagi bacaannya' : 'Sembunyikan bacaan';
    tombol.setAttribute('aria-expanded', String(!bacaanTerlipat));
  }

  function lipatBacaan() {
    bacaanTerlipat = !bacaanTerlipat;
    tampilLipatan();
  }

  /* Wadahnya hanya ada di halaman mapel yang punya bacaan. */
  function tampilBacaan(i) {
    const b = cariBacaan(butir[i].teks);
    if (!b) return;
    if (b.kode !== bacaanKini) {
      bacaanKini = b.kode;
      bacaanTerlipat = false;
      el('tka-bacaan-judul').textContent = b.judul;
      el('tka-bacaan-ket').textContent = rentangBacaan(b.kode);
      ganti(el('tka-bacaan-isi'), paragrafBacaan(b));
      el('tka-bacaan-isi').scrollTop = 0;
    } else if (i !== soalBacaan) {
      bacaanTerlipat = true;
    }
    soalBacaan = i;
    tampilLipatan();
  }

  /* Bacaan terlipat untuk kartu pembahasan; null bila soalnya tanpa bacaan. */
  function bacaanLipatan(i) {
    const b = cariBacaan(butir[i].teks);
    if (!b) return null;
    const judul = buat('summary', '', 'Bacaan: ' + b.judul);
    return isi(buat('details', 'tka-t-bacaan-lipatan'), [judul].concat(paragrafBacaan(b)));
  }
"""
