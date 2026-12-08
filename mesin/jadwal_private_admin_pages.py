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
from jadwal_private_tawar import tanggal_teks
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
COPY_JAM_TIDAK_TERSEDIA = "jam tidak tersedia"
COPY_TAWAR_KOSONG = "Tidak ada jam kosong untuk pola ini. Coba guru lain atau tolak pola ini."
COPY_KIRIM_TAWARAN = "Kirim tawaran ke orang tua"
COPY_TERISI = "Terisi · %s"
JUDUL_SLOT_PEKAN = "Slot pekan ini · %s"
COPY_POLA_MENUNGGU = "%d menunggu"
COPY_TOLAK_POLA = "Tolak pola ini? Orang tua bisa memilih hari dan jam lain."
JUDUL_DAFTAR = "Daftar slot"
COPY_BUAT_TOMBOL = "+ Buat slot"
COPY_BENTROK = "bentrok dengan %s"
COPY_BENTROK_SETUJUI = ("Setujui dikunci: pengajuan bentrok dengan jadwal guru ini. Tawarkan jam lain.")
COPY_JAM_PENUH_SETUJUI = ("Setujui dikunci: tidak ada guru yang bisa memakai jam pilihan orang tua sekarang. "
                          "Tawarkan jam lain atau tolak.")
COPY_TOLAK_BENTROK = ("Pengajuan tidak bisa disetujui: slotnya bentrok dengan jadwal guru ini. "
                      "Tawarkan jam lain atau tolak pengajuannya. Tidak ada yang diubah.")
COPY_TANPA_GURU = "Belum ada akun guru aktif. Tambah akun guru dulu sebelum membuat slot."
COPY_ANTREAN_KOSONG = "Pengajuan muncul setelah orang tua memilih jam dari halaman orang tua."
JUDUL_ANTREAN_KOSONG = "Belum ada pengajuan"
COPY_SLOT_KOSONG = "Belum ada slot."
PEKAN_SEMUA = "Semua slot"
PEKAN_INI = "ini"  # nilai ?pekan= yang diizinkan handler (allow-list); tanpa query juga pekan ini (bawaan mockup)
PEKAN_SEMUA_NILAI = "semua"  # ?pekan=semua = semua slot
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
    return ('<section class="admin-kartu admin-form-pendek">'
            '<form method="post" action="%s">%s'
            '<label>Guru<select name="guru_id" required>%s</select></label>'
            '<fieldset class="pil-grup"><legend>Mulai (WIB)</legend><div class="admin-form-dua">'
            '<input type="date" name="tanggal" required aria-label="Tanggal mulai">'
            '<input type="time" name="jam" required aria-label="Jam mulai (WIB)"></div></fieldset>'
            '<button class="admin-tombol" type="submit">Buat slot</button></form></section>'
            % (RUTE_SLOT, _hidden(token), _opsi_guru(guru)))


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


def _label_nama(siswa_id: int, nama: Optional[str]) -> str:
    """Nama anak saja seperti mockup (tanpa "(#id)"); nama tidak terbaca = "Anak #id"."""
    return nama if nama else "Anak #%d" % siswa_id


def _sel_anak(order_id: str, anak: Optional[Mapping]) -> str:
    """Tautan ke verifikasi order: nama anak / "Anak #id" bila siswanya diketahui, referensi order bila tidak."""
    if anak and order_id in anak:
        siswa_id, nama = anak[order_id]
        teks = _e(_label_nama(siswa_id, nama))
    else:
        teks = L.referensi(order_id)
    return ('<a class="admin-tautan" href="%s?order=%s" title="%s">%s</a>'
            % (RUTE_ORDER, _e(order_id), _e(order_id), teks))


def _opsi_guru_terpilih(guru: Mapping[str, str], terpilih: str) -> str:
    """Opsi guru dengan guru terpilih (guru pertama yang jam pilihan orang tua masih kosong)."""
    opsi = ['<option value="">Pilih guru</option>']
    for akun, nama in sorted(guru.items(), key=lambda x: x[1].casefold()):
        opsi.append('<option value="%s"%s>%s</option>' % (_e(akun), " selected" if akun == terpilih else "", _e(nama)))
    return "".join(opsi)


def _bisa_guru(pilihan: Optional[Mapping]) -> Tuple[str, ...]:
    """Guru yang jam pilihan orang tua masih kosong; data tak terbaca = tuple kosong."""
    return tuple((pilihan or {}).get("bisa", ()))


