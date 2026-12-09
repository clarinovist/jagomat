"""Render admin peta kapasitas guru (`/admin/jadwal/kapasitas`, sisa mockup + B1-B5). Murni render: tanpa I/O.

View-model dari `admin_kapasitas_http`: `senin` (date), `hari_ini` (date), `stat` (dict angka), `peta` ({(hari ISO, menit): Sel}),
`pilih` ((hari, menit) atau None), `guru` ({id: nama}), `kelas` ({id: (min, maks)}), `izin` (set (guru, date)),
`baris_guru` (list dict), `izin_html` (tabel izin, sudah di-escape pembuatnya), `ubah` (list dict dari
`admin_kapasitas_ringkas.ringkas_ubah`), `jumlah_tindakan` (int), `sorotan` (str atau None), `daftar_guru`
(list (id, nama) urut nama), `guru_pilih` (id guru terpilih atau None), `grid` (None atau dict {`guru`, `nama`,
`blok` teks kanonik atau None, `token` token tetapkan atau None}), `penghuni` ({(hari, menit): {guru: label}} dari `admin_kapasitas_penghuni`, hanya mode Per guru).
Nama guru hanya dari peta guru aktif. Nama murid hanya tampil di sel Per guru (halaman admin); tanpa nomor WhatsApp. Sel = tautan GET.
"""
from __future__ import annotations

import html
from datetime import date, timedelta

import admin_kapasitas_keputusan as keputusan
import admin_kapasitas_perguru as perguru
import admin_pola
import guru_jadwal_tetap_aturan as aturan
import kapasitas

RUTE = "/admin/jadwal/kapasitas"
RUTE_TETAP = "/admin/jadwal/tetap"
JUDUL = "Ketersediaan guru"
SUBJUDUL = "Jadwal tetap tiap guru, peta jam kosong, usulan perubahan dari guru, dan izin."
COPY_PETUNJUK = ("Angka di tiap sel = jumlah guru yang masih kosong untuk sesi 60 menit yang mulai di jam itu. "
                 "Klik sel untuk melihat siapa yang kosong dan siapa yang terisi.")
COPY_TANPA_JADWAL = ("Belum ada guru aktif dengan jadwal tetap. Isi jadwal tetap tiap guru dulu; tanpa itu semua jam "
                     "dianggap penuh.")
COPY_TIDAK_SIAP = "Data kapasitas belum bisa dibaca di server. Coba lagi beberapa saat."
COPY_DETAIL_KOSONG = "Pilih satu sel — lihat guru yang masih kosong dan sesi yang sudah terisi di jam itu."
COPY_TANPA_GURU_SEL = "Tidak ada guru berjadwal."
COPY_TANPA_DAFTAR = "Tidak ada."
COPY_GRID_PETUNJUK = ("Centang jam yang bisa mengajar, lalu Simpan. Satu blok minimal 60 menit; jam yang sudah "
                      "dipakai murid tidak bisa dihapus sebelum muridnya dipindahkan.")
COPY_GRID_JUDUL = "Jadwal tetap"
COPY_GRID_SIMPAN = "Simpan jadwal"
COPY_GRID_KEMBALIKAN = "Kembalikan"
LEGENDA_GRID = (("Tidak", "kap-g-tidak"), ("Bisa mengajar", "kap-g-bisa"), ("Terisi (terkunci)", "kap-g-isi"))
COPY_GRID_BACA = "Tampilan baca-saja. Masuk melalui formulir pengelola untuk mengubah jadwal."
COPY_GRID_KOSONG = "Belum ada jadwal tetap"
COPY_PILIH_GURU = "Pilih guru"
COPY_CARI_GURU = "Cari nama guru"
COPY_TAMPILKAN = "Tampilkan"
ID_PILIH_GURU = "kap-pilih-guru-pilih"
ID_CARI_GURU = "kap-pilih-guru-cari"
COPY_KOSONG_GURU = "Belum ada guru aktif"
COPY_KOSONG_GURU_LANGKAH = "Tambahkan akun guru lebih dulu, lalu isi jadwal tetapnya di sini."
GRID_AWAL_MENIT = 8 * 60
GRID_AKHIR_MENIT = 21 * 60
NAMA_HARI_PENDEK = ("Sen", "Sel", "Rab", "Kam", "Jum", "Sab", "Min")
_BULAN = perguru.BULAN_PENDEK
MENIT_PER_JAM = 60
TEKS_BELUM_DIISI = "belum diisi"
KELAS_LUAR = "kap-luar"
KELAS_BANYAK = "kap-banyak"
# Jumlah guru kosong per sel -> kelas warna, seperti mockup: 0 = koral, 1 = amber, 2 atau lebih = aksen penuh.
TINGKAT_KELAS = ((0, "kap-penuh"), (1, "kap-tipis"))
LEGENDA = (("kap-penuh", "0 guru"), ("kap-tipis", "1 guru"), (KELAS_BANYAK, "2 guru atau lebih"),
           (KELAS_LUAR, "Di luar jam layanan"))


