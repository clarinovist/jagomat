"""Renderer murni halaman admin sakelar fitur (tanpa I/O, tanpa JS baru selain skrip konfirmasi kecil).

Satu tabel memuat semua sakelar — sakelar fitur Pengaturan layanan dan sakelar Pengaturan les — dengan satu baris
per fitur, dikelompokkan per area (baris judul area). Penjelasan (dampak, akibat mati, sumber, revisi) dilipat di
``<details>`` supaya tabel tetap rapat.

Kontrak form (satu form untuk semua area):

- Semua sakelar yang bisa diubah dirender sebagai centang di SATU form ``#form-sakelar``. Centang berarti hidup
  (nilai ``1``); tidak dicentang berarti mati. Field tersembunyi ``csrf`` dan ``tinjauan`` (bertanda tangan) membawa
  daftar (nama, revisi, keadaan saat dirender) untuk setiap centang, jadi kiriman hanya bisa memilih nilai di dalam
  daftar yang dilihat admin.
- Satu sandi (``reauth``) dan satu tombol "Simpan perubahan sakelar" untuk semua perubahan. Handler menulis hanya
  sakelar yang nilainya berubah, satu baris riwayat per sakelar; kegagalan di tengah dikembalikan (kompensasi).
- Sakelar yang prasyaratnya belum terpenuhi tidak dirender sebagai centang (tidak bisa dinyalakan dari sini).
- Sakelar yang sedang hidup dan akan dimatikan memakai atribut ``data-akibat``; skrip kecil meminta konfirmasi
  yang menyebut akibatnya sebelum form dikirim (penegakan tetap di server).
- Sakelar Pengaturan les juga masuk form ini; angka dan teks Aturan les tetap di halamannya sendiri.

Semua nilai dinamis di-escape.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import AbstractSet, Mapping, Optional, Sequence, Tuple

import feature_switch
import pengaturan_les as pl
import sakelar_registry
from admin_komponen import badge_aktif, e, lipat_aksi
from admin_rekening_pages import KEADAAN_KOSONG, KEADAAN_TERISI, RUTE_REKENING

RUTE = "/admin/sakelar"
RUTE_LES = "/admin/kelas/pengaturan-les"
JUDUL = "Sakelar fitur"
SUBJUDUL = "Semua sakelar dalam satu halaman, dikelompokkan per area. Mati berarti fiturnya tersembunyi, datanya tidak dihapus."
AKSI_SIMPAN = "simpan_sakelar"
ID_FORM = "form-sakelar"
FUNNEL = "FUNNEL_AKTIF"
TRANSFER = "PESANAN_TRANSFER_AKTIF"
KETERANGAN_TABEL = "Keterangan: %d sakelar · %d hidup"
COPY_SIMPAN = (
    "Centang fitur yang ingin hidup; yang tidak dicentang akan mati. Semua perubahan disimpan sekaligus dengan "
    "satu sandi. Jika ada yang gagal, tidak ada yang berubah."
)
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
COPY_TANPA_FORM = "Masuk melalui formulir untuk mengubah"
LABEL_SUMBER = {
    "db": "diatur admin di halaman ini",
    "env": "nilai bawaan server, belum pernah diubah di sini",
}

Token = Tuple[str, str]

# Satu area = satu baris judul bergabung. Id area dipakai tautan "Lompat ke" halaman induk.
AREA = (
    ("penjualan", "Penjualan dan pembayaran",
     ("FUNNEL_AKTIF", "PESANAN_TRANSFER_AKTIF", "PAKET_BELAJAR")),
    ("pendaftaran-layanan", "Pendaftaran",
     ("DAFTAR_AKUN_ANAK", "DAFTAR_GURU")),
    ("kelas-jadwal", "Kelas dan jadwal",
     ("jadwal_tetap_aktif", "izin_guru_aktif", "private_otomatis_aktif", "pengganti_tawar_aktif",
      "wa_antrean_aktif")),
    ("ruang-anak", "Ruang Anak dan laporan",
     ("guru_tugas_aktif", "cek_ulang_aktif", "laporan_lengkap_aktif", "honor_guru_aktif")),
    ("belajar", "Fitur belajar",
     ("OSN_CEK_BLUEPRINT", "OSN_DASAR_LENGKAP", "OSN_BILANGAN_SEKOLAH", "OSN_MATEMATIKA_AWAL",
      "OSN_MATERI_DASAR", "OSN_CETAK_RINGKAS", "OSN_BANK_KALIMAT", "OSN_LOMBA", "lomba_unggah_aktif")),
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


def _tautan_prasyarat(teks: str) -> str:
    if teks != COPY_BELUM_REKENING:
        return ""
    return ' <a class="admin-tautan-teks" href="%s">Buka halaman rekening</a>' % RUTE_REKENING


def _prasyarat(belum: Sequence[str]) -> str:
    daftar = "".join("<li>%s%s</li>" % (e(teks), _tautan_prasyarat(teks)) for teks in belum)
    return '<p class="admin-meta">Belum bisa dinyalakan karena:</p><ul class="admin-meta">%s</ul>' % daftar


def _tombol_terkunci(teks: str) -> str:
    return '<button class="admin-tombol" type="button" disabled>%s</button>' % e(teks)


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
    """Status satu baris: badge teks ditambah gambar saklar geser CSS (dekoratif, tanpa JavaScript)."""
    return ('%s <span class="admin-saklar%s" aria-hidden="true"><span class="admin-saklar-tuas"></span></span>'
            % (badge_status(aktif, teks_aktif=teks_aktif, teks_mati=teks_mati),
               " admin-saklar-hidup" if aktif else ""))


def _kontrol(nama: str, label: str, aktif: bool, akibat: str = "") -> str:
    """Centang satu sakelar di dalam form tunggal; nilai "1" hanya terkirim bila dicentang (= hidup).

    `akibat` diisi hanya untuk sakelar yang sedang hidup; skrip konfirmasi membacanya saat ada yang akan dimatikan.
    """
    atribut = " checked" if aktif else ""
    if akibat:
        atribut += ' data-akibat="%s"' % e("%s: %s" % (label, akibat))
    return ('<label class="admin-saklar-label"><input type="checkbox" name="%s" value="1"%s>'
            '<span class="admin-saklar" aria-hidden="true"><span class="admin-saklar-tuas"></span></span>'
            '<span class="admin-sr">%s</span></label>' % (e(nama), atribut, e(label)))


def _baris(id_: str, label: str, penjelasan: str, badge: str, tindakan: str) -> str:
    return ('<tr id="%s"><td data-l="Fitur"><strong>%s</strong>%s</td>'
            '<td data-l="Status">%s</td><td data-l="Ubah" class="aksi">%s</td></tr>'
            % (id_, e(label), penjelasan, badge, tindakan))


def _baris_fitur(sakelar: feature_switch.Sakelar, bisa_ubah: bool, boleh: AbstractSet[str],
                 belum: Sequence[str]) -> str:
    info = sakelar_registry.info(sakelar.nama)
    if not bisa_ubah:
        tindakan = '<span class="admin-meta">%s</span>' % e(COPY_TANPA_FORM)
    elif sakelar.nama in boleh:
        tindakan = _kontrol(sakelar.nama, info.label, sakelar.aktif, info.akibat_mati if sakelar.aktif else "")
    elif belum:
        tindakan = _tombol_terkunci("Hidupkan fitur ini") + _prasyarat(belum)
    else:
        tindakan = '<span class="admin-meta">Tidak bisa diubah di sini.</span>'
    return _baris(id_kartu(sakelar.nama), info.label, _penjelasan_fitur(sakelar), _saklar_geser(sakelar.aktif),
                  tindakan)


def _penjelasan_les() -> str:
    return (
        '<details class="admin-sakelar-ket"><summary>Kenapa?</summary>'
        '<p class="admin-meta">Mati berarti fiturnya tersembunyi; data yang sudah ada tidak dihapus. '
        'Angka aturan les diatur di <a class="admin-tautan-teks" href="%s">Aturan les</a>.</p></details>'
        % RUTE_LES
    )


def _baris_les(kunci: str, les: Optional[Mapping[str, object]], bisa_ubah: bool, boleh: AbstractSet[str]) -> str:
    _jenis, _bawaan, label, _batas = pl.DEFINISI[kunci]
    if les is None:
        badge, tindakan = '<span class="admin-badge">Tidak bisa dibaca</span>', ""
    else:
        aktif = bool(les[kunci])
        badge = _saklar_geser(aktif)
        if not bisa_ubah:
            tindakan = '<span class="admin-meta">%s</span>' % e(COPY_TANPA_FORM)
        elif kunci in boleh:
            tindakan = _kontrol(kunci, label, aktif)
        else:
            tindakan = '<span class="admin-meta">Tidak bisa diubah di sini.</span>'
    return _baris(id_baris(kunci), label, _penjelasan_les(), badge, tindakan)


def _hitung(daftar: Sequence[feature_switch.Sakelar], les: Optional[Mapping[str, object]]) -> Tuple[int, int]:
    jumlah_aktif = sum(1 for s in daftar if s.aktif)
    if les is not None:
        jumlah_aktif += sum(1 for kunci in KUNCI_LES if les[kunci])
        return len(daftar) + len(KUNCI_LES), jumlah_aktif
    return len(daftar), jumlah_aktif


def _hidup(nama: str, peta_fitur: Mapping[str, feature_switch.Sakelar],
           les: Optional[Mapping[str, object]]) -> bool:
    if nama in peta_fitur:
        return peta_fitur[nama].aktif
    return bool(les[nama]) if les is not None and nama in les else False


def _kartu_simpan(token: Token) -> str:
    """Satu sandi dan satu tombol untuk semua centang di atas; penegakannya di server."""
    return ('<div class="admin-area-simpan"><p class="admin-meta">%s</p>'
            '<label>Sandi admin saat ini<input type="password" name="reauth" required '
            'autocomplete="current-password"></label>'
            '<button class="admin-tombol" type="submit">Simpan perubahan sakelar</button> '
            '<a class="admin-tautan" href="%s">Batal</a></div>' % (e(COPY_SIMPAN), RUTE))


def _area_html(id_area: str, judul: str, anggota: Sequence[str], peta_fitur, les, bisa_ubah, boleh, prasyarat) -> str:
    baris = []
    for nama in anggota:
        if nama in peta_fitur:
            sakelar = peta_fitur[nama]
            belum = () if sakelar.aktif else tuple(prasyarat.get(nama, ()))
            baris.append(_baris_fitur(sakelar, bisa_ubah, boleh, belum))
        else:
            baris.append(_baris_les(nama, les, bisa_ubah, boleh))
    hidup_area = sum(1 for n in anggota if _hidup(n, peta_fitur, les))
    return ('<section class="admin-kartu admin-kartu-tabel admin-area" id="%s">'
            '<div class="admin-kartu-kepala"><h2>%s</h2><span class="admin-meta">%d sakelar · %d hidup</span></div>'
            '<div class="admin-tabel-wrap" tabindex="0" role="region" aria-label="Sakelar %s">'
            '<table class="admin-tabel admin-tabel-kartu"><thead><tr><th scope="col">Fitur</th>'
            '<th scope="col">Status</th><th scope="col"><span class="admin-meta">Ubah</span></th></tr></thead>'
            '<tbody>%s</tbody></table></div></section>'
            % (e(id_area), e(judul), len(anggota), hidup_area, e(judul), "".join(baris)))


def _tabel(daftar: Sequence[feature_switch.Sakelar], les: Optional[Mapping[str, object]],
           prasyarat: Mapping[str, Sequence[str]], boleh: AbstractSet[str], token: Optional[Token]) -> str:
    """Satu tabel per area di dalam satu form; `token` None = baca-saja (tanpa form dan tanpa centang)."""
    peta_fitur = {s.nama: s for s in daftar}
    jumlah, hidup = _hitung(daftar, les)
    bisa_ubah = token is not None
    area = "".join(_area_html(id_area, judul, anggota, peta_fitur, les, bisa_ubah, boleh, prasyarat)
                   for id_area, judul, anggota in AREA)
    if bisa_ubah and boleh:
        area = ('<form id="%s" method="post" action="%s">%s%s%s</form>'
                % (ID_FORM, RUTE, _hidden(*token), area, _kartu_simpan(token)))
    return ('<div id="sakelar" class="admin-daftar-area"><div class="admin-kartu-kepala"><h2>%s</h2>'
            '<span class="admin-meta">%s</span></div>%s</div>'
            % (e(JUDUL), e(KETERANGAN_TABEL % (jumlah, hidup)), area))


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


SKRIP_KONFIRMASI_SAKELAR = (
    "document.querySelectorAll('form#%s').forEach(function(f){"
    "f.addEventListener('submit',function(e){"
    "var mati=[];"
    "f.querySelectorAll('input[type=checkbox][data-akibat]').forEach(function(c){"
    "if(!c.checked){mati.push(c.getAttribute('data-akibat'));}});"
    "if(mati.length&&!window.confirm('%s\\n\\n- '+mati.join('\\n- '))){e.preventDefault();}"
    "});});" % (ID_FORM, COPY_KONFIRMASI_SEMUA)
)


def bagian(daftar: Sequence[feature_switch.Sakelar], *, boleh: AbstractSet[str] = frozenset(),
           token: Optional[Token] = None, prasyarat: Optional[Mapping[str, Sequence[str]]] = None,
           hasil: Optional[str] = None, les: Optional[Mapping[str, object]] = None) -> BagianSakelar:
    """Bagian sakelar. `boleh` = nama sakelar yang dirender sebagai centang (ikut daftar tinjauan); `token` =
    (csrf, tinjauan) untuk form tunggal, atau None (baca-saja). `les` = nilai berlaku Pengaturan les (None = tak
    terbaca); `prasyarat` = teks belum terpenuhi per sakelar fitur yang mati."""
    sisa = {} if prasyarat is None else prasyarat
    return BagianSakelar(
        tabel=_tabel(daftar, les, sisa, boleh, token),
        status=tuple((s.nama, sakelar_registry.info(s.nama).label, s.aktif) for s in daftar),
        umpan_balik=_umpan_balik(hasil),
        catatan='<p class="admin-meta">%s</p>' % e(COPY_TANPA_SESI) if token is None else "",
        catatan_teknis=_catatan_teknis() if token is not None else "",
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
