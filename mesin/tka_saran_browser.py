"""Fungsi JS murni untuk hasil Tryout TKA: kelompok dan materi yang didahulukan. Tanpa DOM, jadi bisa diuji di Node.

Digabung ke `SKRIP_TRYOUT` sebagai teks statis (hash CSP dihitung dari isi `<script>` di respons).

Hampir tiap materi hanya punya satu atau dua soal, jadi kelompoklah yang dipilih dulu: porsi salah terbesar menang.
Satu salah belum cukup untuk memenangkan kelompok kecil (Data hanya 2 soal) selama ada kelompok lain yang salahnya dua
atau lebih. Bila semua kelompok hanya salah satu, kelompok yang soalnya paling banyak didahulukan.
"""
from __future__ import annotations

FUNGSI_SARAN = """
  const KELIRU_CUKUP = 2;
  const MATERI_DISEBUT = 3;

  function kelompokKeliru(butir, status, kelompok) {
    return kelompok.map((nama, urut) => {
      const nomor = butir.map((_, i) => i).filter(i => butir[i].kelompok === nama);
      return {nama: nama, urut: urut, soal: nomor.length, keliru: nomor.filter(i => status[i] === 'keliru')};
    }).filter(k => k.keliru.length);
  }

  function materiKeliru(butir, keliru) {
    const peta = keliru.reduce((p, i) => {
      const m = butir[i].materi;
      return new Map(p).set(m, (p.get(m) || 0) + 1);
    }, new Map());
    const soal = m => butir.filter(s => s.materi === m).length;
    return Array.from(peta, p => ({materi: p[0], jumlah: p[1], porsi: p[1] / soal(p[0])}))
      .sort((a, b) => b.jumlah - a.jumlah || b.porsi - a.porsi);
  }

  /* null bila tidak ada yang keliru; "lain" = banyaknya materi keliru di kelompok itu yang tidak disebut. */
  function saranMateri(butir, status, kelompok) {
    const ada = kelompokKeliru(butir, status, kelompok);
    if (!ada.length) return null;
    const cukup = ada.filter(k => k.keliru.length >= KELIRU_CUKUP);
    const porsi = k => k.keliru.length / k.soal;
    const urutan = cukup.length
      ? cukup.sort((a, b) => porsi(b) - porsi(a) || b.keliru.length - a.keliru.length || a.urut - b.urut)
      : ada.sort((a, b) => b.soal - a.soal || a.urut - b.urut);
    const materi = materiKeliru(butir, urutan[0].keliru);
    return {kelompok: urutan[0].nama, materi: materi.slice(0, MATERI_DISEBUT),
      lain: Math.max(0, materi.length - MATERI_DISEBUT)};
  }
"""