def _e(nilai) -> str:
    return html.escape(str(nilai), quote=True)


def tgl_pendek(tanggal: date) -> str:
    return "%d %s" % (tanggal.day, _BULAN[tanggal.month - 1])


def tautan_pekan(senin: date, pilih=None, tampil=None) -> str:
    """Tautan GET pekan; `tampil` (mode Per guru, saring kelas) ikut dibawa agar navigasi tidak menghapusnya."""
    return perguru.tautan(senin, pilih, tampil)


def tautan_isi_jadwal(guru: str) -> str:
    """Tautan GET ke grid ketersediaan satu guru. Id guru hanya muncul di URL halaman admin."""
    return "%s?guru=%s" % (RUTE, guru)


def _kartu(isi: str, labelled_by=None, kelas: str = "admin-kartu") -> str:
    atribut = ' aria-labelledby="%s"' % labelled_by if labelled_by else ""
    return '<section class="%s"%s>%s</section>' % (kelas, atribut, isi)


def _nav(senin: date, kini: date, tampil=None) -> str:
    """Navigasi pekan di bawah kepala halaman, seperti mockup: pekan lalu, rentang pekan, pekan ini, pekan depan."""
    awal = kapasitas.senin_dari(kini)
    return ('<p class="kap-nav"><a class="admin-tautan" href="%s">‹ Pekan lalu</a><strong>%s</strong>'
            '<a class="admin-tautan" href="%s">Pekan ini</a><a class="admin-tautan" href="%s">Pekan depan ›</a></p>' % (
                _e(tautan_pekan(senin - timedelta(days=7), None, tampil)), _e(perguru.rentang_pekan(senin)),
                _e(tautan_pekan(awal, None, tampil)), _e(tautan_pekan(senin + timedelta(days=7), None, tampil))))


def kelas_sel(isi) -> str:
    """Kelas warna satu sel dari jumlah guru kosong; None (di luar jam layanan) = kap-luar."""
    if isi is None:
        return KELAS_LUAR
    jumlah = len(isi.kosong)
    return next((kelas for batas, kelas in TINGKAT_KELAS if jumlah <= batas), KELAS_BANYAK)


def legenda() -> str:
    butir = "".join('<span class="%s">%s</span>' % (kelas, _e(label)) for kelas, label in LEGENDA)
    return '<p class="admin-meta kap-legenda">%s</p>' % butir


# --- grid ketersediaan satu guru (P9) ----------------------------------------------------------

def sel_terpilih(blok) -> frozenset:
    """Sel (hari ISO, menit mulai) yang dicentang dari blok kanonik; satu blok 30 menit = satu sel."""
    return frozenset((hari, menit) for hari, mulai, selesai in (blok or ())
                     for menit in range(mulai, selesai, aturan.LANGKAH_MENIT))


def baris_grid(blok) -> tuple:
    """Menit mulai tiap baris grid: jendela layanan 08.00-21.00, diperluas bila blok tersimpan di luarnya."""
    sel = sel_terpilih(blok)
    awal = min([GRID_AWAL_MENIT] + [menit for _hari, menit in sel])
    akhir = max([GRID_AKHIR_MENIT] + [menit + aturan.LANGKAH_MENIT for _hari, menit in sel])
    return tuple(range(awal, akhir, aturan.LANGKAH_MENIT))


