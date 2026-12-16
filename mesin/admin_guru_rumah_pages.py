"""Renderer halaman "Guru" (P12): daftar guru les, buat akun guru, dan detail guru bertab.

Murni: masukan DTO ``admin_guru_baca`` dan token formulir yang sudah dibentuk lapisan HTTP;
keluaran ``str`` HTML tanpa I/O dan tanpa JavaScript. Semua nilai dinamis di-escape di sini.

Tabel daftar memakai kelas ``admin-tabel admin-tabel-kartu`` dengan ``data-l`` per sel supaya di
lebar 390 px tidak ada aksi yang harus digeser. Istilah UI: Guru, Anak, Lembaga, Paket Belajar.
Form yang dipindah ke sini adalah form yang sudah ada: kontak WhatsApp guru, rekening honor,
kelas yang diajar, ruang kelas Private, dan tambah guru ke lembaga. Field, action, CSRF, dan sandi
admin tidak berubah; modul ini hanya menaruhnya di tempat baru.
"""
from __future__ import annotations

from datetime import datetime, timedelta
from typing import Mapping, Optional, Sequence, Tuple

import admin_guru_akun as G
import guru_honor_dasar as hd
import admin_guru_akun_pages as lama
import admin_guru_baca as B
import admin_guru_bintang_pages as bintang_ui
import admin_guru_pekan as guru_pekan
import admin_guru_terakhir
import admin_labels as L
import nama_akun as nama_akun_mod
import admin_pola
import admin_usage_heatmap as heat
from admin_guru_tab import TAB_AKUN, tab_guru
from admin_komponen import e, lipat_aksi
from learning_profile import label_kelas_sekolah

WIB_SELISIH = timedelta(hours=7)  # dibayar_pada disimpan sebagai waktu UTC naif

RUTE = "/admin?section=guru"
RUTE_BUAT = RUTE + "&buat=1"
RUTE_PEMAKAIAN = "/admin/pemakaian"
RUTE_HONOR = "/admin/honor"
RUTE_KETERSEDIAAN = "/admin/jadwal/kapasitas"
RUTE_RUANG = "/admin/kelas/ruang-guru"
RUTE_LEMBAGA = "/admin/lembaga"
RUTE_PENGHARGAAN = "/admin/guru/penghargaan"
COPY_PENGHARGAAN = 'Penghargaan dicatat. Guru melihat lencana "%s" di Panel Guru.'
RUTE_ANAK = "/admin?section=siswa"
RUTE_AKUN_LAMA = RUTE_ANAK + "&filter=akun_lama"
JUDUL = "Guru"
SUBJUDUL = "Guru les yang bisa masuk ke aplikasi, lembaganya, jadwal, dan pemakaiannya."
JUDUL_BUAT = "Buat akun guru"
SUBJUDUL_BUAT = "Akun untuk guru les. Guru langsung bisa masuk setelah dimasukkan ke lembaga."
COPY_BACA_SAJA = "Tampilan baca-saja. Masuk melalui formulir pengelola untuk mengubah data."
COPY_KOSONG = "Belum ada guru"
COPY_KOSONG_LANGKAH = "Buat akun guru pertama, lalu masukkan ke lembaga."
COPY_KOSONG_FILTER = "Ganti filter."
COPY_AKUN_LAMA = "akun lama (sebelum 23 Nov) tidak ada di sini."
COPY_GALAT_DAFTAR_JUDUL = "Daftar guru tidak bisa dimuat"
COPY_GALAT_DAFTAR_KALIMAT = "Berkas akun sedang dikunci oleh proses lain. Coba lagi."
COPY_BELUM_AKTIF = "—"
COPY_AKUN_LAMA_TAUTAN = "Lihat di Anak & orang tua \u203a Akun lama"
COPY_TANPA_JADWAL = "Jadwal tetap belum bisa dibaca sekarang."
COPY_TANPA_PEMAKAIAN = "Pemakaian belum bisa dibaca sekarang."
COPY_TANPA_TERAKHIR = "Terakhir mengajar belum bisa dibaca sekarang."
COPY_BELUM_MENGAJAR = "Belum pernah"
COPY_TANPA_HONOR = "Honor belum bisa dibaca sekarang."
COPY_HONOR_MATI = "Sakelar honor sedang mati. Rekap dan rekening diatur di Pengaturan les."
COPY_BELUM_LEMBAGA = "Guru ini belum bisa menerima murid."
COPY_GALAT_DETAIL_JUDUL = "Detail guru tidak bisa dimuat"
COPY_GALAT_DETAIL_KALIMAT = "Coba lagi sebentar lagi."
COPY_TIDAK_ADA_PERHATIAN = "Tidak ada yang perlu ditangani"
COPY_TANPA_MURID = "Belum ada anak yang dipegang. Anak muncul setelah ditempatkan lewat Penempatan."
COPY_TANPA_JURNAL = "Belum ada perubahan status untuk guru ini."
COPY_RUANG_BELUM = "Belum diisi"
COPY_WA_PETUNJUK = "Dipakai untuk tawaran kelas pengganti dan notifikasi guru. Tidak pernah tampil ke murid atau orang tua."
LABEL_TAB = (
    ("ringkasan", "Ringkasan"),
    ("kelas", "Kelas & jadwal"),
    ("murid", "Murid"),
    ("honor", "Honor"),
    ("pemakaian", "Pemakaian"),
    ("riwayat", "Riwayat"),
)
TAB_DIKENAL = frozenset(kode for kode, _label in LABEL_TAB)
_LABEL_JURNAL = {"nonaktifkan": "Nonaktifkan", "aktifkan": "Aktifkan kembali"}


def samar_wa(wa: Optional[str]) -> str:
    """Nomor WhatsApp guru yang disamarkan (helper yang sama dengan halaman guru lama)."""
    return lama.samar_wa(wa)


def _wa_guru(wa: Optional[str], boleh_aksi: bool) -> str:
    """Detail guru (keputusan Pemilik 8 Des "WA lengkap"): nomor lengkap untuk admin yang boleh aksi; selain itu samar."""
    if wa and boleh_aksi:
        return "<b>%s</b>" % e("+" + "".join(c for c in str(wa) if c.isdigit()))
    return '%s <span class="admin-meta">(disamarkan)</span>' % e(samar_wa(wa))


def _rp(nilai) -> str:
    if type(nilai) is not int:
        return "\u2014"
    return "Rp{:,}".format(nilai).replace(",", ".")


def _kelas(rentang: Optional[Tuple[int, int]]) -> str:
    if not rentang:
        return B.COPY_SEMUA_KELAS
    return "%d\u2013%d" % (rentang[0], rentang[1])


