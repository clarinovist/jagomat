"""Fungsi JS murni untuk hasil Tryout TKA: urutan topik yang paling menaikkan nilai. Tanpa DOM, jadi bisa diuji di Node.

Digabung ke `SKRIP_TRYOUT` sebagai teks statis (hash CSP dihitung dari isi `<script>` di respons).

Urutan materi yang keliru, dari semua kelompok: jumlah soal keliru terbanyak; seri dipecah oleh kelompok yang kelirunya
lebih banyak, lalu porsi salah materi itu, lalu urutan materi di `tka_soal`. Soal kosong tidak dihitung keliru.
"""
from __future__ import annotations

FUNGSI_SARAN = """
  const TOPIK_DISEBUT = 5;
  const MATERI_DIRINGKAS = 3;

  function banyakPer(daftar) {
    return daftar.reduce((p, k) => new Map(p).set(k, (p.get(k) || 0) + 1), new Map());
  }

  /* Semua materi yang keliru, terurut. */
  function urutanTopik(butir, status, urutanMateri) {
    const keliru = butir.filter((_, i) => status[i] === 'keliru');
    const perKelompok = banyakPer(keliru.map(s => s.kelompok));
    const soal = m => butir.filter(s => s.materi === m).length;
    const letak = m => {
      const n = (urutanMateri || []).indexOf(m);
      return n < 0 ? Number.MAX_SAFE_INTEGER : n;
    };
    return Array.from(banyakPer(keliru.map(s => s.materi)), p => ({materi: p[0],
      kelompok: keliru.find(s => s.materi === p[0]).kelompok, jumlah: p[1], porsi: p[1] / soal(p[0])}))
      .sort((a, b) => b.jumlah - a.jumlah || perKelompok.get(b.kelompok) - perKelompok.get(a.kelompok)
        || b.porsi - a.porsi || letak(a.materi) - letak(b.materi));
  }

  function poinSoal(jumlah, totalSoal) { return Math.round(jumlah * 100 / totalSoal); }

  /* Kontrak ringkasan halaman bahan: [kelompok materi nomor 1, materi kelompok itu...], atau kosong. */
  function saranRingkas(topik) {
    if (!topik.length) return [];
    const kelompok = topik[0].kelompok;
    return [kelompok].concat(topik.filter(t => t.kelompok === kelompok).slice(0, MATERI_DIRINGKAS).map(t => t.materi));
  }
"""