def _input_sel(hari: int, menit: int, terpilih, terkunci: bool, terisi=frozenset()) -> str:
    label = "%s %s" % (aturan.NAMA_HARI[hari - 1], aturan.label_menit(menit))
    if (hari, menit) in terisi:
        # Dipakai murid (P9-3): tampil gelap dan tak bisa diubah; nilainya tetap ikut terkirim agar tidak dianggap dihapus.
        return ('<td class="admin-grid-terisi"><label class="admin-grid-sel"><input type="checkbox" checked disabled '
                'aria-label="%s, terisi murid">%s</label></td>' % (
                    _e(label), '' if terkunci else '<input type="hidden" name="sel" value="%d-%d">' % (hari, menit)))
    centang = " checked" if (hari, menit) in terpilih else ""
    kunci = " disabled" if terkunci else ""
    return ('<td><label class="admin-grid-sel"><input type="checkbox" name="sel" value="%d-%d"%s%s '
            'aria-label="%s"></label></td>' % (hari, menit, centang, kunci, _e(label)))


def _label_jam(menit: int) -> str:
    """Jam penuh terlihat; setengah jam hanya untuk pembaca layar, karena grid 30 menit berlabel per jam."""
    label = _e(aturan.label_menit(menit))
    if menit % aturan.MENIT_PER_JAM:
        return '<span class="admin-sr">%s</span>' % label
    return label


def tabel_grid(blok, terkunci: bool = False, terisi=frozenset()) -> str:
    """Tabel hari x jam berisi checkbox per sel; tanpa JS tetap bisa dicentang lalu disimpan. `terisi` = sel yang sudah
    dipakai murid (terkunci per sel)."""
    terpilih = sel_terpilih(blok)
    kepala = "".join('<th scope="col">%s</th>' % _e(NAMA_HARI_PENDEK[i]) for i in range(7))
    baris = "".join(
        '<tr><th scope="row">%s</th>%s</tr>' % (
            _label_jam(menit),
            "".join(_input_sel(hari, menit, terpilih, terkunci, terisi) for hari in range(1, 8)))
        for menit in baris_grid(blok))
    return ('<div class="admin-tabel-wrap" tabindex="0" role="region" aria-label="Jadwal tetap per hari dan jam">'
            '<table class="admin-tabel admin-grid-ketersediaan" data-grid-ketersediaan '
            'aria-label="Jadwal tetap per hari dan jam"><thead><tr><th scope="col">Jam</th>%s</tr></thead>'
            '<tbody>%s</tbody></table></div>' % (kepala, baris))


def _opsi_guru(guru_pilih, daftar) -> str:
    """Pilihan guru; tanpa guru terpilih, "Pilih guru" (tak bisa dipilih) jadi pilihan awal."""
    ada_terpilih = any(guru == guru_pilih for guru, _nama in daftar)
    awal = "" if ada_terpilih else '<option value="" disabled selected>%s</option>' % _e(COPY_PILIH_GURU)
    return awal + "".join('<option value="%s"%s>%s</option>' % (
        _e(guru), " selected" if guru == guru_pilih else "", _e(nama)) for guru, nama in daftar)


def _pilih_guru(guru_pilih, daftar) -> str:
    """Pilih guru sebagai form GET ke `?guru=<id>`; kolom cari memfilter pilihan lewat skrip, tanpa JS tombol tetap bekerja."""
    if not daftar:
        return ""
    return ('<form method="get" action="%s" class="kap-pilih-guru-form kap-pilih-guru-utama" data-pilih-guru>'
            '<label for="%s">Guru</label>'
            '<input type="search" id="%s" placeholder="%s" aria-label="%s" aria-controls="%s" autocomplete="off">'
            '<select id="%s" name="guru">%s</select>'
            '<button type="submit" class="admin-tombol">%s</button>'
            '</form>') % (RUTE, ID_PILIH_GURU, ID_CARI_GURU, _e(COPY_CARI_GURU), _e(COPY_CARI_GURU), ID_PILIH_GURU,
                          ID_PILIH_GURU, _opsi_guru(guru_pilih, daftar), _e(COPY_TAMPILKAN))


