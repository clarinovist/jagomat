"""Render admin jadwal Private: daftar pengajuan/slot lebih dulu, form slot di balik "+ Buat slot".

Murni render (tanpa DB/HTTP). Semua nilai dinamis di-escape. Nama anak pendaftar tampil HANYA di halaman admin ini
(keputusan pemilik 1 Des 2026), lewat peta `anak` yang diisi lapisan HTTP; nama atau kontak orang tua tetap tidak
pernah tampil. Nama guru hanya dari peta guru aktif. Token CSRF/tinjauan disuntik pemanggil per aksi. Tanpa sandi
ulang karena ini penjadwalan, bukan aksi uang. Orang tua hanya melihat waktu, bukan nama guru (lihat jadwal_private_baca).
Tanggal tampil manusiawi lewat `admin_pola.tanggal_wib` setelah nilai ledger UTC naif ditandai "Z".
"""
from __future__ import annotations

import html
from typing import Mapping, Optional, Sequence, Tuple

import admin_labels as L
import admin_pola
import admin_verifikasi_pages as vp
from jadwal_private_pola_aturan import teks_pola
from jadwal_private_tawar_pages import COPY_TOMBOL as COPY_TAWAR_TOMBOL, RUTE as RUTE_TAWAR

RUTE = "/admin/kelas/private"
RUTE_SLOT = RUTE + "/slot"
RUTE_SLOT_BATAL = RUTE + "/slot/batal"
RUTE_SETUJUI = RUTE + "/setujui"
RUTE_TOLAK = RUTE + "/tolak"
RUTE_POLA_SETUJUI = RUTE + "/pola/setujui"
RUTE_POLA_TOLAK = RUTE + "/pola/tolak"
RUTE_ORDER = "/admin/kelas/verifikasi"
JUDUL = "Jadwal Private"
SUBJUDUL = ("Pengajuan jadwal dari orang tua, lalu slot per guru. "
            "Orang tua hanya melihat jam, bukan nama guru.")
JUDUL_SLOT = "Slot Private"
JUDUL_ANTREAN = "Pengajuan orang tua"
JUDUL_POLA = "Pola orang tua (2 hari + 1 jam)"
COPY_POLA_KOSONG = "Belum ada pola dari orang tua."
COPY_POLA_MENUNGGU = "%d menunggu"
COPY_TOLAK_POLA = "Tolak pola ini? Orang tua bisa memilih hari dan jam lain."
JUDUL_DAFTAR = "Daftar slot"
COPY_BUAT_TOMBOL = "+ Buat slot"
COPY_BENTROK = "bentrok dengan %s"
COPY_BENTROK_SETUJUI = ("Setujui dikunci: pengajuan bentrok dengan jadwal guru ini. Tawarkan jam lain.")
COPY_TOLAK_BENTROK = ("Pengajuan tidak bisa disetujui: slotnya bentrok dengan jadwal guru ini. "
                      "Tawarkan jam lain atau tolak pengajuannya. Tidak ada yang diubah.")
COPY_TANPA_GURU = "Belum ada akun guru aktif. Tambah akun guru dulu sebelum membuat slot."
COPY_ANTREAN_KOSONG = "Pengajuan muncul setelah orang tua memilih jam dari halaman orang tua."
JUDUL_ANTREAN_KOSONG = "Belum ada pengajuan"
COPY_SLOT_KOSONG = "Belum ada slot."
COPY_SLOT_PEKAN_KOSONG = "Tidak ada slot di pekan ini."
PEKAN_SEMUA = "Semua slot"
PEKAN_INI = "ini"  # nilai ?pekan= yang diizinkan handler (allow-list)
COPY_BATAL = "Batalkan slot ini? Slot yang dibatalkan tidak bisa dipilih orang tua lagi."
COPY_TOLAK = "Tolak pengajuan ini? Orang tua bisa memilih slot lain."
GURU_TIDAK_AKTIF = "Guru tidak aktif"
COPY_LUAR_JAM_SLOT = "Di luar jam tetap guru"
COPY_LUAR_JAM_SLOT_PERINGATAN = ("Ada slot di luar jam tetap guru. "
                                 "Jadwal tetap hanya acuan; tidak ada slot yang diblokir.")