def _tombol_setujui_pola(pola, tanggal: str, guru: Mapping[str, str], token: Mapping,
                         pilihan: Optional[Mapping]) -> str:
    """Setujui pola: guru (pra-pilih guru pertama yang jam kosong) dan tanggal usulan. Mati bila tak ada guru kosong."""
    bisa = _bisa_guru(pilihan)
    kunci = pilihan is not None and not bisa
    return ('<form method="post" action="%s" class="admin-form-baris">%s<input type="hidden" name="id" value="%d">'
            '<select name="guru_id" required aria-label="Guru">%s</select> '
            '<input type="date" name="tanggal" value="%s" required aria-label="Tanggal mulai">'
            '<button class="admin-tombol" type="submit"%s>Setujui</button></form>'
            % (RUTE_POLA_SETUJUI, _hidden(token["pola_setujui"][pola.id]), pola.id,
               _opsi_guru_terpilih(guru, bisa[0] if bisa else ""), _e(tanggal),
               ' disabled title="%s"' % _e(COPY_JAM_PENUH_SETUJUI) if kunci else ""))


def _tombol_tolak_pola(pola, token: Mapping) -> str:
    return ('<form method="post" action="%s" data-konfirmasi="%s">%s<input type="hidden" name="id" value="%d">'
            '<button class="admin-tombol admin-bahaya" type="submit">Tolak</button></form>'
            % (RUTE_POLA_TOLAK, _e(COPY_TOLAK_POLA), _hidden(token["pola_tolak"][pola.id]), pola.id))


def _radio_jam(chip, pertama: bool) -> str:
    return ('<label class="admin-pilihan"><input type="radio" name="jam" value="%s"%s>'
            '<span>%s WIB · mulai %s</span></label>'
            % (_e(chip.jam), " checked" if pertama else "", _e(chip.jam.replace(":", ".")),
               _e(tanggal_teks(chip.tanggal_mulai))))


def _form_tawar_guru(pola, guru_id: str, nama: str, chips, token: Mapping) -> str:
    """Form tawaran satu guru: radio name="jam" + guru_id + id pola, POST ke rute tawar yang sudah ada (FORM_TAWAR)."""
    radio = "".join(_radio_jam(c, i == 0) for i, c in enumerate(chips))
    return ('<form method="post" action="%s" class="admin-form-pendek">%s'
            '<input type="hidden" name="id" value="%d"><input type="hidden" name="guru_id" value="%s">'
            '<p class="admin-meta">%s</p><div class="admin-chip-baris">%s</div>'
            '<button class="admin-tombol admin-tombol-sekunder" type="submit">%s</button></form>'
            % (RUTE_TAWAR, _hidden(token["tawar"][pola.id]), pola.id, _e(guru_id), _e(nama), radio,
               _e(COPY_KIRIM_TAWARAN)))


def _bagian_tawar(pola, guru: Mapping[str, str], token: Mapping, pilihan: Optional[Mapping]) -> str:
    """"Tawarkan jam lain" dilipat di baris pola: radio jam kosong per guru. Tanpa data pilihan = tautan halaman tawaran."""
    if pilihan is None:
        return ('<a class="admin-tombol admin-tombol-sekunder" href="%s?id=%d">%s</a>'
                % (RUTE_TAWAR, pola.id, _e(COPY_TAWAR_TOMBOL)))
    bagian = [_form_tawar_guru(pola, akun, guru.get(akun, GURU_TIDAK_AKTIF), chips, token)
              for akun, chips in sorted(pilihan.get("chips", {}).items(), key=lambda x: guru.get(x[0], "").casefold())
              if chips]
    isi = "".join(bagian) or '<p class="admin-meta">%s</p>' % _e(COPY_TAWAR_KOSONG)
    return ('<details class="admin-aksi-ubah"><summary class="admin-tombol admin-tombol-sekunder">%s</summary>'
            '<div class="admin-kartu">%s</div></details>' % (_e(COPY_TAWAR_TOMBOL), isi))


