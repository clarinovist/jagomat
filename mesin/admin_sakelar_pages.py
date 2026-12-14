"""Renderer murni halaman admin sakelar fitur (tanpa I/O, tanpa JS baru selain skrip konfirmasi kecil).

Satu kartu per area memuat semua sakelar — sakelar fitur Pengaturan layanan dan sakelar Pengaturan les —
satu baris per fitur (mockup Admin baru). Penjelasan (dampak, akibat mati, sumber, revisi) dilipat di
``<details>``.

Kontrak form (satu form untuk semua area):

- Semua sakelar yang bisa diubah dirender sebagai centang di SATU form ``#form-sakelar``. Centang berarti hidup
  (nilai ``1``); tidak dicentang berarti mati. Field tersembunyi ``csrf`` dan ``tinjauan`` (bertanda tangan) membawa
  daftar (nama, revisi, keadaan saat dirender) untuk setiap centang, jadi kiriman hanya bisa memilih nilai di dalam
  daftar yang dilihat admin.
- Satu sandi (``reauth``) dan satu tombol "Simpan perubahan" di dalam dialog Tinjau untuk semua perubahan. Handler menulis hanya
  sakelar yang nilainya berubah, satu baris riwayat per sakelar; kegagalan di tengah dikembalikan (kompensasi).
- Sakelar yang prasyaratnya belum terpenuhi tidak dirender sebagai centang (tidak bisa dinyalakan dari sini).
- Sakelar yang sedang hidup dan akan dimatikan memakai atribut ``data-akibat``; skrip kecil membuka dialog Tinjau
  yang menyebut akibatnya sebelum form dikirim. Centang tetap di dalam form walau area tertutup atau tersaring.
- Sakelar Pengaturan les juga masuk form ini; angka dan teks Aturan les tetap di halamannya sendiri.

Semua nilai dinamis di-escape.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from typing import AbstractSet, Mapping, Optional, Sequence, Tuple

import design_tokens as T
import feature_switch
import pengaturan_les as pl
import sakelar_registry
from admin_komponen import badge_aktif, baris_aksi, e, kartu_baris, lipat_aksi, teks_meta
from admin_pola import KELAS_TOMBOL_BARIS, galat_kartu, kosong
from admin_rekening_pages import KEADAAN_KOSONG, KEADAAN_TERISI, RUTE_REKENING

RUTE = "/admin/sakelar"
RUTE_LES = "/admin/kelas/pengaturan-les"
JUDUL = "Sakelar fitur"
SUBJUDUL = "Semua sakelar dalam satu halaman, dikelompokkan per area. Mati berarti fiturnya tersembunyi, datanya tidak dihapus."
AKSI_SIMPAN = "simpan_sakelar"
ID_FORM = "form-sakelar"
FUNNEL = "FUNNEL_AKTIF"
TRANSFER = "PESANAN_TRANSFER_AKTIF"
COPY_SIMPAN = "Semua disimpan sekaligus. Jika ada yang gagal, tidak ada yang berubah."
JUDUL_TINJAU = "Simpan perubahan?"
JUDUL_TINJAU_BERUBAH = "Simpan {n} perubahan?"
COPY_KONFIRMASI_SEMUA = (
    "Simpan dan matikan fitur berikut? Fitur yang dimatikan disembunyikan; datanya tidak dihapus."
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
    "Database sakelar belum bisa dibaca di server ini. Tidak ada yang diubah. Operator perlu memeriksa berkas sakelar."
)
JUDUL_GALAT = "Sakelar tidak bisa dibaca"
COPY_GALAT_NILAI = "Aplikasi tetap memakai nilai terakhir. Jangan mengubah apa pun sampai halaman ini terbaca lagi."
COPY_GALAT_KONFLIK = (
    "Sakelar sudah diubah sejak halaman ini dibuka. Buka ulang halaman sakelar, periksa nilai terbaru, "
    "lalu coba lagi. Tidak ada yang diubah."
)
COPY_GALAT_ISIAN = "Permintaan ubah sakelar tidak sah. Tidak ada yang diubah."
COPY_PRASYARAT = "Sakelar belum bisa dinyalakan karena prasyarat belum terpenuhi. Tidak ada yang diubah."
COPY_BELUM_FUNNEL = "Cek Kemampuan dan Paket Coba harus dibuka lebih dulu."
COPY_BELUM_REKENING = "Rekening transfer harus diisi dulu di halaman Rekening transfer (atau belum bisa diperiksa)."
LABEL_SUMBER = {
    "db": "diatur admin di halaman ini",
    "env": "nilai bawaan server, belum pernah diubah di sini",
}

Token = Tuple[str, str]

# Satu area = satu baris judul bergabung. Id area dipakai tautan "Lompat ke" halaman induk.
AREA = (
    ("penjualan", "Penjualan",
     ("FUNNEL_AKTIF", "PESANAN_TRANSFER_AKTIF", "PAKET_BELAJAR")),
    ("pendaftaran-layanan", "Pendaftaran",
     ("DAFTAR_AKUN_ANAK", "DAFTAR_GURU")),
    ("kelas-jadwal", "Kelas & jadwal",
     ("jadwal_tetap_aktif", "izin_guru_aktif", "private_otomatis_aktif", "pengganti_tawar_aktif")),
    ("ruang-anak", "Ruang Anak & laporan",
     ("guru_tugas_aktif", "cek_ulang_aktif", "laporan_lengkap_aktif", "honor_guru_aktif")),
    ("belajar", "Fitur belajar",
     ("OSN_CEK_BLUEPRINT", "OSN_DASAR_LENGKAP", "OSN_BILANGAN_SEKOLAH", "OSN_MATEMATIKA_AWAL",
      "OSN_MATERI_DASAR", "OSN_CETAK_RINGKAS", "OSN_BANK_KALIMAT", "OSN_LOMBA", "lomba_unggah_aktif",
      "lomba_fokus_aktif", "ortu_bantu_ai_aktif", "OSN_LOMBA_SASMO")),
    ("latihan-harian", "Latihan Harian",
     ("LATIHAN_HARIAN", "ulangi_soal_aktif", "xp_level_aktif")),
    ("pesan", "Pesan", ("wa_antrean_aktif",)),
    ("panel-guru", "Panel Guru",
     ("panel_guru_aktif", "profil_murid_guru_aktif", "notifikasi_guru_aktif")),
)
KUNCI_LES = pl.KUNCI_SAKELAR_LES
KODE_SAKELAR = frozenset(("tersimpan", "tetap"))
KODE_PENDAFTARAN = "pendaftaran_tersimpan"
AREA_TERBUKA = frozenset(("penjualan", "pendaftaran-layanan"))
COPY_INFO = "Apa yang terjadi saat mati?"
COPY_AKIBAT_LES = "Fiturnya disembunyikan; datanya tidak dihapus."
COPY_RILIS_MATERI = ("Sakelar bertanda Rilis materi: nyalakan hanya setelah isi materinya disetujui dan cadangan "
                     "pemulihan sudah mengenali jenis soal barunya.")
RILIS_MATERI = ("OSN_CEK_BLUEPRINT", "OSN_DASAR_LENGKAP", "OSN_BILANGAN_SEKOLAH", "OSN_MATEMATIKA_AWAL",
                "OSN_MATERI_DASAR")
# Baris turunan (anak -> induk): hanya tampilan menjorok; server tidak bergantung pada urutan ini.
INDUK = {
    "PESANAN_TRANSFER_AKTIF": "FUNNEL_AKTIF",
    "lomba_unggah_aktif": "OSN_LOMBA",
    "lomba_fokus_aktif": "OSN_LOMBA",
    "ortu_bantu_ai_aktif": "OSN_LOMBA",
    "OSN_LOMBA_SASMO": "OSN_LOMBA",
    "ulangi_soal_aktif": "LATIHAN_HARIAN",
    "xp_level_aktif": "LATIHAN_HARIAN",
    "profil_murid_guru_aktif": "panel_guru_aktif",
    "notifikasi_guru_aktif": "panel_guru_aktif",
}


def _periksa_area() -> Tuple[str, ...]:
    """Urutan tampilan semua sakelar; salah susun = kesalahan programmer, bukan halaman separuh."""
    urutan = tuple(nama for _id, _judul, daftar in AREA for nama in daftar)
    harus = set(feature_switch.NAMA_SAKELAR) | set(KUNCI_LES)
    if len(urutan) != len(set(urutan)) or set(urutan) != harus:
        raise RuntimeError("Area sakelar harus memuat tepat semua sakelar fitur dan sakelar Pengaturan les.")
    return urutan


def _periksa_induk(urutan: Tuple[str, ...]) -> None:
    """Baris turunan sah hanya bila induknya ada, di area yang sama, dan tampil lebih dulu."""
    posisi = {nama: i for i, nama in enumerate(urutan)}
    area_nama = {nama: id_area for id_area, _judul, daftar in AREA for nama in daftar}
    for anak, induk in INDUK.items():
        if anak not in posisi or induk not in posisi or posisi[induk] >= posisi[anak] \
                or area_nama[anak] != area_nama[induk]:
            raise RuntimeError("Induk sakelar tidak sah: %s di bawah %s." % (anak, induk))


URUTAN = _periksa_area()
_periksa_induk(URUTAN)


@dataclass(frozen=True)
class BagianSakelar:
    """Hasil render bagian sakelar: satu tabel per area untuk halaman induk, ditambah status ringkas fitur."""

    tabel: str
    status: Tuple[Tuple[str, str, bool], ...]  # (nama, label, aktif) untuk ringkasan
    umpan_balik: str = ""
    catatan: str = ""
    catatan_teknis: str = ""
    galat_les: str = ""
    umpan_pendaftaran: str = ""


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


def _tautan_prasyarat(teks: str) -> str:
    if teks != COPY_BELUM_REKENING:
        return ""
    return ' <a class="admin-tautan-teks" href="%s">Buka halaman rekening</a>' % RUTE_REKENING


def _prasyarat(belum: Sequence[str]) -> str:
    """Teks prasyarat di bawah tombol nonaktif (mockup: "Belum bisa dinyalakan: ...")."""
    isi = " ".join("%s%s" % (e(teks), _tautan_prasyarat(teks)) for teks in belum)
    return '<span class="admin-meta">Belum bisa dinyalakan: %s</span>' % isi


def _kolom_terkunci(belum: Sequence[str]) -> str:
    """Tombol Hidupkan yang nonaktif dengan teks prasyarat di bawahnya, rata kanan."""
    return ('<span style="display:flex;flex-direction:column;align-items:flex-end;gap:%s">%s%s</span>'
            % (T.SP_1, _tombol_terkunci("Hidupkan fitur ini"), _prasyarat(belum)))


def _chip_ubah() -> str:
    """Penanda "belum disimpan" per baris; tersembunyi sampai skrip melihat centang yang berbeda."""
    return '<span data-ubah-baris hidden><span class="admin-badge perhatian">belum disimpan</span></span>'


def _tombol_terkunci(teks: str) -> str:
    return '<button class="admin-tombol" type="button" disabled>%s</button>' % e(teks)


def _info(id_: str, label: str, isi: str) -> Tuple[str, str]:
    """Tombol "i" 44 px di kolom aksi dan panel penjelasan (dampak, akibat, sumber, revisi) di kolom kiri baris.

    Panel tersembunyi sampai tombol ditekan; skrip mengatur `hidden` dan `aria-expanded` (pola mockup B6_barisSakelar)."""
    id_panel = "ket-" + id_
    tombol = ('<button type="button" class="admin-sakelar-info" data-info aria-expanded="false" aria-controls="%s" '
              'aria-label="%s" title="%s">i</button>' % (id_panel, e("%s (%s)" % (COPY_INFO, label)), e(COPY_INFO)))
    panel = ('<div id="%s" hidden style="margin-top:%s;padding:%s %s;border-radius:%s;background:%s">%s</div>'
             % (id_panel, T.SP_2, T.SP_2, T.SP_3, T.RADIUS_SEDANG, T.ADMIN_AKSEN_LATAR, isi))
    return tombol, panel


def _penjelasan_fitur(sakelar: feature_switch.Sakelar) -> str:
    """Penjelasan dilipat: dampak, akibat mati (bila hidup), lalu sumber dan revisi (bukan jargon di baris tabel)."""
    info = sakelar_registry.info(sakelar.nama)
    akibat = ('<p class="admin-meta">Bila dimatikan: %s</p>' % e(info.akibat_mati)) if sakelar.aktif else ""
    return ('<p class="admin-meta">%s</p>%s<p class="admin-meta">Nilai ini %s. Revisi %d.</p>'
            % (e(info.dampak), akibat, e(LABEL_SUMBER.get(sakelar.sumber, sakelar.sumber)), sakelar.revisi))


def _status_statis(aktif: bool) -> str:
    """Status baca-saja satu baris: teks Hidup/Mati dan saklar dekoratif (tanpa form, tanpa JavaScript)."""
    return ('<span class="admin-sakelar-status">%s</span><span class="admin-saklar%s" aria-hidden="true">'
            '<span class="admin-saklar-tuas"></span></span>'
            % ("Hidup" if aktif else "Mati", " admin-saklar-hidup" if aktif else ""))


def _kontrol(nama: str, label: str, aktif: bool, akibat: str = "") -> str:
    """Satu saklar di dalam form tunggal: centang = hidup (nilai "1"). Teks Hidup/Mati ikut centang lewat CSS.

    `akibat` diisi hanya untuk sakelar yang sedang hidup; skrip tinjau membacanya saat ada yang akan dimatikan.
    `data-label` dipakai dialog tinjauan untuk menyebut nama sakelar."""
    atribut = " checked" if aktif else ""
    if akibat:
        atribut += ' data-akibat="%s"' % e("%s: %s" % (label, akibat))
    atribut += ' data-label="%s"' % e(label)
    return ('<label class="admin-saklar-label"><input type="checkbox" name="%s" value="1"%s>'
            '<span class="admin-sakelar-teks admin-sakelar-teks-mati" aria-hidden="true">Mati</span>'
            '<span class="admin-sakelar-teks admin-sakelar-teks-hidup" aria-hidden="true">Hidup</span>'
            '<span class="admin-saklar" aria-hidden="true"><span class="admin-saklar-tuas"></span></span>'
            '<span class="admin-sr">%s</span></label>' % (e(nama), atribut, e(label)))


def _baris(id_: str, label: str, penjelasan: str, kontrol: str, *, anak: bool = False, hidup: bool = False,
           lencana: str = "", tambahan: str = "") -> str:
    """Satu sakelar = satu baris daftar. Nama tebal, lencana, dan panel "i" di kiri; tombol "i" dan saklar di kanan.

    `data-cari` dan `data-hidup` dibaca skrip filter; `anak` menjorokkan baris turunan."""
    kelas = "admin-sakelar-baris admin-sakelar-anak" if anak else "admin-sakelar-baris"
    tanda = '<span class="admin-sakelar-anak-tanda" aria-hidden="true">↳</span>' if anak else ""
    tombol, panel = _info(id_, label, penjelasan)
    return ('<li class="%s" id="%s" data-cari="%s" data-hidup="%s"><div class="admin-sakelar-isi">%s<strong>%s</strong>%s%s%s</div>'
            '<div class="admin-sakelar-aksi">%s%s</div></li>'
            % (kelas, id_, e(label.lower()), "1" if hidup else "0", tanda, e(label), lencana, tambahan, panel,
               tombol, kontrol))


def _lencana_rilis(nama: str) -> str:
    return '<span class="admin-badge admin-sakelar-rilis">Rilis materi</span>' if nama in RILIS_MATERI else ""


def _belum_bisa_dinyalakan(sakelar: feature_switch.Sakelar, boleh: AbstractSet[str],
                           prasyarat: Mapping[str, Sequence[str]], bisa_ubah: bool) -> Tuple[str, ...]:
    """Teks prasyarat yang belum terpenuhi untuk sakelar yang terkunci di sini; kosong bila tidak terkunci.

    Satu sumber untuk baris dan untuk pembukaan area, supaya keduanya selalu sepakat."""
    if not bisa_ubah or sakelar.aktif or sakelar.nama in boleh:
        return ()
    return tuple(prasyarat.get(sakelar.nama, ()))


def _baris_fitur(sakelar: feature_switch.Sakelar, bisa_ubah: bool, boleh: AbstractSet[str],
                 belum: Sequence[str]) -> str:
    info = sakelar_registry.info(sakelar.nama)
    if not bisa_ubah:
        kontrol = _status_statis(sakelar.aktif)
    elif sakelar.nama in boleh:
        kontrol = _kontrol(sakelar.nama, info.label, sakelar.aktif, info.akibat_mati if sakelar.aktif else "")
    elif belum:
        kontrol = _status_statis(sakelar.aktif) + _kolom_terkunci(belum)
    else:
        kontrol = _status_statis(sakelar.aktif) + '<span class="admin-meta">Tidak bisa diubah di sini.</span>'
    tambahan = _chip_ubah() if bisa_ubah and sakelar.nama in boleh else ""
    return _baris(id_kartu(sakelar.nama), info.label, _penjelasan_fitur(sakelar), kontrol,
                  anak=sakelar.nama in INDUK, hidup=sakelar.aktif, lencana=_lencana_rilis(sakelar.nama),
                  tambahan=tambahan)


def _penjelasan_les() -> str:
    return ('<p class="admin-meta">Mati berarti fiturnya tersembunyi; data yang sudah ada tidak dihapus. '
            'Angka aturan les diatur di <a class="admin-tautan-teks" href="%s">Aturan les</a>.</p>' % RUTE_LES)


def _baris_les(kunci: str, les: Optional[Mapping[str, object]], bisa_ubah: bool, boleh: AbstractSet[str]) -> str:
    _jenis, _bawaan, label, _batas = pl.DEFINISI[kunci]
    lencana = _lencana_rilis(kunci)
    if les is None:
        return _baris(id_baris(kunci), label, _penjelasan_les(),
                      '<span class="admin-badge">Tidak bisa dibaca</span>', anak=kunci in INDUK, lencana=lencana)
    aktif = bool(les[kunci])
    if not bisa_ubah:
        kontrol = _status_statis(aktif)
    elif kunci in boleh:
        kontrol = _kontrol(kunci, label, aktif, COPY_AKIBAT_LES if aktif else "")
    else:
        kontrol = _status_statis(aktif) + '<span class="admin-meta">Tidak bisa diubah di sini.</span>'
    tambahan = _chip_ubah() if bisa_ubah and kunci in boleh else ""
    return _baris(id_baris(kunci), label, _penjelasan_les(), kontrol, anak=kunci in INDUK, hidup=aktif,
                  lencana=lencana, tambahan=tambahan)


def _hidup(nama: str, peta_fitur: Mapping[str, feature_switch.Sakelar],
           les: Optional[Mapping[str, object]]) -> bool:
    if nama in peta_fitur:
        return peta_fitur[nama].aktif
    return bool(les[nama]) if les is not None and nama in les else False


def _kartu_simpan(token: Token) -> str:
    """Satu sandi dan satu tombol untuk semua centang; hanya ada di dalam dialog Tinjau (penegakannya di server)."""
    return ('<div class="admin-kartu admin-sakelar-simpan"><p class="admin-meta">%s</p>'
            '<label>Sandi admin saat ini<input type="password" name="reauth" required '
            'autocomplete="current-password"></label>'
            '<div class="admin-sakelar-simpan-aksi"><button class="admin-tombol" type="submit">'
            'Simpan perubahan</button><a class="admin-tautan" href="%s">Batal</a></div></div>'
            % (e(COPY_SIMPAN), RUTE))


def _area_terbuka(id_area: str, anggota: Sequence[str], peta_fitur: Mapping[str, feature_switch.Sakelar],
                  les: Optional[Mapping[str, object]], boleh: AbstractSet[str],
                  prasyarat: Mapping[str, Sequence[str]], bisa_ubah: bool) -> bool:
    """Terbuka bawaan: Penjualan dan Pendaftaran, atau area dengan sakelar terkunci prasyarat atau Pengaturan les
    yang tak terbaca."""
    if id_area in AREA_TERBUKA:
        return True
    for nama in anggota:
        if nama in peta_fitur:
            if _belum_bisa_dinyalakan(peta_fitur[nama], boleh, prasyarat, bisa_ubah):
                return True
        elif les is None:
            return True
    return False


def _catatan_rilis(anggota: Sequence[str]) -> str:
    """Satu catatan per area yang memuat sakelar materi; dipasang sekali di atas daftar."""
    if not any(nama in RILIS_MATERI for nama in anggota):
        return ""
    return '<p class="admin-meta admin-sakelar-catatan">%s</p>' % e(COPY_RILIS_MATERI)


def _area_html(id_area: str, judul: str, anggota: Sequence[str], peta_fitur, les, bisa_ubah, boleh,
               prasyarat) -> str:
    baris = []
    for nama in anggota:
        if nama in peta_fitur:
            sakelar = peta_fitur[nama]
            belum = _belum_bisa_dinyalakan(sakelar, boleh, prasyarat, bisa_ubah)
            baris.append(_baris_fitur(sakelar, bisa_ubah, boleh, belum))
        else:
            baris.append(_baris_les(nama, les, bisa_ubah, boleh))
    hidup_area = sum(1 for nama in anggota if _hidup(nama, peta_fitur, les))
    terbuka = _area_terbuka(id_area, anggota, peta_fitur, les, boleh, prasyarat, bisa_ubah)
    lencana = " bien" if hidup_area == len(anggota) else ""
    return ('<details class="admin-kartu admin-sakelar-area" id="%s"%s>'
            '<summary class="admin-sakelar-kepala"><h2>%s</h2><span class="admin-badge%s">%d/%d hidup</span>'
            '<span class="admin-sakelar-ubah" data-ubah hidden></span></summary>%s'
            '<ul class="admin-sakelar-daftar" aria-label="Sakelar %s">%s</ul></details>'
            % (e(id_area), " open" if terbuka else "", e(judul), lencana, hidup_area, len(anggota),
               _catatan_rilis(anggota), e(judul), "".join(baris)))


def _filter_sakelar(hidup: int, dengan_berubah: bool) -> str:
    """Pil Semua, Hidup, Mati (+ Belum disimpan bila ada form) dan kotak cari. Tanpa JS hanya tampilan."""
    total = len(URUTAN)
    pil = [("semua", "Semua %d" % total, True), ("hidup", "Hidup %d" % hidup, False),
           ("mati", "Mati %d" % (total - hidup), False)]
    if dengan_berubah:
        pil.append(("berubah", "Belum disimpan 0", False))
    tombol = "".join('<button class="admin-sakelar-pil" type="button" data-filter="%s" aria-pressed="%s">%s</button>'
                     % (kode, "true" if aktif else "false", teks) for kode, teks, aktif in pil)
    return ('<div class="admin-sakelar-filter" role="group" aria-label="Tampilkan sakelar">%s'
            '<label class="admin-sakelar-cari-label" style="display:grid;gap:%s;flex:1 1 14rem;max-width:22rem">'
            'Cari sakelar<input class="admin-sakelar-cari" type="search" placeholder="Lomba, transfer, jadwal" '
            'data-cari-input></label>'
            '<button class="%s" type="button" data-cari-tombol>Cari</button>'
            '<button class="%s" type="button" data-cari-hapus style="display:none">Hapus</button>'
            '</div>' % (tombol, T.SP_1, KELAS_TOMBOL_BARIS, KELAS_TOMBOL_BARIS))


def _bar() -> str:
    """Bar lengket: muncul saat ada centang yang berbeda dari keadaan tersimpan (diatur skrip)."""
    return ('<div class="admin-sakelar-bar" data-bar hidden role="status">'
            '<span data-bar-teks></span>'
            '<div class="admin-sakelar-bar-aksi">'
            '<button class="admin-tombol admin-tombol-sekunder" type="button" data-batal>Batal</button>'
            '<button class="admin-tombol" type="button" data-tinjau>Tinjau dan simpan</button></div></div>'
            )


def _tinjau(token: Token) -> str:
    """Dialog Tinjau: daftar perubahan, lalu satu sandi dan satu tombol simpan. Sandi hanya ada di sini."""
    return ('<dialog class="admin-sakelar-tinjau" id="tinjau-sakelar" aria-labelledby="tinjau-sakelar-judul">'
            '<h2 id="tinjau-sakelar-judul">%s</h2>'
            '<ul class="admin-sakelar-tinjau-daftar" data-daftar-ubah></ul>'
            '%s'
            '<button class="admin-tombol admin-tombol-sekunder" type="button" data-kembali>Kembali</button></dialog>'
            % (e(JUDUL_TINJAU), _kartu_simpan(token)))


def _kosong_cari() -> str:
    """Keadaan kosong bila filter atau kata cari tidak cocok dengan sakelar mana pun; skrip yang menampilkannya."""
    aksi = '<button class="%s" type="button" data-tampil-semua>Tampilkan semua</button>' % KELAS_TOMBOL_BARIS
    return '<div data-kosong hidden>%s</div>' % kosong(
        "Tidak ada sakelar yang cocok", "Ganti filter atau kata pencarian.", aksi)


def _tabel(daftar: Sequence[feature_switch.Sakelar], les: Optional[Mapping[str, object]],
           prasyarat: Mapping[str, Sequence[str]], boleh: AbstractSet[str], token: Optional[Token]) -> str:
    """Satu kartu per area di dalam satu form; `token` None = baca-saja (tanpa form, centang, dan bar)."""
    peta_fitur = {s.nama: s for s in daftar}
    bisa_ubah = token is not None
    area = "".join(_area_html(id_area, judul, anggota, peta_fitur, les, bisa_ubah, boleh, prasyarat)
                   for id_area, judul, anggota in AREA)
    hidup = sum(1 for nama in URUTAN if _hidup(nama, peta_fitur, les))
    dengan_form = bisa_ubah and bool(boleh)
    if dengan_form:
        area = ('<form id="%s" method="post" action="%s">%s%s%s%s</form>'
                % (ID_FORM, RUTE, _hidden(*token), area, _bar(), _tinjau(token)))
    return '<div id="sakelar" class="admin-daftar-area">%s%s%s</div>' % (
        _filter_sakelar(hidup, dengan_form), area, _kosong_cari())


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


GAYA_BARIS_TINJAU = "padding:%s %s;border-radius:%s;" % (T.SP_2, T.SP_3, T.RADIUS_SEDANG)

SUB_SAKELAR = "Semua sakelar dalam satu halaman, dikelompokkan per area. Mati = fitur tersembunyi, data tidak dihapus."
SUB_LAYANAN = "Mati = fitur tersembunyi, data tidak dihapus."  # subjudul tab Pembayaran dan layanan (mockup)
SKRIP_KONFIRMASI_SAKELAR = ";var KONFIG=" + json.dumps({
    "form": ID_FORM,
    "subSakelar": SUB_SAKELAR,
    "subLayanan": SUB_LAYANAN,
    "ubah": "perubahan belum disimpan",
    "pilBerubah": "Belum disimpan",
    "chip": "diubah",
    "nyalakan": "Nyalakan ",
    "matikan": "Matikan ",
    "akibat": "Akibat:",
    "judulBerubah": JUDUL_TINJAU_BERUBAH,
    "gayaHidup": GAYA_BARIS_TINJAU + "background:%s;" % T.ADMIN_AKSEN_LATAR,
    "gayaMati": GAYA_BARIS_TINJAU + "background:%s;" % T.ADMIN_BAHAYA_LATAR,
}, ensure_ascii=False) + ";" + r'''(function(){
var SAKELAR=document.getElementById('sakelar');
if(!SAKELAR){return;}
var FORM=document.getElementById(KONFIG.form);
var BARIS=SAKELAR.querySelectorAll('li[data-cari]');
var AREA=SAKELAR.querySelectorAll('details.admin-sakelar-area');
var FILTER=SAKELAR.querySelector('.admin-sakelar-filter');
var PIL=FILTER?FILTER.querySelectorAll('[data-filter]'):[];
var CARI_INPUT=FILTER?FILTER.querySelector('input[type=search]'):null;
var BERUBAH_PIL=FILTER?FILTER.querySelector('[data-filter=berubah]'):null;
var KOSONG=SAKELAR.querySelector('[data-kosong]');
var CARI_TOMBOL=ambil(FILTER,'[data-cari-tombol]');
var CARI_HAPUS=ambil(FILTER,'[data-cari-hapus]');
var TAMPIL_SEMUA=ambil(SAKELAR,'[data-tampil-semua]');
var KEADAAN='semua';
var CARI='';
function kumpul(daftar){return Array.prototype.slice.call(daftar);}
function ambil(akar,sel){return akar?akar.querySelector(sel):null;}
function kotakCentang(li){return ambil(li,'input[type=checkbox]');}
function hidupBaris(li){var c=kotakCentang(li);return c?c.checked:li.getAttribute('data-hidup')==='1';}
function berubah(c){return c.checked!==c.defaultChecked;}
function daftarUbah(){return FORM?kumpul(FORM.querySelectorAll('input[type=checkbox]')).filter(berubah):[];}
function cocokKeadaan(li){
  var c=kotakCentang(li);
  if(KEADAAN==='hidup'){return hidupBaris(li);}
  if(KEADAAN==='mati'){return !hidupBaris(li);}
  if(KEADAAN==='berubah'){return !!c&&berubah(c);}
  return true;
}
function cocokCari(li){return CARI===''||li.getAttribute('data-cari').indexOf(CARI)!==-1;}
function tampilkanPil(){
  kumpul(PIL).forEach(function(p){p.setAttribute('aria-pressed',String(p.getAttribute('data-filter')===KEADAAN));});
}
function terapkanFilter(){
  var aktif=KEADAAN!=='semua'||CARI!=='';
  kumpul(BARIS).forEach(function(li){li.hidden=!(cocokKeadaan(li)&&cocokCari(li));});
  kumpul(AREA).forEach(function(area){
    var ada=area.querySelectorAll('li[data-cari]:not([hidden])').length;
    area.hidden=aktif&&ada===0;
    if(aktif&&ada>0){area.open=true;}
  });
  var adaCocok=kumpul(BARIS).some(function(li){return !li.hidden;});
  if(KOSONG){KOSONG.hidden=!aktif||adaCocok;}
  if(CARI_HAPUS){CARI_HAPUS.style.display=CARI===''?'none':'';}
  tampilkanPil();
}
kumpul(PIL).forEach(function(p){
  p.addEventListener('click',function(){KEADAAN=p.getAttribute('data-filter');terapkanFilter();});
});
if(CARI_INPUT){
  CARI_INPUT.addEventListener('input',function(){CARI=CARI_INPUT.value.trim().toLowerCase();terapkanFilter();});
}
function kosongkanCari(){if(CARI_INPUT){CARI_INPUT.value='';}CARI='';}
if(CARI_TOMBOL){CARI_TOMBOL.addEventListener('click',function(){
  CARI=CARI_INPUT?CARI_INPUT.value.trim().toLowerCase():'';terapkanFilter();
});}
if(CARI_HAPUS){CARI_HAPUS.addEventListener('click',function(){kosongkanCari();terapkanFilter();});}
if(TAMPIL_SEMUA){TAMPIL_SEMUA.addEventListener('click',function(){KEADAAN='semua';kosongkanCari();terapkanFilter();});}
kumpul(SAKELAR.querySelectorAll('button[data-info]')).forEach(function(b){
  b.addEventListener('click',function(){
    var panel=document.getElementById(b.getAttribute('aria-controls'));
    if(!panel){return;}
    panel.hidden=!panel.hidden;
    b.setAttribute('aria-expanded',String(!panel.hidden));
  });
});
var BAR=ambil(FORM,'[data-bar]');
var BAR_TEKS=ambil(FORM,'[data-bar-teks]');
var TINJAU=FORM?FORM.querySelector('dialog.admin-sakelar-tinjau'):null;
var DAFTAR_UBAH=ambil(TINJAU,'[data-daftar-ubah]');
var PW=ambil(FORM,'input[name=reauth]');
function segarkan(){
  var n=daftarUbah().length;
  if(BAR){BAR.hidden=n===0;}
  if(BAR_TEKS){BAR_TEKS.textContent=n+' '+KONFIG.ubah;}
  if(BERUBAH_PIL){BERUBAH_PIL.textContent=KONFIG.pilBerubah+' '+n;}
  kumpul(BARIS).forEach(function(li){
    var c=kotakCentang(li);
    li.classList.toggle('admin-sakelar-berubah',!!c&&berubah(c));
    var tanda=ambil(li,'[data-ubah-baris]');
    if(tanda){tanda.hidden=!(c&&berubah(c));}
  });
  kumpul(AREA).forEach(function(area){
    var k=kumpul(area.querySelectorAll('input[type=checkbox]')).filter(berubah).length;
    var chip=ambil(area,'[data-ubah]');
    if(chip){chip.hidden=k===0;chip.textContent=k+' '+KONFIG.chip;}
  });
  if(KEADAAN==='berubah'){terapkanFilter();}
}
if(FORM){
  FORM.addEventListener('change',segarkan);
  var BATAL=ambil(FORM,'[data-batal]');
  if(BATAL){BATAL.addEventListener('click',function(){FORM.reset();segarkan();});}
}
function isiTinjau(){
  if(!DAFTAR_UBAH){return;}
  var judul=ambil(TINJAU,'h2');
  var perubahan=daftarUbah();
  if(judul){judul.textContent=KONFIG.judulBerubah.replace('{n}',String(perubahan.length));}
  while(DAFTAR_UBAH.firstChild){DAFTAR_UBAH.removeChild(DAFTAR_UBAH.firstChild);}
  perubahan.forEach(function(c){
    var label=c.getAttribute('data-label')||c.name;
    var li=document.createElement('li');
    li.setAttribute('style',c.checked?KONFIG.gayaHidup:KONFIG.gayaMati);
    li.appendChild(document.createTextNode((c.checked?KONFIG.nyalakan:KONFIG.matikan)+label));
    var akibat=c.checked?null:c.getAttribute('data-akibat');
    if(akibat){
      var awalan=label+': ';
      var rincian=document.createElement('span');
      rincian.className='admin-meta';
      rincian.textContent=KONFIG.akibat+' '+(akibat.indexOf(awalan)===0?akibat.slice(awalan.length):akibat);
      li.appendChild(rincian);
    }
    DAFTAR_UBAH.appendChild(li);
  });
}
function bukaTinjau(){
  isiTinjau();
  if(TINJAU&&typeof TINJAU.showModal==='function'){
    if(!TINJAU.open){TINJAU.showModal();}
  } else if(TINJAU){
    TINJAU.hidden=false;
    TINJAU.scrollIntoView();
  }
  if(PW){PW.focus();}
}
var TOMBOL_TINJAU=ambil(FORM,'[data-tinjau]');
if(TOMBOL_TINJAU){TOMBOL_TINJAU.addEventListener('click',bukaTinjau);}
if(TINJAU){
  if(typeof TINJAU.showModal!=='function'){TINJAU.hidden=true;}
  var KEMBALI=ambil(TINJAU,'[data-kembali]');
  if(KEMBALI){KEMBALI.addEventListener('click',function(){
    if(typeof TINJAU.close==='function'){TINJAU.close();}else{TINJAU.hidden=true;}
  });}
  // Enter di form (misalnya kolom cari) tidak boleh menyimpan tanpa lewat dialog tinjau.
  if(FORM&&typeof TINJAU.showModal==='function'){
    FORM.addEventListener('submit',function(ev){if(!TINJAU.open){ev.preventDefault();bukaTinjau();}});
  }
}
var TABLIST=document.querySelector('.admin-tab-sakelar');
var PANEL_SAKELAR=document.getElementById('panel-sakelar');
var PANEL_LAYANAN=document.getElementById('panel-layanan');
function dalamPanel(panel,id){var t=document.getElementById(id);return !!(panel&&t&&panel.contains(t));}
function tabDariHash(){
  var id=location.hash.replace('#','');
  if(id==='layanan'||dalamPanel(PANEL_LAYANAN,id)){return 'layanan';}
  if(id==='sakelar'||dalamPanel(PANEL_SAKELAR,id)){return 'sakelar';}
  return null;
}
function pilihTab(nama,catatHash){
  var layanan=nama==='layanan';
  var sub=document.querySelector('.admin-kepala .admin-sub');
  if(sub){sub.textContent=layanan?KONFIG.subLayanan:KONFIG.subSakelar;}
  PANEL_SAKELAR.hidden=layanan;
  PANEL_LAYANAN.hidden=!layanan;
  kumpul(TABS).forEach(function(t){
    var terpilih=String(t.getAttribute('data-tab')===nama);
    t.setAttribute('aria-selected',terpilih);t.setAttribute('aria-pressed',terpilih);
  });
  if(catatHash){history.replaceState(null,'','#'+nama);}
}
if(TABLIST&&PANEL_SAKELAR&&PANEL_LAYANAN){
  var TABS=TABLIST.querySelectorAll('[role=tab]');
  TABLIST.hidden=false;
  kumpul(TABS).forEach(function(t){
    t.addEventListener('click',function(){pilihTab(t.getAttribute('data-tab'),true);});
  });
  var dariQuery=/[?&](dukungan=|hasil=pendaftaran_tersimpan)/.test(location.search);
  pilihTab(tabDariHash()||(dariQuery?'layanan':'sakelar'),false);
  window.addEventListener('hashchange',function(){
    var nama=tabDariHash();
    if(!nama){return;}
    pilihTab(nama,false);
    var t=document.getElementById(location.hash.replace('#',''));
    if(t){t.scrollIntoView();}
  });
}
segarkan();
})();'''


def bagian(daftar: Sequence[feature_switch.Sakelar], *, boleh: AbstractSet[str] = frozenset(),
           token: Optional[Token] = None, prasyarat: Optional[Mapping[str, Sequence[str]]] = None,
           hasil: Optional[str] = None, les: Optional[Mapping[str, object]] = None) -> BagianSakelar:
    """Bagian sakelar. `boleh` = nama sakelar yang dirender sebagai centang (ikut daftar tinjauan);
    `token` = (csrf, tinjauan) untuk form tunggal, atau None (baca-saja). `les` = nilai berlaku
    Pengaturan les (None = tak terbaca); `prasyarat` = teks belum terpenuhi per sakelar fitur yang mati.
    Umpan balik pendaftaran dipisah ke `umpan_pendaftaran` agar tampil di panel layanan."""
    sisa = {} if prasyarat is None else prasyarat
    return BagianSakelar(
        tabel=_tabel(daftar, les, sisa, boleh, token),
        status=tuple((s.nama, sakelar_registry.info(s.nama).label, s.aktif) for s in daftar),
        umpan_balik=_umpan_balik(hasil) if hasil in KODE_SAKELAR else "",
        catatan='<p class="admin-meta">%s</p>' % e(COPY_TANPA_SESI) if token is None else "",
        catatan_teknis=_catatan_teknis() if token is not None else "",
        galat_les=_galat_les(les),
        umpan_pendaftaran=_umpan_balik(hasil) if hasil == KODE_PENDAFTARAN else "")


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
    return galat_kartu(JUDUL_GALAT, COPY_GALAT_NILAI, RUTE)


COPY_PENDAFTARAN_GALAT = (
    "Pengaturan pendaftaran mandiri belum bisa dibaca di server ini. Tidak ada yang diubah. "
    "Operator perlu memeriksa penyimpanan admin."
)


def halaman_pendaftaran_galat() -> str:
    return ('<section class="admin-kartu admin-galat" id="pendaftaran" role="alert"><h2>Pendaftaran mandiri: belum siap</h2>'
            '<p>%s</p></section>' % e(COPY_PENDAFTARAN_GALAT))


def halaman_pendaftaran_baca(dibuka: bool) -> str:
    """Sesi tanpa kuki (baca-saja): status dan keterangan saja, tanpa form."""
    return kartu_baris(
        "pendaftaran", "Pendaftaran mandiri",
        badge_status(dibuka, teks_aktif="Dibuka", teks_mati="Ditutup"),
        baris_aksi("Pendaftaran baru", teks_meta(COPY_TANPA_SESI), "", ""),
    )
