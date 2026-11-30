"""Render admin peta kapasitas guru (`/admin/jadwal/kapasitas`, sisa mockup + B1-B5). Murni render: tanpa I/O.

View-model dari `admin_kapasitas_http`: `senin` (date), `hari_ini` (date), `stat` (dict angka), `peta` ({(hari ISO, menit): Sel}),
`pilih` ((hari, menit) atau None), `guru` ({id: nama}), `kelas` ({id: (min, maks)}), `izin` (set (guru, date)),
`baris_guru` (list dict), `izin_html` (tabel izin, sudah di-escape pembuatnya), `ubah` (list dict dari
`admin_kapasitas_ringkas.ringkas_ubah`), `jumlah_tindakan` (int), `sorotan` (str atau None).
Nama guru hanya dari peta guru aktif. Tanpa data anak dan tanpa nomor WhatsApp. Sel = tautan GET.
"""
from __future__ import annotations

import html
from datetime import date, timedelta

import guru_jadwal_tetap_aturan as aturan
import kapasitas

RUTE = "/admin/jadwal/kapasitas"
RUTE_TETAP = "/admin/jadwal/tetap"
JUDUL = "Jadwal guru & kapasitas"
SUBJUDUL = "Peta jam kosong guru per pekan: jadwal tetap dikurangi sesi terisi dan izin. Baca-saja."
COPY_PETUNJUK = ("Angka di tiap sel = jumlah guru yang masih kosong untuk sesi 60 menit yang mulai di jam itu. "
                 "Klik sel untuk melihat siapa yang kosong dan siapa yang terisi.")
COPY_TANPA_JADWAL = ("Belum ada guru aktif dengan jadwal tetap. Isi jadwal tetap tiap guru dulu; tanpa itu semua jam "
                     "dianggap penuh.")
COPY_TIDAK_SIAP = "Data kapasitas belum bisa dibaca di server. Coba lagi beberapa saat."
COPY_DETAIL_KOSONG = "Pilih satu sel — lihat guru yang masih kosong dan sesi yang sudah terisi di jam itu."
COPY_TANPA_GURU_SEL = "Tidak ada guru berjadwal."
COPY_TANPA_DAFTAR = "Tidak ada."
COPY_DAMPAK_BELUM = "Sesi terdampak belum dihitung."
COPY_TANPA_DAMPAK = "Tanpa sesi terdampak."
NAMA_HARI_PENDEK = ("Sen", "Sel", "Rab", "Kam", "Jum", "Sab", "Min")
KEPALA_GURU = ("Guru", "Kelas diajar", "Jadwal tetap", "Terisi / minggu", "Kosong / minggu", "Jadwal")
_BULAN = ("Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des")
KELAS_LUAR = "kap-luar"
KELAS_BANYAK = "kap-banyak"
# (batas inklusif jumlah guru kosong, kelas): 0 penuh, 1 tipis, 2 lega, 3-4 cukup; lebih dari itu kap-banyak.
TINGKAT_KELAS = ((0, "kap-penuh"), (1, "kap-tipis"), (2, "kap-lega"), (4, "kap-cukup"))
LEGENDA = (("kap-penuh", "Tidak ada guru"), ("kap-tipis", "1 guru"), ("kap-lega", "2 guru"),
           ("kap-cukup", "3–4 guru"), (KELAS_BANYAK, "5+ guru"), (KELAS_LUAR, "Di luar jam layanan"))


def _e(nilai) -> str:
    return html.escape(str(nilai), quote=True)


def tgl_pendek(tanggal: date) -> str:
    return "%d %s" % (tanggal.day, _BULAN[tanggal.month - 1])


def tautan_pekan(senin: date, pilih=None) -> str:
    kueri = "minggu=" + senin.isoformat()
    if pilih is not None:
        kueri += "&sel=%d-%d" % pilih
    return "%s?%s" % (RUTE, kueri)


def _kartu(isi: str, labelled_by=None, kelas: str = "admin-kartu") -> str:
    atribut = ' aria-labelledby="%s"' % labelled_by if labelled_by else ""
    return '<section class="%s"%s>%s</section>' % (kelas, atribut, isi)


def _stat(judul: str, angka, ket: str) -> str:
    return ('<section class="admin-stat"><h2>%s</h2><div><strong>%s</strong><span>%s</span></div></section>'
            % (_e(judul), _e(angka), _e(ket)))


def _kartu_stat(stat) -> str:
    return ('<div class="admin-grid-stat">%s%s%s%s</div>' % (
        _stat("Guru berjadwal", "%d/%d" % (stat["guru_berjadwal"], stat["guru_aktif"]), "punya jadwal tetap"),
        _stat("Jam kosong", stat["jam_kosong"], "jam guru pekan ini"),
        _stat("Sesi terisi", stat["sesi_terisi"], "pertemuan pekan ini"),
        _stat("Perlu tindakan", stat["perlu_tindakan"], stat.get("rincian") or "usulan jadwal + izin guru")))