def _item_pola(entri, guru: Mapping[str, str], token: Mapping, anak: Optional[Mapping],
               pilihan: Optional[Mapping]) -> str:
    """Pengajuan pola sebagai daftar utama: nama anak, pola, chip jam tak tersedia, Setujui, tawaran, dan Tolak."""
    pola = entri.pola
    jam_penuh = pilihan is not None and not _bisa_guru(pilihan)
    chip = admin_pola.chip(COPY_JAM_TIDAK_TERSEDIA, "perhatian") if jam_penuh else ""
    return ('<li class="admin-antrean-item"><div class="admin-antrean-isi"><b>%s</b> %s'
            '<span class="admin-meta">%s · diajukan %s</span></div>'
            '<div class="admin-aksi-sesi-baris">%s%s</div>%s</li>'
            % (_sel_anak(pola.order_id, anak), chip, _e(teks_pola(pola.hari_a, pola.hari_b, pola.jam)),
               _e(_tanggal(pola.dibuat)), _tombol_setujui_pola(pola, entri.tanggal_usulan, guru, token, pilihan),
               _tombol_tolak_pola(pola, token), _bagian_tawar(pola, guru, token, pilihan)))


def _item_antrean(entri, guru: Mapping[str, str], token: Mapping, anak: Optional[Mapping]) -> str:
    """Pengajuan slot (orang tua memilih slot): chip bentrok/kedaluwarsa, Setujui (dikunci bila bentrok), dan Tolak."""
    return ('<li class="admin-antrean-item"><div class="admin-antrean-isi"><b>%s</b> %s%s'
            '<span class="admin-meta">%s · mulai %s · diajukan %s</span></div>'
            '<div class="admin-aksi-sesi-baris">%s%s</div></li>'
            % (_sel_anak(entri.order_id, anak), _badge_basi(entri), _badge_bentrok(entri),
               _e(_nama_guru(guru, entri.guru_id)), _e(_tanggal(entri.mulai)), _e(_tanggal(entri.dibuat)),
               _tombol_setujui(entri, token), _tombol_tolak(entri, token)))


def _kartu_pengajuan(antrean: Sequence, pola: Sequence, guru: Mapping[str, str], token: Mapping,
                     anak: Optional[Mapping], pilihan: Optional[Mapping]) -> str:
    """Satu kartu pengajuan: pola orang tua dulu (daftar utama), lalu pengajuan slot; jumlah menunggu = chip amber."""
    items = [_item_pola(e, guru, token, anak, (pilihan or {}).get(e.pola.id)) for e in pola]
    items += [_item_antrean(e, guru, token, anak) for e in antrean]
    if not items:
        return admin_pola.kosong(JUDUL_ANTREAN_KOSONG, COPY_ANTREAN_KOSONG)
    return ('<section class="admin-kartu"><h2>%s</h2><p>%s</p><ul class="admin-antrean">%s</ul></section>'
            % (_e(JUDUL_ANTREAN), admin_pola.chip(COPY_POLA_MENUNGGU % len(items), "perhatian"), "".join(items)))


def _tombol_batal(slot, token: Mapping) -> str:
    if slot.status not in STATUS_BISA_BATAL:
        return ""
    return ('<form method="post" action="%s" data-konfirmasi="%s">%s<input type="hidden" name="id" value="%d">'
            '<button class="admin-tombol admin-bahaya" type="submit">Batalkan slot</button></form>'
            % (RUTE_SLOT_BATAL, _e(COPY_BATAL), _hidden(token["batal"][slot.slot_id]), slot.slot_id))


def _status_slot(slot, anak_slot: Optional[Mapping], luar_jam: bool) -> str:
    """Status slot: "Terisi · <nama anak>" bila pengajuan disetujui terbaca; selain itu label status biasa."""
    if slot.status == "terisi" and anak_slot and slot.slot_id in anak_slot:
        return admin_pola.chip(COPY_TERISI % _nama_anak(anak_slot[slot.slot_id]), "baik")
    status = LABEL_STATUS.get(slot.status, slot.status)
    if luar_jam:
        status += " · " + COPY_LUAR_JAM_SLOT
    return admin_pola.chip(status, NADA_STATUS.get(slot.status, "netral"))


def _nama_anak(nilai) -> str:
    """Label anak dari (siswa_id, nama) hasil `_label_anak`; nama tidak terbaca = "Anak #id"."""
    siswa_id, nama = nilai
    return _label_nama(siswa_id, nama)