def _kelas_anak(nilai) -> str:
    try:
        return label_kelas_sekolah(nilai)
    except ValueError:
        return "Kelas belum diisi"


def _hidden(nama: str, nilai) -> str:
    return '<input type="hidden" name="%s" value="%s">' % (e(nama), e(nilai))


def _sandi() -> str:
    return ('<label>Sandi admin saat ini<input type="password" name="reauth" required '
            'autocomplete="current-password"></label>')


def _kartu(judul: str, isi: str) -> str:
    return '<section class="admin-kartu"><h2>%s</h2>%s</section>' % (e(judul), isi)


def _kartu_tabel(judul: str, kepala: Sequence[str], baris: str, kaki: str, keterangan: str,
                 aksi: str = "") -> str:
    """Kartu tabel; `aksi` = HTML tombol di kepala (sudah di-escape pemanggil), kosong = tanpa tombol."""
    return (
        '<section class="admin-kartu admin-kartu-tabel"><div class="admin-kartu-kepala">'
        '<h2>%s</h2><span class="admin-meta">%s</span>%s</div>'
        '<div class="admin-tabel-wrap" tabindex="0" role="region" aria-label="%s">'
        '<table class="admin-tabel admin-tabel-kartu"><thead><tr>%s</tr></thead><tbody>%s</tbody></table></div>'
        '<div class="admin-kartu-kaki">%s</div></section>'
        % (e(judul), e(keterangan), aksi, e(judul), "".join(kepala), baris, kaki)
    )


def _chip(label: str, nada: str = "netral") -> str:
    return admin_pola.chip(label, nada)


def _lembaga(baris: B.BarisGuru) -> str:
    if baris.lembaga is None:
        return _chip(B.COPY_TANPA_LEMBAGA, "perhatian")
    nada = "baik" if baris.peran_lembaga == G.PERAN_KOORDINATOR else "netral"
    return _chip(baris.lembaga, nada)


def _sinyal(baris: B.BarisGuru) -> str:
    if baris.sinyal is None:
        return '<span class="admin-redup">\u2014</span>'
    return _chip(B.LABEL_SINYAL.get(baris.sinyal, baris.sinyal), B.NADA_SINYAL.get(baris.sinyal, "netral"))


def _per_hari(teks):
    hari = {}
    for blok in teks.split("; "):
        nama, _, jam = blok.partition(" ")
        hari.setdefault(nama, []).append(jam)
    return hari


def jadwal_harian(teks):
    return "<br>".join("%s %s" % (e(hari), " · ".join(e(j) for j in jam))
                       for hari, jam in _per_hari(teks).items())


def ringkas_jam(teks):
    """Ringkas blok WIB kanonik dari ringkas_blok."""
    if not teks or teks == B.COPY_TANPA_JADWAL:
        return B.COPY_TANPA_JADWAL
    hari = _per_hari(teks)
    total = 0
    for daftar in hari.values():
        for blok in daftar:
            try:
                awal, akhir = blok.split("–")
                jam, menit = map(int, awal.split("."))
                jam2, menit2 = map(int, akhir.split("."))
            except ValueError:
                return teks
            total += 60 * (jam2 - jam) + menit2 - menit
    jam, menit = divmod(total, 60)
    durasi = " ".join(x for x in (f"{jam} jam" if jam else "", f"{menit} menit" if menit else "") if x)
    return f"{len(hari)} hari · {durasi}"


def _jadwal_cell(baris: B.BarisGuru, tersedia: bool) -> str:
    if not tersedia:
        return '<span class="admin-redup">\u2014</span>'
    teks = baris.jadwal or B.COPY_TANPA_JADWAL
    if teks == B.COPY_TANPA_JADWAL:
        return '<span class="admin-redup">%s</span>' % e(teks)
    return jadwal_harian(teks)


def _terakhir_cell(baris: B.BarisGuru, gagal: bool) -> str:
    """Tanggal pertemuan selesai terbaru (WIB); kosong = belum pernah mengajar; gagal baca = strip."""
    if gagal:
        return '<span class="admin-redup" title="%s">—</span>' % e(COPY_TANPA_TERAKHIR)
    teks = admin_guru_terakhir.tanggal_wib(baris.terakhir_mengajar) if baris.terakhir_mengajar else ""
    return e(teks) if teks else '<span class="admin-redup">%s</span>' % e(COPY_BELUM_MENGAJAR)


def alamat_guru(id_akun: str) -> str:
    return "%s&id=%s" % (RUTE, id_akun)


def lencana_nonaktif(baris: B.BarisGuru) -> str:
    return " " + _chip("Nonaktif", "netral") if baris.nonaktif else ""


def _chip_filter(data: B.HalamanGuru) -> str:
    jumlah = dict(data.jumlah_filter)
    item = []
    for kode, label in B.LABEL_FILTER.items():
        if kode == "jadwal_belum" and not data.jadwal_tersedia:
            continue
        href = RUTE if kode == "semua" else "%s&status=%s" % (RUTE, kode)
        item.append(
            '<a class="admin-chip"%s href="%s">%s<span class="admin-cnt">%d</span></a>'
            % (' aria-current="true"' if data.saring == kode else "", e(href), e(label), jumlah.get(kode, 0))
        )
    return '<nav class="admin-chip-baris" aria-label="Filter guru">%s</nav>' % "".join(item)


def _sel_bintang(bintang, id_akun: str) -> str:
    return bintang_ui.sel_tabel(bintang, id_akun) if bintang is not None else '<span class="admin-redup">—</span>'


def _aktif_sejak(aktivitas: Optional[str], kini: Optional[str]) -> str:
    """"aktif N hari lalu" dari aktivitas sesi anak pemilik guru (tanggal di depan, UTC naif).

    Tanpa data (anak hanya lewat penempatan, belum ada sesi, atau tanggal tak terbaca) tampil strip, bukan klaim "tidak pernah aktif".
    """
    if not isinstance(aktivitas, str) or not isinstance(kini, str):
        return COPY_BELUM_AKTIF
    try:
        dulu = datetime.strptime(aktivitas[:10], "%Y-%m-%d").date()
        sekarang = datetime.strptime(kini[:10], "%Y-%m-%d").date()
    except ValueError:
        return COPY_BELUM_AKTIF
    selisih = (sekarang - dulu).days
    if selisih <= 0:
        return "aktif hari ini"
    return "aktif %d hari lalu" % selisih


