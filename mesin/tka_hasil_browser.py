"""Bagian JS layar hasil dan pembahasan Tryout TKA: saran, grafik, kisi nomor, dan satu kartu pembahasan.

Digabung ke `SKRIP_TRYOUT` sebagai teks statis (hash CSP dihitung dari isi `<script>` di respons), jadi memakai
keadaan dan pembantu DOM milik skrip itu (`butir`, `keadaan`, `kunci`, `el`, `buat`, `isi`, `ganti`). Semua teks lewat
`textContent`; `innerHTML` hanya untuk SVG tepercaya dari `tka_gambar`.

Cara menjelaskan diambil dari `kunci.langkah`; bila soalnya belum punya langkah, kembali ke teks `kunci.bahas`.
"""
from __future__ import annotations

FUNGSI_HASIL = """
  const KETERANGAN_NOMOR = {benar: 'tepat', keliru: 'belum tepat', kosong: 'belum dijawab', separuh: 'belum lengkap'};
  let terbuka = null;

  /* ---- susunan langkah ---- */
  function teksSemua(daftar, jumlah) {
    return Array.isArray(daftar) && daftar.length === jumlah && daftar.every(t => typeof t === 'string');
  }

  function langkahCocok(s, l) {
    if (l === null) return true;
    if (s.bentuk !== 'pg') return teksSemua(l, s.opsi.length);
    return Array.isArray(l) && l.length > 0 && l.every(p => teksSemua(p, 2));
  }

  function langkahSah(daftar) {
    if (daftar === undefined) return true;
    return Array.isArray(daftar) && daftar.length === butir.length && daftar.every((l, i) => langkahCocok(butir[i], l));
  }

  /* ---- nilai, saran, dan grafik ---- */
  function nilai(i) {
    if (!terjawab(i)) return 'kosong';
    const j = keadaan.jawab[i];
    const k = kunci.kunci[i];
    const tepat = butir[i].bentuk === 'bs'
      ? j.every((v, n) => v === (k.indexOf(n) >= 0 ? 1 : 0))
      : j.length === k.length && k.every(v => j.indexOf(v) >= 0);
    return tepat ? 'benar' : 'keliru';
  }

  function batangKelompok(nama, status, disarankan) {
    const nomor = butir.map((_, i) => i).filter(i => butir[i].kelompok === nama);
    if (!nomor.length) return null;
    const benar = nomor.filter(i => status[i] === 'benar').length;
    const rel = isi(buat('div', 'tka-t-rel'), [buat('i', nama === disarankan ? 'tka-t-disarankan' : '')]);
    rel.setAttribute('aria-hidden', 'true');
    rel.firstChild.style.width = (benar / nomor.length * 100) + '%';
    const angka = buat('span');
    tampilKosong(angka, benar, nomor);
    const teks = isi(buat('div', 'tka-t-baris'), [buat('span', '', nama), angka]);
    return isi(buat('div', 'tka-t-batang'), [teks, rel]);
  }

  /* Soal kosong disebut di label batang, supaya saran tidak tampak bertentangan dengan grafik. */
  function tampilKosong(label, benar, nomor) {
    const separuh = nomor.filter(i => sebagian(i)).length;
    const kosongnya = nomor.filter(i => !terjawab(i) && !sebagian(i)).length;
    label.textContent = benar + ' dari ' + nomor.length + (kosongnya ? ', ' + kosongnya + ' belum dijawab' : '')
      + (separuh ? ', ' + separuh + ' belum lengkap' : '');
  }

  function pesanTanpaSaran(status) {
    const kosongnya = status.filter(s => s === 'kosong').length;
    if (!kosongnya) return 'Semua benar. Coba ceritakan caramu menghitung ke Ayah atau Bunda.';
    if (kosongnya === status.length) return 'Belum ada soal yang selesai dijawab, jadi belum ada materi yang bisa disarankan.';
    return 'Semua yang selesai kamu jawab sudah benar. Soal sisanya bisa dicoba lagi.';
  }

  /* Mengembalikan nama kelompok yang disarankan (untuk warna batang), atau null. */
  function tampilSaran(status) {
    const saran = saranMateri(butir, status, data.kelompok);
    ['tka-saran-label', 'tka-saran-judul', 'tka-saran-utama'].forEach(id => { el(id).hidden = !saran; });
    el('tka-saran-judul').textContent = saran ? saran.kelompok : '';
    ganti(el('tka-saran'), saran ? saran.materi.map(m => buat('li', '', m.materi)) : []);
    el('tka-saran-pesan').textContent = saran ? '' : pesanTanpaSaran(status);
    return saran ? saran.kelompok : null;
  }

  /* ---- kisi nomor ---- */
  function tombolHasil(i, status) {
    const jenis = sebagian(i) ? 'separuh' : status;
    const x = buat('button', 'tka-t-h tka-t-h-' + jenis, String(i + 1));
    x.type = 'button';
    x.setAttribute('aria-label', 'Soal ' + (i + 1) + ', ' + KETERANGAN_NOMOR[jenis]);
    x.setAttribute('aria-pressed', 'false');
    x.addEventListener('click', () => (terbuka === i ? tutupKartu() : bukaKartu(i)));
    return isi(buat('li'), [x]);
  }

  function tandaiKisi() {
    Array.from(el('tka-bahas-kisi').children).forEach((li, n) => {
      li.firstChild.setAttribute('aria-pressed', String(n === terbuka));
    });
  }

  function tutupKartu() {
    terbuka = null;
    tandaiKisi();
    ganti(el('tka-bahas'), []);
  }

  function bukaKartu(i) {
    terbuka = i;
    tandaiKisi();
    const kartu = pembahasan(i, nilai(i));
    ganti(el('tka-bahas'), [kartu]);
    kartu.scrollIntoView({block: 'start'});
    kartu.querySelector('[tabindex="-1"]').focus({preventScroll: true});
  }

  /* Nomor belum tepat sesudah `i`, berputar ke awal; null bila tidak ada nomor lain. */
  function berikutnya(i) {
    const urut = butir.map((_, n) => (i + 1 + n) % butir.length);
    const ada = urut.find(n => n !== i && nilai(n) !== 'benar');
    return ada === undefined ? null : ada;
  }

  /* ---- isi kartu ---- */
  function teksJawaban(i, daftar) {
    return daftar && daftar.length ? daftar.map(n => butir[i].opsi[n]).join(', ') : 'Belum dijawab';
  }

  function kotakJawaban(kelas, keterangan, teks) {
    return isi(buat('div', kelas), [buat('span', '', keterangan), buat('b', '', teks)]);
  }

  function banding(i, status) {
    const tepat = teksJawaban(i, kunci.kunci[i]);
    if (status === 'benar') {
      return isi(buat('div', 'tka-t-banding tka-t-satu'),
        [kotakJawaban('tka-t-yang-tepat', 'Jawabanmu tepat', tepat)]);
    }
    return isi(buat('div', 'tka-t-banding'), [
      kotakJawaban('tka-t-jawabanmu', 'Jawabanmu', teksJawaban(i, keadaan.jawab[i])),
      kotakJawaban('tka-t-yang-tepat', 'Yang tepat', tepat)
    ]);
  }

  function caranya(i, langkah) {
    const judul = buat('h5', '', 'Caranya');
    if (!langkah) return [judul, buat('p', 'tka-t-langkah', kunci.bahas[i])];
    return [judul, isi(buat('ol', 'tka-t-cara'),
      langkah.map(p => isi(buat('li'), [buat('span', '', p[0]), buat('b', '', p[1])])))];
  }

  /* Baris kecil hanya bila jawaban anak beda dari kenyataan. */
  function bedaJawaban(i, n, benar) {
    const j = keadaan.jawab[i];
    if (butir[i].bentuk === 'bs') {
      const v = j ? j[n] : null;
      if (v !== 0 && v !== 1) return 'Belum dijawab';
      return v === benar ? '' : 'Jawabanmu: ' + (v ? 'Benar' : 'Salah');
    }
    if (!terjawab(i)) return '';
    const dipilih = j.indexOf(n) >= 0;
    if (dipilih === Boolean(benar)) return '';
    return dipilih ? 'Kamu pilih' : 'Tidak kamu pilih';
  }

  function barisCek(i, n, langkah) {
    const benar = kunci.kunci[i].indexOf(n) >= 0 ? 1 : 0;
    const beda = bedaJawaban(i, n, benar);
    const teks = isi(buat('div'), [buat('b', '', butir[i].opsi[n]),
      langkah ? buat('span', '', langkah[n]) : null, beda ? buat('small', '', beda) : null]);
    return isi(buat('li'), [teks, buat('em', benar ? 'tka-t-benar' : 'tka-t-keliru', benar ? 'Benar' : 'Salah')]);
  }

  function isiJawaban(i, status) {
    const langkah = kunci.langkah ? kunci.langkah[i] : null;
    if (butir[i].bentuk === 'pg') return [banding(i, status)].concat(caranya(i, langkah));
    const baris = isi(buat('ul', 'tka-t-cek'), butir[i].opsi.map((_, n) => barisCek(i, n, langkah)));
    return langkah ? [baris] : [baris].concat(caranya(i, null));
  }

  function tombolLanjut(i) {
    const n = berikutnya(i);
    if (n === null) return null;
    const panah = buat('span', '', ' →');
    panah.setAttribute('aria-hidden', 'true');
    const x = isi(buat('button', 'tka-t-tombol tka-t-kedua'), [buat('span', '', 'Soal ' + (n + 1)), panah]);
    x.type = 'button';
    x.addEventListener('click', () => bukaKartu(n));
    return x;
  }

  function pembahasan(i, status) {
    const s = butir[i];
    const label = sebagian(i) ? 'Belum lengkap'
      : {benar: 'Tepat', keliru: 'Belum tepat', kosong: 'Belum dijawab'}[status];
    const judul = buat('h4', '', 'Soal ' + (i + 1));
    judul.setAttribute('tabindex', '-1');
    const ragu = keadaan.ragu[i] ? buat('span', 'tka-t-tanda tka-t-tadi-ragu', 'Tadi ragu-ragu') : null;
    const tanda = isi(buat('div', 'tka-t-tandaan'), [ragu, buat('span', 'tka-t-tanda tka-t-' + status, label)]);
    const gambar = buat('div', 'tka-t-gambar');
    gambar.innerHTML = s.gambar; /* SVG statis tepercaya dari tka_gambar */
    return isi(buat('article', 'tka-t-bahas-kartu'), [isi(buat('div', 'tka-t-kepala'), [judul, tanda]),
      buat('p', 'tka-t-redup', s.tanya), s.gambar ? gambar : null]
      .concat(isiJawaban(i, status), [tombolLanjut(i)]));
  }

  /* Ringkasan untuk halaman bahan (`tka_bahan_browser`), tetap di perangkat ini:
     kelompok = [nama, tepat, keliru, jumlah soal]; saran = [kelompok, materi...] atau kosong. */
  function simpanRingkas(status) {
    const banyak = (nama, s) => butir.filter((b, i) => b.kelompok === nama && (!s || status[i] === s)).length;
    const saran = saranMateri(butir, status, data.kelompok);
    const ringkas = {
      kelompok: data.kelompok.map(nama => [nama, banyak(nama, 'benar'), banyak(nama, 'keliru'), banyak(nama)])
        .filter(b => b[3]),
      saran: saran ? [saran.kelompok].concat(saran.materi.map(m => m.materi)) : []
    };
    try {
      window.localStorage.setItem(akar.dataset.simpan + '_hasil', JSON.stringify(ringkas));
    } catch (e) {
      tandaiTakTersimpan();
    }
  }

  function tampilHasil() {
    const status = butir.map((_, i) => nilai(i));
    const meleset = status.filter(s => s !== 'benar').length;
    el('tka-benar').textContent = String(butir.length - meleset);
    el('tka-jumlah-kosong').textContent = kalimatSisa(belumDijawab(), belumLengkap());
    const disarankan = tampilSaran(status);
    ganti(el('tka-kelompok'), data.kelompok.map(nama => batangKelompok(nama, status, disarankan)));
    el('tka-bahas-judul').textContent = meleset ? 'Lihat ' + meleset + ' soal yang belum tepat' : 'Lihat caranya';
    ganti(el('tka-bahas-kisi'), status.map((s, i) => tombolHasil(i, s)));
    tutupKartu();
    if (bisaSimpan) simpanRingkas(status);
    el('tka-ulangi-yakin').hidden = true;
    el('tka-ulangi').hidden = false;
    tampilkan('hasil');
  }
"""
