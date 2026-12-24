"""Renderer halaman "Anak & orang tua" (P11): daftar anak, akun lama, dan detail anak bertab.

Murni: input DTO dari ``admin_anak_baca`` dan potongan HTML yang sudah aman, keluaran ``str``.
Tanpa I/O dan tanpa JavaScript. Semua nilai dinamis di-escape di sini. Tabel memakai kelas
``admin-tabel admin-tabel-kartu`` dengan ``data-l`` per sel supaya di 390 px tidak ada aksi atau
bukti yang harus digeser. Istilah UI: Anak, Guru, Orang tua, Paket Belajar.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Mapping, Optional, Sequence

import admin_anak_baca as B
import admin_labels as L
import admin_pola
from admin_anak_belajar_pages import daftar_terakhir, kartu_belajar
from admin_komponen import e, hidden_filter, lipat_aksi, pager
from learning_profile import label_kelas_sekolah
import kontak_nama
import nama_akun

TAB = (
    ("ringkasan", "Ringkasan"),
    ("paket", "Paket & tagihan"),
    ("belajar", "Belajar"),
    ("orang_tua", "Orang tua"),
    ("login", "Login"),
    ("riwayat", "Riwayat"),
)
TAB_DIKENAL = frozenset(kode for kode, _label in TAB)
KOP_DAFTAR = "Setiap anak dengan kontak orang tua, paket, dan gurunya."
KOP_AKUN_LAMA = "Akun orang tua lama yang dulu berperan guru (sebelum 23 Nov 2026)."
COPY_AKUN_LAMA = ("Akun ini tidak dimigrasi (keputusan 23 Nov). Baca-saja; yang bisa dilakukan hanya reset "
                  "atau hapus login. Data dummy: bisa dibersihkan lewat operasi terpisah dengan izin Pemilik.")
COPY_TAUTAN_BELUM = "Tautan orang tua belum dibuat. Pesan WhatsApp untuk anak ini tertahan sampai tautan ada."
COPY_TAUTAN_AKTIF = "Tautan orang tua aktif."
COPY_PIN_ADA = "Terpasang"
COPY_PIN_TIDAK = "Tidak ada"
COPY_PIN_GAGAL = "Status PIN tirai belum bisa dibaca."
COPY_PIN_DIHAPUS_ADMIN = "terakhir dihapus admin %s"
# Kode pesan tetap dari `pin_admin_http` (303); nilai lain diabaikan, isian tidak pernah dipantulkan.
PESAN_PIN = {
    "pin-dihapus": "PIN tirai dihapus. Orang tua bisa memasang PIN baru dari halaman orang tua di akun anak.",
    "pin-tidak-ada": "Anak ini tidak punya PIN tirai. Tidak ada yang dihapus.",
}
# Kode pesan tetap dari `admin_anak_kontak_http` (303): nomor tidak pernah ikut di pesan.
PESAN_KONTAK_ORTU = {
    "kontak-ubah": "Nomor WhatsApp orang tua disimpan.",
}
COPY_GALAT_DAFTAR_JUDUL = "Daftar anak tidak bisa dimuat"
COPY_GALAT_DAFTAR_KALIMAT = "Basis data belajar sedang sibuk. Tidak ada data yang berubah."
COPY_KOSONG_ANAK = "Anak muncul setelah orang tua mendaftar lewat Cek Kemampuan."
COPY_TANPA_AKTIVITAS = "Belum pernah sejak 23 Nov"  # akun lama tanpa sesi anak sama sekali
COPY_KOSONG_FILTER = "Ganti filter atau kata kunci."
COPY_BACA_SAJA = "Tampilan baca-saja. Masuk melalui formulir untuk mencari dan mengelola akun."
COPY_RIWAYAT_KOSONG = "Belum ada tindakan admin yang tercatat untuk anak ini."
COPY_RIWAYAT_GAGAL_SEBAGIAN = ("Jurnal admin belum bisa dibaca sekarang. Yang tampil hanya jejak PIN tirai; "
                               "tindakan admin lain tidak ditampilkan.")
COPY_RIWAYAT_GAGAL = "Riwayat admin belum bisa dibaca sekarang. Tidak ada data yang ditampilkan sebagian."
ID_FORM_PILIH = "form-pilih-anak"
COPY_PILIH = ("Centang anak yang sudah punya akun murid, lalu tambahkan ke pilihan massal. Anak tanpa akun "
              "murid tidak bisa dicentang.")
COPY_PILIH_KOSONG = "Belum ada akun murid"
COPY_NOMOR_BELUM = "Nomor belum ada"
_GAGAL_PAKET = "Paket dan tagihan belum bisa dibaca sekarang; daftar di bawah belum lengkap."
_GAGAL_TAUTAN = "Status tautan orang tua belum bisa dibaca sekarang."
_STATUS_PAKET = {
    B.PAKET_AKTIF: "Paket aktif",
    B.PAKET_SEGERA: "Paket aktif",
    B.PAKET_BELUM_LUNAS: "Belum lunas",
    B.PAKET_TANPA: "Tanpa paket",
}
_NADA_PAKET = {
    B.PAKET_AKTIF: "baik",
    B.PAKET_SEGERA: "baik",
    B.PAKET_BELUM_LUNAS: "perhatian",
    B.PAKET_TANPA: "netral",
}


def tampil_wa(nama: Optional[str], wa: str) -> str:
    """Nomor disamarkan; bila nama orang tua ada: 'Nama · ••••1234' (admin saja, format lama tanpa nama)."""
    return kontak_nama.samar_nama_wa(nama, wa) if nama else samar_wa(wa)


def samar_wa(wa: str) -> str:
    """Nomor orang tua yang disamarkan: hanya empat digit terakhir (sama seperti antrean WhatsApp)."""
    angka = "".join(c for c in str(wa) if c.isdigit())
    return "+62 \u2022\u2022\u2022 " + angka[-4:]


def _kelas(nilai) -> str:
    try:
        return label_kelas_sekolah(nilai)
    except ValueError:
        return "Kelas belum diisi"


def _kelas_angka(nilai) -> str:
    """Kolom Kelas daftar (mockup): angka saja; label lengkap "Kelas 4" tetap tampil di detail."""
    teks = _kelas(nilai)
    return teks[len("Kelas "):] if teks.startswith("Kelas ") else teks


def _tanggal(iso) -> str:
    return admin_pola.tanggal_wib(iso)


def _tanggal_paket(berakhir) -> str:
    teks = admin_pola.tanggal_wib((berakhir or "") + "Z") if berakhir else "\u2014"
    return teks.split(",")[0] if teks != "\u2014" else teks


def _tanggal_epoch(epoch) -> str:
    if type(epoch) is not int:
        return "\u2014"
    return admin_pola.tanggal_wib(datetime.fromtimestamp(epoch, timezone.utc))


def _chip(label: str, nada: str) -> str:
    return admin_pola.chip(label, nada)


def _catatan(gagal_paket: bool, gagal_tautan: bool) -> str:
    hasil = ""
    if gagal_paket:
        hasil += admin_pola.galat("Paket dan tagihan belum terbaca", _GAGAL_PAKET)
    if gagal_tautan:
        hasil += admin_pola.galat("Status tautan orang tua belum terbaca", _GAGAL_TAUTAN)
    return hasil


def _form_cari(csrf: str, *, section: str, cari: str, filter_data: Mapping[str, str], label: str,
               placeholder: str) -> str:
    """Pencarian tetap POST agar nama tidak masuk URL (Keputusan 20 Nov #3); tampil di badan halaman, di bawah judul."""
    if not csrf:
        return '<p class="admin-meta">%s</p>' % e(COPY_BACA_SAJA)
    return (
        '<form id="form-cari-anak" class="admin-form-cari anak-cari" method="post" action="/admin">'
        '<input type="hidden" name="mode" value="cari">'
        '<input type="hidden" name="section" value="%s">'
        '<input type="hidden" name="csrf" value="%s">%s'
        '<label class="admin-cari"><span>%s</span>'
        '<input name="cari" maxlength="80" value="%s" autocomplete="off" placeholder="%s"></label>'
        '<button class="admin-tombol admin-tombol-sekunder" type="submit">Cari</button></form>'
        % (e(section), e(csrf), hidden_filter(filter_data), e(label), e(cari), e(placeholder))
    )


def _chip_filter(data: B.HalamanAnak) -> str:
    jumlah = dict(data.jumlah_filter)
    chip = []
    for kode in B.FILTER:
        label = B.LABEL_FILTER[kode]
        href = "/admin?section=siswa" + ("" if kode == "semua" else "&filter=" + kode)
        aktif = data.filter == kode
        chip.append(
            '<a class="admin-chip"%s href="%s">%s<span class="admin-cnt">%d</span></a>'
            % (' aria-current="true"' if aktif else "", e(href), e(label), jumlah.get(kode, 0))
        )
    return '<nav class="admin-chip-baris" aria-label="Filter anak">%s</nav>' % "".join(chip)


COPY_KODE_BELUM = "Belum dibuat"
COPY_NOMOR_DAFTAR = ("Nomor lengkap hanya tampil di halaman detail. Di daftar dan antrean tetap disamarkan "
                     "(4 angka terakhir) supaya aman kalau layar difoto atau dibagikan.")
ID_BAR_PILIH = "bar-pilih"
COPY_BAR_LANJUT = "Lanjut ke aksi massal"
COPY_BAR_BATAL = "Batal"
# Skrip Salin (isi tanpa tag <script>). Dipasang lewat hash CSP halaman; tanpa itu tombol tidak berfungsi,
# nomor tetap terlihat dan bisa dipilih manual.
SKRIP_SALIN = (
    "document.addEventListener('click',function(ev){"
    "var t=ev.target.closest&&ev.target.closest('[data-salin]');"
    "if(t&&navigator.clipboard){navigator.clipboard.writeText(t.getAttribute('data-salin'));}});"
)


def _tombol_salin(nilai: str) -> str:
    return ('<button type="button" class="admin-tombol admin-tombol-sekunder admin-tombol-kecil" '
            'data-salin="%s">Salin</button>' % e(nilai))


def _wa_lengkap(wa) -> str:
    """Nomor lengkap untuk tampilan detail admin: digit saja dengan awalan +."""
    return "+" + "".join(c for c in str(wa) if c.isdigit())


def _kode_html(kode: Optional[str]) -> str:
    """Kode murid lengkap + Salin (detail admin); tanpa kode = teks 'Belum dibuat'."""
    if not kode:
        return e(COPY_KODE_BELUM)
    return "<code>%s</code> %s" % (e(kode), _tombol_salin(kode))


def _kontak_wa(data: "B.DetailAnak", boleh_aksi: bool) -> str:
    """Nomor WA orang tua: lengkap + Salin hanya di detail untuk admin yang boleh aksi; selain itu disamarkan."""
    if not data.wa:
        return "Nomor WhatsApp belum ada."
    if boleh_aksi:
        return "<b>%s</b> %s" % (e(_wa_lengkap(data.wa)), _tombol_salin(_wa_lengkap(data.wa)))
    return "%s <span class=\"admin-meta\">(disamarkan)</span>" % e(tampil_wa(data.nama_ortu, data.wa))


def _tanggal_aktif(aktivitas) -> str:
    """Tanggal sesi terakhir anak untuk daftar ("aktif 1 Des 2026"); tanpa sesi = strip."""
    if not aktivitas:
        return "—"
    return _tanggal(aktivitas).split(",")[0]


def _kode_kelas(item: B.BarisAnak) -> str:
    """Kode murid `JM-XXX-XXX` (pembentuk `kode_murid.buat_kode`); tanpa kode = nomor anak, bukan kode karangan."""
    if item.kode:
        return item.kode
    return "Anak #%d" % item.id


def _paket_sel(item: B.BarisAnak) -> str:
    chip = _chip(_STATUS_PAKET.get(item.status_paket, "Tanpa paket"), _NADA_PAKET.get(item.status_paket, "netral"))
    if item.status_paket == B.PAKET_SEGERA:
        chip += " " + _chip("habis \u2264 7 hari", "perhatian")
    catatan = item.paket_nama or ""
    if item.paket_berakhir and item.status_paket in (B.PAKET_AKTIF, B.PAKET_SEGERA):
        catatan = "%s \u00b7 aktif s.d. %s" % (catatan, _tanggal_paket(item.paket_berakhir))
    elif item.paket_berakhir and item.status_paket == B.PAKET_TANPA:
        catatan = "%s \u00b7 berakhir %s" % (catatan, _tanggal_paket(item.paket_berakhir))
    detail = '<span class="admin-sel-sub">%s</span>' % e(catatan) if catatan else ""
    return chip + detail


def _orang_tua_sel(item: B.BarisAnak, gagal_tautan: bool = False) -> str:
    """Nomor tersamar (atau strip) dan status tautan satu baris kecil; amber hanya bila tautan benar-benar belum dibuat."""
    if not item.wa:
        wa = '<span class="admin-redup" title="%s">\N{EM DASH}</span>' % e(COPY_NOMOR_BELUM)
    else:
        wa = '<span class="admin-wa-samar">%s</span>' % e(tampil_wa(item.nama_ortu, item.wa))
    return wa + _tautan_sel(item, gagal_tautan)


def _tautan_sel(item: B.BarisAnak, gagal_tautan: bool) -> str:
    """Status tautan: aktif, belum dibuat (amber), atau strip bila statusnya tidak bisa dibaca (bukan 'belum')."""
    if item.tautan_dibuat:
        return '<span class="admin-sel-sub">tautan aktif</span>'
    if gagal_tautan:
        return '<span class="admin-sel-sub admin-redup" title="%s">\N{EM DASH}</span>' % e(_GAGAL_TAUTAN)
    return '<span class="admin-sel-sub anak-tautan-belum">tautan belum dibuat</span>'


def _sel_pilih(item: B.BarisAnak, akun_murid: Optional[str]) -> str:
    """Centang pilihan baris: hanya akun murid yang ada; tanpa akun = kotak nonaktif, alasannya di title dan pembaca layar."""
    if not akun_murid:
        return ('<input type="checkbox" disabled aria-label="%s tidak bisa dipilih" title="%s">'
                '<span class="admin-sr">%s</span>'
                % (e(item.nama), e(COPY_PILIH_KOSONG), e(COPY_PILIH_KOSONG)))
    return ('<input type="checkbox" form="%s" name="target" value="%s" aria-label="Pilih %s">'
            % (ID_FORM_PILIH, e(akun_murid), e(item.nama)))


def _baris_anak(item: B.BarisAnak, akun_murid: Optional[str] = None, gagal_tautan: bool = False) -> str:
    return (
        '<tr>'
        '<td data-l="Pilih" class="aksi">%s</td>'
        '<td data-l="Anak"><div class="admin-sel-nama"><span class="admin-avatar" aria-hidden="true">%s</span>'
        '<span class="admin-sel-teks"><a href="/admin?section=siswa&amp;id=%d">%s</a>'
        '<span class="admin-sel-sub">%s</span></span></div></td>'
        '<td data-l="Kelas" data-angka>%s</td>'
        '<td data-l="Paket">%s</td>'
        '<td data-l="Guru / kelompok">%s</td>'
        '<td data-l="Orang tua">%s</td>'
        '<td data-l="Aksi" class="aksi"><a class="admin-tombol admin-tombol-sekunder admin-tombol-kecil" href="/admin?section=siswa&amp;id=%d"'
        ' aria-label="Buka anak %s">Buka</a></td>'
        '</tr>'
        % (
            _sel_pilih(item, akun_murid),
            e((item.nama or "?")[:1].upper()), item.id, e(item.nama), e("%s · aktif %s" % (_kode_kelas(item), _tanggal_aktif(item.aktivitas))),
            e(_kelas_angka(item.kelas_sekolah)), _paket_sel(item),
            e(item.guru or "\u2014"), _orang_tua_sel(item, gagal_tautan), item.id, e(item.nama),
        )
    )


def _form_pilih(csrf: str, token_pilih: str, token_halaman: str) -> str:
    """Form native ke alur bulk yang sudah ada; tombolnya tampil di kaki tabel lewat atribut form (saudara pager)."""
    return (
        '<form class="anak-pilih-aksi" id="%s" method="post" action="/admin/bulk/pilih">'
        '<input type="hidden" name="csrf" value="%s">'
        '<input type="hidden" name="pilihan" value="%s">'
        '<input type="hidden" name="halaman_token" value="%s">'
        '<input type="hidden" name="mode" value="tambah">'
        '<input type="hidden" name="halaman" value="1">'
        '<button class="admin-tombol admin-tombol-sekunder admin-tombol-kecil" type="submit" title="%s">'
        'Tambahkan yang dicentang ke pilihan</button></form>'
        % (ID_FORM_PILIH, e(csrf), e(token_pilih), e(token_halaman), e(COPY_PILIH))
    )


def _kartu_tabel(judul: str, kepala: Sequence[str], baris: str, kaki: str, *, keterangan: str = "") -> str:
    """Tabel kartu tanpa kepala judul (ikut mockup); judul jadi nama wilayah tabel, keterangan turun ke kaki."""
    th = "".join(kepala)
    teks = '<p class="admin-meta">%s</p>' % e(keterangan) if keterangan else ""
    return (
        '<section class="admin-kartu admin-kartu-tabel"><div class="admin-tabel-wrap" tabindex="0" role="region" '
        'aria-label="%s"><table class="admin-tabel admin-tabel-kartu">'
        '<thead><tr>%s</tr></thead><tbody>%s</tbody></table></div>'
        '<div class="admin-kartu-kaki anak-kaki">%s%s</div></section>'
        % (e(judul), th, baris, teks, kaki)
    )


def _blok_massal(csrf: str, token_bulk: str) -> str:
    """Pintu masuk alur bulk yang sudah ada (tanpa checkbox per baris), dilipat kecil di bawah tabel."""
    import admin_pages as P
    return (
        '<details class="admin-lipat-kecil"><summary>Kelola akun massal</summary>'
        '<p><a class="admin-tautan-teks" href="/admin/bulk/pilih?peran=murid">Kelola akun murid terpilih</a> '
        '&middot; <a class="admin-tautan-teks" href="/admin/bulk/pilih?peran=guru">Kelola akun guru terpilih</a> '
        '&middot; <a class="admin-tautan-teks" href="/admin?section=guru&amp;buat=1">Buat akun guru</a></p>'
        '%s</details>'
        % (P.render_bulk_awal(csrf, token_bulk) if csrf and token_bulk else "")
    )


def _bar_pilih() -> str:
    """Bilah "n anak dipilih" di atas tabel; tampil lewat JS. Tombolnya membawa centang ke halaman pilihan massal
    yang sudah ada (tinjau, sandi admin, CSRF di sana); bilah ini tidak menjalankan aksi sendiri."""
    return (
        '<div id="%s" class="admin-bar-pilih" role="status" hidden>'
        '<span id="%s-jumlah">0 anak dipilih</span> '
        '<button class="admin-tombol admin-tombol-kecil" type="submit" form="%s">%s</button> '
        '<button id="%s-batal" class="admin-tombol admin-tombol-sekunder admin-tombol-kecil" type="button">%s</button>'
        '</div>'
    ) % (ID_BAR_PILIH, ID_BAR_PILIH, ID_FORM_PILIH, COPY_BAR_LANJUT, ID_BAR_PILIH, COPY_BAR_BATAL)


# Skrip bilah (isi tanpa tag <script>, hash CSP otomatis lewat skrip_tambahan). Tanpa JS bilah tetap tersembunyi.
SKRIP_PILIH = (
    "(function(){"
    "var kotak=document.querySelectorAll('input[form=\"%s\"][name=\"target\"]');"
    "var bar=document.getElementById('%s');"
    "if(!bar||!kotak.length){return;}"
    "var jumlah=document.getElementById('%s-jumlah');"
    "function perbarui(){var n=0;for(var i=0;i<kotak.length;i++){if(kotak[i].checked){n++;}}"
    "bar.hidden=n===0;jumlah.textContent=n+' anak dipilih';}"
    "for(var i=0;i<kotak.length;i++){kotak[i].addEventListener('change',perbarui);}"
    "document.getElementById('%s-batal').addEventListener('click',function(){"
    "for(var i=0;i<kotak.length;i++){kotak[i].checked=false;}perbarui();});"
    "})();"
) % (ID_FORM_PILIH, ID_BAR_PILIH, ID_BAR_PILIH, ID_BAR_PILIH)


def _kosong_anak(data: B.HalamanAnak) -> str:
    if data.cari:
        return admin_pola.kosong("Tidak ada anak di filter ini", COPY_KOSONG_FILTER,
                                 '<a class="admin-tautan" href="/admin?section=siswa">Hapus pencarian</a>')
    return admin_pola.kosong("Belum ada anak", COPY_KOSONG_ANAK,
                             '<a class="admin-tautan" href="/admin/kelas/penempatan-murid">'
                             'Buka penempatan &amp; peserta</a>')


def _isi_tabel_anak(data: B.HalamanAnak, baris: str, csrf: str, token_pilih: str, token_halaman: str) -> str:
    """Tabel daftar anak; kaki memuat keterangan, pager, dan form pilihan (hanya bila token lengkap)."""
    if not baris:
        return _kosong_anak(data)
    pilih = _form_pilih(csrf, token_pilih, token_halaman) if csrf and token_pilih and token_halaman else ""
    halaman = pager(
        section="siswa", halaman=data.halaman, jumlah_halaman=data.jumlah_halaman,
        total=data.total,
        filter_data={**{"filter": data.filter, "status": data.status_lama},
                     **({"cari": data.cari} if data.cari else {})},
        via_post=bool(data.cari), csrf=csrf, selalu_tampil=True, satuan="anak",
    )
    return _kartu_tabel(
        "Daftar anak",
        ('<th scope="col">Pilih</th>', '<th scope="col">Anak</th>', '<th scope="col" data-angka>Kelas</th>',
         '<th scope="col">Paket</th>', '<th scope="col">Guru / kelompok</th>',
         '<th scope="col">Orang tua</th>', '<th scope="col">Aksi</th>'),
        baris, halaman + pilih,
        keterangan="Diurutkan menurut nama. %d anak per halaman. %s" % (data.per_halaman, COPY_NOMOR_DAFTAR),
    )


def render_daftar(
    data: B.HalamanAnak,
    *,
    csrf: str = "",
    token_bulk: str = "",
    token_pilih: str = "",
    token_halaman: str = "",
    akun_murid: Optional[Mapping[int, str]] = None,
) -> str:
    """Halaman daftar anak atau daftar akun lama (satu filter yang sama)."""
    if data.gagal_daftar:
        return admin_pola.galat_kartu(COPY_GALAT_DAFTAR_JUDUL, COPY_GALAT_DAFTAR_KALIMAT)
    if data.filter == "akun_lama":
        return render_akun_lama(data, csrf=csrf)
    akun_murid = akun_murid or {}
    baris = "".join(_baris_anak(item, akun_murid.get(item.id), data.gagal_tautan) for item in data.item)
    isi_tabel = _isi_tabel_anak(data, baris, csrf, token_pilih, token_halaman)
    bar = _bar_pilih() if baris and csrf and token_pilih and token_halaman else ""
    catatan_cari = (
        '<p class="admin-meta">%d hasil pencarian. Chip menampilkan daftar tanpa kata kunci.</p>' % data.total
        if data.cari else ""
    )
    catatan_status = (
        '<p class="admin-banner-info">Menampilkan filter lama: %s. <a class="admin-tautan" '
        'href="/admin?section=siswa">Tampilkan semua anak</a></p>' % e(L.label_status(data.status_lama))
        if data.status_lama != "semua" else ""
    )
    return (
        _form_cari(csrf, section="siswa", cari=data.cari, filter_data={"filter": data.filter},
                   label="Cari nama, kode murid, atau 4 angka akhir WhatsApp", placeholder="JM-K7P-4QX")
        + catatan_cari + _chip_filter(data) + catatan_status
        + _catatan(data.gagal_paket, data.gagal_tautan)
        + bar
        + isi_tabel
        + _blok_massal(csrf, token_bulk)
    )


def _aktivitas_akun(item: B.AkunLamaBaris) -> str:
    """Sesi terakhir anak-anak akun lama; tanpa sesi = tanda strip (bukan nol atau tanggal palsu)."""
    return _tanggal(item.aktivitas) if item.aktivitas else COPY_TANPA_AKTIVITAS


def _baris_akun_lama(item: B.AkunLamaBaris) -> str:
    return (
        '<tr><td data-l="Akun lama"><b>%s</b></td>'
        '<td data-l="Anak" data-angka>%d</td>'
        '<td data-l="Dibuat">%s</td>'
        '<td data-l="Aktivitas">%s</td>'
        '<td data-l="Aksi" class="aksi">'
        '<a class="admin-tombol admin-tombol-sekunder admin-tombol-kecil" href="/admin?section=keluarga&amp;id=%s">Lihat anak</a> '
        '<a class="admin-tombol admin-tombol-sekunder admin-tombol-kecil" href="/admin/tinjau?aksi=account_password_reset&amp;id=%s">Reset sandi</a> '
        '<a class="admin-tombol admin-tombol-sekunder admin-tombol-kecil admin-bahaya" href="/admin/tinjau?aksi=account_login_delete&amp;id=%s">Hapus login\u2026</a>'
        '</td></tr>'
        % (e(item.alias), item.jumlah_anak, _tanggal_epoch(item.dibuat), _aktivitas_akun(item), e(item.id_akun),
           e(item.id_akun), e(item.id_akun))
    )


def render_akun_lama(data: B.HalamanAnak, *, csrf: str = "") -> str:
    """Tabel akun orang tua lama: baca-saja, aksi hanya lewat halaman tinjau yang sudah ada."""
    baris = "".join(_baris_akun_lama(item) for item in data.akun_lama)
    if not baris:
        isi_kosong = admin_pola.kosong("Tidak ada akun lama", "Semua akun lama sudah dibersihkan.")
    else:
        isi_kosong = _kartu_tabel(
            "Akun lama",
            ('<th scope="col">Akun lama</th>', '<th scope="col" data-angka>Anak</th>',
             '<th scope="col">Dibuat</th>', '<th scope="col">Aktivitas</th>', '<th scope="col">Aksi</th>'),
            baris,
            pager(
                section="siswa", halaman=data.akun_lama_halaman,
                jumlah_halaman=data.akun_lama_jumlah_halaman,
                total=data.akun_lama_total,
                filter_data={**{"filter": "akun_lama"}, **({"cari": data.cari} if data.cari else {})},
                via_post=bool(data.cari), csrf=csrf,
            ),
            keterangan="Baca-saja. Baris tanpa tanggal dibuat berarti receipt pendaftaran tidak tersedia.",
        )
    return (
        _form_cari(csrf, section="keluarga", cari=data.cari, filter_data={},
                   label="Cari alias akun lama", placeholder="Alias akun")
        + _chip_filter(data)
        + '<p class="admin-banner-info">%s</p>' % e(COPY_AKUN_LAMA)
        + isi_kosong
    )


def _kartu(judul: str, isi: str) -> str:
    return '<section class="admin-kartu"><h2>%s</h2>%s</section>' % (e(judul), isi)


def tab_aktif(tab: str) -> str:
    """Kode tab yang benar-benar dirender: tab tak dikenal jatuh ke Ringkasan."""
    return tab if tab in TAB_DIKENAL else "ringkasan"


def _tabs(anak_id: int, aktif: str, tautan_belum: bool = False) -> str:
    butir = [
        (label + (" •" if tautan_belum and kode == "orang_tua" else ""),
         "/admin?section=siswa&id=%d&tab=%s" % (anak_id, kode), kode == aktif)
        for kode, label in TAB
    ]
    return admin_pola.tab_baris("Bagian detail anak", butir)


def _peringatan(data: B.DetailAnak) -> str:
    item = []
    if data.tautan_dibuat is None:
        item.append(("Tautan orang tua belum dibuat", "Pesan WhatsApp untuk anak ini tidak bisa dikirim.",
                     "orang_tua", "Buka Orang tua"))
    if data.status_paket == B.PAKET_SEGERA:
        item.append(("Paket habis \u2264 7 hari", "Ingatkan orang tua soal perpanjangan.",
                     "paket", "Buka Paket & tagihan"))
    if data.status_paket == B.PAKET_BELUM_LUNAS:
        item.append(("Ada tagihan belum lunas", "Tagihan yang belum dibayar menahan paket berjalan.",
                     "paket", "Buka Paket & tagihan"))
    return "".join(
        '<div class="admin-kartu admin-catatan"><span><b>%s</b> \u00b7 %s</span> '
        '<a class="admin-tombol admin-tombol-sekunder admin-tombol-kecil" href="/admin?section=siswa&amp;id=%d&amp;tab=%s">%s</a></div>'
        % (e(judul), e(kalimat), data.anak.id, e(tab), e(label))
        for judul, kalimat, tab, label in item
    )


def _terakhir(data: B.DetailAnak) -> str:
    if not data.sesi:
        return '<p class="admin-meta">Belum ada sesi.</p>'
    baris = "".join(
        '<li class="admin-entri"><div class="admin-entri-baris">'
        '<a class="admin-tautan" href="/sesi/%d">Sesi %d</a>'
        '<span class="admin-entri-kalimat">Profil %s</span>'
        '<span class="admin-meta">%s</span></div></li>'
        % (item.id, item.id, e(item.tingkat), e(_tanggal(item.waktu_aktivitas)))
        for item in data.sesi[:B.BATAS_SESI_RINGKAS]
    )
    return '<ol class="admin-entri-daftar">%s</ol>' % baris


COPY_SESI_BELUM = "—"  # jumlah sesi per paket belum ada di data anak; strip sampai ada sumbernya
COPY_PERPANJANGAN_PENGINGAT = "Ingatkan orang tua soal perpanjangan."
COPY_PERPANJANGAN_BELUM = "Belum perlu diperpanjang."
COPY_PESAN_BELUM = "—"  # pesan WhatsApp terakhir belum punya sumber baca


def _perpanjangan_teks(sisa_hari) -> str:
    """Pengingat perpanjangan hanya untuk paket yang habis dalam batas pengingat; tidak menjanjikan tagihan otomatis."""
    if type(sisa_hari) is int and sisa_hari <= B.HARI_PENGINGAT:
        return COPY_PERPANJANGAN_PENGINGAT
    return COPY_PERPANJANGAN_BELUM


def _guru_kelompok(data: B.DetailAnak) -> str:
    """Guru/kelompok di Ringkasan: nama guru jadi tombol ke detail guru bila akunnya ada; selain itu teks."""
    if not data.guru:
        return e("Belum ditempatkan")
    if not data.guru_id:
        return e(data.guru)
    return ('<a class="admin-tombol admin-tombol-sekunder admin-tombol-kecil" href="/admin?section=guru&amp;id=%s">%s</a>'
            % (e(data.guru_id), e(data.guru)))


def _identitas(data: B.DetailAnak, form_kelas: str, boleh_aksi: bool) -> str:
    anak = data.anak
    paket = _chip(_STATUS_PAKET.get(data.status_paket, "Tanpa paket"),
                  _NADA_PAKET.get(data.status_paket, "netral"))
    catatan_paket = data.paket_nama or ""
    if data.paket_berakhir and data.status_paket in (B.PAKET_AKTIF, B.PAKET_SEGERA):
        catatan_paket = "%s \u00b7 s.d. %s" % (catatan_paket, _tanggal_paket(data.paket_berakhir))
    tautan_kelas = (
        '<a class="admin-tautan admin-tautan-kecil" href="/admin/tinjau?aksi=student_school_grade_update&amp;id=%d">'
        'Ubah kelas sekolah\u2026</a>' % anak.id
    ) if boleh_aksi and not form_kelas else ""
    isi = (
        '<dl class="admin-rincian">'
        '<dt>Kode murid</dt><dd>%s</dd>'
        '<dt>Kelas sekolah</dt><dd>%s</dd>'
        '<dt>Guru / kelompok</dt><dd>%s</dd>'
        '<dt>Paket</dt><dd>%s <span class="admin-meta">%s</span></dd>'
        '<dt>Konteks latihan</dt><dd>Profil %s</dd>'
        '<dt>Jumlah sesi</dt><dd>%d</dd>'
        '</dl>'
        '<div class="admin-aksi-baca">'
        '<a class="admin-tombol admin-tombol-sekunder admin-tombol-kecil" href="/anak/%d?section=rencana">Buka profil</a>'
        '<a class="admin-tombol admin-tombol-sekunder admin-tombol-kecil" href="/anak/%d?section=perkembangan">Buka laporan</a></div>'
        % (
            _kode_html(data.kode),
            form_kelas or ("%s %s" % (e(_kelas(anak.kelas_sekolah)), tautan_kelas)),
            _guru_kelompok(data), paket, e(catatan_paket), e(anak.tingkat),
            anak.jumlah_sesi, anak.id, anak.id,
        )
    )
    return _kartu("Ringkasan anak", isi)


def _paket(data: B.DetailAnak) -> str:
    masa = "".join(
        '<dt>Paket</dt><dd>%s</dd><dt>Aktif sampai</dt><dd>%s</dd><dt>Sisa</dt><dd>%s</dd>'
        '<dt>Sesi</dt><dd>%s</dd><dt>Perpanjangan</dt><dd>%s</dd>'
        % (e(item.nama), e(_tanggal_paket(item.berakhir)),
           e("%d hari" % item.sisa_hari if item.sisa_hari else "habis"),
           e(COPY_SESI_BELUM), e(_perpanjangan_teks(item.sisa_hari)))
        for item in data.masa
    )
    if masa:
        isi_masa = '<dl class="admin-rincian" aria-label="Paket berjalan">%s</dl>' % masa
    else:
        isi_masa = '<p class="admin-meta">Belum ada paket berjalan. Paket aktif muncul setelah pembayaran disetujui.</p>'
    tagihan = "".join(
        '<tr><td data-l="Produk"><a class="admin-tombol admin-tombol-sekunder admin-tombol-kecil" href="/admin/pesanan/tagihan?kode=%s">%s</a></td>'
        '<td data-l="Nominal" data-angka>%s</td><td data-l="Status">%s</td></tr>'
        % (e(item.order_id), e(item.paket_nama),
           e(_rupiah(item.nominal)), e(B.LABEL_STATUS_TAGIHAN.get(item.status, item.status)))
        for item in data.tagihan
    )
    isi_tagihan = (
        '<div class="admin-tabel-wrap" tabindex="0" role="region" aria-label="Tagihan anak">'
        '<table class="admin-tabel admin-tabel-kartu"><thead><tr><th scope="col">Produk</th>'
        '<th scope="col" data-angka>Nominal</th><th scope="col">Status</th></tr></thead><tbody>%s</tbody></table></div>'
        % tagihan
    ) if tagihan else '<p class="admin-meta">Belum ada tagihan Paket Belajar untuk anak ini.</p>'
    return (
        _kartu("Paket berjalan", isi_masa)
        + _kartu("Tagihan", '<p class="admin-meta">Produk membuka detail tagihan. Periksa bukti ada di halaman itu.</p>'
                + isi_tagihan)
    )


def _rupiah(nilai) -> str:
    if type(nilai) is not int:
        return "\u2014"
    return "Rp{:,}".format(nilai).replace(",", ".")


def _belajar(data: B.DetailAnak) -> str:
    return kartu_belajar(data.belajar, data.anak.id) + _aktivitas_sesi(data)


def _aktivitas_sesi(data: B.DetailAnak) -> str:
    baris = "".join(
        '<tr><td data-l="Sesi"><a class="admin-tautan" href="/sesi/%d">Sesi %d</a></td>'
        '<td data-l="Level soal">Profil %s</td><td data-l="Waktu">%s</td>'
        '<td data-l="Status">%s</td></tr>'
        % (item.id, item.id, e(item.tingkat), e(_tanggal(item.waktu_aktivitas)),
           '<span class="admin-badge batal">Dibatalkan</span>' if item.dibatalkan
           else '<span class="admin-badge">Tercatat</span>')
        for item in data.sesi
    )
    if not baris:
        baris = '<tr><td colspan="4" class="admin-kosong">Belum ada sesi.</td></tr>'
    return (
        '<section class="admin-kartu"><h2>Aktivitas sesi terbaru</h2>'
        '<p class="admin-meta">Kelas sekolah tidak menentukan kemampuan atau konteks soal lama. '
        'Data P3\u2013P6 lama tidak dipakai untuk menebak kelas. '
        'Riwayat administratif saja; bukan status belajar atau kelulusan.</p>'
        '<div class="admin-tabel-wrap" tabindex="0" role="region" aria-label="Aktivitas sesi terbaru">'
        '<table class="admin-tabel admin-tabel-kartu"><thead><tr><th scope="col">Sesi</th>'
        '<th scope="col">Level soal sesi</th><th scope="col">Waktu</th><th scope="col">Status</th></tr></thead>'
        '<tbody>%s</tbody></table></div>'
        '<div class="admin-aksi-baca">'
        '<a class="admin-tombol admin-tombol-sekunder admin-tombol-kecil" href="/anak/%d?section=rencana">Buka profil</a>'
        '<a class="admin-tombol admin-tombol-sekunder admin-tombol-kecil" href="/anak/%d?section=perkembangan">Buka laporan</a></div></section>'
        % (baris, data.anak.id, data.anak.id)
    )


def _status_pin(data: B.DetailAnak) -> str:
    if data.pin_terpasang is None:
        return '<span class="admin-redup">%s</span>' % e(COPY_PIN_GAGAL)
    teks = e(COPY_PIN_ADA if data.pin_terpasang else COPY_PIN_TIDAK)
    if data.pin_dihapus_terakhir:
        teks += ' <span class="admin-meta">\u00b7 %s</span>' % e(
            COPY_PIN_DIHAPUS_ADMIN % admin_pola.tanggal_wib(data.pin_dihapus_terakhir + "Z"))
    return teks


def _kabar_pin(pesan: str) -> str:
    teks = PESAN_PIN.get(pesan) or PESAN_KONTAK_ORTU.get(pesan)
    return '<p class="admin-kartu admin-catatan" role="status">%s</p>' % e(teks) if teks else ""


KELAS_TOMBOL_LIPAT = "admin-tombol admin-tombol-sekunder admin-tombol-kecil"


def _tautan_status(data: B.DetailAnak) -> str:
    if data.tautan_dibuat:
        return '%s <span class="admin-meta">· dibuat %s</span>' % (
            e(COPY_TAUTAN_AKTIF), e(admin_pola.tanggal_wib(data.tautan_dibuat + "Z")))
    return '<span class="admin-redup">%s</span>' % e(COPY_TAUTAN_BELUM)


def _kontak_orang_tua(data: B.DetailAnak, boleh_aksi: bool, form_kontak: str) -> str:
    nama = ('<dt>Nama orang tua</dt><dd>%s</dd>' % e(data.nama_ortu)) if boleh_aksi and data.nama_ortu else ""
    isi = ('<dl class="admin-rincian">%s<dt>WhatsApp orang tua</dt><dd>%s</dd>'
           '<dt>Pesan terakhir</dt><dd>%s</dd></dl>'
           % (nama, _kontak_wa(data, boleh_aksi), e(COPY_PESAN_BELUM)))
    if boleh_aksi and data.wa:
        isi += '<p class="admin-meta">%s</p>' % e(COPY_NOMOR_DAFTAR)
    if boleh_aksi and form_kontak:
        isi += lipat_aksi("Ubah kontak…", KELAS_TOMBOL_LIPAT, form_kontak)
    return isi


def _halaman_ortu(data: B.DetailAnak, kartu_tautan: str, boleh_aksi: bool, form_pin: str) -> str:
    """Kartu "Halaman orang tua" (mockup): status tautan dan PIN, lalu Putar tautan dan Hapus PIN tirai.

    Tombol Salin tautan sengaja tidak ada: tautan baru hanya tampil sekali di respons privat (tautan_ortu_admin).
    """
    isi = ('<dl class="admin-rincian"><dt>Tautan</dt><dd>%s</dd><dt>PIN tirai</dt><dd>%s</dd></dl>'
           % (_tautan_status(data), _status_pin(data)))
    if not boleh_aksi:
        return isi + '<p class="admin-meta">%s</p>' % e(COPY_BACA_SAJA)
    isi += lipat_aksi("Putar tautan…", KELAS_TOMBOL_LIPAT,
                      kartu_tautan or '<p class="admin-meta">Formulir tautan belum tersedia.</p>')
    if data.pin_terpasang and form_pin:
        isi += form_pin
    return isi


def _orang_tua(data: B.DetailAnak, kartu_tautan: str, boleh_aksi: bool, form_pin: str = "",
               pesan: str = "", form_kontak: str = "") -> str:
    dua_kartu = (_kartu("Kontak orang tua", _kontak_orang_tua(data, boleh_aksi, form_kontak))
                 + _kartu("Halaman orang tua", _halaman_ortu(data, kartu_tautan, boleh_aksi, form_pin)))
    return _kabar_pin(pesan) + '<div class="admin-dua-kolom">%s</div>' % dua_kartu


COPY_PERANGKAT_KOSONG = "Tidak ada"


def _perangkat_teks(perangkat) -> str:
    """Perangkat aktif: jumlah sesi yang belum kedaluarsa; akun tak terbaca = strip."""
    if perangkat is None:
        return "—"
    if perangkat.jumlah <= 0:
        return COPY_PERANGKAT_KOSONG
    return "%d perangkat" % perangkat.jumlah


def _masuk_terakhir_teks(perangkat) -> str:
    if perangkat is None or perangkat.masuk_terakhir is None:
        return "—"
    return _tanggal_epoch(int(perangkat.masuk_terakhir))


def _aksi_login(login_id, form_keluarkan: str, internal: bool = False) -> str:
    """Keluarkan perangkat sebagai formulir langsung; tanpa formulir tetap tautan ke halaman tinjau. Akun internal
    tanpa tautan setel ulang sandi (namanya tidak diketahui siapa pun)."""
    if form_keluarkan:
        return form_keluarkan
    setel = "" if internal else (
        '<a class="admin-tombol admin-tombol-sekunder admin-tombol-kecil" href="/admin/tinjau?aksi=account_password_reset&amp;id=%s">'
        'Setel ulang sandi…</a>' % e(login_id))
    return (
        '<div class="admin-aksi-baca">%s'
        '<a class="admin-tombol admin-tombol-sekunder admin-tombol-kecil" href="/admin/tinjau?aksi=account_session_revoke&amp;id=%s">'
        'Keluarkan perangkat…</a></div>' % (setel, e(login_id))
    )


def _login(data: B.DetailAnak, form_keluarkan: str, boleh_aksi: bool, form_sandi: str = "") -> str:
    anak = data.anak
    if not anak.login_pengguna:
        isi = '<p class="admin-meta">Anak ini belum punya login. Masuk lewat QR atau tautan dari guru itu normal.</p>'
        if boleh_aksi:
            isi += ('<div class="admin-aksi-baca"><a class="admin-tombol admin-tombol-sekunder admin-tombol-kecil" href="/admin/tinjau?aksi=student_login_create&amp;id=%d"'
                    '>Buat login murid</a></div>' % anak.id)
        return _kartu("Login anak", isi)
    internal = nama_akun.murid_internal(anak.login_pengguna)
    nama_login = e(nama_akun.TEKS_LEWAT_ORTU) if internal else "<code>%s</code>" % e(anak.login_pengguna)
    isi = (
        '<dl class="admin-rincian"><dt>Login anak</dt><dd>%s</dd>'
        '<dt>Perangkat aktif</dt><dd>%s</dd><dt>Masuk terakhir</dt><dd>%s</dd></dl>'
        % (nama_login, e(_perangkat_teks(data.perangkat)), e(_masuk_terakhir_teks(data.perangkat)))
    )
    if boleh_aksi and anak.login_id:
        isi += _aksi_login(anak.login_id, form_keluarkan, internal)
        if form_sandi and not internal:
            isi += lipat_aksi("Setel ulang sandi…", admin_pola.KELAS_TOMBOL_BARIS, form_sandi)
    return _kartu("Login anak", isi)


COPY_HAPUS_ANAK_TERTAHAN = (
    "Hapus anak tidak tersedia: profil punya riwayat atau referensi terlindungi, "
    "atau pemeriksaan hapus belum bisa dibaca."
)


def _tombol_hapus_anak(siswa_id: int, boleh_hapus: bool) -> str:
    """Hapus anak: tautan ke halaman tinjau bila pemeriksaan lolos; tombol nonaktif bila tidak."""
    if not boleh_hapus:
        return '<button type="button" class="admin-tombol admin-bahaya admin-tombol-kecil" disabled>Hapus anak…</button>'
    return ('<a class="admin-tombol admin-bahaya admin-tombol-kecil" href="/admin/tinjau?aksi=student_delete&amp;id=%d">'
            'Hapus anak…</a>' % siswa_id)


def _tombol_hapus_login(login_id) -> str:
    """Hapus login selalu tampil (mockup); nonaktif bila anak tidak punya login."""
    if not login_id:
        return '<button type="button" class="admin-tombol admin-bahaya admin-tombol-kecil" disabled>Hapus login…</button>'
    return ('<a class="admin-tombol admin-bahaya admin-tombol-kecil" href="/admin/tinjau?aksi=account_login_delete&amp;id=%s">'
            'Hapus login…</a>' % e(login_id))


def _zona_bahaya(data: B.DetailAnak, boleh_aksi: bool, boleh_hapus: bool) -> str:
    if not boleh_aksi:
        return ""
    aksi = [_tombol_hapus_login(data.anak.login_id), _tombol_hapus_anak(data.anak.id, boleh_hapus)]
    tagihan = " (anak ini punya tagihan, jadi tidak bisa dihapus)" if data.tagihan and not boleh_hapus else ""
    tertahan = "" if boleh_hapus else '<p class="admin-meta">%s</p>' % e(COPY_HAPUS_ANAK_TERTAHAN)
    isi = (
        '<p>Hapus login: data belajar dan tagihan tetap. Hapus anak hanya untuk profil tanpa riwayat%s.</p>'
        '<div class="admin-aksi-baca">%s</div>%s' % (tagihan, "".join(aksi), tertahan)
    )
    return admin_pola.zona_bahaya("Zona bahaya", isi)


def _riwayat(hasil) -> str:
    """Garis waktu Riwayat (mockup): tindakan terbaru dulu; tanpa kontak, sandi, atau token."""
    if hasil is None or (getattr(hasil, "gagal", True) and not getattr(hasil, "baris", ())):
        return _kartu("Riwayat", '<p class="admin-kartu admin-galat" role="alert">%s</p>'
                      % e(COPY_RIWAYAT_GAGAL))
    galat = ('<p class="admin-kartu admin-galat" role="alert">%s</p>' % e(COPY_RIWAYAT_GAGAL_SEBAGIAN)
             if hasil.gagal else "")
    if not hasil.baris:
        return admin_pola.kosong("Belum ada riwayat", COPY_RIWAYAT_KOSONG)
    baris = "".join(
        '<li class="admin-entri"><div class="admin-entri-baris"><span class="admin-entri-kalimat">%s</span>'
        '<span class="admin-meta">%s · oleh %s</span></div></li>'
        % (e(item.aksi), e(admin_pola.tanggal_wib(item.waktu)), e(item.oleh))
        for item in hasil.baris
    )
    return (
        '<section class="admin-kartu"><div class="admin-kartu-kepala">'
        '<h2>Riwayat</h2><span class="admin-meta">%d tindakan terbaru</span></div>'
        '<ol class="admin-entri-daftar" aria-label="Riwayat anak">%s</ol></section>'
        % (len(hasil.baris), baris)
    ) + galat


COPY_GALAT_DETAIL_JUDUL = "Detail anak tidak bisa dimuat"
COPY_GALAT_DETAIL_KALIMAT = "Coba lagi sebentar lagi. Tidak ada perubahan yang tersimpan setengah jalan."


def render_detail_galat() -> str:
    """Kartu galat detail anak (mockup): jejak kembali ke daftar lalu kartu galat; tanpa data anak."""
    return ('<p class="admin-jejak"><a href="/admin?section=siswa">← Anak &amp; orang tua</a></p>'
            + admin_pola.galat_kartu(COPY_GALAT_DETAIL_JUDUL, COPY_GALAT_DETAIL_KALIMAT))


def render_detail(
    data: B.DetailAnak,
    *,
    tab: str = "ringkasan",
    form_kelas: str = "",
    kartu_tautan: str = "",
    form_keluarkan: str = "",
    form_pin: str = "",
    form_kontak: str = "",
    pesan: str = "",
    boleh_aksi: bool = False,
    boleh_hapus: bool = False,
    riwayat=None,
    form_sandi: str = "",
    kartu_lomba: str = "",
    kartu_akun_ortu: str = "",
) -> str:
    """Detail anak bertab GET tanpa JavaScript; tab tak dikenal jatuh ke Ringkasan."""
    aktif = tab_aktif(tab)
    penyusun = {
        "ringkasan": lambda: _peringatan(data) + _ringkasan(data, form_kelas, boleh_aksi),
        "paket": lambda: _paket(data) + kartu_lomba,
        "belajar": lambda: _belajar(data),
        "riwayat": lambda: _riwayat(riwayat),
        "orang_tua": lambda: _orang_tua(data, kartu_tautan, boleh_aksi, form_pin, pesan, form_kontak) + kartu_akun_ortu,
        "login": lambda: _login(data, form_keluarkan, boleh_aksi, form_sandi),
    }
    isi = penyusun[aktif]()
    return (
        '<p class="admin-jejak"><a href="/admin?section=siswa">\u2190 Anak &amp; orang tua</a>'
        ' \u203a %s</p>' % e(data.anak.nama)
        + _tabs(data.anak.id, aktif, tautan_belum=not data.tautan_dibuat) + isi
        + _zona_bahaya(data, boleh_aksi, boleh_hapus)
    )


def _ringkasan(data: B.DetailAnak, form_kelas: str, boleh_aksi: bool) -> str:
    """Tab Ringkasan (mockup): identitas kiri, Terakhir kanan (kehadiran, tugas, Latihan Harian + sesi latihan terakhir)."""
    terakhir = daftar_terakhir(data.belajar, data.anak.id) + _terakhir(data)
    return ('<div class="admin-dua-kolom"><div>%s</div><div>%s</div></div>'
            % (_identitas(data, form_kelas, boleh_aksi), _kartu("Terakhir", terakhir)))


def judul_detail(data: B.DetailAnak) -> str:
    """Subjudul kepala halaman detail: kode, kelas, dan status paket."""
    bagian = [data.kode or "#%d" % data.anak.id, _kelas(data.anak.kelas_sekolah),
              _STATUS_PAKET.get(data.status_paket, "Tanpa paket")]
    return " \u00b7 ".join(bagian)