def _baris_tabel(baris: B.BarisGuru, tersedia: bool, bintang=None, gagal_terakhir: bool = False,
                 kini: Optional[str] = None) -> str:
    return (
        '<tr>'
        '<td data-l="Guru"><a href="%s">%s</a>%s<span class="admin-sel-sub">%s</span></td>'
        '<td data-l="Lembaga">%s</td>'
        '<td data-l="Kelas">%s</td>'
        '<td data-l="Anak" data-angka>%d<span class="admin-sel-sub">%d Private · %d Mini</span></td>'
        '<td data-l="Jadwal tetap">%s</td>'
        '<td data-l="Pemakaian">%s</td>'
        '<td data-l="Terakhir mengajar">%s</td>'
        '<td data-l="Bintang">%s</td>'
        '<td data-l="Aksi" class="aksi"><a class="admin-tombol admin-tombol-sekunder admin-tombol-kecil" href="%s" aria-label="Buka guru %s">Buka</a></td>'
        '</tr>'
        % (
            e(alamat_guru(baris.id_akun)), e(baris.pengguna), lencana_nonaktif(baris),
            e(_aktif_sejak(baris.aktivitas_terakhir, kini)),
            _lembaga(baris), e(_kelas(baris.kelas)), baris.jumlah_anak, baris.jumlah_privat, baris.jumlah_mini,
            _jadwal_cell(baris, tersedia), _sinyal(baris), _terakhir_cell(baris, gagal_terakhir),
            _sel_bintang(bintang, baris.id_akun),
            e(alamat_guru(baris.id_akun)), e(baris.pengguna),
        )
    )


def _catatan_akun_lama(jumlah: int) -> str:
    if not jumlah:
        return ""
    return (
        '<p class="admin-meta">%d %s</p><p><a class="admin-tombol admin-tombol-sekunder admin-tombol-kecil" href="%s">%s</a></p>'
        % (jumlah, e(COPY_AKUN_LAMA), e(RUTE_AKUN_LAMA), e(COPY_AKUN_LAMA_TAUTAN))
    )


def render_galat_daftar() -> str:
    """Kartu galat daftar guru (mockup galatKartu): daftar yang gagal dibaca tidak menyamar sebagai daftar kosong."""
    return admin_pola.galat_kartu(COPY_GALAT_DAFTAR_JUDUL, COPY_GALAT_DAFTAR_KALIMAT)


def aksi_daftar(*, boleh_aksi: bool) -> str:
    """Satu pintu "+ Buat akun guru" di kanan atas kepala daftar; tanpa hak tulis tidak ada tombol."""
    if not boleh_aksi:
        return ""
    return '<a class="admin-tombol" href="%s">+ Buat akun guru</a>' % e(RUTE_BUAT)


def _kartu_terbaik(bintang, penghargaan: Optional[bintang_ui.KondisiPenghargaan]) -> str:
    if penghargaan is None:
        return bintang_ui.kartu(bintang, alamat_guru)
    return bintang_ui.kartu(bintang, alamat_guru, penghargaan, _form_penghargaan(penghargaan.token))


def _form_penghargaan(token) -> str:
    """Form "Beri penghargaan" untuk Guru terbaik (tinjauan terikat aksi, CSRF, sandi ulang); tanpa token = kosong."""
    if token is None:
        return ""
    csrf, tinjauan = token
    return ('<form method="post" action="%s" class="admin-form-pendek">%s%s%s'
            '<button class="admin-tombol" type="submit">Beri penghargaan</button></form>'
            % (e(RUTE_PENGHARGAAN), _hidden("csrf", csrf), _hidden("tinjauan", tinjauan), _sandi()))


def _banner_daftar(pesan: str, penghargaan: Optional[bintang_ui.KondisiPenghargaan]) -> str:
    if pesan != bintang_ui.PESAN_PENGHARGAAN or penghargaan is None:
        return ""
    return '<p class="admin-pesan" role="status">%s</p>' % e(COPY_PENGHARGAAN % penghargaan.judul)


def render_daftar(data: B.HalamanGuru, *, boleh_aksi: bool = True,
                  penghargaan: Optional[bintang_ui.KondisiPenghargaan] = None, pesan: str = "",
                  kini: Optional[str] = None) -> str:
    """Daftar guru les: chip filter (GET), tabel kartu, dan tautan akun lama; tombol buat ada di kepala (aksi_daftar)."""
    baca = "" if boleh_aksi else '<p class="admin-meta">%s</p>' % e(COPY_BACA_SAJA)
    baris = "".join(
        _baris_tabel(item, data.jadwal_tersedia, data.bintang, data.gagal_terakhir, kini) for item in data.item)
    if baris:
        tabel = _kartu_tabel(
            "Daftar guru",
            ('<th scope="col">Guru</th>', '<th scope="col">Lembaga</th>', '<th scope="col">Kelas</th>',
             '<th scope="col" data-angka>Anak</th>', '<th scope="col">Jadwal tetap</th>',
             '<th scope="col">Pemakaian</th>', '<th scope="col">Terakhir mengajar</th>',
             '<th scope="col">Bintang</th>', '<th scope="col">Aksi</th>'),
            baris, _catatan_akun_lama(data.jumlah_lama),
            "Diurutkan menurut nama. %d guru les." % data.total,
        )
    else:
        if data.saring == "semua":
            kosong = admin_pola.kosong(
                COPY_KOSONG, COPY_KOSONG_LANGKAH,
                ('<a class="admin-tautan" href="%s">+ Buat akun guru</a>' % e(RUTE_BUAT)) if boleh_aksi else "",
            )
        else:
            kosong = admin_pola.kosong("Tidak ada guru di filter ini", COPY_KOSONG_FILTER,
                                       '<a class="admin-tautan" href="%s">Tampilkan semua guru</a>' % e(RUTE))
        tabel = kosong + _catatan_akun_lama(data.jumlah_lama)
    peringatan = ("<p class=\"admin-meta\">%s</p>" % e(COPY_TANPA_PEMAKAIAN)) if data.gagal_pemakaian else ""
    terbaik = _kartu_terbaik(data.bintang, penghargaan) if data.bintang is not None and data.bintang.nama else ""
    return (tab_guru(TAB_AKUN) + _banner_daftar(pesan, penghargaan) + baca + peringatan + _chip_filter(data)
            + terbaik + tabel)


def render_buat(*, form: str, bulk: str, boleh_aksi: bool) -> str:
    """Halaman "Buat akun guru": jejak, form lama apa adanya, dan alur CSV yang sudah ada."""
    jejak = ('<p class="admin-jejak"><a href="%s">\u2190 Guru</a> \u203a Buat akun guru</p>' % e(RUTE))
    if not boleh_aksi:
        return jejak + '<p class="admin-meta">%s</p>' % e(COPY_BACA_SAJA)
    return jejak + form + bulk