def _nav(senin: date, kini: date) -> str:
    awal = kapasitas.senin_dari(kini)
    return ('<p class="kap-nav"><a class="admin-tautan" href="%s">&larr; Pekan lalu</a>'
            '<strong>%s &ndash; %s</strong><a class="admin-tautan" href="%s">Pekan ini</a>'
            '<a class="admin-tautan" href="%s">Pekan depan &rarr;</a></p>' % (
                _e(tautan_pekan(senin - timedelta(days=7))), _e(tgl_pendek(senin)),
                _e(tgl_pendek(senin + timedelta(days=6))), _e(tautan_pekan(awal)),
                _e(tautan_pekan(senin + timedelta(days=7)))))


def kelas_sel(isi) -> str:
    """Kelas warna satu sel dari jumlah guru kosong; None (di luar jam layanan) = kap-luar."""
    if isi is None:
        return KELAS_LUAR
    jumlah = len(isi.kosong)
    return next((kelas for batas, kelas in TINGKAT_KELAS if jumlah <= batas), KELAS_BANYAK)


def legenda() -> str:
    butir = "".join('<span class="%s">%s</span>' % (kelas, _e(label)) for kelas, label in LEGENDA)
    return '<p class="admin-meta kap-legenda">%s</p>' % butir


def _sel(senin: date, hari: int, menit: int, isi, pilih) -> str:
    kelas = kelas_sel(isi)
    if isi is None:
        return '<td class="%s" aria-label="di luar jadwal">&middot;</td>' % kelas
    terpilih = " kap-pilih" if pilih == (hari, menit) else ""
    label = "%d guru kosong, %d terisi" % (len(isi.kosong), len(isi.terisi))
    return ('<td class="%s%s"><a href="%s" aria-label="%s">%d</a></td>'
            % (kelas, terpilih, _e(tautan_pekan(senin, (hari, menit))), _e(label), len(isi.kosong)))