# Kolom cari memfilter pilihan guru dan form dikirim saat pilihan berubah (skrip berhash CSP lewat `admin_kapasitas_http`).
# Tanpa skrip ini kolom cari hanya dekorasi dan tombol Tampilkan tetap bekerja.
SKRIP_PILIH_GURU = """(function(){
  var form = document.querySelector('form[data-pilih-guru]');
  if (!form) { return; }
  var cari = form.querySelector('input[type=search]');
  var pilih = form.querySelector('select[name=guru]');
  if (!cari || !pilih) { return; }
  var butir = Array.prototype.slice.call(pilih.options);
  cari.addEventListener('input', function(){
    var kunci = cari.value.trim().toLowerCase();
    var terpilih = pilih.value;
    while (pilih.firstChild) { pilih.removeChild(pilih.firstChild); }
    butir.forEach(function(o){
      if (!o.value || o.value === terpilih || o.textContent.toLowerCase().indexOf(kunci) !== -1) { pilih.appendChild(o); }
    });
    pilih.value = terpilih;
  });
  pilih.addEventListener('change', function(){
    if (form.requestSubmit) { form.requestSubmit(); } else { form.submit(); }
  });
})();"""


def _legenda_grid() -> str:
    return "".join('<span class="%s">%s</span>' % (kelas, _e(label)) for label, kelas in LEGENDA_GRID)


def _kartu_grid(view) -> str:
    grid = view.get("grid")
    if grid is None:
        tautan = '<a class="admin-tautan" href="/admin?section=guru">Buka Guru</a>'
        return admin_pola.kosong(COPY_KOSONG_GURU, COPY_KOSONG_GURU_LANGKAH, tautan)
    blok = aturan.urai_blok(grid["blok"]) if grid["blok"] else ()
    total = sum(selesai - mulai for _hari, mulai, selesai in blok)
    judul = "%s · %s" % (COPY_GRID_JUDUL, grid["nama"])
    kepala = ('<div class="admin-kartu-kepala"><h2 id="h-grid">%s</h2><span class="admin-meta">%s / minggu</span>'
              '</div>' % (_e(judul), _e(_jam(total) if blok else COPY_GRID_KOSONG)))
    tabel = tabel_grid(blok, terkunci=grid["token"] is None, terisi=grid.get("terisi", frozenset()))
    isi = '<p class="admin-meta">%s</p>' % _e(COPY_GRID_PETUNJUK)
    if grid["token"] is None:
        isi += tabel + '<p class="admin-ket">%s</p>' % _e(COPY_GRID_BACA)
    else:
        isi += ('<form method="post" action="%s/%s" class="admin-form-pendek">'
                '<input type="hidden" name="token" value="%s">'
                '<input type="hidden" name="aksi" value="tetapkan">'
                '<input type="hidden" name="bentuk" value="grid">'
                '<input type="hidden" name="kembali" value="kapasitas">'
                '<input type="hidden" name="sel" value="">%s'
                '<p class="admin-meta kap-legenda">%s</p>'
                '<button class="admin-tombol" type="submit">%s</button> '
                '<button class="admin-tombol admin-tombol-sekunder" type="reset">%s</button></form>' % (
                    _e(RUTE_TETAP), _e(grid["guru"]), _e(grid["token"]), tabel, _legenda_grid(), _e(COPY_GRID_SIMPAN),
                    _e(COPY_GRID_KEMBALIKAN)))
    return '<section class="admin-kartu kap-kartu" aria-labelledby="h-grid">%s%s</section>' % (kepala, isi)


def _sel(senin: date, hari: int, menit: int, isi, pilih, tampil=None) -> str:
    kelas = kelas_sel(isi)
    if isi is None:
        return '<td class="%s" aria-label="di luar jadwal">&middot;</td>' % kelas
    terpilih = " kap-pilih" if pilih == (hari, menit) else ""
    label = "%d guru kosong, %d terisi" % (len(isi.kosong), len(isi.terisi))
    return ('<td class="%s%s"><a href="%s" aria-label="%s">%d</a></td>'
            % (kelas, terpilih, _e(tautan_pekan(senin, (hari, menit), tampil)), _e(label), len(isi.kosong)))