def kepala_sub_html(data: B.DetailGuru) -> str:
    """Subjudul kepala detail (mockup): chip lembaga INLINE lalu "kelas … · aktif …" (teks di-escape)."""
    return "%s · %s" % (_lembaga(data.baris), e(ringkas_kepala(data)))


def _label_tab(kode: str, label: str, jumlah_murid: int) -> str:
    """Tab Murid memuat jumlah anak yang dipegang, seperti mockup "Murid (n)"."""
    return "%s (%d)" % (label, jumlah_murid) if kode == "murid" else label


def _tabs(id_akun: str, aktif: str, jumlah_murid: int = 0) -> str:
    butir = [
        (_label_tab(kode, label, jumlah_murid), "%s&tab=%s" % (alamat_guru(id_akun), kode), kode == aktif)
        for kode, label in LABEL_TAB
    ]
    return admin_pola.tab_baris("Bagian detail guru", butir)


def _stat(label: str, nilai: str, keterangan: str, aksi: str = "") -> str:
    return ('<div class="admin-stat"><h2>%s</h2><div><strong>%s</strong><span>%s</span></div>%s</div>'
            % (e(label), e(nilai), e(keterangan), aksi))


def _form_lembaga(data: B.DetailGuru, lembaga: Sequence[Tuple[int, str, str, str]]) -> str:
    if not lembaga:
        return ('<p class="admin-meta">Belum ada lembaga yang bisa menerima guru ini. '
                '<a class="admin-tautan" href="%s">Buka Lembaga</a></p>' % e(RUTE_LEMBAGA))
    form = "".join(
        '<form method="post" action="/admin/lembaga/anggota" class="admin-form-pendek">%s%s%s%s'
        '<button class="admin-tombol admin-tombol-sekunder" type="submit">Masukkan ke %s</button></form>'
        % (_hidden("csrf", csrf), _hidden("tinjauan", tinjauan),
           _hidden("lembaga_id", lembaga_id) + _hidden("guru", data.guru.pengguna), _sandi(), e(nama))
        for lembaga_id, nama, csrf, tinjauan in lembaga
    )
    return ('<p class="admin-meta">Masukkan guru ke lembaga yang sudah ada. Setiap aksi meminta sandi admin.</p>'
            '%s' % form)


def _form_wa(data: B.DetailGuru, token) -> str:
    """Form sunting nomor WA guru (field/action sama dengan form lama). Isian terisi nomor tersimpan supaya Simpan
    tanpa mengetik ulang tidak menghapus nomor; di luar form nomor hanya tampil disamarkan."""
    if token is None:
        return ""
    csrf, tinjauan = token
    tersimpan = '<p class="admin-meta">Kosongkan lalu simpan untuk menghapus nomor.</p>' if data.baris.wa else ""
    return (
        '%s<form method="post" action="/admin/guru/kontak" class="admin-form-pendek">%s%s'
        '<label>Nomor WhatsApp<input type="tel" name="wa" maxlength="32" value="%s" placeholder="0812... atau 628..."></label>'
        '<label>Sandi admin saat ini<input type="password" name="reauth" autocomplete="current-password" required></label>'
        '<button class="admin-tombol" type="submit">Simpan nomor WA</button></form>'
        % (tersimpan, _hidden("csrf", csrf), _hidden("tinjauan", tinjauan), e(data.baris.wa or ""))
    )


def _form_rekening(data: B.DetailGuru, token) -> str:
    return lama._form_rekening(token, data.rekening)


def _form_ruang(data: B.DetailGuru, token) -> str:
    if token is None:
        return '<p class="admin-meta">%s</p>' % e(COPY_BACA_SAJA)
    csrf, tinjauan = token
    nilai = data.ruang_kelas or ""
    return (
        '<form method="post" action="%s" class="admin-form-pendek">%s%s'
        '<label>Tautan ruang kelas Private<input type="url" inputmode="url" name="tautan" maxlength="200" '
        'autocomplete="off" placeholder="https://..." value="%s"></label>'
        '<button class="admin-tombol" type="submit">Simpan tautan</button></form>'
        % (e(RUTE_RUANG), _hidden("csrf", csrf), _hidden("tinjauan", tinjauan), e(nilai))
    )


def _form_kelas(data: B.DetailGuru, token) -> str:
    if token is None:
        catatan = COPY_BACA_SAJA if data.kelas_tersedia else ""
        return '<p class="admin-meta">Kelas diajar: %s. %s</p>' % (e(_kelas(data.kelas)), e(catatan))
    csrf, tinjauan = token
    a, b = data.kelas or (1, 6)
    opsi = lambda pilih: "".join(
        '<option value="%d"%s>%d</option>' % (k, " selected" if k == pilih else "", k) for k in range(1, 10)
    )
    return (
        '<form method="post" action="%s?aksi=guru_kelas" class="admin-form-pendek">%s%s'
        '<label>Kelas diajar dari<select name="kelas_min">%s</select></label>'
        '<label>sampai<select name="kelas_maks">%s</select></label>'
        '<button class="admin-tombol admin-tombol-sekunder" type="submit">Simpan kelas</button></form>%s'
        % (e(RUTE_KETERSEDIAAN), _hidden("csrf", csrf), _hidden("tinjauan", tinjauan),
           opsi(a), opsi(b), "" if data.kelas else '<p class="admin-meta">Belum diisi: semua kelas.</p>')
    )


def _perlu_perhatian(data: B.DetailGuru, *, boleh_aksi: bool) -> str:
    """Kartu "Perlu perhatian" (mockup, di sebelah Kontak): hanya butir yang datanya SUDAH dibaca ringkasan ini.

    Butir: jadwal tetap belum diisi, pemakaian turun, laporan belum dikirim, dan izin tanpa pengganti 28 hari ke depan.
    Tanpa butir, kartu tetap tampil dengan satu kalimat keadaan tenang (mockup).
    """
    butir = []
    if data.jadwal_tersedia and not data.jadwal and not data.jadwal_menunggu:
        butir.append(("Jadwal tetap belum diisi",
                      'Belum ada jam tetap, jadi tawaran kelas pengganti tidak bisa memakai jadwal ini. '
                      '<a class="admin-tautan" href="%s">Atur ketersediaan guru</a>.' % e(RUTE_KETERSEDIAAN)))
    if data.baris.sinyal == heat.SINYAL_TURUN:
        butir.append(("Pemakaian turun",
                      'Pemakaian delapan minggu terakhir lebih rendah dari periode sebelumnya. '
                      '<a class="admin-tautan" href="%s">Lihat ringkasan pemakaian</a>.' % e(RUTE_PEMAKAIAN)))
    butir.extend(_butir_pekan(data.pekan))
    if not butir:
        isi = '<p class="admin-meta">%s</p>' % e(COPY_TIDAK_ADA_PERHATIAN)
    else:
        isi = '<ol class="admin-perjalanan">%s</ol>' % "".join(
            '<li><span class="admin-titik"></span><span><strong>%s</strong> %s</span></li>' % (e(judul), teks)
            for judul, teks in butir
        )
    return '<section class="admin-kartu"><h2>Perlu perhatian</h2>%s</section>' % isi