STATUS_DIBATALKAN = "dibatalkan"
STATUS_BISA_BATAL = frozenset({"terbuka"})  # slot yang sedang diajukan harus ditolak/diputuskan dulu (server menolak batal)
LABEL_STATUS = {
    "terbuka": "Terbuka",
    "diajukan": "Diajukan",
    "terisi": "Terisi",
    "dibatalkan": "Dibatalkan",
    "lewat": "Lewat",
}
NADA_STATUS = {"terbuka": "netral", "diajukan": "perhatian", "terisi": "baik",
               "dibatalkan": "netral", "lewat": "netral"}


def _e(nilai) -> str:
    return html.escape(str(nilai), quote=True)


def _hidden(token: Mapping) -> str:
    return vp._hidden(token["csrf"], token["tinjauan"])


def _nama_guru(guru: Mapping[str, str], akun_id: str) -> str:
    return guru.get(akun_id, GURU_TIDAK_AKTIF)


def _opsi_guru(guru: Mapping[str, str]) -> str:
    opsi = ['<option value="">Pilih guru</option>']
    for akun, nama in sorted(guru.items(), key=lambda x: x[1].casefold()):
        opsi.append('<option value="%s">%s</option>' % (_e(akun), _e(nama)))
    return "".join(opsi)


def _tanggal(nilai) -> str:
    """Tanggal WIB manusiawi untuk nilai ledger UTC naif; kosong/tak sah = "—"."""
    return admin_pola.tanggal_wib(str(nilai) + "Z") if nilai else "—"


def _form_buat_slot(guru: Mapping[str, str], token: Mapping) -> str:
    """Form buat slot (field, action, dan token tetap sama); dibuka dari tombol "+ Buat slot" di kepala halaman."""
    return ('<section class="admin-kartu admin-form-pendek"><h2>%s</h2>'
            '<form method="post" action="%s">%s'
            '<label>Guru<select name="guru_id" required>%s</select></label>'
            '<label>Tanggal mulai<input type="date" name="tanggal" required></label>'
            '<label>Jam mulai (WIB)<input type="time" name="jam" required></label>'
            '<button class="admin-tombol" type="submit">Buat slot</button></form></section>'
            % (JUDUL_SLOT, RUTE_SLOT, _hidden(token), _opsi_guru(guru)))


def aksi_kepala(guru: Mapping[str, str], token: Mapping) -> str:
    """Aksi kepala "+ Buat slot": form yang sama dilipat di kanan atas kepala halaman; tanpa guru aktif = kosong."""
    if not guru:
        return ""
    return ('<details class="admin-aksi-ubah">'
            '<summary class="admin-tombol admin-tombol-sekunder">%s</summary>%s</details>'
            % (COPY_BUAT_TOMBOL, _form_buat_slot(guru, token)))


def _kartu_tanpa_guru() -> str:
    return ('<section class="admin-kartu"><h2>%s</h2><p class="admin-meta">%s</p></section>'
            % (JUDUL_SLOT, _e(COPY_TANPA_GURU)))


def _badge_bentrok(entri) -> str:
    """Chip bentrok per nama jadwal (mis. "bentrok dengan Mini Kelas 4-5 Pagi"); kosong bila tidak bentrok."""
    return "".join(admin_pola.chip(COPY_BENTROK % nama, "bahaya") for nama in entri.bentrok)


def _tombol_setujui(entri, token: Mapping) -> str:
    """Tombol Setujui hanya untuk pengajuan hidup dan TIDAK bentrok; pengajuan basi/bentrok harus ditolak."""
    if entri.basi:
        return ""
    kunci = ' disabled title="%s"' % _e(COPY_BENTROK_SETUJUI) if entri.bentrok else ""
    return ('<form method="post" action="%s">%s<input type="hidden" name="id" value="%d">'
            '<button class="admin-tombol" type="submit"%s>Setujui</button></form>'
            % (RUTE_SETUJUI, _hidden(token["setujui"][entri.pengajuan_id]), entri.pengajuan_id, kunci))


def _tombol_tolak(entri, token: Mapping) -> str:
    return ('<form method="post" action="%s" data-konfirmasi="%s">%s<input type="hidden" name="id" value="%d">'
            '<button class="admin-tombol admin-bahaya" type="submit">Tolak</button></form>'
            % (RUTE_TOLAK, _e(COPY_TOLAK), _hidden(token["tolak"][entri.pengajuan_id]), entri.pengajuan_id))


def _badge_basi(entri) -> str:
    if not entri.basi:
        return ""
    return '<span class="admin-badge">kedaluwarsa: %s</span>' % _e(entri.alasan_basi)