def tabel_peta(senin: date, peta, pilih, tampil=None) -> str:
    waktu = sorted({m for (_h, m) in peta})
    if not waktu:
        return '<p class="admin-kosong">%s</p>' % _e(COPY_TANPA_JADWAL)
    kepala = "".join('<th scope="col">%s<br><small>%s</small></th>'
                     % (NAMA_HARI_PENDEK[i], _e(tgl_pendek(senin + timedelta(days=i)))) for i in range(7))
    baris = "".join(
        '<tr><th scope="row">%s</th>%s</tr>' % (
            aturan.label_menit(m), "".join(_sel(senin, h, m, peta.get((h, m)), pilih, tampil) for h in range(1, 8)))
        for m in waktu)
    return ('<div class="admin-tabel-wrap" tabindex="0" role="region" aria-label="Peta kapasitas pekan">'
            '<table class="admin-tabel kap-peta"><thead><tr><th scope="col">Jam</th>%s</tr></thead>'
            '<tbody>%s</tbody></table></div>' % (kepala, baris))


def _sorotan(kalimat) -> str:
    if not kalimat:
        return ""
    return '<p class="kap-sorotan" role="note">%s</p>' % _e(kalimat)


def _kartu_peta(view) -> str:
    senin = view["senin"]
    tampil = view.get("tampil") or perguru.Tampil()
    if tampil.guru:
        return perguru.kartu_per_guru(senin, view["pilih"], tampil, view["peta"], view["guru"],
                                      view.get("penghuni") or {}, _teks_terisi_per_guru(view["baris_guru"]),
                                      view.get("kelas") or {})
    judul = '<h2 id="h-peta">Peta kapasitas · %s</h2>' % _e(perguru.rentang_pekan(senin))
    return _kartu(
        perguru.kepala(judul, senin, view["pilih"], tampil)
        + '<p class="admin-meta">%s</p>%s%s%s%s%s' % (
            _e(COPY_PETUNJUK), perguru.chip_kelas(senin, view["pilih"], tampil),
            tabel_peta(senin, view["peta"], view["pilih"], tampil),
            detail_sel(senin, view["pilih"], view["peta"], view["guru"], view["kelas"], view["izin"]),
            legenda(), _sorotan(view.get("sorotan"))),
        labelled_by="h-peta", kelas="admin-kartu kap-kartu")


# --- detail sel: kotak di dalam kartu peta, seperti mockup ----------------------------------------------

def _nama_guru(guru_id: str, guru, kelas) -> str:
    nama = guru.get(guru_id, "Guru")
    rentang = kelas.get(guru_id)
    if rentang is None:
        return nama
    return "%s · Kelas %d–%d" % (nama, rentang[0], rentang[1])


def _daftar(butir) -> str:
    if not butir:
        return '<p class="admin-meta">%s</p>' % _e(COPY_TANPA_DAFTAR)
    return '<ul class="kap-daftar">%s</ul>' % "".join(
        '<li><span>%s</span><span class="kap-tanda">%s</span></li>' % (_e(teks), _e(label))
        for teks, label in butir)


def _judul_sel(senin: date, pilih) -> tuple:
    hari, menit = pilih
    tanggal = senin + timedelta(days=hari - 1)
    judul = "%s %s pukul %s WIB" % (aturan.NAMA_HARI[hari - 1], tgl_pendek(tanggal), aturan.label_menit(menit))
    return tanggal, judul