COPY_PEKAN_BELUM = "belum terbaca"


def _stat_pekan(ringkas: Optional[guru_pekan.RingkasPekan]) -> str:
    if ringkas is None:
        return _stat("Pertemuan pekan ini", COPY_PEKAN_BELUM, "—")
    return _stat("Pertemuan pekan ini", "%d" % ringkas.pertemuan_pekan_ini, "%d izin pekan ini" % ringkas.izin_pekan_ini)


def _butir_pekan(ringkas: Optional[guru_pekan.RingkasPekan]) -> list:
    """Butir "Perlu perhatian" dari ringkasan pekan: laporan belum terkirim dan izin tanpa pengganti."""
    if ringkas is None:
        return []
    butir = []
    if ringkas.laporan_belum_dikirim:
        butir.append(("Laporan belum dikirim", "%d sesi selesai dalam %d hari terakhir belum punya laporan terkirim."
                      % (ringkas.laporan_belum_dikirim, guru_pekan.JENDELA_LAPORAN_HARI)))
    if ringkas.izin_tanpa_pengganti:
        butir.append(("Izin tanpa pengganti", "%d pertemuan dari izin yang disetujui belum punya pengganti."
                      % ringkas.izin_tanpa_pengganti))
    return butir


def _tindakan_akun(guru: G.GuruRingkas) -> str:
    """Kartu "Tindakan" tanpa Reset sandi/Keluarkan perangkat (kepala halaman) dan tanpa hapus login (Zona bahaya).

    Butir yang tersisa: tambah ke lembaga dan lihat anak. Tanpa butir = tanpa kartu.
    """
    lembaga = "" if guru.lembaga else '<a class="admin-tautan" href="%s">Tambah ke lembaga</a>' % e(RUTE_LEMBAGA)
    siswa = ('<a class="admin-tautan" href="/admin?section=keluarga&amp;id=%s">Lihat anak</a>' % e(guru.id_akun)
             if guru.jumlah_siswa else "")
    if not (lembaga or siswa):
        return ""
    return (
        '<section class="admin-kartu"><h2>Tindakan</h2><p class="admin-aksi-baca">%s%s</p>'
        '<p class="admin-meta">Setiap tindakan meminta sandi admin dan tercatat di Riwayat admin.</p></section>'
        % (lembaga, siswa))


COPY_HAPUS_LOGIN = "Hapus login: akun guru ini dihapus permanen dan tidak bisa masuk lagi."


def _hapus_login(guru: G.GuruRingkas) -> str:
    """Hapus login di Zona bahaya, di samping Nonaktifkan (temuan uji 16 Des 2026: admin mencarinya di sini).

    Guru yang masih terikat lembaga mendapat alasan + tautan Lembaga, bukan tautan hapus.
    """
    hapus = (
        lama.catatan_tahan_hapus(guru.peran_lembaga, guru.lembaga)
        if guru.lembaga else
        '<a class="admin-tautan admin-bahaya" href="%s">Tinjau penghapusan login</a>' % e(
            lama.alamat_tinjau("account_login_delete", guru.id_akun)))
    return '<p>%s</p>%s' % (e(COPY_HAPUS_LOGIN), hapus)


def _banner_belum_lembaga(data: B.DetailGuru, *, boleh_aksi: bool,
                          lembaga: Sequence[Tuple[int, str, str, str]]) -> str:
    """Banner Ringkasan (mockup): guru tanpa lembaga belum bisa menerima murid; form masuk lembaga tetap ber-sandi admin."""
    if data.baris.lembaga is not None:
        return ""
    form = _form_lembaga(data, lembaga) if boleh_aksi else ""
    return ('<section class="admin-kartu admin-catatan" role="status"><p><b>%s</b> %s</p>%s</section>'
            % (e("Belum masuk lembaga."), e(COPY_BELUM_LEMBAGA), form))


def _ringkasan(data: B.DetailGuru, *, boleh_aksi: bool, kontak_token, ruang_token,
               lembaga: Sequence[Tuple[int, str, str, str]]) -> str:
    baris = data.baris
    banner = _banner_belum_lembaga(data, boleh_aksi=boleh_aksi, lembaga=lembaga)
    peringatan = _perlu_perhatian(data, boleh_aksi=boleh_aksi)
    stat = '<div class="admin-grid-stat">%s</div>' % "".join((
        _stat("Anak dipegang", "%d" % data.total_anak, "%d Private · %d Mini" % (baris.jumlah_privat, baris.jumlah_mini)),
        _stat("Jadwal tetap", ringkas_jam(data.jadwal).replace(" jam", "\u00a0jam").replace(" menit", "\u00a0menit"),
              ("menunggu putusan" if data.jadwal_menunggu else "berlaku") if data.jadwal
              else "belum diatur",
              '<a class="admin-tombol admin-tombol-sekunder admin-tombol-kecil" href="%s&amp;tab=kelas">Lihat jadwal</a>'
              % e(alamat_guru(data.guru.id_akun))),
        _stat_pekan(data.pekan),
        _stat("Pemakaian", B.LABEL_SINYAL.get(data.sinyal or "", "\u2014"), "8 minggu terakhir"),
    ))
    kontak = (
        '<dl class="admin-rincian"><dt>WhatsApp guru</dt><dd>%s</dd>'
        '<dt>Ruang kelas Private</dt><dd>%s</dd></dl>'
        '<p class="admin-meta">%s</p>'
        % (_wa_guru(baris.wa, boleh_aksi), e(data.ruang_kelas or COPY_RUANG_BELUM), e(COPY_WA_PETUNJUK))
    )
    if boleh_aksi and kontak_token is not None:
        kontak += ('<details class="admin-lipat-kecil"><summary>Ubah nomor WhatsApp guru\u2026</summary>%s</details>'
                   % _form_wa(data, kontak_token))
    dua_kolom = '<div class="admin-dua-kolom">%s%s</div>' % (
        _kartu("Kontak & ruang kelas", kontak + _form_ruang(data, ruang_token)), peringatan)
    return (
        banner + stat + dua_kolom
        + (_tindakan_akun(data.guru) if boleh_aksi and not baris.nonaktif else "")
        + lama._tautan_jurnal(data.guru)
    )


