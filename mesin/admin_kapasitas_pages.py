"""Render admin peta kapasitas guru (`/admin/jadwal/kapasitas`, Fase 1 sisa mockup). Murni render: tanpa I/O.

View-model dari `admin_kapasitas_http`: `senin` (date), `stat` (dict angka), `peta` ({(hari ISO, menit): Sel}),
`pilih` ((hari, menit) atau None), `guru` ({id: nama}), `baris_guru` (list dict), `izin_html` (bagian izin
Fase 2, sudah di-escape oleh pembuatnya). Nama guru hanya dari peta guru aktif. Tanpa data anak. Sel = tautan GET.
"""
from __future__ import annotations

import html
from datetime import date, timedelta
from typing import Mapping, Optional, Sequence, Tuple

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
NAMA_HARI_PENDEK = ("Sen", "Sel", "Rab", "Kam", "Jum", "Sab", "Min")
_BULAN = ("Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des")


def _e(nilai) -> str:
    return html.escape(str(nilai), quote=True)


def tgl_pendek(tanggal: date) -> str:
    return "%d %s" % (tanggal.day, _BULAN[tanggal.month - 1])


def tautan_pekan(senin: date, pilih: Optional[Tuple[int, int]] = None) -> str:
    kueri = "minggu=" + senin.isoformat()
    if pilih is not None:
        kueri += "&sel=%d-%d" % pilih
    return "%s?%s" % (RUTE, kueri)


def _stat(judul: str, angka, ket: str) -> str:
    return ('<section class="admin-stat"><h2>%s</h2><div><strong>%s</strong><span>%s</span></div></section>'
            % (_e(judul), _e(angka), _e(ket)))


def _kartu_stat(stat: Mapping) -> str:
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


def _kelas_sel(isi: Optional["kapasitas.Sel"]) -> str:
    if isi is None:
        return "kap-luar"
    if not isi.kosong:
        return "kap-penuh"
    return "kap-tipis" if len(isi.kosong) == 1 else "kap-lega"


def _sel(senin: date, hari: int, menit: int, isi, pilih) -> str:
    kelas = _kelas_sel(isi)
    if isi is None:
        return '<td class="%s" aria-label="di luar jadwal">&middot;</td>' % kelas
    terpilih = " kap-pilih" if pilih == (hari, menit) else ""
    label = "%d guru kosong, %d terisi" % (len(isi.kosong), len(isi.terisi))
    return ('<td class="%s%s"><a href="%s" aria-label="%s">%d</a></td>'
            % (kelas, terpilih, _e(tautan_pekan(senin, (hari, menit))), _e(label), len(isi.kosong)))


def _tabel_peta(senin: date, peta: Mapping, pilih) -> str:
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
            '<tbody>%s</tbody></table></div>'
            '<p class="admin-meta kap-legenda"><span class="kap-lega">2+ kosong</span>'
            '<span class="kap-tipis">1 kosong</span><span class="kap-penuh">penuh</span></p>' % (kepala, baris))


def _detail(senin: date, pilih, peta: Mapping, guru: Mapping[str, str]) -> str:
    if pilih is None:
        return ""
    isi = peta.get(pilih)
    hari, menit = pilih
    tanggal = senin + timedelta(days=hari - 1)
    judul = "%s %s pukul %s WIB" % (aturan.NAMA_HARI[hari - 1], tgl_pendek(tanggal), aturan.label_menit(menit))
    if isi is None:
        return '<section class="admin-kartu"><h2>%s</h2><p class="admin-meta">Tidak ada guru berjadwal.</p></section>' \
            % _e(judul)

    def _daftar(ids) -> str:
        if not ids:
            return '<p class="admin-meta">Tidak ada.</p>'
        return "<ul>%s</ul>" % "".join("<li>%s</li>" % _e(guru.get(g, "Guru")) for g in ids)
    return ('<section class="admin-kartu"><h2>%s</h2><div class="admin-dua-kolom"><div><h3>Kosong</h3>%s</div>'
            '<div><h3>Terisi atau izin</h3>%s</div></div></section>'
            % (_e(judul), _daftar(isi.kosong), _daftar(isi.terisi)))


def _tabel_guru(baris_guru: Sequence[Mapping]) -> str:
    isi = "".join(
        '<tr><td><a class="admin-tautan" href="%s/%s">%s</a></td><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td>'
        '</tr>' % (
            RUTE_TETAP, _e(b["guru"]), _e(b["nama"]),
            _e(b["blok_teks"]), _e(_jam(b["total"])), _e(_jam(b["terisi"])),
            _e(_jam(max(0, b["total"] - b["terisi"]))), b.get("kelas_html", "")) for b in baris_guru)
    if not isi:
        isi = '<tr><td colspan="6" class="admin-kosong">Belum ada guru aktif.</td></tr>'
    return ('<section class="admin-kartu admin-kartu-tabel"><div class="admin-kartu-kepala"><h2>Guru pekan ini</h2>'
            '</div><div class="admin-tabel-wrap" tabindex="0" role="region" aria-label="Guru pekan ini">'
            '<table class="admin-tabel"><thead><tr><th scope="col">Guru</th><th scope="col">Jadwal tetap</th>'
            '<th scope="col">Jam tetap</th><th scope="col">Terisi</th><th scope="col">Kosong</th>'
            '<th scope="col">Kelas yang diajar</th></tr></thead>'
            '<tbody>%s</tbody></table></div></section>' % isi)


def _jam(menit: int) -> str:
    jam, sisa = divmod(int(menit), 60)
    return "%d jam" % jam if not sisa else "%d j %d m" % (jam, sisa)


def halaman(view: Mapping) -> str:
    senin = view["senin"]
    return ("%s%s<section class=\"admin-kartu\"><h2>Peta pekan</h2><p class=\"admin-meta\">%s</p>%s%s</section>%s%s"
            % (_kartu_stat(view["stat"]), view.get("izin_html", ""), _e(COPY_PETUNJUK), _nav(senin, view["hari_ini"]),
               _tabel_peta(senin, view["peta"], view["pilih"]),
               _detail(senin, view["pilih"], view["peta"], view["guru"]), _tabel_guru(view["baris_guru"])))


def halaman_tidak_siap() -> str:
    return '<section class="admin-kartu"><p class="admin-galat">%s</p></section>' % _e(COPY_TIDAK_SIAP)