def detail_sel(senin: date, pilih, peta, guru, kelas, izin) -> str:
    """Detail sel di dalam kartu peta: tanpa sel terpilih = petunjuk; dengan sel = jumlah dan dua daftar (kosong, terisi)."""
    if pilih is None:
        return '<p class="admin-meta">%s</p>' % _e(COPY_DETAIL_KOSONG)
    tanggal, judul = _judul_sel(senin, pilih)
    isi = peta.get(pilih)
    if isi is None:
        return ('<div class="kap-detail"><strong>%s</strong><p class="admin-meta">%s</p></div>'
                % (_e(judul), _e(COPY_TANPA_GURU_SEL)))
    sesi = sum(1 for g in isi.terisi if (g, tanggal) not in izin)
    ringkasan = "%d guru kosong · %d sesi terisi" % (len(isi.kosong), sesi)
    kosong_butir = [(_nama_guru(g, guru, kelas), "Kosong") for g in isi.kosong]
    terisi_butir = [(_nama_guru(g, guru, kelas), "Izin" if (g, tanggal) in izin else "Sesi") for g in isi.terisi]
    return ('<div class="kap-detail"><strong>%s</strong><p class="admin-meta">%s</p>'
            '<h3 class="kap-judul-kecil">Masih kosong</h3>%s<h3 class="kap-judul-kecil">Sudah terisi</h3>%s</div>'
            % (_e(judul), _e(ringkasan), _daftar(kosong_butir), _daftar(terisi_butir)))


# --- daftar guru ----------------------------------------------------------------------------------

def _jam(menit: int) -> str:
    jam, sisa = divmod(int(menit), 60)
    return "%d jam" % jam if not sisa else "%d j %d m" % (jam, sisa)


def _lencana_guru(baris) -> str:
    lencana = []
    if baris.get("izin_tgl"):
        lencana.append("Izin %s" % baris["izin_tgl"])
    if baris.get("ajukan"):
        lencana.append("Ajukan ubah")
    return "".join('<span class="kap-tanda">%s</span> ' % _e(teks) for teks in lencana)


def _angka_jam(menit) -> str:
    return "%g" % (menit / MENIT_PER_JAM)


def _jam_terisi(baris) -> str:
    """Teks "N dari M jam" sepanjang pekan satu guru, atau "belum diisi". Satu rumus untuk Per guru dan lipatan."""
    if not baris["total"]:
        return TEKS_BELUM_DIISI
    return "%s dari %s jam" % (_angka_jam(baris["terisi"]), _angka_jam(baris["total"]))


def _teks_terisi_per_guru(baris_guru) -> dict:
    """{guru: teks jam} dari baris yang sama dengan lipatan, supaya kedua tempat selalu sama."""
    return {b["guru"]: _jam_terisi(b) for b in baris_guru}


def _ringkas_guru(baris, rentang) -> str:
    """Satu baris guru di lipatan, seperti mockup: nama, SD a–b, jam kosong dan terisi pekan ini."""
    kosong = max(0, baris["total"] - baris["terisi"])
    sd = ["SD %s" % perguru.rentang_teks(rentang[baris["guru"]])] if baris["guru"] in rentang else []
    sub = " · ".join(sd + ["%s jam kosong" % _angka_jam(kosong), "%s terisi" % _angka_jam(baris["terisi"])])
    ubah_kelas = ('<details class="kap-kelas"><summary>Kelas</summary>%s</details>' % baris["kelas_html"]
                  if baris.get("kelas_html") else "")
    return ('<li><span><strong>%s</strong> %s<small>%s</small></span>'
            '<div class="kap-aksi"><a class="admin-tautan kap-ubah" href="%s">Isi jadwal</a>%s</div></li>' % (
                _e(baris["nama"]), _lencana_guru(baris), _e(sub), _e(tautan_isi_jadwal(baris["guru"])), ubah_kelas))


def daftar_guru(baris_guru, rentang) -> str:
    isi = "".join(_ringkas_guru(b, rentang) for b in baris_guru) or ('<li class="admin-meta">%s</li>' % _e(COPY_KOSONG_GURU))
    return '<ul class="kap-daftar kap-guru-ringkas">%s</ul>' % isi


# --- perlu keputusan (usulan jadwal tetap tanpa kartu tawar pengganti) --------------------------------------------------------------------------

def tabel_blok(judul: str, kepala, baris: str, kosong: str) -> str:
    """Tabel tanpa kartu sendiri (dipakai di dalam kartu Perlu keputusan)."""
    th = "".join('<th scope="col">%s</th>' % _e(k) for k in kepala)
    isi = baris or '<tr><td colspan="%d" class="admin-kosong">%s</td></tr>' % (len(kepala), _e(kosong))
    return ('<div class="kap-blok"><h3 class="kap-judul-kecil">%s</h3>'
            '<div class="admin-tabel-wrap" tabindex="0" role="region" aria-label="%s">'
            '<table class="admin-tabel"><thead><tr>%s</tr></thead><tbody>%s</tbody></table></div></div>'
            % (_e(judul), _e(judul), th, isi))