COPY_PEKAN_KOSONG = "Belum ada pertemuan pekan ini."
LABEL_STATUS_PERTEMUAN = {
    "mendatang": ("terjadwal", "baik"),
    "berlangsung": ("berlangsung", "baik"),
    "selesai": ("selesai", "netral"),
    "dibatalkan": ("dibatalkan", "netral"),
    "jadwal_ulang": ("jadwal diulang", "nanti"),
}


def _waktu_pertemuan(wib: datetime) -> str:
    """"Sen 8 Des, 16.00" (WIB), seperti kolom Waktu di mockup."""
    return "%s %d %s, %02d.%02d" % (L.HARI[wib.weekday()][:3], wib.day, L.BULAN[wib.month - 1], wib.hour, wib.minute)


def _status_pertemuan(p: guru_pekan.PertemuanPekan) -> str:
    if p.butuh_pengganti:
        return _chip("izin · cari pengganti", "perhatian")
    label, nada = LABEL_STATUS_PERTEMUAN.get(p.status, (p.status, "netral"))
    return _chip(label, nada)


def _baris_pertemuan(p: guru_pekan.PertemuanPekan) -> str:
    judul = p.judul.replace(": ", " · ", 1)
    return ('<tr><td data-l="Waktu">%s</td><td data-l="Kelas">%s</td><td data-l="Status">%s</td></tr>'
            % (e(_waktu_pertemuan(p.wib)), e(judul), _status_pertemuan(p)))


def _kartu_pekan(data: B.DetailGuru) -> str:
    """Tabel "Pertemuan pekan ini" (mockup): baca dari ringkasan pekan yang sama dengan Ringkasan; tanpa data = strip."""
    aksi = '<a class="admin-tombol admin-tombol-sekunder admin-tombol-kecil" href="%s">Buka Ketersediaan guru</a>' % (
        e(RUTE_KETERSEDIAAN))
    ringkas = data.pekan
    if ringkas is not None and ringkas.pertemuan:
        return _kartu_tabel(
            "Pertemuan pekan ini",
            ('<th scope="col">Waktu</th>', '<th scope="col">Kelas</th>', '<th scope="col">Status</th>'),
            "".join(_baris_pertemuan(p) for p in ringkas.pertemuan), "", "", aksi,
        )
    teks = COPY_PEKAN_BELUM if ringkas is None else COPY_PEKAN_KOSONG
    return ('<section class="admin-kartu"><div class="admin-kartu-kepala"><h2>Pertemuan pekan ini</h2>%s</div>'
            '<p class="admin-meta">%s</p></section>' % (aksi, e(teks)))


def _kelas_jadwal(data: B.DetailGuru, kelas_token) -> str:
    if not data.jadwal_tersedia:
        isi_jadwal = '<p class="admin-meta">%s</p>' % e(COPY_TANPA_JADWAL)
    else:
        isi_jadwal = (
            '<dl class="admin-rincian"><dt>Jadwal tetap</dt><dd>%s</dd>'
            '<dt>Usulan menunggu</dt><dd>%s</dd></dl>'
            '<p class="admin-meta"><a class="admin-tombol admin-tombol-sekunder admin-tombol-kecil" href="%s">Buka Ketersediaan guru</a> '
            'untuk melihat dan mengubah grid minggu.</p>'
            % (jadwal_harian(data.jadwal) if data.jadwal else e(B.COPY_TANPA_JADWAL), "Ya" if data.jadwal_menunggu else "Tidak",
               e(RUTE_KETERSEDIAAN))
        )
    return (_kartu("Kelas yang diajar", _form_kelas(data, kelas_token)) + _kartu_pekan(data)
            + _kartu("Jadwal tetap", isi_jadwal))


def _paket_teks(paket: Optional[str]) -> str:
    """Nama paket anak di tab Murid; tanpa penempatan = strip (mockup)."""
    return e(paket) if paket else '<span class="admin-redup">—</span>'


def _murid(data: B.DetailGuru) -> str:
    if not data.anak:
        return admin_pola.kosong("Belum ada murid", COPY_TANPA_MURID,
                                 '<a class="admin-tautan" href="/admin/kelas/penempatan-murid">Buka penempatan</a>')
    baris = "".join(
        '<tr><td data-l="Anak"><a href="%s&amp;id=%d">%s</a></td>'
        '<td data-l="Kelas">%s</td>'
        '<td data-l="Paket">%s</td>'
        '<td data-l="Aksi" class="aksi"><a class="admin-tombol admin-tombol-sekunder admin-tombol-kecil" href="%s&amp;id=%d" aria-label="Buka anak %s">Buka</a></td>'
        '</tr>'
        % (e(RUTE_ANAK), item.id, e(item.nama), e(_kelas_anak(item.kelas)), _paket_teks(item.paket),
           e(RUTE_ANAK), item.id, e(item.nama))
        for item in data.anak
    )
    return _kartu_tabel(
        "Anak yang dipegang",
        ('<th scope="col">Anak</th>', '<th scope="col">Kelas</th>', '<th scope="col">Paket</th>',
         '<th scope="col">Aksi</th>'),
        baris, "", "%d anak." % data.total_anak,
    )


KELAS_TOMBOL_KECIL = "admin-tombol admin-tombol-sekunder admin-tombol-kecil"


def _label_periode(periode) -> str:
    """"Desember 2026" dari periode "2026-12"; nilai tak terbaca ditampilkan apa adanya."""
    try:
        bulan = datetime.strptime(str(periode), "%Y-%m")
    except ValueError:
        return str(periode or "")
    return "%s %d" % (L.BULAN_PENUH[bulan.month - 1], bulan.year)


def _tanggal_bayar(periode, tanggal_bayar) -> str:
    """Tanggal transfer honor: tanggal_bayar di bulan sesudah periode ("2026-12" + 5 = "5 Jan 2027")."""
    try:
        bulan = datetime.strptime(str(periode), "%Y-%m")
        hari = int(tanggal_bayar)
    except (TypeError, ValueError):
        return COPY_BELUM_AKTIF
    tahun, nomor_bulan = (bulan.year + 1, 1) if bulan.month == 12 else (bulan.year, bulan.month + 1)
    return "%d %s %d" % (hari, L.BULAN[nomor_bulan - 1], tahun)


def _rekening_samar(rek: Optional[Mapping]) -> str:
    """Empat digit terakhir lewat helper masking yang sama dengan Panel Guru; tanpa nomor = strip."""
    nomor = (rek or {}).get("nomor_rekening") or ""
    return hd.masking(nomor) if nomor else COPY_BELUM_AKTIF