def _baris_slot(slot, guru: Mapping[str, str], token: Mapping, *, luar_jam: bool = False,
                anak_slot: Optional[Mapping] = None) -> str:
    return ('<tr><td data-l="Guru">%s</td><td data-l="Mulai (WIB)">%s</td>'
            '<td data-l="Status">%s</td><td data-l="Aksi">%s</td></tr>'
            % (_e(_nama_guru(guru, slot.guru_id)), _e(_tanggal(slot.mulai)), _status_slot(slot, anak_slot, luar_jam),
               _tombol_batal(slot, token)))


def _chip_pekan(label: str, aktif: bool) -> str:
    """Filter Daftar slot (GET; nilai `?pekan=` di-allow-list handler): Semua slot dan Slot pekan ini · rentang."""
    def chip(teks: str, alamat: str, sedang: bool) -> str:
        return '<a class="admin-chip"%s href="%s">%s</a>' % (' aria-current="true"' if sedang else "", _e(alamat), _e(teks))
    return ('<nav class="admin-chip-baris" aria-label="Saring daftar slot"><span class="admin-meta">Daftar slot</span>%s%s</nav>'
            % (chip(PEKAN_SEMUA, RUTE + "?pekan=" + PEKAN_SEMUA_NILAI, not aktif), chip("Slot pekan ini · " + label, RUTE, aktif)))


def _judul_slot(pekan: Optional[Tuple[str, bool]]) -> str:
    """Judul kartu slot: "Slot pekan ini · <rentang>" bila difilter pekan ini; selain itu "Daftar slot"."""
    return JUDUL_SLOT_PEKAN % pekan[0] if pekan and pekan[1] else JUDUL_DAFTAR


def _kartu_slot_kosong(judul: str) -> str:
    """Kartu slot kosong seperti mockup: judul kartu dan satu kalimat "Belum ada slot.", tanpa keadaan kosong bermaskot."""
    return ('<section class="admin-kartu"><h2>%s</h2><p class="admin-meta">%s</p></section>'
            % (_e(judul), _e(COPY_SLOT_KOSONG)))


def _kartu_daftar(slot: Sequence, guru: Mapping[str, str], token: Mapping, *,
                  luar_jam: frozenset = frozenset(), pekan: Optional[Tuple[str, bool]] = None,
                  anak_slot: Optional[Mapping] = None) -> str:
    baris = "".join(_baris_slot(s, guru, token, luar_jam=s.slot_id in luar_jam, anak_slot=anak_slot) for s in slot)
    catatan = ('<p class="admin-catatan" role="note">%s</p>' % _e(COPY_LUAR_JAM_SLOT_PERINGATAN)
               if luar_jam else "")
    chip = _chip_pekan(*pekan) if pekan else ""
    kosong = COPY_SLOT_KOSONG
    kartu = (vp._tabel(_judul_slot(pekan), ("Guru", "Mulai (WIB)", "Status", "Aksi"), baris, kosong, kartu=True)
             if baris else _kartu_slot_kosong(_judul_slot(pekan)))
    return chip + catatan + kartu


def halaman(slot: Sequence, antrean: Sequence, guru: Mapping[str, str], token: Mapping, *,
            luar_jam: frozenset = frozenset(), pola: Sequence = (), anak: Optional[Mapping] = None,
            anak_slot: Optional[Mapping] = None, pekan: Optional[Tuple[str, bool]] = None,
            pilihan: Optional[Mapping] = None) -> str:
    """Pengajuan orang tua (pola dan slot dalam satu kartu, daftar utama), lalu daftar slot. Form "+ Buat slot" di kepala.

    `luar_jam`: id slot yang punya pertemuan di luar jam tetap guru (ditandai, tidak diblokir).
    `pola`: entri pola 'diajukan' (token `pola_setujui` / `pola_tolak` / `tawar` per id pola).
    `anak`: {order_id: (siswa_id, nama atau None)} untuk kolom Anak. `anak_slot`: {slot_id: (siswa_id, nama)} untuk
    status "Terisi · nama". `pilihan`: {pola_id: {"bisa": guru yang jam pilihan masih kosong, "chips": {guru: jam}}};
    None per pola = data tak terbaca (Setujui tanpa pra-pilih dan tautan tawaran terpisah).
    """
    return (_kartu_pengajuan(antrean, pola, guru, token, anak, pilihan)
            + _kartu_daftar(slot, guru, token, luar_jam=luar_jam, pekan=pekan, anak_slot=anak_slot)
            + ("" if guru else _kartu_tanpa_guru()))