def _sel_anak(order_id: str, anak: Optional[Mapping]) -> str:
    """Tautan ke verifikasi order: "Nama (#id)" / "Anak #id" bila siswanya diketahui, referensi order bila tidak."""
    if anak and order_id in anak:
        siswa_id, nama = anak[order_id]
        teks = _e(vp.label_anak(nama, siswa_id))
    else:
        teks = L.referensi(order_id)
    return ('<a class="admin-tautan" href="%s?order=%s" title="%s">%s</a>'
            % (RUTE_ORDER, _e(order_id), _e(order_id), teks))


def _baris_antrean(entri, guru: Mapping[str, str], token: Mapping, anak: Optional[Mapping] = None) -> str:
    return ('<tr><td data-l="Anak">%s</td><td data-l="Guru">%s</td>'
            '<td data-l="Mulai (WIB)">%s</td><td data-l="Diajukan">%s</td>'
            '<td data-l="Aksi">%s%s<div class="admin-aksi-sesi-baris">%s%s</div></td></tr>'
            % (_sel_anak(entri.order_id, anak),
               _e(_nama_guru(guru, entri.guru_id)), _e(_tanggal(entri.mulai)), _e(_tanggal(entri.dibuat)),
               _badge_basi(entri), _badge_bentrok(entri), _tombol_setujui(entri, token),
               _tombol_tolak(entri, token)))


def _kartu_antrean(antrean: Sequence, guru: Mapping[str, str], token: Mapping,
                   anak: Optional[Mapping] = None) -> str:
    baris = "".join(_baris_antrean(entri, guru, token, anak) for entri in antrean)
    if not baris:
        return admin_pola.kosong(JUDUL_ANTREAN_KOSONG, COPY_ANTREAN_KOSONG)
    return vp._tabel(_judul_antrean(len(antrean)), ("Anak", "Guru", "Mulai (WIB)", "Diajukan", "Aksi"), baris,
                     COPY_ANTREAN_KOSONG, kartu=True)


def _judul_antrean(jumlah: int) -> str:
    """Judul kartu pengajuan dengan jumlah yang menunggu (mockup L.private), mis. "Pengajuan orang tua · 2 menunggu"."""
    return "%s · %s" % (JUDUL_ANTREAN, COPY_POLA_MENUNGGU % jumlah)


def _baris_pola(entri, guru: Mapping[str, str], token: Mapping, anak: Optional[Mapping] = None) -> str:
    """Satu pola: tautan ke order (teks nama anak bila diketahui), pola, form setujui (guru + tanggal mulai), tolak.

    Tanpa nama atau kontak orang tua.
    """
    pola = entri.pola
    setujui = ('<form method="post" action="%s">%s<input type="hidden" name="id" value="%d">'
               '<select name="guru_id" required>%s</select> '
               '<input type="date" name="tanggal" value="%s" required>'
               '<button class="admin-tombol" type="submit">Setujui</button></form>'
               % (RUTE_POLA_SETUJUI, _hidden(token["pola_setujui"][pola.id]), pola.id, _opsi_guru(guru),
                  _e(entri.tanggal_usulan)))
    tolak = ('<form method="post" action="%s" data-konfirmasi="%s">%s<input type="hidden" name="id" value="%d">'
             '<button class="admin-tombol admin-bahaya" type="submit">Tolak</button></form>'
             % (RUTE_POLA_TOLAK, _e(COPY_TOLAK_POLA), _hidden(token["pola_tolak"][pola.id]), pola.id))
    tawar = ('<a class="admin-tombol admin-tombol-sekunder" href="%s?id=%d">%s</a>'
             % (RUTE_TAWAR, pola.id, _e(COPY_TAWAR_TOMBOL)))
    return ('<tr><td data-l="Anak">%s</td><td data-l="Pola">%s</td>'
            '<td data-l="Diajukan">%s</td>'
            '<td data-l="Aksi"><div class="admin-aksi-sesi-baris">%s%s%s</div></td></tr>'
            % (_sel_anak(pola.order_id, anak),
               _e(teks_pola(pola.hari_a, pola.hari_b, pola.jam)), _e(_tanggal(pola.dibuat)), setujui, tawar, tolak))


def _judul_pola(jumlah: int) -> str:
    """Judul lipatan pola orang tua; jumlah yang menunggu hanya tampil bila ada."""
    return JUDUL_POLA + ((" · " + COPY_POLA_MENUNGGU % jumlah) if jumlah else "")