def _tanggal_utc_wib(nilai) -> str:
    """"5 Des 2026" dari waktu UTC naif (dibayar_pada) dalam WIB; tak terbaca = strip."""
    try:
        waktu = datetime.strptime(str(nilai)[:19], "%Y-%m-%dT%H:%M:%S") + WIB_SELISIH
    except ValueError:
        return COPY_BELUM_AKTIF
    return "%d %s %d" % (waktu.day, L.BULAN[waktu.month - 1], waktu.year)


def _stat_rekening(data: B.DetailGuru, rekening_token) -> str:
    """Stat Rekening honor: hanya empat digit; "Ubah" membuka form rekening yang sudah ada (sandi tetap)."""
    nilai = _rekening_samar(data.rekening)
    if rekening_token is None:
        return _stat("Rekening honor", nilai, COPY_BACA_SAJA)
    return _stat("Rekening honor", nilai, "",
                 lipat_aksi("Ubah", KELAS_TOMBOL_KECIL, _form_rekening(data, rekening_token)))


def _stat_honor(rekap: Mapping) -> str:
    """Stat periode berjalan (dibayar tanggal bayar bulan berikutnya) dan jumlah sesi yang dihitung."""
    periode = rekap.get("periode")
    return "".join((
        _stat("%s (berjalan)" % _label_periode(periode), _rp(rekap.get("total_rupiah")),
              "dibayar " + _tanggal_bayar(periode, rekap.get("tanggal_bayar"))),
        _stat("Sesi dihitung", "%d" % int(rekap.get("jumlah_sesi") or 0), "setelah laporan terkirim"),
    ))


def _riwayat_honor(riwayat: Sequence[Mapping]) -> str:
    """Riwayat pembayaran sebagai garis waktu (sesuai mockup); tanggal transfer dari dibayar_pada."""
    if not riwayat:
        return _kartu("Riwayat pembayaran", '<p class="admin-meta">Belum ada pembayaran tercatat.</p>')
    butir = "".join(
        '<li><span class="admin-titik"></span><span><strong>%s · %s</strong><br>'
        '<span class="admin-meta">%d sesi · ditransfer %s</span></span></li>'
        % (e(_label_periode(item.get("periode"))), e(_rp(item.get("total_rupiah"))),
           int(item.get("jumlah_sesi") or 0), e(_tanggal_utc_wib(item.get("dibayar_pada"))))
        for item in riwayat
    )
    return _kartu("Riwayat pembayaran", '<ol class="admin-perjalanan">%s</ol>' % butir)


def _honor(data: B.DetailGuru, rekening_token) -> str:
    if not data.honor_aktif:
        return (_kartu("Honor", '<p class="admin-meta">%s</p>' % e(COPY_HONOR_MATI))
                + _kartu("Rekening honor", '<p class="admin-meta">Rekening diisi setelah sakelar honor hidup.</p>'))
    rekap = data.honor
    stat = _stat_honor(rekap) if rekap is not None else ""
    catatan = "" if rekap is not None else '<p class="admin-meta">%s</p>' % e(COPY_TANPA_HONOR)
    return (
        '<p><a class="%s" href="%s">Buka Honor Guru</a></p>' % (KELAS_TOMBOL_KECIL, e(RUTE_HONOR))
        + catatan
        + '<div class="admin-grid-stat">%s%s</div>' % (stat, _stat_rekening(data, rekening_token))
        + _riwayat_honor(data.honor_riwayat)
    )


def _batang_pemakaian(minggu: Sequence[object]) -> str:
    """Batang sesi dibuat per minggu (WIB), tinggi dari minggu terbanyak; angka sesi tampil di bawah tiap batang."""
    maks = max([m.sesi_dibuat for m in minggu] + [1])
    batang = "".join(
        '<li class="admin-batang"><span class="admin-batang-isi" style="height:%d%%"></span>'
        '<span class="admin-sr">Minggu %s: %d sesi dibuat</span></li>'
        % (round(100 * m.sesi_dibuat / maks), m.senin.isoformat(), m.sesi_dibuat)
        for m in minggu
    )
    angka = "".join(
        '<li class="admin-batang" style="align-items:flex-start;justify-content:center">'
        '<span class="admin-meta">%d</span></li>' % m.sesi_dibuat
        for m in minggu
    )
    return (
        '<ol class="admin-batang-grafik" aria-label="Sesi dibuat per minggu">%s</ol>'
        '<ol class="admin-batang-grafik" style="height:auto;margin-top:6px" aria-hidden="true">%s</ol>'
        % (batang, angka)
    )


def _kalimat_sinyal(sinyal: Optional[str]) -> str:
    """Sinyal pemakaian dengan kalimat perbandingan dua minggu (sesuai mockup) dan tautan ringkasan semua guru."""
    chip = admin_pola.chip(B.LABEL_SINYAL.get(sinyal or "", "—"), B.NADA_SINYAL.get(sinyal or "", "netral"))
    return ('<p class="admin-meta">Sinyal: %s · membandingkan 2 minggu terakhir dengan 2 minggu sebelumnya. '
            '<a class="admin-tautan" href="%s">Ringkasan semua guru</a>.</p>' % (chip, e(RUTE_PEMAKAIAN)))


def _pemakaian(data: B.DetailGuru) -> str:
    judul = "Sesi per minggu · 8 minggu"
    if data.pemakaian is None:
        return _kartu(judul, '<p class="admin-meta">%s</p>' % e(COPY_TANPA_PEMAKAIAN))
    return _kartu(judul, _batang_pemakaian(data.pemakaian.minggu) + _kalimat_sinyal(data.sinyal))


def _li_jurnal(item, peta_nama) -> str:
    return ('<li><span class="admin-titik"></span><span><strong>%s</strong><br>'
            '<span class="admin-meta">%s, oleh %s, revisi %d</span></span></li>'
            % (e(_LABEL_JURNAL.get(item.aksi, item.aksi)), e(admin_pola.tanggal_wib(item.pada)),
               nama_akun_mod.nama_html(item.oleh, peta_nama), item.revisi))


def _li_tambahan(entri: dict, peta_nama) -> str:
    """Entri jadwal tetap disetujui / masuk lembaga (mockup): judul · isi, lalu tanggal dan pelaku bila ada."""
    judul = e(entri["judul"]) + (" · " + e(entri["isi"]) if entri["isi"] else "")
    meta = e(admin_pola.tanggal_wib(entri["pada"]))
    if entri["oleh"]:
        meta += ", oleh %s" % nama_akun_mod.nama_html(entri["oleh"], peta_nama)
    return ('<li><span class="admin-titik"></span><span><strong>%s</strong><br>'
            '<span class="admin-meta">%s</span></span></li>' % (judul, meta))


