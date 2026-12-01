"""Renderer murni halaman admin sakelar fitur (tanpa I/O, tanpa JS baru).

Satu tabel memuat semua sakelar — sakelar fitur Pengaturan layanan dan sakelar Pengaturan les — dengan satu baris
per fitur, dikelompokkan per area (baris judul area). Penjelasan (dampak, akibat mati, sumber, revisi) dilipat di
``<details>`` supaya tabel tetap rapat. Tombol ubah netral (tidak merah); mematikan fitur yang sedang hidup tetap
memakai konfirmasi ``data-konfirmasi`` yang menyebut akibatnya (skrip konfirmasi admin yang sudah ada).

Kontrak form:

- Sakelar fitur yang sedang HIDUP tetap POST satu per satu ke ``/admin/sakelar`` dengan tepat ``csrf``, ``tinjauan``,
  ``reauth``, dan ``aksi`` (jalur lama) supaya konfirmasi mematikan tidak hilang.
- Sakelar fitur yang sedang MATI dan boleh dinyalakan dikumpulkan menjadi SATU form per area: centang geser CSS
  (tanpa JavaScript) yang terhubung ke form lewat atribut ``form``, satu sandi, satu tombol "Simpan perubahan area
  ini". Handler area (aksi ``simpan_area_sakelar``) memeriksa CSRF, tinjauan bertanda tangan yang mengikat area dan
  daftar (nama, revisi), sandi ulang, lalu hanya menulis sakelar yang nilainya berubah.
- Sakelar Pengaturan les tetap POST ke ``/admin/kelas/pengaturan-les`` dengan form yang sama seperti halaman
  Aturan les: semua kunci ``pengaturan_les.DEFINISI`` ikut terkirim; nilai yang tidak diubah dikirim apa adanya
  sebagai field tersembunyi, dan satu sakelar baris ini dikirim dengan nilai tujuan (kebalikan keadaannya).
  Handler lama yang memutuskan, jadi CSRF + tinjauan + optimistic concurrency tetap sama.

Prasyarat yang belum terpenuhi hanya ditampilkan di sini sebagai kenyamanan; penegakannya di server.
Semua nilai dinamis di-escape.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping, Optional, Sequence, Tuple

import feature_switch
import pengaturan_les as pl
import pengaturan_les_admin_http as les_http
import sakelar_registry
from admin_komponen import badge_aktif, e, lipat_aksi
from admin_rekening_pages import KEADAAN_KOSONG, KEADAAN_TERISI, RUTE_REKENING

RUTE = "/admin/sakelar"
RUTE_LES = les_http.RUTE
AKSI_LES = les_http.AKSI_SIMPAN
JUDUL = "Sakelar fitur"
SUBJUDUL = "Semua sakelar dalam satu halaman, dikelompokkan per area. Mati berarti fiturnya tersembunyi, datanya tidak dihapus."
AKSI_UBAH = "ubah_sakelar"
AKSI_AREA = "simpan_area_sakelar"
FUNNEL = "FUNNEL_AKTIF"
TRANSFER = "PESANAN_TRANSFER_AKTIF"
KETERANGAN_TABEL = "Keterangan: %d sakelar · %d hidup"
COPY_AREA_SIMPAN = (
    "Centang fitur yang ingin dinyalakan, lalu simpan sekali untuk area ini. Fitur yang sedang hidup dimatikan "
    "lewat tombol Matikan di barisnya supaya konfirmasi akibatnya tetap muncul."
)

COPY_HASIL = {
    "tersimpan": "Pengaturan tersimpan. Perubahan berlaku dalam beberapa detik.",
    "tetap": "Tidak ada perubahan untuk disimpan. Pengaturan tidak diubah.",
    "pendaftaran_tersimpan": "Pengaturan pendaftaran mandiri tersimpan.",
}
KODE_HASIL = frozenset(COPY_HASIL)
COPY_TANPA_SESI = "Tampilan baca-saja. Masuk melalui formulir untuk mengubah pengaturan."
COPY_CATATAN = (
    "Saat Anda pertama kali mengubah salah satu fitur, nilai bawaan server untuk semua fitur di halaman ini "
    "disimpan lebih dulu. Sesudah itu pengaturan di halaman ini yang berlaku, dan mengubah nilai bawaan server "
    "tidak lagi berpengaruh."
)
COPY_LES_TIDAK_TERBACA = (
    "Sakelar Pengaturan les belum bisa dibaca di server ini. Sakelar fitur di halaman ini tetap berlaku; "
    "operator perlu memeriksa penyimpanan pengaturan les."
)
COPY_TIDAK_SIAP = (
    "Database sakelar tidak dapat dibaca atau skemanya tidak dikenal di server ini. Tidak ada yang diubah. "
    "Operator perlu memeriksa berkas sakelar sebelum sakelar bisa dilihat atau diubah."
)
COPY_GALAT_KONFLIK = (
    "Sakelar sudah diubah sejak halaman ini dibuka. Buka ulang halaman sakelar, periksa nilai terbaru, "
    "lalu coba lagi. Tidak ada yang diubah."
)
COPY_GALAT_ISIAN = "Permintaan ubah sakelar tidak sah. Tidak ada yang diubah."
COPY_PRASYARAT = "Sakelar belum bisa dinyalakan karena prasyarat belum terpenuhi. Tidak ada yang diubah."
COPY_BELUM_FUNNEL = "Cek Kemampuan dan Paket Coba harus dibuka lebih dulu."
COPY_BELUM_REKENING = "Rekening transfer harus diisi dulu di halaman Rekening transfer (atau belum bisa diperiksa)."
COPY_KONFIRMASI_MATI = "Matikan %s? %s"
LABEL_SUMBER = {
    "db": "diatur admin di halaman ini",
    "env": "nilai bawaan server, belum pernah diubah di sini",
}

Token = Tuple[str, str]

# Satu area = satu baris judul bergabung. Id area dipakai tautan "Lompat ke" halaman induk.
AREA = (
    ("penjualan", "Penjualan dan pembayaran",
     ("FUNNEL_AKTIF", "PESANAN_TRANSFER_AKTIF", "PAKET_BELAJAR", "ganti_paket_status_aktif")),
    ("pendaftaran-layanan", "Pendaftaran",
     ("DAFTAR_AKUN_ANAK", "DAFTAR_GURU")),
    ("kelas-jadwal", "Kelas dan jadwal",
     ("jadwal_tetap_aktif", "izin_guru_aktif", "private_otomatis_aktif", "pengganti_tawar_aktif",
      "wa_antrean_aktif")),
    ("ruang-anak", "Ruang Anak dan laporan",
     ("guru_tugas_aktif", "cek_ulang_aktif", "laporan_lengkap_aktif", "honor_guru_aktif")),
    ("belajar", "Fitur belajar",
     ("OSN_CEK_BLUEPRINT", "OSN_DASAR_LENGKAP", "OSN_BILANGAN_SEKOLAH", "OSN_MATEMATIKA_AWAL",
      "OSN_MATERI_DASAR", "OSN_CETAK_RINGKAS", "OSN_BANK_KALIMAT", "OSN_LOMBA")),
    ("latihan-harian", "Latihan Harian",
     ("LATIHAN_HARIAN", "ulangi_soal_aktif", "xp_level_aktif")),
    ("panel-guru", "Panel Guru",
     ("panel_guru_aktif", "panel_guru_v2_aktif", "profil_murid_guru_aktif", "notifikasi_guru_aktif")),
)
KUNCI_LES = tuple(kunci for kunci, data in pl.DEFINISI.items() if data[0] == pl.BOOL)


def _periksa_area() -> Tuple[str, ...]:
    """Urutan tampilan semua sakelar; salah susun = kesalahan programmer, bukan halaman separuh."""
    urutan = tuple(nama for _id, _judul, daftar in AREA for nama in daftar)
    harus = set(feature_switch.NAMA_SAKELAR) | set(KUNCI_LES)
    if len(urutan) != len(set(urutan)) or set(urutan) != harus:
        raise RuntimeError("Area sakelar harus memuat tepat semua sakelar fitur dan sakelar Pengaturan les.")
    return urutan


URUTAN = _periksa_area()


@dataclass(frozen=True)
class BagianSakelar:
    """Hasil render bagian sakelar: satu tabel per area untuk halaman induk, ditambah status ringkas fitur."""

    tabel: str
    status: Tuple[Tuple[str, str, bool], ...]  # (nama, label, aktif) untuk ringkasan
    umpan_balik: str = ""
    catatan: str = ""
    catatan_teknis: str = ""
    galat_les: str = ""


def id_kartu(nama: str) -> str:
    """Id jangkar baris satu sakelar fitur, mis. s-funnel_aktif."""
    return "s-" + nama.lower()


def id_baris(kunci: str) -> str:
    """Id jangkar baris satu sakelar Pengaturan les; kuncinya sudah huruf kecil."""
    return "s-les-" + kunci


def badge_status(aktif: bool, *, teks_aktif: str = "Aktif", teks_mati: str = "Mati") -> str:
    """Penanda status besar: hijau untuk aktif, netral untuk mati."""
    return badge_aktif(aktif, teks_aktif, teks_mati)


def _hidden(csrf: str, tinjauan: str) -> str:
    return ('<input type="hidden" name="csrf" value="%s"><input type="hidden" name="tinjauan" value="%s">'
            % (e(csrf), e(tinjauan)))


def _label_aksi(aktif: bool) -> Tuple[str, str]:
    """(teks tombol, teks ringkasan terlipat) netral untuk kedua arah."""
    return ("Matikan", "Matikan fitur ini…") if aktif else ("Hidupkan", "Hidupkan fitur ini…")


def _form(sakelar: feature_switch.Sakelar, token: Token) -> str:
    info = sakelar_registry.info(sakelar.nama)
    aktif = sakelar.aktif
    teks, ringkasan = _label_aksi(aktif)
    konfirmasi = ' data-konfirmasi="%s"' % e(COPY_KONFIRMASI_MATI % (info.label, info.akibat_mati)) if aktif else ""
    form = (
        '<form class="admin-form-bagian admin-form-pendek" method="post" action="%s"%s>%s'
        '<label>Sandi admin saat ini<input type="password" name="reauth" required '
        'autocomplete="current-password"></label>'
        '<button class="admin-tombol" type="submit">%s</button></form>'
        % (RUTE, konfirmasi, _hidden(*token), teks))
    return lipat_aksi(ringkasan, "admin-tombol", form)


def _tombol_terkunci(teks: str) -> str:
    return '<button class="admin-tombol" type="button" disabled>%s</button>' % e(teks)


def _tautan_prasyarat(teks: str) -> str:
    if teks != COPY_BELUM_REKENING:
        return ""
    return ' <a class="admin-tautan-teks" href="%s">Buka halaman rekening</a>' % RUTE_REKENING


def _prasyarat(belum: Sequence[str]) -> str:
    daftar = "".join("<li>%s%s</li>" % (e(teks), _tautan_prasyarat(teks)) for teks in belum)
    return '<p class="admin-meta">Belum bisa dinyalakan karena:</p><ul class="admin-meta">%s</ul>' % daftar


def _tindakan(sakelar: feature_switch.Sakelar, tokens: Optional[Mapping[str, Token]],
              belum: Sequence[str]) -> str:
    if tokens is None:
        return '<span class="admin-meta">Masuk melalui formulir untuk mengubah</span>'
    if sakelar.nama in tokens:
        return _form(sakelar, tokens[sakelar.nama])
    teks = _label_aksi(sakelar.aktif)[0]
    return _tombol_terkunci(teks + " fitur ini") + (_prasyarat(belum) if belum else "")


def _penjelasan_fitur(sakelar: feature_switch.Sakelar) -> str:
    """Penjelasan dilipat: dampak, akibat mati, lalu sumber dan revisi (bukan jargon di baris tabel)."""
    info = sakelar_registry.info(sakelar.nama)
    akibat = ('<p class="admin-meta">Bila dimatikan: %s</p>' % e(info.akibat_mati)) if sakelar.aktif else ""
    return (
        '<details class="admin-sakelar-ket"><summary>Kenapa?</summary>'
        '<p class="admin-meta">%s</p>%s<p class="admin-meta">Nilai ini %s. Revisi %d.</p></details>'
        % (e(info.dampak), akibat, e(LABEL_SUMBER.get(sakelar.sumber, sakelar.sumber)), sakelar.revisi)
    )


def _saklar_geser(aktif: bool, teks_aktif: str = "Hidup", teks_mati: str = "Mati") -> str:
    """Status satu baris: badge teks ditambah gambar saklar geser CSS (dekoratif, tanpa JavaScript).

    Gambar geser TIDAK bisa diklik: handler POST hanya menerima satu sakelar per kiriman dan menolak field
    tambahan, jadi tindakan tetap tombol per baris yang meminta sandi admin. Gambar ini hanya mempercepat
    membaca keadaan hidup/mati.
    """
    return ('%s <span class="admin-saklar%s" aria-hidden="true"><span class="admin-saklar-tuas"></span></span>'
            % (badge_status(aktif, teks_aktif=teks_aktif, teks_mati=teks_mati),
               " admin-saklar-hidup" if aktif else ""))


def _baris_fitur(sakelar: feature_switch.Sakelar, tokens: Optional[Mapping[str, Token]],
                 prasyarat: Mapping[str, Sequence[str]], token_area: Optional[Mapping[str, Token]] = None,
                 id_area: str = "") -> str:
    info = sakelar_registry.info(sakelar.nama)
    belum = () if sakelar.aktif else tuple(prasyarat.get(sakelar.nama, ()))
    boleh = tokens is not None and sakelar.nama in tokens
    if tokens is None:
        tindakan = '<span class="admin-meta">Masuk melalui formulir untuk mengubah</span>'
    elif sakelar.aktif:
        # Mematikan tetap jalur lama: konfirmasi akibatnya ikut terbawa di form baris.
        tindakan = _form(sakelar, tokens[sakelar.nama])
    elif belum:
        tindakan = _tombol_terkunci(_label_aksi(False)[0] + " fitur ini") + _prasyarat(belum)
    elif boleh and token_area is not None and id_area in token_area:
        tindakan = _saklar_centang(sakelar.nama, id_area, info.label)
    else:
        tindakan = '<span class="admin-meta">Tidak bisa diubah di sini.</span>'
    return (
        '<tr id="%s"><td data-l="Fitur"><strong>%s</strong>%s</td>'
        '<td data-l="Status">%s</td><td data-l="Ubah" class="aksi">%s</td></tr>'
        % (id_kartu(sakelar.nama), e(info.label), _penjelasan_fitur(sakelar), _saklar_geser(sakelar.aktif),
           tindakan)
    )


def _nilai_les(les: Mapping[str, object], kunci: str) -> str:
    return pl.ke_teks(les[kunci])


def _form_les(kunci: str, les: Mapping[str, object], token: Token, aktif: bool) -> str:
    """Form satu sakelar Pengaturan les: semua kunci DEFINISI terkirim, hanya kunci baris ini yang berubah."""
    tersembunyi = "".join(
        '<input type="hidden" name="%s" value="%s">' % (e(nama), e(_nilai_les(les, nama)))
        for nama in pl.DEFINISI if nama != kunci)
    tujuan = "0" if aktif else "1"
    teks = _label_aksi(aktif)[0]
    return (
        '<form class="admin-form-bagian admin-form-pendek" method="post" action="%s">%s%s'
        '<input type="hidden" name="%s" value="%s">'
        '<button class="admin-tombol" type="submit">%s</button></form>'
        % (RUTE_LES, _hidden(*token), tersembunyi, e(kunci), tujuan, teks)
    )


def _tindakan_les(kunci: str, les: Optional[Mapping[str, object]], token_les: Optional[Token]) -> Tuple[str, str]:
    """(badge status, sel tindakan) satu sakelar Pengaturan les; data tak terbaca = jujur, bukan "mati"."""
    if les is None:
        return ('<span class="admin-badge">Tidak bisa dibaca</span>', "")
    aktif = bool(les[kunci])
    if token_les is None:
        return (_saklar_geser(aktif), '<span class="admin-meta">Masuk melalui formulir untuk mengubah</span>')
    return (_saklar_geser(aktif), _form_les(kunci, les, token_les, aktif))


def id_form_area(id_area: str) -> str:
    """Id form simpan satu area; centang di baris tabel terhubung lewat atribut ``form``."""
    return "form-area-" + id_area


def _saklar_centang(nama: str, id_area: str, label: str) -> str:
    """Centang saklar geser (CSS) milik form area; tanpa JavaScript, nilai hanya dikirim bila dicentang."""
    return (
        '<label class="admin-saklar-label"><input type="checkbox" form="%s" name="%s" value="1">'
        '<span class="admin-saklar" aria-hidden="true"><span class="admin-saklar-tuas"></span></span>'
        '<span class="admin-sr">Hidupkan %s</span></label>'
        % (e(id_form_area(id_area)), e(nama), e(label))
    )


def _form_area_html(id_area: str, token: Token) -> str:
    return (
        '<form class="admin-area-simpan" id="%s" method="post" action="%s">%s'
        '<input type="hidden" name="aksi" value="%s">'
        '<p class="admin-meta">%s</p>'
        '<label>Sandi admin saat ini<input type="password" name="reauth" required '
        'autocomplete="current-password"></label>'
        '<button class="admin-tombol" type="submit">Simpan perubahan area ini</button></form>'
        % (e(id_form_area(id_area)), RUTE, _hidden(*token), AKSI_AREA, e(COPY_AREA_SIMPAN))
    )


def _baris_les(kunci: str, les: Optional[Mapping[str, object]], token_les: Optional[Token]) -> str:
    _jenis, _bawaan, label, _batas = pl.DEFINISI[kunci]
    badge, tindakan = _tindakan_les(kunci, les, token_les)
    return (
        '<tr id="%s"><td data-l="Fitur"><strong>%s</strong>%s</td>'
        '<td data-l="Status">%s</td><td data-l="Ubah" class="aksi">%s</td></tr>'
        % (id_baris(kunci), e(label), _penjelasan_les(), badge, tindakan)
    )


def _penjelasan_les() -> str:
    return (
        '<details class="admin-sakelar-ket"><summary>Kenapa?</summary>'
        '<p class="admin-meta">Mati berarti fiturnya tersembunyi; data yang sudah ada tidak dihapus. '
        'Angka aturan les diatur di <a class="admin-tautan-teks" href="%s">Aturan les</a>.</p></details>'
        % RUTE_LES
    )

def _hitung(daftar: Sequence[feature_switch.Sakelar], les: Optional[Mapping[str, object]]) -> Tuple[int, int]:
    jumlah_aktif = sum(1 for s in daftar if s.aktif)
    if les is not None:
        jumlah_aktif += sum(1 for kunci in KUNCI_LES if les[kunci])
        return len(daftar) + len(KUNCI_LES), jumlah_aktif
    return len(daftar), jumlah_aktif


def _tabel(daftar: Sequence[feature_switch.Sakelar], tokens: Optional[Mapping[str, Token]],
           prasyarat: Mapping[str, Sequence[str]], les: Optional[Mapping[str, object]],
           token_les: Optional[Token], token_area: Optional[Mapping[str, Token]] = None) -> str:
    """Satu tabel per area (bukan satu tabel panjang); setiap baris tetap satu sakelar.

    Sakelar fitur yang hidup memakai form baris lama (konfirmasi mematikan), sedangkan sakelar fitur yang mati
    dikumpulkan pada satu form area berisi centang geser CSS. Sakelar Pengaturan les tetap form baris ke
    rutenya sendiri.
    """
    peta_fitur = {s.nama: s for s in daftar}
    jumlah, hidup = _hitung(daftar, les)
    tabel_area = []
    for id_area, judul, anggota in AREA:
        baris = []
        bisa_centang = False
        for nama in anggota:
            if nama in peta_fitur:
                if (tokens is not None and nama in tokens and not peta_fitur[nama].aktif
                        and not prasyarat.get(nama) and token_area is not None and id_area in token_area):
                    bisa_centang = True
                baris.append(_baris_fitur(peta_fitur[nama], tokens, prasyarat, token_area, id_area))
            else:
                baris.append(_baris_les(nama, les, token_les))
        hidup_area = sum(1 for n in anggota if _hidup(n, peta_fitur, les))
        form_area = (_form_area_html(id_area, token_area[id_area])
                     if bisa_centang and token_area is not None and id_area in token_area else "")
        tabel_area.append(
            '<section class="admin-kartu admin-kartu-tabel admin-area" id="%s">'
            '<div class="admin-kartu-kepala"><h2>%s</h2><span class="admin-meta">%d sakelar \u00b7 %d hidup</span></div>'
            '<div class="admin-tabel-wrap" tabindex="0" role="region" aria-label="Sakelar %s">'
            '<table class="admin-tabel admin-tabel-kartu"><thead><tr><th scope="col">Fitur</th>'
            '<th scope="col">Status</th><th scope="col"><span class="admin-meta">Ubah</span></th></tr></thead>'
            '<tbody>%s</tbody></table></div>%s</section>'
            % (e(id_area), e(judul), len(anggota), hidup_area, e(judul), "".join(baris), form_area))
    return ('<div id="sakelar" class="admin-daftar-area"><div class="admin-kartu-kepala"><h2>%s</h2>'
            '<span class="admin-meta">%s</span></div>%s</div>'
            % (e(JUDUL), e(KETERANGAN_TABEL % (jumlah, hidup)), "".join(tabel_area)))


def _hidup(nama: str, peta_fitur: Mapping[str, feature_switch.Sakelar],
           les: Optional[Mapping[str, object]]) -> bool:
    if nama in peta_fitur:
        return peta_fitur[nama].aktif
    return bool(les[nama]) if les is not None and nama in les else False


def _umpan_balik(hasil: Optional[str]) -> str:
    if hasil not in COPY_HASIL:
        return ""
    return '<p class="admin-kartu admin-catatan" role="status" aria-atomic="true">%s</p>' % e(COPY_HASIL[hasil])


def _catatan_teknis() -> str:
    return ('<details class="admin-detail-teknis admin-catatan-teknis"><summary>Cara kerja pengaturan ini</summary>'
            '<p class="admin-meta">%s</p></details>' % e(COPY_CATATAN))


def _galat_les(les: Optional[Mapping[str, object]]) -> str:
    if les is not None:
        return ""
    return ('<p class="admin-kartu admin-galat" role="alert">%s</p>' % e(COPY_LES_TIDAK_TERBACA))


def bagian(daftar: Sequence[feature_switch.Sakelar], tokens: Optional[Mapping[str, Token]], *,
           prasyarat: Optional[Mapping[str, Sequence[str]]] = None, hasil: Optional[str] = None,
           les: Optional[Mapping[str, object]] = None,
           token_les: Optional[Token] = None,
           token_area: Optional[Mapping[str, Token]] = None) -> BagianSakelar:
    """Bagian sakelar. `tokens` = {nama: (csrf, tinjauan)} untuk form baris (mematikan fitur hidup), atau None
    (baca-saja, tanpa form); baris tanpa token memakai tombol nonaktif dan menampilkan `prasyarat`.

    `les` = nilai berlaku semua kunci Pengaturan les (None = tak terbaca), `token_les` = (csrf, tinjauan) form
    Pengaturan les atau None (baca-saja). `token_area` = {id area: (csrf, tinjauan)} untuk form simpan area
    berisi centang sakelar fitur yang sedang mati."""
    sisa = {} if prasyarat is None else prasyarat
    token_les_aktif = token_les if les is not None and tokens is not None else None
    token_area_aktif = token_area if tokens is not None else None
    return BagianSakelar(
        tabel=_tabel(daftar, tokens, sisa, les, token_les_aktif, token_area_aktif),
        status=tuple((s.nama, sakelar_registry.info(s.nama).label, s.aktif) for s in daftar),
        umpan_balik=_umpan_balik(hasil),
        catatan='<p class="admin-meta">%s</p>' % e(COPY_TANPA_SESI) if tokens is None else "",
        catatan_teknis=_catatan_teknis() if tokens is not None else "",
        galat_les=_galat_les(les))


def _langkah(teks: str, selesai: Optional[bool], keterangan: str) -> str:
    kelas, badge = {
        True: ("selesai", '<span class="admin-badge bien">Selesai</span>'),
        False: ("belum", '<span class="admin-badge perhatian">Belum</span>'),
        None: ("tak-tahu", '<span class="admin-badge">Belum bisa diperiksa</span>'),
    }[selesai]
    return ('<li class="admin-langkah-item %s"><div class="admin-langkah-isi"><strong>%s</strong>'
            '<span class="admin-meta">%s</span></div>%s</li>' % (kelas, e(teks), keterangan, badge))


def _langkah_rekening(rekening: Optional[str]) -> str:
    if rekening == KEADAAN_TERISI:
        return _langkah("Isi rekening tujuan transfer", True,
                        'Rekening sudah terisi. <a class="admin-tautan-teks" href="%s">Lihat atau ubah rekening</a>.'
                        % RUTE_REKENING)
    if rekening == KEADAAN_KOSONG:
        return _langkah("Isi rekening tujuan transfer", False,
                        'Rekening belum diisi. <a class="admin-tautan-teks" href="%s">Isi di halaman rekening</a>.'
                        % RUTE_REKENING)
    if rekening is None:
        return _langkah("Isi rekening tujuan transfer", None, "Status rekening belum bisa dibaca di server ini.")
    return _langkah("Isi rekening tujuan transfer", False,
                    "Skema rekening belum dipasang operator, jadi rekening belum bisa diisi.")


def _langkah_qris(qris_tutup: Optional[bool]) -> str:
    awal = "Tutup pembayaran QRIS"
    if qris_tutup:
        return _langkah(awal, True, "QRIS sudah tertutup.")
    if qris_tutup is None:
        return _langkah(awal, None, "Status QRIS belum bisa dibaca di server ini.")
    return _langkah(awal, False, 'QRIS masih terbuka. Pilih Tutup di kartu '
                                 '<a class="admin-tautan-teks" href="#pembayaran">Pembayaran QRIS</a>.')


def _langkah_transfer(transfer_aktif: bool) -> str:
    return _langkah("Nyalakan pembayaran transfer rekening", transfer_aktif,
                    ('Sudah menyala.' if transfer_aktif else
                     'Belum menyala. Gunakan tombol Nyalakan di baris '
                     '<a class="admin-tautan-teks" href="#%s">Pembayaran transfer rekening</a>.' % id_kartu(TRANSFER)))


def checklist_transfer(*, rekening: Optional[str], qris_tutup: Optional[bool], transfer_aktif: bool) -> str:
    """Langkah bernomor membuka transfer; status tiap langkah dari data server (bukan tebakan halaman).

    `rekening` = keadaan rekening (KEADAAN_*) atau None bila tak terbaca; `qris_tutup` = None bila tahap QRIS
    tak terbaca."""
    langkah = (_langkah_rekening(rekening), _langkah_qris(qris_tutup), _langkah_transfer(transfer_aktif))
    return ('<section class="admin-kartu admin-checklist" id="buka-transfer"><h3>Cara membuka transfer rekening</h3>'
            '<p class="admin-meta">Kerjakan berurutan. QRIS ditutup dulu supaya satu pesanan tidak terbayar dua kali.</p>'
            '<ol class="admin-langkah">%s</ol></section>' % "".join(langkah))


def halaman_galat() -> str:
    return ('<section class="admin-kartu admin-galat" role="alert"><h2>Belum siap</h2><p>%s</p></section>'
            % e(COPY_TIDAK_SIAP))


COPY_PENDAFTARAN_GALAT = (
    "Pengaturan pendaftaran mandiri belum bisa dibaca di server ini. Tidak ada yang diubah. "
    "Operator perlu memeriksa penyimpanan admin."
)


def halaman_pendaftaran_galat() -> str:
    return ('<section class="admin-kartu admin-galat" id="pendaftaran" role="alert"><h2>Pendaftaran mandiri: belum siap</h2>'
            '<p>%s</p></section>' % e(COPY_PENDAFTARAN_GALAT))


def halaman_pendaftaran_baca(dibuka: bool) -> str:
    """Sesi tanpa kuki (baca-saja): status saja, tanpa form."""
    return ('<section class="admin-kartu" id="pendaftaran"><div class="admin-fitur-kepala">'
            '<h2>Pendaftaran mandiri: %s</h2>%s</div>'
            '<p class="admin-meta">%s</p></section>'
            % ("dibuka" if dibuka else "ditutup",
               badge_status(dibuka, teks_aktif="Dibuka", teks_mati="Ditutup"), e(COPY_TANPA_SESI)))