def _ubah_butir(baris) -> str:
    """Satu usulan seperti mockup; judul dan sub sama dengan kartu Perlu keputusan (keputusan.judul_ubah dan sub_ubah)."""
    return ('<li><span><strong>%s</strong><small>%s</small></span>'
            '<div class="kap-aksi">%s<a class="admin-tautan" href="%s/%s">Tinjau</a></div></li>' % (
                _e(keputusan.judul_ubah(baris)), _e(keputusan.sub_ubah(baris)),
                keputusan.aksi_usulan(baris), RUTE_TETAP, _e(baris["guru"])))


def _bagian_ubah(ubah) -> str:
    if not ubah:
        return ""
    return ('<h3 class="kap-judul-kecil">Perubahan jadwal tetap</h3><ul class="kap-daftar">%s</ul>'
            % "".join(_ubah_butir(b) for b in ubah))


def kartu_pengajuan(izin_html: str, ubah, jumlah: int) -> str:
    """Satu kartu "Perlu keputusan": tabel izin, lalu satu baris per usulan jadwal tetap dengan Setujui/Tolak dan Tinjau."""
    if not izin_html and not ubah:
        return ""
    return _kartu('<div class="admin-kartu-kepala"><h2 id="h-pengajuan">Perlu keputusan</h2>'
                  '<span class="kap-tanda">%d</span></div>%s%s'
                  % (jumlah, izin_html, _bagian_ubah(ubah)), labelled_by="h-pengajuan")


def _ringkas_stat(stat) -> str:
    """Angka pekan ini sebagai satu baris keterangan kecil (pengganti empat kartu angka yang tak ada di mockup)."""
    rincian = stat.get("rincian")
    return ('<p class="admin-meta kap-ringkas">Guru berjadwal %s · Jam kosong %s · Sesi terisi %s · Perlu tindakan %s%s</p>'
            % (_e("%d/%d" % (stat["guru_berjadwal"], stat["guru_aktif"])), _e(stat["jam_kosong"]),
               _e(stat["sesi_terisi"]), _e(stat["perlu_tindakan"]), _e(" (%s)" % rincian if rincian else "")))


def _bagian_guru(baris_guru, stat, rentang) -> str:
    """Lipatan "Semua guru pekan ini (n)" seperti mockup: angka pekan satu baris, lalu satu baris per guru."""
    return ('<details class="kap-lipat"><summary>Semua guru pekan ini (%d)</summary>%s%s</details>'
            % (len(baris_guru), _ringkas_stat(stat), daftar_guru(baris_guru, rentang)))


def _susunan_peta(view, tampil) -> str:
    """Per jam: Jadwal tetap di kiri, peta (dengan detail sel) di kanan. Per guru: jadwal semua guru lebar penuh."""
    if tampil.guru:
        return _kartu_grid(view) + _kartu_peta(view)
    return ('<div class="admin-dua-kolom kap-dua-kolom">%s<div class="kap-kolom">%s</div></div>'
            % (_kartu_grid(view), _kartu_peta(view)))


def halaman(view) -> str:
    tampil = view.get("tampil") or perguru.Tampil()
    pengajuan = view.get("keputusan_html") or kartu_pengajuan(
        view.get("izin_html", ""), view.get("ubah", []), view.get("jumlah_tindakan", 0))
    return "".join((
        _nav(view["senin"], view["hari_ini"], tampil),
        pengajuan,
        view.get("cari_html", ""),
        _pilih_guru(view.get("guru_pilih"), view.get("daftar_guru") or ()),
        _susunan_peta(view, tampil),
        _bagian_guru(view["baris_guru"], view["stat"], view.get("kelas") or {}),
    ))


def halaman_tidak_siap() -> str:
    return '<section class="admin-kartu"><p class="admin-galat">%s</p></section>' % _e(COPY_TIDAK_SIAP)