def _riwayat(data: B.DetailGuru, peta_nama) -> str:
    if data.gagal_jurnal:
        return admin_pola.galat("Jurnal status guru belum terbaca", "Coba lagi beberapa saat.")
    entri = [(item.pada, _li_jurnal(item, peta_nama)) for item in data.jurnal]
    entri += [(x["pada"], _li_tambahan(x, peta_nama)) for x in data.riwayat_tambahan]
    if not entri:
        return admin_pola.kosong("Belum ada riwayat", COPY_TANPA_JURNAL,
                                 '<a class="admin-tautan" href="%s">Buka Riwayat admin</a>'
                                 % e("/admin?section=riwayat&sumber=guru"))
    urut = sorted(entri, key=lambda pasangan: pasangan[0] or 0, reverse=True)
    butir = "".join(html for _pada, html in urut)
    return _kartu(
        "Riwayat status guru",
        '<ol class="admin-perjalanan">%s</ol>'
        '<p class="admin-meta">Jejak nonaktifkan dan aktifkan kembali.</p>' % butir,
    )


def render_galat_detail() -> str:
    """Kartu galat detail guru (mockup galatKartu): detail yang gagal dibaca tidak menyamar sebagai halaman kosong."""
    return admin_pola.galat_kartu(COPY_GALAT_DETAIL_JUDUL, COPY_GALAT_DETAIL_KALIMAT)


def _tombol_nonaktifkan(g: G.GuruRingkas) -> str:
    """Tombol Nonaktifkan guru (mockup S3): koordinator ditahan, guru lain menuju alur nonaktif yang sudah ada."""
    if g.peran_lembaga == G.PERAN_KOORDINATOR:
        return ('<button type="button" class="admin-tombol admin-bahaya" disabled>Nonaktifkan guru\u2026</button>'
                + lama._tautan_nonaktifkan(g))
    return ('<a class="admin-tombol admin-bahaya" href="%s?id=%s">Nonaktifkan guru\u2026</a>'
            % (e(lama.RUTE_NONAKTIFKAN), e(g.id_akun)))


def _zona_bahaya(data: B.DetailGuru, boleh_aksi: bool, peta_nama) -> str:
    if not boleh_aksi:
        return ""
    if data.baris.nonaktif:
        isi = lama._kartu_nonaktif(data.guru, peta_nama)
    else:
        isi = ('<p>Nonaktifkan: guru keluar dari semua perangkat dan tidak muncul di penempatan baru. '
               'Anak dan jadwal tidak dihapus, dan tindakan bisa dibatalkan.</p>%s%s'
               % (_tombol_nonaktifkan(data.guru), _hapus_login(data.guru)))
    return admin_pola.zona_bahaya("Zona bahaya", isi)


COPY_PESAN_DETAIL = {
    "kontak": "Nomor WhatsApp guru tersimpan.",
    "rekening": "Rekening honor guru diperbarui.",
    "ruang": "Tautan ruang kelas Private tersimpan.",
    "kelas": "Kelas yang diajar tersimpan.",
    "lembaga": "Guru dimasukkan ke lembaga.",
}


def _banner_detail(pesan: str) -> str:
    """Banner hasil simpan di detail guru; kode yang tidak dikenal tidak menampilkan apa pun."""
    copy = COPY_PESAN_DETAIL.get(pesan)
    return '<p class="admin-pesan" role="status">%s</p>' % e(copy) if copy else ""


def render_detail(
    data: B.DetailGuru,
    *,
    tab: str = "ringkasan",
    boleh_aksi: bool = False,
    kontak_token=None,
    rekening_token=None,
    kelas_token=None,
    ruang_token=None,
    lembaga: Sequence[Tuple[int, str, str, str]] = (),
    pesan: str = "",
    peta_nama,
) -> str:
    """Detail guru bertab GET tanpa JavaScript; tab tak dikenal jatuh ke Ringkasan. `peta_nama` dibaca HTTP."""
    aktif = tab if tab in TAB_DIKENAL else "ringkasan"
    isi = {
        "ringkasan": lambda: _ringkasan(data, boleh_aksi=boleh_aksi, kontak_token=kontak_token,
                                        ruang_token=ruang_token, lembaga=lembaga),
        "kelas": lambda: _kelas_jadwal(data, kelas_token),
        "murid": lambda: _murid(data),
        "honor": lambda: _honor(data, rekening_token),
        "pemakaian": lambda: _pemakaian(data),
        "riwayat": lambda: _riwayat(data, peta_nama),
    }[aktif]()
    banner = _banner_detail(pesan)
    return (
        '<p class="admin-jejak"><a href="%s">\u2190 Guru</a> \u203a %s</p>'
        % (e(RUTE), e(data.baris.pengguna))
        + banner + _tabs(data.guru.id_akun, aktif, data.total_anak) + isi
        + _zona_bahaya(data, boleh_aksi, peta_nama)
    )


def aksi_kepala(data: B.DetailGuru, *, boleh_aksi: bool) -> str:
    """Aksi kepala detail: reset sandi dan keluarkan perangkat memakai halaman tinjau yang sudah ada."""
    if not boleh_aksi or data.baris.nonaktif:
        return ""
    return (
        '<a class="admin-tombol admin-tombol-sekunder" href="%s">Reset sandi</a>'
        '<a class="admin-tombol admin-tombol-sekunder" href="%s">Keluarkan perangkat</a>'
        % (e(lama.alamat_tinjau("account_password_reset", data.guru.id_akun)),
           e(lama.alamat_tinjau("account_session_revoke", data.guru.id_akun)))
    )


def _tanggal_iso(aktivitas: Optional[str]) -> str:
    """"4 Des 2026" dari awalan tanggal ISO (YYYY-MM-DD); tanpa data = strip."""
    try:
        tanggal = datetime.strptime(aktivitas[:10], "%Y-%m-%d")
    except (TypeError, ValueError):
        return COPY_BELUM_AKTIF
    return "%d %s %d" % (tanggal.day, L.BULAN[tanggal.month - 1], tanggal.year)


def ringkas_kepala(data: B.DetailGuru) -> str:
    """Subjudul kepala detail (mockup): kelas dan tanggal aktif terakhir, teks biasa; lembaga ada di chip kepala."""
    bagian = ["kelas " + _kelas(data.baris.kelas) if data.baris.kelas else "semua kelas",
              "aktif " + _tanggal_iso(data.baris.aktivitas_terakhir)]
    if data.baris.nonaktif:
        bagian.append("nonaktif")
    return " · ".join(bagian)
