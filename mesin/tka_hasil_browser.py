"""Bagian JS layar hasil dan pembahasan Tryout TKA: perkiraan nilai, urutan topik, grafik, kisi nomor, dan satu kartu
pembahasan.

Digabung ke `SKRIP_TRYOUT` sebagai teks statis (hash CSP dihitung dari isi `<script>` di respons), jadi memakai
keadaan dan pembantu DOM milik skrip itu (`butir`, `keadaan`, `kunci`, `el`, `buat`, `isi`, `ganti`). Semua teks lewat
`textContent`; `innerHTML` hanya untuk SVG tepercaya dari `tka_gambar`.

Cara menjelaskan diambil dari `kunci.langkah`; bila soalnya belum punya langkah, kembali ke teks `kunci.bahas`. Blok
"Yang keliru" dari `kunci.keliru`, hanya untuk pilihan salah yang dipilih anak. Tabel perkiraan (`data.perkiraan`) bukan
kunci; ringkasan tryout lain dibaca dari `localStorage` (`data.lain`) dan tidak dikirim ke mana pun.
"""
from __future__ import annotations

FUNGSI_HASIL = """
  const KETERANGAN_NOMOR = {benar: 'tepat', keliru: 'belum tepat', kosong: 'belum dijawab', separuh: 'belum lengkap'};
  const KOSONG_MAKS = 3; /* lebih dari ini: rentang perkiraan tidak ditampilkan */
  const BANDING_MAKS = 24; /* jawaban lebih panjang dari ini: kotak pembanding ditumpuk */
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
    if (!kosongnya) return data.semuaTepat;
    if (kosongnya === status.length) return 'Belum ada soal yang selesai dijawab, jadi belum ada materi yang bisa disarankan.';
    return 'Semua yang selesai kamu jawab sudah benar. Soal sisanya bisa dicoba lagi.';
  }

  function barisTopik(t) {
    const ket = t.jumlah + ' soal, sekitar ' + poinSoal(t.jumlah, butir.length) + ' poin';
    return isi(buat('li'), [buat('span', '', t.materi), buat('small', '', ket)]);
  }

  /* Mengembalikan kelompok materi nomor 1 (untuk warna batang), atau null. */
  function tampilSaran(status) {
    const topik = urutanTopik(butir, status, data.materi).slice(0, TOPIK_DISEBUT);
    ['tka-saran-label', 'tka-saran-judul', 'tka-saran-utama', 'tka-saran']
      .forEach(id => { el(id).hidden = !topik.length; });
    el('tka-saran-judul').textContent = topik.length ? topik[0].materi : '';
    ganti(el('tka-saran'), topik.map(barisTopik));
    el('tka-saran-pesan').textContent = topik.length ? '' : pesanTanpaSaran(status);
    return topik.length ? topik[0].kelompok : null;
  }

  /* ---- perkiraan nilai ---- */
  function barisRingkasSah(b) {
    return Array.isArray(b) && b.length === 4 && typeof b[0] === 'string'
      && b.slice(1).every(n => Number.isInteger(n) && n >= 0) && b[1] + b[2] <= b[3];
  }

  /* Jumlah benar tryout lain dari ringkasan di HP; null bila tidak ada, rusak, atau terlalu banyak kosong. */
  function benarTryoutLain(nama) {
    try {
      const d = JSON.parse(window.localStorage.getItem(nama));
      if (!d || !Array.isArray(d.kelompok) || !d.kelompok.every(barisRingkasSah)) return null;
      const jumlah = kolom => d.kelompok.reduce((n, b) => n + b[kolom], 0);
      if (jumlah(3) !== butir.length) return null;
      const kosongnya = d.kosong === undefined ? jumlah(3) - jumlah(1) - jumlah(2) : d.kosong;
      return Number.isInteger(kosongnya) && kosongnya >= 0 && kosongnya <= KOSONG_MAKS ? jumlah(1) : null;
    } catch (e) {
      return null;
    }
  }

  function tampilPerkiraan(status) {
    const benar = status.filter(s => s === 'benar').length;
    const lengkap = status.filter(s => s === 'kosong').length <= KOSONG_MAKS;
    const lain = lengkap ? (data.lain || []).map(benarTryoutLain).filter(n => n !== null) : [];
    const tryout = 1 + lain.length;
    const total = lain.reduce((n, x) => n + x, benar);
    const baris = lengkap && data.perkiraan ? data.perkiraan[tryout][total] : null;
    el('tka-kira').hidden = lengkap && !baris;
    el('tka-kira-rentang').textContent = baris ? baris[0] + ' sampai ' + baris[2] : '';
    el('tka-kira-ket').textContent = lengkap
      ? 'Perkiraan dari ' + tryout + ' tryout (' + tryout * butir.length + ' soal). Nilai ujian bisa berbeda.'
      : 'Perkiraan nilai muncul kalau soal kosong paling banyak ' + KOSONG_MAKS + '.';
    el('tka-isi-kosong').hidden = lengkap;
    el('tka-kira-mentah').textContent = 'Nilai tryout ini ' + Math.round(benar / butir.length * 100);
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
    const anak = teksJawaban(i, keadaan.jawab[i]);
    const panjang = Math.max(anak.length, tepat.length) > BANDING_MAKS;
    return isi(buat('div', panjang ? 'tka-t-banding tka-t-tumpuk' : 'tka-t-banding'), [
      kotakJawaban('tka-t-jawabanmu', 'Jawabanmu', anak),
      kotakJawaban('tka-t-yang-tepat', 'Yang tepat', tepat)
    ]);
  }

  function caranya(i, langkah) {
    const judul = buat('h5', '', data.judulBahas);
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

  /* ---- yang keliru ---- */
  /* Pilihan salah yang benar-benar dipilih anak: yang dipilih/dicentang, atau pernyataan salah yang ditandai Benar. */
  function salahDipilih(i) {
    const j = keadaan.jawab[i];
    if (j === null) return [];
    const k = kunci.kunci[i];
    const dipilih = butir[i].bentuk === 'bs' ? butir[i].opsi.map((_, n) => n).filter(n => j[n] === 1) : j.slice();
    return dipilih.filter(n => k.indexOf(n) < 0).sort();
  }

  function barisKeliru(i, n) {
    const daftar = Array.isArray(kunci.keliru) ? kunci.keliru[i] : null;
    const teks = daftar ? daftar[n] : null;
    if (!teksSemua(teks, 2)) return null;
    const opsi = butir[i].bentuk === 'pg' ? null : buat('span', 'tka-t-keliru-opsi', butir[i].opsi[n]);
    return isi(buat('li'), [opsi, buat('span', '', teks[0]), buat('b', '', teks[1])]);
  }

  /* null bila tidak ada yang bisa ditunjuk (termasuk server lama tanpa "keliru"). */
  function blokKeliru(i) {
    const baris = salahDipilih(i).map(n => barisKeliru(i, n)).filter(Boolean);
    if (!baris.length) return null;
    return isi(buat('div', 'tka-t-yang-keliru'), [buat('h5', '', 'Yang keliru'), isi(buat('ul'), baris)]);
  }

  function isiJawaban(i, status) {
    const langkah = kunci.langkah ? kunci.langkah[i] : null;
    if (butir[i].bentuk === 'pg') return [banding(i, status), blokKeliru(i)].concat(caranya(i, langkah));
    const baris = isi(buat('ul', 'tka-t-cek'), butir[i].opsi.map((_, n) => barisCek(i, n, langkah)));
    return [blokKeliru(i), baris].concat(langkah ? [] : caranya(i, null));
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
      bacaanLipatan(i), buat('p', 'tka-t-redup', s.tanya), s.gambar ? gambar : null]
      .concat(isiJawaban(i, status), [tombolLanjut(i)]));
  }

  /* Ringkasan untuk halaman bahan (`tka_bahan_browser`), tetap di perangkat ini:
     kelompok = [nama, tepat, keliru, jumlah soal]; saran = [kelompok, materi...] atau kosong;
     kosong = soal yang belum dijawab atau belum lengkap. */
  function simpanRingkas(status) {
    const banyak = (nama, s) => butir.filter((b, i) => b.kelompok === nama && (!s || status[i] === s)).length;
    const ringkas = {
      kelompok: data.kelompok.map(nama => [nama, banyak(nama, 'benar'), banyak(nama, 'keliru'), banyak(nama)])
        .filter(b => b[3]),
      saran: saranRingkas(urutanTopik(butir, status, data.materi)),
      kosong: status.filter(s => s === 'kosong').length
    };
    try {
      window.localStorage.setItem(akar.dataset.simpan + '_hasil', JSON.stringify(ringkas));
    } catch (e) {
      tandaiTakTersimpan();
    }
  }

  /* Pita sinyal situs (`offline_browser`) basi begitu hasil berhasil diambil. */
  function sembunyikanPitaSinyal() {
    const pita = document.getElementById('banner-offline-jagomat');
    if (pita) pita.hidden = true;
  }

  function tampilHasil() {
    const status = butir.map((_, i) => nilai(i));
    const meleset = status.filter(s => s !== 'benar').length;
    el('tka-benar').textContent = String(butir.length - meleset);
    el('tka-jumlah-kosong').textContent = kalimatSisa(belumDijawab(), belumLengkap());
    tampilPerkiraan(status);
    const disarankan = tampilSaran(status);
    ganti(el('tka-kelompok'), data.kelompok.map(nama => batangKelompok(nama, status, disarankan)));
    el('tka-bahas-judul').textContent = meleset ? 'Lihat ' + meleset + ' soal yang belum tepat' : 'Lihat caranya';
    ganti(el('tka-bahas-kisi'), status.map((s, i) => tombolHasil(i, s)));
    tutupKartu();
    if (bisaSimpan) simpanRingkas(status);
    el('tka-ulangi-yakin').hidden = true;
    el('tka-ulangi').hidden = false;
    sembunyikanPitaSinyal();
    tampilkan('hasil');
  }
"""