def tabel_peta(senin: date, peta, pilih) -> str:
    waktu = sorted({m for (_h, m) in peta})
    if not waktu:
        return '<p class="admin-kosong">%s</p>' % _e(COPY_TANPA_JADWAL)
    kepala = "".join('<th scope="col">%s<br><small>%s</small></th>'
                     % (NAMA_HARI_PENDEK[i], _e(tgl_pendek(senin + timedelta(days=i)))) for i in range(7))
    baris = "".join(
        '<tr><th scope="row">%s</th>%s</tr>' % (
            aturan.label_menit(m), "".join(_sel(senin, h, m, peta.get((h, m)), pilih) for h in range(1, 8)))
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
    return _kartu(
        '<h2 id="h-peta">Peta kapasitas</h2><p class="admin-meta">%s</p>%s%s%s%s' % (
            _e(COPY_PETUNJUK), _nav(senin, view["hari_ini"]), tabel_peta(senin, view["peta"], view["pilih"]),
            legenda(), _sorotan(view.get("sorotan"))),
        labelled_by="h-peta")


# --- kartu detail sel (selalu tampil) -------------------------------------------------------------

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


def kartu_detail(senin: date, pilih, peta, guru, kelas, izin) -> str:
    """Kartu detail sel: tanpa sel terpilih = petunjuk; dengan sel = jumlah dan dua daftar (kosong, sudah terisi)."""
    if pilih is None:
        return _kartu('<h2>Detail sel</h2><p class="admin-meta">%s</p>' % _e(COPY_DETAIL_KOSONG))
    tanggal, judul = _judul_sel(senin, pilih)
    isi = peta.get(pilih)
    if isi is None:
        return _kartu('<h2>%s</h2><p class="admin-meta">%s</p>' % (_e(judul), _e(COPY_TANPA_GURU_SEL)))
    sesi = sum(1 for g in isi.terisi if (g, tanggal) not in izin)
    ringkasan = "%d guru kosong · %d sesi terisi" % (len(isi.kosong), sesi)
    kosong_butir = [(_nama_guru(g, guru, kelas), "Kosong") for g in isi.kosong]
    terisi_butir = [(_nama_guru(g, guru, kelas), "Izin" if (g, tanggal) in izin else "Sesi") for g in isi.terisi]
    return _kartu(
        '<h2>%s</h2><p class="admin-meta">%s</p><h3 class="kap-judul-kecil">Masih kosong</h3>%s'
        '<h3 class="kap-judul-kecil">Sudah terisi</h3>%s' % (
            _e(judul), _e(ringkasan), _daftar(kosong_butir), _daftar(terisi_butir)))


# --- daftar guru ----------------------------------------------------------------------------------

def _jam(menit: int) -> str:
    jam, sisa = divmod(int(menit), 60)
    return "%d jam" % jam if not sisa else "%d j %d m" % (jam, sisa)


def _nama_kolom(baris) -> str:
    lencana = []
    if baris.get("izin_tgl"):
        lencana.append("Izin %s" % baris["izin_tgl"])
    if baris.get("ajukan"):
        lencana.append("Ajukan ubah")
    tanda = "".join('<span class="kap-tanda">%s</span> ' % _e(teks) for teks in lencana)
    return '<strong>%s</strong><div>%s</div>' % (_e(baris["nama"]), tanda)


def _terisi_kolom(baris) -> str:
    total, terisi = baris["total"], baris["terisi"]
    if not total:
        return "—"
    return ('<span class="kap-beban"><meter class="kap-meter" min="0" max="%d" value="%d"></meter>%s</span>'
            % (total, terisi, _e(_jam(terisi))))


def _baris_guru_html(baris) -> str:
    return "<tr><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>" % (
        _nama_kolom(baris), baris.get("kelas_html", ""), _e(baris["blok_teks"]), _terisi_kolom(baris),
        _e(_jam(max(0, baris["total"] - baris["terisi"]))),
        '<a class="admin-tautan kap-ubah" href="%s/%s">Ubah jadwal</a>' % (RUTE_TETAP, _e(baris["guru"])))


def tabel_guru(baris_guru) -> str:
    isi = "".join(_baris_guru_html(b) for b in baris_guru) or (
        '<tr><td colspan="6" class="admin-kosong">Belum ada guru aktif.</td></tr>')
    kepala = "".join('<th scope="col">%s</th>' % _e(k) for k in KEPALA_GURU)
    return _kartu(
        '<div class="admin-kartu-kepala"><h2 id="h-guru">Guru pekan ini</h2></div>'
        '<div class="admin-tabel-wrap" tabindex="0" role="region" aria-label="Guru pekan ini">'
        '<table class="admin-tabel"><thead><tr>%s</tr></thead><tbody>%s</tbody></table></div>' % (kepala, isi),
        labelled_by="h-guru", kelas="admin-kartu admin-kartu-tabel")


# --- pengajuan dari guru --------------------------------------------------------------------------

def tabel_blok(judul: str, kepala, baris: str, kosong: str) -> str:
    """Tabel tanpa kartu sendiri (dipakai di dalam kartu Pengajuan dari guru)."""
    th = "".join('<th scope="col">%s</th>' % _e(k) for k in kepala)
    isi = baris or '<tr><td colspan="%d" class="admin-kosong">%s</td></tr>' % (len(kepala), _e(kosong))
    return ('<div class="kap-blok"><h3 class="kap-judul-kecil">%s</h3>'
            '<div class="admin-tabel-wrap" tabindex="0" role="region" aria-label="%s">'
            '<table class="admin-tabel"><thead><tr>%s</tr></thead><tbody>%s</tbody></table></div></div>'
            % (_e(judul), _e(judul), th, isi))


def _dampak_teks(dampak) -> str:
    if dampak is None:
        return COPY_DAMPAK_BELUM
    return dampak or COPY_TANPA_DAMPAK


def _ubah_butir(baris) -> str:
    chip = '<span class="kap-tanda">Mulai %s</span>' % _e(baris["mulai"]) if baris.get("mulai") else ""
    return ('<li><span><strong>%s · ubah jadwal tetap</strong> %s<small>%s · %s</small></span>'
            '<a class="admin-tautan" href="%s/%s">Tinjau</a></li>' % (
                _e(baris["nama"]), chip, _e(baris["selisih"]), _e(_dampak_teks(baris.get("dampak"))),
                RUTE_TETAP, _e(baris["guru"])))


def _bagian_ubah(ubah) -> str:
    if not ubah:
        return ""
    return ('<h3 class="kap-judul-kecil">Perubahan jadwal tetap</h3><ul class="kap-daftar">%s</ul>'
            % "".join(_ubah_butir(b) for b in ubah))


def kartu_pengajuan(izin_html: str, ubah, jumlah: int) -> str:
    """Satu kartu "Pengajuan dari guru": tabel izin, lalu satu baris per usulan jadwal tetap dengan tautan Tinjau."""
    if not izin_html and not ubah:
        return ""
    return _kartu('<h2 id="h-pengajuan">Pengajuan dari guru <span class="kap-tanda">%d</span></h2>%s%s'
                  % (jumlah, izin_html, _bagian_ubah(ubah)), labelled_by="h-pengajuan")


def halaman(view) -> str:
    detail = kartu_detail(view["senin"], view["pilih"], view["peta"], view["guru"], view["kelas"], view["izin"])
    pengajuan = kartu_pengajuan(view.get("izin_html", ""), view.get("ubah", []), view.get("jumlah_tindakan", 0))
    return ('%s<div class="admin-dua-kolom admin-kolom-2-1">%s%s</div>%s%s' % (
        _kartu_stat(view["stat"]), _kartu_peta(view), detail, pengajuan, tabel_guru(view["baris_guru"])))


def halaman_tidak_siap() -> str:
    return '<section class="admin-kartu"><p class="admin-galat">%s</p></section>' % _e(COPY_TIDAK_SIAP)
