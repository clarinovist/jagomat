"""Renderer HTML murni halaman admin "Profil guru publik" (tanpa DB, tanpa data anak).

Halaman ini bagian dari grup Konten: isi halaman publik, bukan akun guru. Daftar profil
dulu, form "+ Tambah profil" tersembunyi (atribut hidden) sampai `?baru=1` tanpa
JavaScript), dan hapus profil di zona bahaya terpisah. Setiap aksi tulis tetap meminta
sandi admin.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Mapping, Optional, Sequence

import admin_pola
from admin_komponen import e, lipat_aksi
import profil_guru_settings as pg

PESAN_BELUM_SIAP = "Penyimpanan profil guru belum disiapkan oleh pengelola rilis."
AKSI_TAMBAH = "/admin/profil-guru/tambah"
AKSI_UBAH = "/admin/profil-guru/ubah"
AKSI_HAPUS = "/admin/profil-guru/hapus"
RUTE = "/admin/profil-guru"
RUTE_TAMBAH_BARU = "/admin/profil-guru?baru=1"
ID_FORM_TAMBAH = "tambah-profil"
KOLOM_SETUJU = "setuju_tertulis"  # centang persetujuan tertulis guru; wajib di form tambah, tidak disimpan
LABEL_SETUJU = "Guru sudah memberi persetujuan tertulis untuk ditampilkan"
JUDUL = "Profil guru publik"
SUBJUDUL = (
    "Nama, pendidikan, dan lama mengajar yang tampil di halaman publik. "
    "Tanpa foto, kontak, atau data anak."
)
CATATAN = (
    "Isi hanya dengan persetujuan tertulis guru yang bersangkutan. Hanya nama, latar pendidikan, "
    "dan lama mengajar; tanpa foto, kontak, atau data anak. Profil baru tersembunyi sampai "
    "Anda mencentang \"Tampilkan di halaman publik\"."
)
COPY_KOSONG = "Profil baru tersembunyi sampai dicentang \"Tampilkan\"."
COPY_ZONA = "Hapus profil menghilangkan kartunya dari halaman publik. Jejak audit tetap tersimpan."


@dataclass(frozen=True)
class TokenForm:
    """Token CSRF dan tinjauan bertanda tangan yang sudah dibuat lapisan HTTP."""
    csrf: str
    tambah: str
    ubah: Mapping[int, str] = field(default_factory=dict)
    hapus: Mapping[int, str] = field(default_factory=dict)


def _tersembunyi(csrf: str, token: str) -> str:
    return ('<input type="hidden" name="csrf" value="%s">'
            '<input type="hidden" name="tinjauan" value="%s">') % (e(csrf), e(token))


def _kolom_reauth() -> str:
    return ('<label>Sandi admin saat ini<input type="password" name="reauth" required '
            'autocomplete="current-password"></label>')


def _kolom_dasar(profil: Optional[pg.ProfilGuru], urutan_awal: int) -> str:
    """Nama, latar, lama mengajar, dan urutan (satu baris di form tambah, mockup)."""
    def nilai(nama):
        return e(getattr(profil, nama)) if profil else ""

    urutan = profil.urutan if profil else urutan_awal
    return (
        '<label>Nama guru<input name="nama" maxlength="%d" value="%s" required></label>'
        '<label>Latar pendidikan<input name="latar" maxlength="%d" value="%s" required></label>'
        '<label>Lama mengajar<input name="lama_mengajar" maxlength="%d" value="%s" required></label>'
        '<label>Urutan tampil (%d sampai %d)<input name="urutan" type="number" min="%d" max="%d" '
        'value="%d" required></label>'
    ) % (
        pg.BATAS_NAMA, nilai("nama"), pg.BATAS_LATAR, nilai("latar"), pg.BATAS_LAMA,
        nilai("lama_mengajar"), pg.URUTAN_MIN, pg.URUTAN_MAKS, pg.URUTAN_MIN, pg.URUTAN_MAKS, urutan,
    )


def _kolom_tampil(profil: Optional[pg.ProfilGuru]) -> str:
    return '<label><input type="checkbox" name="tampil" value="1"%s> Tampilkan di halaman publik</label>' % (
        " checked" if profil and profil.tampil else "")


def _kolom_isian(profil: Optional[pg.ProfilGuru], urutan_awal: int) -> str:
    return _kolom_dasar(profil, urutan_awal) + _kolom_tampil(profil)


def _kolom_setuju() -> str:
    """Centang wajib di form tambah: persetujuan tertulis guru. Hanya gerbang server, tidak disimpan."""
    return ('<label class="admin-setuju"><input type="checkbox" name="%s" value="1" required> %s</label>'
            % (KOLOM_SETUJU, e(LABEL_SETUJU)))


def _form_tambah(token: TokenForm, jumlah: int, buka: bool = False) -> str:
    """Form tambah selalu ada di markup; tersembunyi sampai `?baru=1` dari tombol kepala."""
    if jumlah >= pg.BATAS_BARIS:
        return ('<section class="admin-kartu"><h2>Tambah profil guru</h2><p class="admin-meta">'
                'Daftar penuh: maksimal %d profil. Hapus satu profil untuk menambah yang baru.</p></section>'
                % pg.BATAS_BARIS)
    sembunyi = "" if buka else " hidden"
    return (
        '<section class="admin-kartu admin-profil-baru" id="%s"%s><h2>Tambah profil guru</h2>'
        '<form class="admin-form-bagian admin-form-pendek" method="post" action="%s">%s'
        '<div class="admin-form-baris">%s</div>%s'
        '<div class="admin-form-baris">%s%s<button class="admin-tombol" type="submit">Tambah profil</button></div>'
        '</form></section>'
    ) % (ID_FORM_TAMBAH, sembunyi, AKSI_TAMBAH, _tersembunyi(token.csrf, token.tambah),
         _kolom_dasar(None, jumlah + 1), _kolom_setuju(), _kolom_tampil(None), _kolom_reauth())


def _konfirmasi_hapus(profil: pg.ProfilGuru) -> str:
    dampak = ("Kartu guru ini langsung hilang dari halaman publik. " if profil.tampil
              else "Profil ini tidak sedang tampil di halaman publik. ")
    return ("Hapus profil \"%s\" secara permanen? %sJejak audit tetap tersimpan; "
            "tindakan tidak dapat dibatalkan." % (profil.nama, dampak))


KALIMAT_HAPUS = "Hapus profil dari halaman publik. Butuh sandi admin."


def _form_hapus(profil: pg.ProfilGuru, token: TokenForm) -> str:
    return (
        '<form class="admin-form-bagian admin-form-pendek" method="post" action="%s" data-konfirmasi="%s">'
        '%s%s<button class="admin-tombol admin-bahaya" type="submit">Hapus profil…</button></form>'
    ) % (AKSI_HAPUS, e(_konfirmasi_hapus(profil)), _tersembunyi(token.csrf, token.hapus[profil.id]),
         _kolom_reauth())


def _bisa_ubah(profil: pg.ProfilGuru, token: Optional[TokenForm]) -> bool:
    return token is not None and profil.id in token.ubah and profil.id in token.hapus


def _isian_tersembunyi(profil: pg.ProfilGuru, tampil: bool) -> str:
    """Isian yang dibawa sakelar: nilai profil apa adanya; `tampil` hanya dikirim bila nilai barunya tampil."""
    kolom = "".join('<input type="hidden" name="%s" value="%s">' % (nama, e(getattr(profil, nama)))
                    for nama in ("nama", "latar", "lama_mengajar"))
    urutan = '<input type="hidden" name="urutan" value="%d">' % profil.urutan
    return kolom + urutan + ('<input type="hidden" name="tampil" value="1">' if tampil else "")


def _sakelar(profil: pg.ProfilGuru, token: Optional[TokenForm]) -> str:
    """Sakelar Tampil/Tersembunyi (mockup): lipatan yang memuat form ubah bersandi ulang, membalik `tampil`."""
    if not _bisa_ubah(profil, token):
        return ""
    ubah = (
        '<form class="admin-form-bagian admin-form-pendek" method="post" action="%s">%s%s'
        '<p class="admin-meta">Ubah status tampil butuh sandi admin.</p>'
        '<div class="admin-form-baris">%s<button class="admin-tombol" type="submit">%s</button>'
        '<a class="admin-tautan" href="%s">Batal</a></div></form>'
    ) % (AKSI_UBAH, _tersembunyi(token.csrf, token.ubah[profil.id]),
         _isian_tersembunyi(profil, not profil.tampil), _kolom_reauth(),
         "Tampilkan" if not profil.tampil else "Sembunyikan", RUTE)
    tombol = ('<summary class="admin-togel" role="switch" aria-checked="%s" aria-label="%s">'
              '<span class="admin-togel-bulat" aria-hidden="true"></span></summary>'
              % ("true" if profil.tampil else "false", e("Tampilkan %s" % profil.nama)))
    return '<details class="admin-togel-lipat">%s%s</details>' % (tombol, ubah)


def _status(profil: pg.ProfilGuru) -> str:
    return '<span class="admin-profil-status">%s</span>' % ("Tampil" if profil.tampil else "Tersembunyi")


def _aksi_ubah(profil: pg.ProfilGuru, token: Optional[TokenForm]) -> str:
    if not _bisa_ubah(profil, token):
        return ""
    ubah = (
        '<form class="admin-form-bagian admin-form-pendek" method="post" action="%s">%s%s%s'
        '<button class="admin-tombol" type="submit">Simpan perubahan</button></form>'
    ) % (AKSI_UBAH, _tersembunyi(token.csrf, token.ubah[profil.id]), _kolom_isian(profil, 1),
         _kolom_reauth())
    return lipat_aksi("Ubah", "admin-tombol admin-tombol-sekunder admin-tombol-kecil", ubah)


def _baris_profil(profil: pg.ProfilGuru, token: Optional[TokenForm]) -> str:
    isi = ('<div class="admin-profil-isi"><strong>%s</strong><span class="admin-meta">%s · %s</span></div>'
           % (e(profil.nama), e(profil.latar), e(profil.lama_mengajar)))
    kendali = '<div class="admin-profil-kendali">%s%s</div>' % (_status(profil), _sakelar(profil, token))
    return ('<div class="admin-profil-baris"><span class="admin-profil-urut">#%d</span>%s%s%s</div>'
            % (profil.urutan, isi, kendali, _aksi_ubah(profil, token)))


def _daftar(profil: Sequence[pg.ProfilGuru], token: Optional[TokenForm]) -> str:
    """Satu kartu untuk seluruh daftar; satu baris per profil."""
    if not profil:
        return admin_pola.kosong("Belum ada profil guru", COPY_KOSONG)
    return '<section class="admin-kartu admin-profil">%s</section>' % "".join(
        _baris_profil(p, token) for p in profil)


def _zona_profil(p: pg.ProfilGuru, token: TokenForm) -> str:
    """Zona bahaya satu bar (mockup .zona): judul dan keterangan di kiri, sandi dan tombol hapus di kanan."""
    judul = "Zona bahaya · %s" % p.nama
    return ('<section class="admin-kartu admin-zona-bahaya admin-zona-bar" aria-label="%s">'
            '<div class="admin-zona-teks"><h2>%s</h2><p class="admin-meta">%s</p></div>%s</section>'
            % (e(judul), e(judul), e(KALIMAT_HAPUS), _form_hapus(p, token)))


def _zona_bahaya(profil: Sequence[pg.ProfilGuru], token: Optional[TokenForm]) -> str:
    """Satu zona bahaya per profil (mockup): judul "Zona bahaya · <nama>" dengan sandi dan tombol hapus."""
    if token is None or not profil:
        return ""
    return "".join(
        _zona_profil(p, token)
        for p in profil if p.id in token.hapus
    )


def halaman(profil: Optional[Sequence[pg.ProfilGuru]], token: Optional[TokenForm] = None,
            feedback: str = "", *, buka_tambah: bool = False) -> str:
    """``profil`` None = penyimpanan belum siap; ``token`` None = hanya baca (tanpa form)."""
    if profil is None:
        return ('<section class="admin-kartu admin-catatan" role="status" aria-atomic="true">'
                '<h2>Penyimpanan belum siap</h2><p>%s</p></section>' % e(PESAN_BELUM_SIAP))
    status = ('<p class="admin-kartu admin-catatan" role="status" aria-atomic="true">%s</p>' % e(feedback)
              if feedback else "")
    catatan = '<p class="admin-meta admin-catatan-garis">%s</p>' % e(CATATAN)
    tambah = _form_tambah(token, len(profil), buka_tambah) if token is not None else ""
    return status + tambah + _daftar(profil, token) + catatan + _zona_bahaya(profil, token)


def aksi_kepala(token: Optional[TokenForm]) -> str:
    """Tautan "+ Tambah profil" untuk kepala halaman; membuka form tambah yang tadinya tersembunyi (atribut hidden) lewat `?baru=1`."""
    if token is None:
        return ""
    return '<a class="admin-tombol" href="%s">+ Tambah profil</a>' % RUTE_TAMBAH_BARU
