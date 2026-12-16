"""Renderer HTML murni halaman admin "Lembaga les" (tanpa JS, tanpa data anak).

Setiap aksi tulis membawa token CSRF, tinjauan bertanda tangan per aksi, dan kolom sandi
admin (`reauth`), mengikuti Keputusan Pemilik 20 Nov #1. Satu kartu = satu lembaga:
koordinator, anggota (Lepas per baris di balik `<details>`), form tambah guru, lalu
riwayat aksi (20 terakhir), lalu zona bahaya Bubarkan di kotak merah terpisah. Hanya jumlah anak yang ditampilkan;
tidak ada nama anak di halaman ini.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Mapping, Optional, Sequence, Tuple

import admin_labels as L
import admin_pola
from admin_komponen import e, lipat_aksi

BATAS_NAMA = 80
AKSI_BUAT = "lembaga_buat"
AKSI_TAMBAH = "lembaga_tambah"
AKSI_LEPAS = "lembaga_lepas"
AKSI_BUBARKAN = "lembaga_bubarkan"
AKSI_GANTI_KOORDINATOR = "lembaga_koordinator_ganti"
RUTE = "/admin/lembaga"
RUTE_BUAT_BARU = "/admin/lembaga?baru=1"
RUTE_GANTI_KOORDINATOR = "/admin/lembaga/koordinator"
ID_FORM_BUAT = "buat-lembaga"
NAMA_GURU_TIDAK_DIKENAL = "Guru tidak dikenal"
NAMA_ADMIN_TIDAK_DIKENAL = "Admin tidak dikenal"
AKSI_RIWAYAT = {
    "buat": "Buat lembaga",
    "tambah": "Tambah anggota",
    "lepas": "Lepas anggota",
    "bubarkan": "Bubarkan lembaga",
    "koordinator_ganti": "Ganti koordinator",
}
KUNCI_TINJAU_KOORDINATOR = "tinjau_koordinator"
COPY_NAMA_TIDAK_COCOK = "Nama lembaga yang diketik tidak cocok. Tidak ada yang dibubarkan."
COPY_CATATAN = (
    "Pemilik les melihat ringkasan agregat dan boleh memindahkan anak antar guru lembaganya, tanpa "
    "akses ke isi belajar anak. Satu guru hanya boleh masuk satu lembaga; akun admin tidak bisa "
    "menjadi pemilik atau anggota. Setiap perubahan meminta sandi admin."
)
COPY_KOSONG = (
    "Buat lembaga supaya guru bisa dikelompokkan dan anak pendaftar punya koordinator."
)


KUNCI_DILEPAS = "dilepas"
COPY_DILEPAS = "%s sudah dilepas dari lembaga."
COPY_DILEPAS_HAPUS = ('Loginnya belum dihapus. Untuk menghapusnya, buka akun guru ini lalu pilih '
                      '"Tinjau penghapusan login" di Zona bahaya.')
LABEL_BUKA_AKUN = "Buka akun %s"


@dataclass(frozen=True)
class GuruDilepas:
    """Guru yang baru dilepas (dari `?dilepas=`): nama, alamat detail akunnya, dan apakah akunnya nonaktif."""
    nama: str
    alamat: str
    nonaktif: bool = False


def banner_dilepas(guru: Optional[GuruDilepas]) -> str:
    """Banner sesudah Lepas: hapus login ada di halaman akun guru, bukan di Lembaga (temuan uji 16 Des 2026).

    Akun nonaktif tidak punya tombol hapus login, jadi petunjuk hapus hanya untuk akun aktif.
    """
    if guru is None:
        return ""
    petunjuk = "" if guru.nonaktif else " " + COPY_DILEPAS_HAPUS
    return ('<p class="admin-pesan" role="status">%s <a class="admin-tautan" href="%s">%s</a></p>'
            % (e(COPY_DILEPAS % guru.nama + petunjuk), e(guru.alamat), e(LABEL_BUKA_AKUN % guru.nama)))


def teks_konfirmasi_lepas(guru: str, jumlah_anak: int) -> str:
    """Teks `confirm()` lepas anggota; menyebut bahwa anaknya tetap milik guru itu."""
    if jumlah_anak <= 0:
        return "Lepas %s dari lembaga?" % guru
    return "Lepas %s dari lembaga? %d anak tetap milik %s; pemilik les tidak bisa lagi memindahkannya." % (
        guru, jumlah_anak, guru)


@dataclass(frozen=True)
class TokenLembaga:
    """Token CSRF dan tinjauan bertanda tangan yang sudah dibuat lapisan HTTP."""
    csrf: str
    buat: str
    tambah: Mapping[int, str] = field(default_factory=dict)
    lepas: Mapping[Tuple[int, str], str] = field(default_factory=dict)
    anak_guru: Mapping[str, int] = field(default_factory=dict)
    bubarkan: Mapping[int, str] = field(default_factory=dict)


def _pilihan(nama_guru: Sequence[str]) -> str:
    return "".join('<option value="%s">%s</option>' % (e(n), e(n)) for n in nama_guru)


def _tersembunyi(csrf: str, tinjauan: str, lembaga_id: Optional[int] = None) -> str:
    isi = ('<input type="hidden" name="csrf" value="%s">'
           '<input type="hidden" name="tinjauan" value="%s">') % (e(csrf), e(tinjauan))
    if lembaga_id is not None:
        isi += '<input type="hidden" name="lembaga_id" value="%d">' % int(lembaga_id)
    return isi


def _kolom_sandi() -> str:
    return ('<label>Sandi admin<input type="password" name="reauth" required '
            'autocomplete="current-password"></label>')


def _form_buat(token: Optional[TokenLembaga], calon: Sequence[str], buka: bool = False) -> str:
    """Form buat selalu ada di markup (token tetap terbaca); tersembunyi sampai `?baru=1` dari tombol kepala."""
    if token is None:
        return ""
    sembunyi = "" if buka else " hidden"
    if not calon:
        return ('<section class="admin-kartu admin-lembaga-buat" id="%s"%s><h2>Buat lembaga</h2>'
                '<p class="admin-meta">Belum ada akun guru yang bebas untuk dijadikan pemilik.</p></section>'
                % (ID_FORM_BUAT, sembunyi))
    return (
        '<section class="admin-kartu admin-lembaga-buat" id="%s"%s><h2>Buat lembaga</h2>'
        '<form class="admin-lembaga-baris-form" method="post" action="%s/buat">%s'
        '<label>Nama lembaga<input name="nama" maxlength="%d" required></label>'
        '<label>Koordinator (guru)<select name="pemilik" required>%s</select></label>%s'
        '<button class="admin-tombol" type="submit">Buat lembaga</button></form></section>'
    ) % (
        ID_FORM_BUAT, sembunyi, RUTE, _tersembunyi(token.csrf, token.buat), BATAS_NAMA,
        _pilihan(calon), _kolom_sandi(),
    )


def _form_lepas(token: TokenLembaga, lembaga_id: int, guru: str) -> str:
    tinjauan = token.lepas.get((lembaga_id, guru))
    if tinjauan is None:
        return ""
    return (
        '<form class="admin-form-cari admin-lembaga-lepas" method="post" action="%s/lepas" '
        'data-konfirmasi="%s">%s<input type="hidden" name="guru" value="%s">'
        '<p class="admin-meta">%s</p>%s'
        '<button class="admin-tombol admin-tombol-sekunder" type="submit">Lepas dari lembaga</button></form>'
    ) % (
        RUTE,
        e(teks_konfirmasi_lepas(guru, token.anak_guru.get(guru, 0))),
        _tersembunyi(token.csrf, tinjauan, lembaga_id), e(guru),
        e(COPY_LEPAS_BARIS), _kolom_sandi(),
    )


COPY_LEPAS_BARIS = (
    "Anak yang dipegang guru ini tetap miliknya; ia tidak lagi muncul di penempatan lembaga ini."
)


def _tanggal_sejak(dibuat: Optional[str]) -> str:
    """'2026-11-20 10:05:00' (WIB naif) -> '20 Nov 2026'; nilai tak terbaca = kosong."""
    try:
        tanggal = datetime.strptime((dibuat or "")[:10], "%Y-%m-%d")
    except ValueError:
        return ""
    return "%d %s %d" % (tanggal.day, L.BULAN[tanggal.month - 1], tanggal.year)


def _sejak_teks(sejak: Optional[Mapping[str, str]], guru: str) -> str:
    tanggal = _tanggal_sejak((sejak or {}).get(guru))
    return '<span class="admin-meta">sejak %s</span>' % e(tanggal) if tanggal else ""


def _baris_anggota(token: TokenLembaga, lembaga_id: int, guru: str,
                   sejak: Optional[Mapping[str, str]] = None) -> str:
    form = _form_lepas(token, lembaga_id, guru)
    aksi = lipat_aksi("Lepas…", "admin-tombol admin-tombol-sekunder admin-tombol-kecil", form) if form else ""
    return (
        '<div class="admin-pihak"><span class="admin-pihak-peran">Anggota</span>'
        '<div class="admin-pihak-isi"><strong>%s</strong>%s</div>%s</div>' % (e(guru), _sejak_teks(sejak, guru), aksi)
    )


def _bagian_anggota(token: TokenLembaga, lembaga_id: int, anggota: Tuple[str, ...],
                    sejak: Optional[Mapping[str, str]] = None) -> str:
    isi = "".join(_baris_anggota(token, lembaga_id, g, sejak) for g in anggota) or (
        '<p class="admin-meta">Belum ada anggota.</p>')
    return '<div class="admin-bagian admin-lembaga-bagian">%s</div>' % isi


# Tombol "Tambah guru" hanya mengikat akun guru yang sudah ada; akun barunya dibuat lewat alur Buat akun guru (butir QA #5).
_TAUTAN_BUAT_GURU = '<a class="admin-tombol admin-tombol-sekunder admin-tombol-kecil" href="/admin/tinjau?aksi=account_teacher_create&amp;dari=lembaga">Buat akun guru baru</a>'


# Pilihan kosong lebih dulu: guru yang baru dilepas tidak boleh terpilih otomatis lalu ikut "Tambah" (temuan uji 16 Des 2026).
OPSI_PILIH_GURU = '<option value="" selected>Pilih guru…</option>'


def _form_tambah(token: TokenLembaga, lembaga_id: int, calon: Sequence[str]) -> str:
    tinjauan = token.tambah.get(lembaga_id)
    if tinjauan is None:
        return ""
    if not calon:
        return ('<div class="admin-bagian admin-lembaga-bagian"><p class="admin-meta">Semua guru sudah terikat '
                'pada lembaga. %s</p></div>' % _TAUTAN_BUAT_GURU)
    return (
        '<div class="admin-bagian admin-lembaga-bagian">'
        '<form class="admin-lembaga-baris-form" method="post" action="%s/anggota">%s'
        '<label>Tambah guru yang belum bergabung<select name="guru" required>%s%s</select></label>%s'
        '%s<button class="admin-tombol" type="submit">Tambah</button></form></div>'
    ) % (RUTE, _tersembunyi(token.csrf, tinjauan, lembaga_id), OPSI_PILIH_GURU, _pilihan(calon), _kolom_sandi(),
         _TAUTAN_BUAT_GURU)


def _form_bubarkan(token: TokenLembaga, lembaga_id: int, nama: str) -> str:
    tinjauan = token.bubarkan.get(lembaga_id)
    if tinjauan is None:
        return ""
    return (
        '<form class="admin-lembaga-baris-form" method="post" action="%s/bubarkan" '
        'data-konfirmasi="%s">%s'
        '<p class="admin-meta">Keanggotaan dihapus; anak tetap milik gurunya. Ketik nama lembaga untuk memastikan.</p>'
        '<input name="konfirmasi_nama" aria-label="Ketik nama lembaga" placeholder="%s" autocomplete="off" required>%s'
        '<button class="admin-tombol admin-bahaya" type="submit">Bubarkan…</button></form>'
    ) % (
        RUTE,
        e("Bubarkan lembaga %s? Keanggotaan dihapus; anak tetap milik gurunya masing-masing "
          "dan jejak pemindahan tetap tersimpan." % nama),
        _tersembunyi(token.csrf, tinjauan, lembaga_id), e(nama), _kolom_sandi(),
    )


def _zona_bahaya(token: Optional[TokenLembaga], baris) -> str:
    """Kotak merah terpisah per lembaga (pola layar 50); pola ketik nama dipertahankan."""
    if token is None:
        return ""
    form = _form_bubarkan(token, int(baris["id"]), baris["nama"])
    if not form:
        return ""
    return admin_pola.zona_bahaya("Bubarkan %s" % baris["nama"], form)


def _form_pilih_koordinator(lembaga_id: int, anggota: Sequence[str]) -> str:
    """Pilih anggota, lalu GET halaman tinjau; bukan form tulis (tanpa CSRF/sandi)."""
    if not anggota:
        return ''
    return (
        '<details class="admin-aksi-ubah"><summary class="admin-tombol admin-tombol-sekunder '
        'admin-tombol-kecil">Ganti koordinator…</summary>'
        '<form class="admin-form-cari" method="get" action="%s">'
        '<input type="hidden" name="%s" value="1">'
        '<input type="hidden" name="lembaga_id" value="%d">'
        '<label>Anggota yang menjadi koordinator<select name="calon" required>%s</select></label>'
        '<button class="admin-tombol admin-tombol-sekunder" type="submit">Tinjau</button>'
        '</form></details>'
    ) % (RUTE, KUNCI_TINJAU_KOORDINATOR, lembaga_id, _pilihan(anggota))


def _koordinator(baris, lembaga_id: int, anggota: Sequence[str]) -> str:
    return (
        '<div class="admin-pihak"><span class="admin-pihak-peran">Koordinator</span>'
        '<div class="admin-pihak-isi"><strong>%s</strong>'
        '<span class="admin-meta">melihat ringkasan lembaga, boleh memindahkan '
        'anak antar guru</span>%s</div></div>' % (
            e(baris["pemilik"]), _form_pilih_koordinator(lembaga_id, anggota))
    )


def teks_konfirmasi_koordinator(nama: str, jumlah_anak: int) -> str:
    return (
        "Ganti koordinator menjadi %s? %d anak akan ikut pindah, dan koordinator lama tetap menjadi "
        "anggota lembaga." % (nama, jumlah_anak)
    )


def halaman_tinjau_koordinator(baris, calon: str, jumlah_anak: int, csrf: str, tinjauan: str) -> str:
    """Tinjauan tertutup: sebut jumlah anak (tanpa nama), minta sandi dan konfirmasi."""
    lembaga_id = int(baris["id"])
    isi = (
        '<section class="admin-kartu admin-catatan"><p class="admin-meta">'
        'Koordinator saat ini: <strong>%s</strong>. Koordinator baru: <strong>%s</strong>. '
        '<strong>%d anak</strong> akan ikut pindah ke koordinator baru; koordinator lama tetap menjadi '
        'anggota lembaga. Nama anak tidak ditampilkan di halaman ini.</p></section>'
        '<form class="admin-form-pendek" method="post" action="%s" '
        'data-konfirmasi="%s">%s'
        '<input type="hidden" name="lembaga_id" value="%d">'
        '<input type="hidden" name="guru_baru" value="%s">%s'
        '<button class="admin-tombol admin-bahaya" type="submit">Ganti koordinator</button></form>'
    ) % (
        e(baris["pemilik"]), e(calon), jumlah_anak, RUTE_GANTI_KOORDINATOR,
        e(teks_konfirmasi_koordinator(calon, jumlah_anak)),
        _tersembunyi(csrf, tinjauan), lembaga_id, e(calon), _kolom_sandi(),
    )
    return admin_pola.jejak((("Lembaga les", RUTE), ("Ganti koordinator", None))) + admin_pola.zona_bahaya(
        "Ganti koordinator", isi)


def _meta_guru(jumlah_guru: int, jumlah_anak: Optional[int]) -> str:
    teks = "%d guru" % jumlah_guru
    if jumlah_anak is not None:
        teks += " · %d anak" % jumlah_anak
    return teks


@dataclass(frozen=True)
class BarisRiwayat:
    """Satu baris Riwayat aksi; nama guru dan admin sudah diisi pemanggil. Tanpa data anak."""
    waktu: str
    aksi: str
    guru: str
    jumlah_anak: int
    oleh: str


def _riwayat(baris: Sequence[BarisRiwayat]) -> str:
    """Bagian "Riwayat aksi" di kartu lembaga (20 terakhir dari jurnal); tanpa JavaScript."""
    if not baris:
        isi = '<p class="admin-meta">Belum ada aksi tercatat.</p>'
    else:
        isi = ('<table class="admin-tabel"><thead><tr><th>Waktu</th><th>Aksi</th><th>Guru</th>'
               '<th>Jumlah anak</th><th>Oleh</th></tr></thead><tbody>%s</tbody></table>') % "".join(
            "<tr><td>%s</td><td>%s</td><td>%s</td><td>%d</td><td>%s</td></tr>" % (
                e(admin_pola.tanggal_wib(b.waktu)), e(AKSI_RIWAYAT.get(b.aksi, b.aksi)),
                e(b.guru), b.jumlah_anak, e(b.oleh))
            for b in baris)
    return ('<div class="admin-bagian admin-lembaga-bagian"><details class="admin-lembaga-riwayat">'
            '<summary>Riwayat aksi</summary>%s</details></div>') % isi


def _kartu(baris, anggota: Tuple[str, ...], token: Optional[TokenLembaga], calon: Sequence[str],
           jumlah_anak: Optional[int], riwayat: Sequence[BarisRiwayat] = (),
           sejak: Optional[Mapping[str, str]] = None) -> str:
    lembaga_id = int(baris["id"])
    kelola = _bagian_anggota(token, lembaga_id, anggota, sejak) if token is not None else (
        '<div class="admin-bagian admin-lembaga-bagian">%s</div>' % _baris_anggota_baca(anggota, sejak))
    return (
        '<section class="admin-kartu admin-lembaga"><div class="admin-kartu-kepala"><h2>%s</h2>'
        '<span class="admin-meta">%s</span></div>'
        '<div class="admin-bagian admin-lembaga-bagian">%s</div>'
        '%s%s%s</section>'
    ) % (
        e(baris["nama"]), e(_meta_guru(1 + len(anggota), jumlah_anak)),
        _koordinator(baris, lembaga_id, anggota), kelola,
        _form_tambah(token, lembaga_id, calon) if token is not None else "", _riwayat(riwayat),
    )


def _baris_anggota_baca(anggota: Tuple[str, ...], sejak: Optional[Mapping[str, str]] = None) -> str:
    if not anggota:
        return '<p class="admin-meta">Belum ada anggota.</p>'
    return "".join(
        '<div class="admin-pihak"><span class="admin-pihak-peran">Anggota</span>'
        '<div class="admin-pihak-isi"><strong>%s</strong>%s</div></div>' % (e(g), _sejak_teks(sejak, g))
        for g in anggota
    )


def halaman(lembaga: Sequence[tuple], calon: Sequence[str], token: Optional[TokenLembaga],
            *, buka_buat: bool = False, anak_lembaga: Optional[Mapping[int, int]] = None,
            riwayat: Optional[Mapping[int, Sequence[BarisRiwayat]]] = None,
            sejak: Optional[Mapping[str, str]] = None, dilepas: Optional[GuruDilepas] = None) -> str:
    """``lembaga`` = [(baris, anggota)], ``calon`` = guru yang belum terikat.

    ``token`` None (sesi bukan cookie) = halaman hanya-baca tanpa form tulis.
    ``anak_lembaga`` = jumlah anak per id lembaga (None = jumlah tidak ditampilkan).
    riwayat = Riwayat aksi per id lembaga (None = kosong).
    ``dilepas`` = guru yang baru dilepas (banner menuju akunnya), None = tanpa banner.
    """
    def jumlah(baris) -> Optional[int]:
        return None if anak_lembaga is None else anak_lembaga.get(int(baris["id"]))

    if lembaga:
        isi = "".join(
            _kartu(b, a, token, calon, jumlah(b), (riwayat or {}).get(int(b["id"]), ()), sejak)
            + _zona_bahaya(token, b) for b, a in lembaga)
    else:
        isi = admin_pola.kosong("Belum ada lembaga", COPY_KOSONG, aksi_kepala(token))
    catatan = '<p class="admin-meta admin-catatan-garis">%s</p>' % e(COPY_CATATAN)
    return banner_dilepas(dilepas) + _form_buat(token, calon, buka_buat) + isi + catatan


COPY_GALAT_JUDUL = "Lembaga tidak bisa dimuat"
COPY_GALAT_KALIMAT = "Coba lagi sebentar lagi."


def halaman_galat() -> str:
    """Kartu galat saat daftar lembaga gagal dibaca (mockup galatKartu): bukan daftar kosong."""
    return admin_pola.galat_kartu(COPY_GALAT_JUDUL, COPY_GALAT_KALIMAT)


def aksi_kepala(token: Optional[TokenLembaga]) -> str:
    """Tautan "+ Buat lembaga" untuk kepala halaman; membuka form buat yang tadinya tersembunyi (atribut hidden) lewat `?baru=1`."""
    if token is None:
        return ""
    return '<a class="admin-tombol" href="%s">+ Buat lembaga</a>' % RUTE_BUAT_BARU
