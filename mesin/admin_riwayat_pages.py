"""Tampilan riwayat admin: gabungan baru dan tiga tampilan lama (tindakan, batch, AI).

Nama field filter lama (aksi, mulai, selesai, actor_id, status) dan nilai aksi tidak
berubah; form tetap GET agar tautan filter dan paginasi lama tetap berlaku. Tampilan
gabungan memakai field `jenis`, `mulai`, `selesai`, dan `oleh`.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from urllib.parse import urlencode

import admin_guru_akun_pages as P
import admin_labels as L
import admin_pola
import auth
import nama_akun as nama_akun_mod
from admin_daftar_pages import kartu_tabel
from admin_komponen import badge_status, e, opsi, pager, waktu

LABEL_AKSI = {
    "account_password_reset": "Reset sandi",
    "account_session_revoke": "Cabut sesi",
    "account_login_delete": "Hapus login",
    "account_teacher_create": "Buat guru",
    "student_login_create": "Buat login murid",
    "student_level_update": "Ubah level soal (akun lama)",
    "student_school_grade_update": "Ubah kelas sekolah", "student_delete": "Hapus siswa kosong",
    "registration_config_update": "Ubah pendaftaran",
}
LABEL_AKSI_AI = {"ai_settings_update": "Ubah pengaturan AI", "ai_synthetic_test": "Tes koneksi AI"}
LABEL_AKSI_BATCH = {
    "account_teacher_create": "Buat guru", "account_password_reset": "Reset sandi",
    "account_session_revoke": "Cabut sesi",
}
LABEL_TARGET = {
    "account": "akun", "account_candidate": "akun baru", "student": "siswa",
    "registration_config": "pengaturan pendaftaran",
}
RENTANG_CEPAT = (("Hari ini", 1), ("7 hari", 7), ("30 hari", 30))
STATUS_BATCH = ("ready", "running", "partial", "stopped", "succeeded", "attention")
CATATAN_RIWAYAT = (
    '<p class="admin-meta">Riwayat dimulai saat fitur aktif; bukan semua aktivitas belajar. '
    'Tidak ada kejadian lama yang direka ulang. ID ditampilkan lengkap dan dapat dipilih untuk disalin.</p>'
)
# Harus sama dengan `admin_riwayat_gabungan.JENIS` (modul itu mengimpor halaman ini, jadi tak bisa diimpor balik).
JENIS_GABUNGAN = ("Semua", "Pembayaran", "Akun", "Jadwal", "Harga", "Sakelar", "Status guru", "Batch", "AI")
# Jenis yang chip-nya disembunyikan bila section terkait dijadwalkan mati (DROP AI); data lamanya tetap ada.
SECTION_JENIS_GABUNGAN = {"AI": "ai"}
# Satu catatan kecil di bawah daftar gabungan.
CATATAN_GABUNGAN = '<p class="admin-meta">Perubahan lembaga dan aturan honor belum tercatat di riwayat.</p>'


def nav_riwayat(aktif=None) -> str:
    """Satu tautan kembali ke daftar Riwayat admin (dipakai halaman detail batch dan status guru).

    `aktif` tidak lagi dipakai: lima tab sudah digantikan satu daftar dengan chip Jenis. Parameter
    dipertahankan karena `admin_pages` memanggil dengan argumen ini."""
    return '<p class="admin-jejak"><a class="admin-tautan" href="/admin?section=riwayat">Riwayat admin</a></p>'


def _kepala(*nama) -> tuple:
    return tuple('<th scope="col">%s</th>' % e(x) for x in nama)


def _filter_bersih(filter_data, diizinkan):
    return {k: v for k, v in (filter_data or {}).items() if k in diizinkan}


def _rentang_cepat(dasar, filter_data, sekarang=None) -> str:
    """Tautan GET yang mengisi ``mulai``/``selesai`` (tanggal WIB) dan mempertahankan filter lain."""
    hari = (sekarang or datetime.now(L.WIB)).astimezone(L.WIB).date()
    tautan = []
    for label, jumlah in RENTANG_CEPAT:
        mulai = (hari - timedelta(days=jumlah - 1)).isoformat()
        query = list(dasar) + [
            (kunci, nilai) for kunci, nilai in (filter_data or {}).items()
            if nilai and kunci not in ("mulai", "selesai", "section", "sumber", "halaman")
        ] + [("mulai", mulai), ("selesai", hari.isoformat())]
        aktif = (filter_data or {}).get("mulai") == mulai and (filter_data or {}).get("selesai") == hari.isoformat()
        tautan.append('<a class="admin-chip"%s href="/admin?%s">%s</a>' % (
            ' aria-current="true"' if aktif else "", e(urlencode(query)), e(label)))
    return '<nav class="admin-chip-baris admin-rentang-cepat" aria-label="Rentang cepat">%s</nav>' % "".join(tautan)


def _chip_jenis(filter_data) -> str:
    """Filter chip Jenis tindakan (GET); mempertahankan filter tanggal dan pelaku yang sedang aktif.

    Jenis entri riwayat = aksi yang tercatat (`LABEL_AKSI`), jadi chip memakai kunci filter `aksi` yang sudah
    dilayani server. Bila data tidak mengenal aksi itu, tindakan tak bisa disaring lewat chip ini."""
    kini = (filter_data or {}).get("aksi", "")
    lain = [(kunci, nilai) for kunci, nilai in (filter_data or {}).items()
            if nilai and kunci in ("actor_id", "mulai", "selesai")]
    tautan = [("Semua", "")] + [(label, kode) for kode, label in LABEL_AKSI.items()]
    chip = []
    for label, kode in tautan:
        query = [("section", "riwayat")] + ([("aksi", kode)] if kode else []) + lain
        chip.append('<a class="admin-chip admin-chip-jenis"%s href="/admin?%s">%s</a>' % (
            ' aria-current="true"' if kode == kini else "", e(urlencode(query)), e(label)))
    return ('<nav class="admin-chip-baris admin-jenis-riwayat" aria-label="Jenis tindakan">'
            '<span class="admin-meta">Jenis</span>%s</nav>' % "".join(chip))


def _form_filter(tersembunyi, isi, tombol, rentang="", *, kartu=True) -> str:
    """Satu baris filter GET; penyaring selalu aksi sekunder (aksi utama halaman tetap satu).

    `kartu=False` = baris tanpa kartu, seperti mockup riwayat gabungan.
    """
    kelas = ("admin-kartu " if kartu else "") + "admin-form-cari admin-filter-riwayat"
    return (
        '<form method="get" action="/admin" class="%s" aria-label="Saring riwayat">%s%s%s'
        '<button class="admin-tombol admin-tombol-sekunder">%s</button></form>'
        % (kelas, tersembunyi, rentang, isi, e(tombol))
    )


def _huruf_kecil_awal(teks: str) -> str:
    """Huruf pertama dikecilkan hanya bila kata berikutnya bukan singkatan (mis. "AI")."""
    if len(teks) > 1 and teks[1].islower():
        return teks[0].lower() + teks[1:]
    return teks


def _kalimat_entri(item) -> str:
    label = LABEL_AKSI.get(item.aksi, L.label_status(item.aksi))
    target = LABEL_TARGET.get(item.jenis_target, item.jenis_target.replace("_", " "))
    return "Pengelola melakukan <strong>%s</strong> pada %s." % (e(_huruf_kecil_awal(label)), e(target))


def _peta_nama(peta_nama):
    """Peta id -> nama login untuk satu render; None = baca sekali di sini, bukan per baris."""
    return nama_akun_mod.peta() if peta_nama is None else peta_nama


def _akun_atau_referensi(nilai, peta_nama) -> str:
    """Id akun tampil sebagai nama login; id lain (operasi, batch, target siswa) tetap referensi kode."""
    if auth.id_akun_sah(nilai):
        return nama_akun_mod.nama_html(nilai, peta_nama)
    return L.referensi(nilai)


def _rincian_entri(item, peta_nama) -> str:
    return (
        '<details class="admin-lipat-kecil"><summary>Rincian</summary><dl class="admin-rincian-daftar">'
        '<dt>Waktu</dt><dd>%s</dd><dt>Pelaku</dt><dd>%s</dd><dt>Aksi</dt><dd>%s</dd><dt>Target</dt><dd>%s</dd>'
        '</dl></details>' % (
            e(L.tanggal(item.dibuat)), nama_akun_mod.nama_html(item.actor_id, peta_nama), L.referensi(item.aksi),
            _akun_atau_referensi(item.target_id, peta_nama))
    )


def _entri_tindakan(item, peta_nama) -> str:
    return (
        '<li class="admin-entri"><div class="admin-entri-baris"><span class="admin-entri-jam">%s</span>'
        '<span class="admin-entri-kalimat">%s</span>%s</div>%s</li>' % (
            e(L.waktu(item.dibuat).strftime("%H.%M") if L.waktu(item.dibuat) else "—"),
            _kalimat_entri(item), badge_status((item.status,)), _rincian_entri(item, peta_nama))
    )


def _kelompok_per_hari(item, peta_nama, sekarang=None) -> str:
    """Kelompokkan berurutan per hari WIB; judul "Hari ini", "Kemarin", atau tanggal."""
    kelompok, judul_kini = [], None
    for entri in item:
        judul = L.judul_hari(entri.dibuat, sekarang)
        if judul != judul_kini:
            kelompok.append((judul, []))
            judul_kini = judul
        kelompok[-1][1].append(_entri_tindakan(entri, peta_nama))
    return "".join(
        '<section class="admin-hari"><h3>%s</h3><ul class="admin-entri-daftar">%s</ul></section>' % (e(judul), "".join(isi))
        for judul, isi in kelompok
    )


def _kartu_kelompok(judul, keterangan, isi, kaki) -> str:
    return (
        '<section class="admin-kartu admin-kartu-tabel"><div class="admin-kartu-kepala">'
        '<h2>%s</h2><span class="admin-meta">%s</span></div>%s'
        '<div class="admin-kartu-kaki">%s</div></section>' % (e(judul), e(keterangan), isi, kaki)
    )


def _hidden(**nilai) -> str:
    return "".join('<input type="hidden" name="%s" value="%s">' % (e(k), e(v)) for k, v in nilai.items())


def _opsi_aksi(label, kini, semua="Semua aksi") -> str:
    return opsi("", semua, kini) + "".join(opsi(k, v, kini) for k, v in label.items())


def render_riwayat(data, *, filter_data=None, sekarang=None, peta_nama=None) -> str:
    filter_data = _filter_bersih(filter_data, ("actor_id", "aksi", "status", "mulai", "selesai"))
    isi = _kelompok_per_hari(data.item, _peta_nama(peta_nama), sekarang) or '<p class="admin-kosong admin-kartu-catatan">Belum ada tindakan admin.</p>'
    aksi = filter_data.get("aksi", "")
    form = _form_filter(
        _hidden(section="riwayat") + (_hidden(aksi=aksi) if aksi else ""),
        '<label>ID pengelola<input name="actor_id" value="%s" maxlength="80"></label>'
        '<label>Mulai (WIB)<input type="date" name="mulai" value="%s"></label>'
        '<label>Sampai (WIB)<input type="date" name="selesai" value="%s"></label>' % (
            e(filter_data.get("actor_id", "")),
            e(filter_data.get("mulai", "")), e(filter_data.get("selesai", ""))),
        "Saring riwayat",
        _rentang_cepat((("section", "riwayat"),), filter_data, sekarang),
    )
    return (
        nav_riwayat("tindakan") + _chip_jenis(filter_data) + form
        + _kartu_kelompok(
            "Riwayat tindakan", "%d hasil" % data.total, isi,
            pager(section="riwayat", halaman=data.halaman, jumlah_halaman=data.jumlah_halaman,
                  total=data.total, filter_data=filter_data, via_post=False))
        + CATATAN_RIWAYAT
    )


def render_riwayat_ai(data, *, filter_data=None, sekarang=None, peta_nama=None) -> str:
    filter_data = _filter_bersih(filter_data, ("actor_id", "aksi", "mulai", "selesai"))
    peta = _peta_nama(peta_nama)
    baris = "".join(
        '<tr><td>%s</td><td>%s</td><td><strong>%s</strong></td><td>%s</td><td>%s</td></tr>' % (
            e(L.tanggal(x.dibuat)),
            nama_akun_mod.nama_html(x.actor_id or "Tidak tercatat (sebelum metadata)", peta), e(LABEL_AKSI_AI[x.aksi]),
            badge_status((x.status,)),
            L.referensi(x.operasi_id or (
                "Revisi %s (sebelum metadata operasi)" % x.revisi if x.revisi else "Sebelum metadata operasi")),
        ) for x in data.item
    ) or '<tr><td colspan="5" class="admin-kosong">Belum ada riwayat AI.</td></tr>'
    form = _form_filter(
        _hidden(section="riwayat", sumber="ai"),
        '<label>Mulai (WIB)<input type="date" name="mulai" value="%s"></label>'
        '<label>Sampai (WIB)<input type="date" name="selesai" value="%s"></label>'
        '<label>ID pengelola<input name="actor_id" maxlength="80" value="%s"></label>'
        '<label>Aksi<select name="aksi">%s</select></label>' % (
            e(filter_data.get("mulai", "")), e(filter_data.get("selesai", "")),
            e(filter_data.get("actor_id", "")), _opsi_aksi(LABEL_AKSI_AI, filter_data.get("aksi", ""))),
        "Saring riwayat",
        _rentang_cepat((("section", "riwayat"), ("sumber", "ai")), filter_data, sekarang),
    )
    return (
        nav_riwayat("ai") + form
        + kartu_tabel(
            "Riwayat dari penyimpanan AI", _kepala("Waktu", "Pelaku", "Aksi", "Status", "Referensi"), baris,
            pager(section="riwayat", halaman=data.halaman, total=data.total,
                  jumlah_halaman=data.jumlah_halaman, filter_data=dict(filter_data, sumber="ai"), via_post=False),
            catatan='<p class="admin-meta admin-kartu-catatan">Pengaturan dikelompokkan per operasi atau revisi. '
                    'Identitas tes lama yang belum tercatat tidak ditebak.</p>',
            keterangan="%d hasil" % data.total)
        + CATATAN_RIWAYAT
    )


def render_audit_batch(data, *, filter_data=None, sekarang=None, peta_nama=None) -> str:
    filters = _filter_bersih(filter_data, ("actor_id", "aksi", "status", "mulai", "selesai"))
    peta = _peta_nama(peta_nama)
    baris = "".join(
        '<tr><td><a href="/admin?section=riwayat&amp;sumber=batch&amp;id=%s">%s</a></td>'
        '<td>%s</td><td><strong>%s</strong></td><td data-angka>%d</td><td>%s</td><td>%s</td></tr>' % (
            e(x.batch_id), e(x.batch_id), nama_akun_mod.nama_html(x.actor_id, peta), e(LABEL_AKSI_BATCH.get(x.aksi, x.aksi)),
            x.jumlah_total,
            e(" · ".join("%d %s" % (n, L.label_status(status)) for status, n in x.jumlah_status)),
            e(L.tanggal(x.dibuat))) for x in data.item
    ) or '<tr><td colspan="6" class="admin-kosong">Belum ada batch.</td></tr>'
    form = _form_filter(
        _hidden(section="riwayat", sumber="batch"),
        '<label>ID pengelola<input name="actor_id" maxlength="80" value="%s"></label>'
        '<label>Mulai WIB<input type="date" name="mulai" value="%s"></label>'
        '<label>Sampai WIB<input type="date" name="selesai" value="%s"></label>'
        '<label>Aksi<select name="aksi">%s</select></label>'
        '<label>Status<select name="status">%s</select></label>' % (
            e(filters.get("actor_id", "")), e(filters.get("mulai", "")), e(filters.get("selesai", "")),
            _opsi_aksi(LABEL_AKSI_BATCH, filters.get("aksi", "")),
            opsi("", "Semua status", filters.get("status", "")) + "".join(
                opsi(k, L.label_status(k), filters.get("status", "")) for k in STATUS_BATCH)),
        "Saring batch",
        _rentang_cepat((("section", "riwayat"), ("sumber", "batch")), filters, sekarang),
    )
    return (
        nav_riwayat("batch") + form
        + kartu_tabel(
            "Riwayat batch tersimpan",
            _kepala("Batch", "Pelaku", "Aksi", "Target", "Hasil", "Waktu"), baris,
            pager(section="riwayat", halaman=data.halaman, jumlah_halaman=data.jumlah_halaman,
                  total=data.total, filter_data=dict(filters, sumber="batch"), via_post=False),
            catatan='<p class="admin-meta admin-kartu-catatan">Metadata operasi tanpa alias, sandi, atau isi draft. '
                    'Satu batch dapat memiliki beberapa kelompok dan hasil parsial.</p>',
            keterangan="%d hasil" % data.total)
        + CATATAN_RIWAYAT
    )


LABEL_AKSI_GURU = {"nonaktifkan": "Nonaktifkan", "aktifkan": "Aktifkan"}
CATATAN_JURNAL_GURU = (
    '<p class="admin-meta admin-kartu-catatan">Mencatat nonaktifkan dan aktifkan kembali sejak fitur ini aktif. '
    'Nama diambil dari akun yang masih ada; akun yang sudah dihapus ditandai.</p>'
)


def _sel_guru(id_akun: str, nama_akun) -> str:
    """Nama guru dengan tautan selama akunnya masih ada; bila tidak, "Akun terhapus" beserta awalan ID."""
    if id_akun not in nama_akun:
        return '<span class="admin-redup">%s</span>' % nama_akun_mod.nama_html(id_akun, nama_akun)
    return '<a class="admin-tautan" href="%s">%s</a>' % (e(P.alamat_guru(id_akun)), e(nama_akun[id_akun]))


def _baris_guru(x, nama_akun, peta_nama) -> str:
    return (
        "<tr><td>%s</td><td><strong>%s</strong></td><td>%s</td><td>%s</td><td data-angka>%d</td></tr>" % (
            e(L.tanggal(x.pada)), e(LABEL_AKSI_GURU.get(x.aksi, x.aksi)), _sel_guru(x.id_akun, nama_akun),
            nama_akun_mod.nama_html(x.oleh, peta_nama), x.revisi)
    )


def _catatan_filter_guru(filter_id: str) -> str:
    if not filter_id:
        return ""
    return (
        '<p class="admin-meta admin-kartu-catatan">Hanya satu guru. '
        '<a class="admin-tautan" href="/admin?section=riwayat&amp;sumber=guru">Tampilkan semua guru</a></p>'
    )


def render_riwayat_guru(data, *, nama_akun, filter_id="", sekarang=None, peta_nama=None) -> str:
    """Tab Status guru: jejak nonaktifkan / aktifkan dari jurnal; nama diambil dari akun yang masih ada.

    `sekarang` diterima demi kesamaan dengan render_riwayat, tidak dipakai: tabel ini tidak dikelompokkan per hari.
    """
    filter_pager = {"sumber": "guru", **({"id": filter_id} if filter_id else {})}
    peta = _peta_nama(peta_nama)
    baris = "".join(_baris_guru(x, nama_akun, peta) for x in data.item) or (
        '<tr><td colspan="5" class="admin-kosong">Belum ada perubahan status guru.</td></tr>'
    )
    return (
        nav_riwayat("guru")
        + kartu_tabel(
            "Status guru", _kepala("Waktu", "Aksi", "Guru", "Oleh", "Revisi"), baris,
            pager(section="riwayat", halaman=data.halaman, jumlah_halaman=data.jumlah_halaman,
                  total=data.total, filter_data=filter_pager, via_post=False),
            catatan=CATATAN_JURNAL_GURU + _catatan_filter_guru(filter_id),
            keterangan="%d hasil" % data.total)
        + CATATAN_RIWAYAT
    )


# --- Riwayat gabungan (tabel Waktu/Jenis/Tindakan/Oleh sesuai mockup) -------------------

def jenis_chip_tampil() -> tuple:
    """Jenis yang punya chip: semua kecuali yang section-nya ada di `admin_pages.SECTION_AKAN_DIMATIKAN`.

    Diimpor saat dipanggil: `admin_pages` mengimpor modul ini, jadi impor di tingkat modul akan berputar.
    """
    from admin_pages import SECTION_AKAN_DIMATIKAN
    return tuple(j for j in JENIS_GABUNGAN if SECTION_JENIS_GABUNGAN.get(j) not in SECTION_AKAN_DIMATIKAN)


def _chip_jenis_gabungan(filter_data, hitung) -> str:
    """Chip Jenis berupa tautan GET dengan jumlahnya; mempertahankan tanggal dan pengelola yang aktif."""
    kini = (filter_data or {}).get("jenis") or "Semua"
    lain = [(kunci, nilai) for kunci, nilai in (filter_data or {}).items()
            if nilai and kunci in ("mulai", "selesai", "oleh")]
    jumlah = dict(hitung)
    chip = []
    for label in jenis_chip_tampil():
        query = [("section", "riwayat"), ("sumber", "gabungan")] + (
            [("jenis", label)] if label != "Semua" else []) + lain
        chip.append('<a class="admin-chip admin-chip-jenis"%s href="/admin?%s">%s<span class="admin-cnt">%d</span></a>' % (
            ' aria-current="true"' if kini == label else "", e(urlencode(query)), e(label), jumlah.get(label, 0)))
    return ('<nav class="admin-chip-baris admin-jenis-riwayat" aria-label="Jenis catatan">'
            '<span class="admin-meta">Jenis</span>%s</nav>' % "".join(chip))


def _waktu_gabungan(epoch) -> str:
    """Epoch UTC menjadi tanggal WIB manusiawi; nilai UTC tetap di atribut datetime."""
    try:
        detik = datetime.fromtimestamp(int(epoch), timezone.utc)
    except (TypeError, ValueError, OverflowError, OSError):
        return "—"
    return '<time datetime="%s">%s</time>' % (
        e(detik.isoformat()), e(admin_pola.tanggal_wib(detik)))


def _tindakan_gabungan(x) -> str:
    """Tindakan; entri Pembayaran dengan kode tagihan sah menjadi tautan ke halaman Tagihan (bukti bisa dibuka di sana).

    Diimpor saat dipanggil: modul tagihan menarik banyak modul pembayaran, dan halaman ini diimpor `admin_pages`.
    """
    order_id = getattr(x, "order_id", "")
    if not order_id:
        return e(x.tindakan)
    import admin_pembayaran_semua
    import admin_tagihan_baca
    try:
        kode = admin_tagihan_baca.periksa_kode(order_id)
    except ValueError:
        return e(x.tindakan)
    return '<a class="admin-tautan" href="%s">%s</a>' % (
        e(admin_pembayaran_semua.jalur_tagihan(kode)), e(x.tindakan))


JUDUL_GALAT_RIWAYAT = "Riwayat tidak bisa dimuat"
KALIMAT_GALAT_RIWAYAT = "Coba lagi."
# Jumlah sumber gabungan di admin_riwayat_gabungan.kumpulkan; dijaga test agar tidak bergeser diam-diam.
JUMLAH_SUMBER_RIWAYAT = 8


def _galat_total(hasil) -> bool:
    """Semua sumber gagal dibaca: kartu galat, bukan tabel kosong yang menyamar sebagai "tidak ada tindakan"."""
    return len(getattr(hasil, "dilewati", ()) or ()) >= JUMLAH_SUMBER_RIWAYAT


def _catatan_sumber(hasil) -> str:
    """Nama sumber yang tidak terbaca; bila sebagian, sumber lain tetap tampil."""
    dilewati = getattr(hasil, "dilewati", ()) or ()
    if not dilewati:
        return ""
    akhir = "Sumber lain tetap ditampilkan." if hasil.item else "Tidak ada sumber yang terbaca."
    return '<p class="admin-meta admin-kartu-catatan">Sumber tidak terbaca: %s. %s</p>' % (e(", ".join(dilewati)), akhir)


def _tabel_riwayat(hasil, filter_data) -> str:
    baris = "".join(
        '<tr><td data-l="Waktu">%s</td><td data-l="Jenis">%s</td><td data-l="Tindakan">%s</td>'
        '<td data-l="Oleh">%s</td></tr>' % (
            _waktu_gabungan(x.waktu), admin_pola.chip(x.jenis), _tindakan_gabungan(x), e(x.oleh))
        for x in hasil.item
    )
    isi = (
        '<div class="admin-tabel-wrap" tabindex="0" role="region" aria-label="Riwayat admin">'
        '<table class="admin-tabel admin-tabel-kartu"><thead><tr>%s</tr></thead><tbody>%s</tbody></table></div>'
        % ("".join(_kepala("Waktu", "Jenis", "Tindakan", "Oleh")), baris)
    ) if hasil.item else admin_pola.kosong(
        "Belum ada tindakan", "Tindakan admin tercatat di sini sejak fitur riwayat aktif.")
    kaki = pager(
        section="riwayat", halaman=hasil.halaman, jumlah_halaman=hasil.jumlah_halaman,
        total=hasil.total, filter_data=dict(filter_data, sumber="gabungan"), via_post=False)
    return '<section class="admin-kartu admin-kartu-tabel">%s<div class="admin-kartu-kaki">%s</div></section>' % (isi, kaki)


def _opsi_pengelola(pilihan, kini: str) -> str:
    """Opsi Pengelola: "Semua", lalu nama pelaku dari seluruh bacaan (id mentah tidak ditampilkan di halaman)."""
    return opsi("", "Semua", kini) + "".join(opsi(nama, nama, kini) for nama in pilihan)


def render_riwayat_gabungan(hasil, *, filter_data=None) -> str:
    """Daftar ringkas lintas jurnal: chip Jenis beserta jumlah, saringan tanggal WIB, dan tabel tanpa kartu judul.

    `hasil` berasal dari ``admin_riwayat_gabungan``; modul ini sengaja tidak mengimpor
    pembacanya supaya pembaca tetap bebas memakai label di sini tanpa impor berputar.
    Jumlah "N hasil" hanya dari pager di kaki tabel, tidak ganda di kepala. Bila semua sumber gagal, yang tampil
    hanya kartu galat "Riwayat tidak bisa dimuat" (mockup) beserta nama sumbernya.
    """
    filter_data = _filter_bersih(filter_data, ("jenis", "mulai", "selesai", "oleh"))
    catatan_sumber = _catatan_sumber(hasil)
    if _galat_total(hasil):
        return admin_pola.galat_kartu(JUDUL_GALAT_RIWAYAT, KALIMAT_GALAT_RIWAYAT) + catatan_sumber
    form = _form_filter(
        _hidden(section="riwayat", sumber="gabungan"),
        '<label>Dari<input type="date" name="mulai" value="%s"></label>'
        '<label>Sampai<input type="date" name="selesai" value="%s"></label>'
        '<label>Pengelola<select name="oleh">%s</select></label>' % (
            e(filter_data.get("mulai", "")), e(filter_data.get("selesai", "")),
            _opsi_pengelola(hasil.pengelola, filter_data.get("oleh", ""))),
        "Saring", kartu=False,
    )
    return (
        _chip_jenis_gabungan(filter_data, hasil.hitung) + form + _tabel_riwayat(hasil, filter_data)
        + CATATAN_GABUNGAN + catatan_sumber
    )