def _kartu_pola(entri_pola: Sequence, guru: Mapping[str, str], token: Mapping,
                anak: Optional[Mapping] = None) -> str:
    """Pola orang tua dilipat (tanpa JS); isi tabel tidak berubah."""
    baris = "".join(_baris_pola(entri, guru, token, anak) for entri in entri_pola)
    tabel = vp._tabel(JUDUL_POLA, ("Anak", "Pola", "Diajukan", "Aksi"), baris, COPY_POLA_KOSONG, kartu=True)
    return ('<details class="admin-aksi-ubah"><summary class="admin-tautan-teks">%s</summary>%s</details>'
            % (_e(_judul_pola(len(entri_pola))), tabel))


def _tombol_batal(slot, token: Mapping) -> str:
    if slot.status not in STATUS_BISA_BATAL:
        return ""
    return ('<form method="post" action="%s" data-konfirmasi="%s">%s<input type="hidden" name="id" value="%d">'
            '<button class="admin-tombol admin-bahaya" type="submit">Batalkan slot</button></form>'
            % (RUTE_SLOT_BATAL, _e(COPY_BATAL), _hidden(token["batal"][slot.slot_id]), slot.slot_id))


def _baris_slot(slot, guru: Mapping[str, str], token: Mapping, *, luar_jam: bool = False) -> str:
    status = LABEL_STATUS.get(slot.status, slot.status)
    if luar_jam:
        status += " · " + COPY_LUAR_JAM_SLOT
    chip = admin_pola.chip(status, NADA_STATUS.get(slot.status, "netral"))
    return ('<tr><td data-l="Guru">%s</td><td data-l="Mulai (WIB)">%s</td>'
            '<td data-l="Status">%s</td><td data-l="Aksi">%s</td></tr>'
            % (_e(_nama_guru(guru, slot.guru_id)), _e(_tanggal(slot.mulai)), chip, _tombol_batal(slot, token)))


def _chip_pekan(label: str, aktif: bool) -> str:
    """Filter Daftar slot (GET; nilai `?pekan=` di-allow-list handler): Semua slot dan Slot pekan ini · rentang."""
    def chip(teks: str, alamat: str, sedang: bool) -> str:
        return '<a class="admin-chip"%s href="%s">%s</a>' % (' aria-current="true"' if sedang else "", _e(alamat), _e(teks))
    return ('<nav class="admin-chip-baris" aria-label="Saring daftar slot"><span class="admin-meta">Daftar slot</span>%s%s</nav>'
            % (chip(PEKAN_SEMUA, RUTE, not aktif), chip("Slot pekan ini · " + label, RUTE + "?pekan=" + PEKAN_INI, aktif)))


def _kartu_daftar(slot: Sequence, guru: Mapping[str, str], token: Mapping, *,
                  luar_jam: frozenset = frozenset(), pekan: Optional[Tuple[str, bool]] = None) -> str:
    baris = "".join(_baris_slot(s, guru, token, luar_jam=s.slot_id in luar_jam) for s in slot)
    catatan = ('<p class="admin-catatan" role="note">%s</p>' % _e(COPY_LUAR_JAM_SLOT_PERINGATAN)
               if luar_jam else "")
    chip = _chip_pekan(*pekan) if pekan else ""
    kosong = COPY_SLOT_PEKAN_KOSONG if pekan and pekan[1] else COPY_SLOT_KOSONG
    kartu = (vp._tabel(JUDUL_DAFTAR, ("Guru", "Mulai (WIB)", "Status", "Aksi"), baris, kosong, kartu=True)
             if baris else admin_pola.kosong(JUDUL_DAFTAR, kosong))
    return chip + catatan + kartu


def halaman(slot: Sequence, antrean: Sequence, guru: Mapping[str, str], token: Mapping, *,
            luar_jam: frozenset = frozenset(), pola: Sequence = (),
            anak: Optional[Mapping] = None, pekan: Optional[Tuple[str, bool]] = None) -> str:
    """Pengajuan slot, pengajuan pola (terlipat), lalu daftar slot. Form "+ Buat slot" ada di kepala (`aksi_kepala`).

    `luar_jam`: id slot yang punya pertemuan di luar jam tetap guru (ditandai, tidak diblokir).
    `pola`: entri pola 'diajukan' (token `pola_setujui` / `pola_tolak` per id pola).
    `anak`: {order_id: (siswa_id, nama atau None)} untuk kolom Anak; kosong = tautan memakai referensi order.
    """
    return (_kartu_antrean(antrean, guru, token, anak) + _kartu_pola(pola, guru, token, anak)
            + _kartu_daftar(slot, guru, token, luar_jam=luar_jam, pekan=pekan)
            + ("" if guru else _kartu_tanpa_guru()))
