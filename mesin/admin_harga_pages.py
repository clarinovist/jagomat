"""Renderer halaman admin Harga & rekening (murni: tanpa I/O, tanpa JS).

Satu tabel semua produk: Private, Mini Class, Latihan Harian (Bulanan dan Tahunan), dan Peta Kemampuan. Produk
yang boleh diubah admin punya form di dalam `<details>` per baris:

- Private/Mini Class: form harga lama, POST ke `/admin/harga` (csrf, tinjauan, kode, harga_baru, yakin, reauth).
- Latihan Harian: form POST ke `/admin/kelas/pengaturan-les` yang sama dengan Pengaturan les (semua kunci
  pengaturan dikirim apa adanya sebagai field tersembunyi), sandi per aksi mengikuti handler itu.
- Peta Kemampuan: harga tetap di kode, tampil baca-saja dengan catatan "diatur lewat rilis".

Kolom "Diubah" memakai tanggal manusiawi WIB (`admin_pola.tanggal_wib`); waktu UTC mentah tetap ada di
atribut `title`/`datetime` elemen `<time>`. Semua nilai dinamis di-escape.
"""
from __future__ import annotations

from typing import Mapping, Optional, Sequence, Tuple

import admin_harga_baca as baca
import admin_labels as L
import admin_pola
import harga
import harga_aturan as a
import harian_langganan_dasar as paket_harian
import nama_akun
import paket_belajar_katalog as katalog
from admin_komponen import e
from pesanan_transfer_pages import rupiah

RUTE = "/admin/harga"
RUTE_HARIAN = "/admin/kelas/pengaturan-les"
JUDUL = "Harga & rekening"
SUBJUDUL = "Semua harga produk di satu tempat. Harga baru hanya berlaku untuk tagihan baru; tagihan lama tetap."
AKSI_UBAH = "ubah_harga"
FIELD_KODE = "kode"
FIELD_HARGA = "harga_baru"
FIELD_YAKIN = "yakin"
NILAI_YAKIN = "1"
FIELD_KONFIRMASI = "konfirmasi_selisih"  # nama field form versi lama; tetap diterima handler
NILAI_KONFIRMASI = "ya"
HASIL_TERSIMPAN = "tersimpan"
COPY_HASIL = {HASIL_TERSIMPAN: "Harga tersimpan. Harga baru berlaku untuk tagihan BARU."}
KODE_HASIL = frozenset(COPY_HASIL)
COPY_TAGIHAN_BARU = (
    "Harga baru berlaku untuk tagihan BARU. Tagihan yang sudah dibuat tetap pada harga yang tersimpan."
)
COPY_TANPA_SESI = "Tampilan baca-saja. Masuk melalui formulir untuk mengubah harga."
COPY_BELUM_DIPASANG = "Pengaturan harga belum dipasang di server ini. Tidak ada yang diubah."
COPY_TIDAK_SIAP = (
    "Pengaturan harga belum bisa dibaca di server ini. Tidak ada yang diubah; periksa pemasangan skema harga."
)
COPY_KONFLIK = (
    "Harga sudah diubah sejak halaman ini dibuka. Buka ulang halaman Harga, periksa nilai terbaru, "
    "lalu coba lagi. Tidak ada yang diubah."
)
COPY_ISIAN = "Permintaan ubah harga tidak sah. Tidak ada yang diubah."
KALIMAT_GALAT_HARGA = "Tagihan baru tetap memakai harga terakhir yang tersimpan."
COPY_LAYANAN = "Layanan harga belum bisa menyelesaikan tindakan ini. Tidak ada yang diubah; coba lagi nanti."
COPY_FORMAT = "Harga harus angka bulat tanpa pemisah ribuan, spasi, tanda, atau desimal. Tidak ada yang diubah."
COPY_SELISIH_BESAR = (
    "Harga baru lebih dari 2 kali lipat atau kurang dari separuh harga aktif. Periksa angkanya (salah ketik nol?). "
    "Bila sudah benar, centang konfirmasi \"Saya yakin\" di form lalu simpan lagi. Tidak ada yang diubah."
)
COPY_KONFIRMASI = "Saya yakin, harga ini memang benar (bisa jadi lebih dari 2 kali atau kurang dari separuh harga aktif)."
COPY_HARGA_SAMA = "Harga baru sama dengan harga aktif. Tidak ada yang diubah."
COPY_TANPA_BATAS = "tanpa batas latihan"
COPY_SETARA_BULANAN = "setara ±Rp%s rb/bulan"
BULAN_PER_TAHUN = 12
RIBU = 1000
COPY_PETA = "belum bisa diatur dari admin"
COPY_BACA_SAJA = "baca-saja"
COPY_RUMUS_DEPOSIT = "Tagihan setelah potongan deposit Peta = harga − %s."
COPY_SETELAH_DEPOSIT = "Tagihan setelah potongan deposit: %s"
COPY_HARIAN = (
    "Harga Latihan Harian Bulanan dan Tahunan diatur di sini (dulu di Pengaturan les). Tagihan yang sudah terbit "
    "tetap pada harga yang tersimpan."
)

Token = Tuple[str, str]


def pola_isian_harga() -> str:
    """Pola HTML dan batas digit dari harga_aturan (dibaca saat dipanggil)."""
    return "[0-9]{1,%d}" % len(str(a.HARGA_MAKS))


def _rentang_teks() -> str:
    return ("Rentang %s–%s, kelipatan %s. Lebih dari 2× atau kurang dari ½ harga aktif perlu centang \"Saya yakin\"."
            % (rupiah(a.HARGA_MIN), rupiah(a.HARGA_MAKS), rupiah(a.KELIPATAN)))


def _hidden(nama: str, nilai: str) -> str:
    return '<input type="hidden" name="%s" value="%s">' % (e(nama), e(nilai))


def _time(nilai: str) -> str:
    """Waktu UTC naif dari store sebagai tanggal WIB manusiawi; UTC mentah tetap di title/datetime."""
    if not nilai:
        return "—"
    teks = admin_pola.tanggal_wib(nilai if nilai.endswith("Z") or "+" in nilai else nilai + "Z")
    return '<time datetime="%s" title="%s">%s</time>' % (e(nilai), e(nilai), e(teks))


def _kunci_sandi() -> str:
    return ('<label>Sandi admin (setiap kali, menyangkut uang)<input type="password" name="reauth" required '
            'autocomplete="current-password"></label>')


def _centang_yakin() -> str:
    return ('<label class="admin-meta"><input type="checkbox" name="%s" value="%s"> %s</label>'
            % (FIELD_YAKIN, NILAI_YAKIN, e(COPY_KONFIRMASI)))


def _kolom_harga(label: str, nama: str, nilai, *, wajib: bool) -> str:
    """Isian harga: teks + inputmode numeric (bukan type=number) dan pola digit dari harga_aturan."""
    return ('<label>%s (Rp, tanpa titik)<input type="text" name="%s" inputmode="numeric" pattern="%s" '
            'value="%s"%s autocomplete="off"></label>'
            % (e(label), e(nama), e(pola_isian_harga()), e(nilai), " required" if wajib else ""))


def _id_ubah(medan: str) -> str:
    return "ubah-%s" % medan


def _ubah_tautan(medan: str, *, terbuka: bool = False) -> str:
    """Tautan Ubah: membuka baris terbuka di bawah produknya (`:target`, tanpa JavaScript). Baris yang sudah
    terbuka dari server (galat selisih besar) memakai Tutup yang memuat ulang halaman tanpa baris itu."""
    if terbuka:
        return ('<a class="admin-tombol admin-tombol-sekunder admin-tombol-kecil" href="%s#produk">Tutup</a>' % RUTE)
    # Mockup: tombol yang sama berganti Ubah <-> Tutup. Tanpa JS: dua tautan, CSS memilih lewat baris form :target.
    return ('<a class="admin-tombol admin-tombol-sekunder admin-tombol-kecil admin-harga-ubah" href="#%s">Ubah</a>'
            '<a class="admin-tombol admin-tombol-sekunder admin-tombol-kecil admin-harga-tutup" href="#produk">Tutup</a>'
            % _id_ubah(medan))


def _baris_ubah(medan: str, form: str, *, terbuka: bool = False) -> str:
    """Baris terbuka (colspan) berisi form ubah; tersembunyi sampai tautan Ubah dipilih, kecuali `terbuka`
    (galat selisih besar). Tutup ada di tombol baris produk (Ubah <-> Tutup); baris `terbuka` memuat ulang halaman."""
    kelas = "admin-ubah-baris admin-ubah-baris-terbuka" if terbuka else "admin-ubah-baris"
    if terbuka:
        return '<tr id="%s" class="%s"><td colspan="4">%s</td></tr>' % (_id_ubah(medan), kelas, form)
    return '<tr id="%s" class="%s"><td colspan="4">%s</td></tr>' % (_id_ubah(medan), kelas, form)


def _form_produk(produk: baca.BarisProduk, token: Token, *, yakin: bool = False) -> str:
    """Form harga produk; centang `yakin` hanya ikut setelah galat selisih besar untuk produk ini."""
    csrf, tinjauan = token
    centang = _centang_yakin() if yakin else ""
    return (
        '<form class="admin-form-bagian admin-form-pendek" method="post" action="%s">%s%s%s'
        '%s%s%s'
        '<span class="admin-meta">%s</span>%s'
        '<button class="admin-tombol" type="submit">Simpan harga</button></form>'
        % (RUTE, _hidden("csrf", csrf), _hidden("tinjauan", tinjauan), _hidden(FIELD_KODE, produk.kode),
           _kolom_harga("Harga baru", FIELD_HARGA, "", wajib=True), centang, _kunci_sandi(),
           e(_rentang_teks()), _tagihan_bersih(produk) + _catatan_deposit(produk))
    )


def _form_harian(baris: baca.BarisHarian, isian: baca.IsianHarian, token: Token, *, yakin: bool = False) -> str:
    csrf, tinjauan = token
    tetap = "".join(_hidden(kunci, nilai) for kunci, nilai in isian.nilai.items() if kunci != baris.medan)
    return (
        '<form class="admin-form-bagian admin-form-pendek" method="post" action="%s">%s%s%s'
        '%s%s%s'
        '<span class="admin-meta">%s</span>'
        '<button class="admin-tombol" type="submit">Simpan harga</button></form>'
        % (RUTE_HARIAN, _hidden("csrf", csrf), _hidden("tinjauan", tinjauan), tetap,
           _kolom_harga("Harga baru", baris.medan, isian.nilai.get(baris.medan, ""), wajib=True),
           _centang_yakin() if yakin else "", _kunci_sandi(), e(_rentang_teks()))
    )


def _sel_produk(produk: baca.BarisProduk, token: Optional[Token], *, terbuka: bool = False) -> str:
    if not produk.bisa_diubah:
        keterangan = '<br><small class="admin-meta">%s</small>' % e(COPY_PETA)
        return _baris(produk.label, rupiah(produk.rupiah), _sumber(produk),
                      admin_pola.chip(COPY_BACA_SAJA, "netral"), keterangan)
    keterangan = _keterangan_produk(produk, baca_saja=token is None)
    if token is None:
        return _baris(produk.label, rupiah(produk.rupiah), _sumber(produk),
                      admin_pola.chip(COPY_BACA_SAJA, "netral"), keterangan)
    return (_baris(produk.label, rupiah(produk.rupiah), _sumber(produk),
                   _ubah_tautan(produk.kode, terbuka=terbuka), keterangan)
            + _baris_ubah(produk.kode, _form_produk(produk, token, yakin=terbuka), terbuka=terbuka))


def _setara_bulanan(tahunan: int) -> str:
    """Harga tahunan dibagi 12 bulan dalam ribuan, satu desimal dengan koma (299.000 -> 24,9)."""
    return ("%.1f" % (tahunan / BULAN_PER_TAHUN / RIBU)).replace(".", ",")


def _keterangan_harian(baris: baca.BarisHarian) -> str:
    """Keterangan baris Latihan Harian (mockup): Bulanan tanpa batas; Tahunan setara harga per bulan."""
    if baris.kode == paket_harian.PAKET_BULANAN:
        teks = COPY_TANPA_BATAS
    elif baris.kode == paket_harian.PAKET_TAHUNAN:
        teks = COPY_SETARA_BULANAN % _setara_bulanan(baris.rupiah)
    else:
        return ""
    return '<br><small class="admin-meta">%s</small>' % e(teks)


def _sel_harian(baris: baca.BarisHarian, isian: baca.IsianHarian, token: Optional[Token], *,
                terbuka: bool = False) -> str:
    """Baris Latihan Harian; centang "Saya yakin" hanya ikut bila `terbuka` (galat selisih besar untuk medan ini)."""
    sumber = _sumber_diubah(baris.diubah)
    if token is None:
        return _baris(baris.label, rupiah(baris.rupiah), sumber, admin_pola.chip(COPY_BACA_SAJA, "netral"),
                      _keterangan_harian(baris))
    return (_baris(baris.label, rupiah(baris.rupiah), sumber, _ubah_tautan(baris.medan, terbuka=terbuka),
                   _keterangan_harian(baris))
            + _baris_ubah(baris.medan, _form_harian(baris, isian, token, yakin=terbuka), terbuka=terbuka))


def _baris(label: str, harga_teks: str, sumber: str, aksi: str, keterangan: str) -> str:
    return (
        '<tr><td data-l="Produk"><b>%s</b>%s</td><td data-l="Harga aktif" data-angka><strong>%s</strong></td>'
        '<td data-l="Diubah">%s</td><td data-l="Aksi">%s</td></tr>'
        % (e(label), keterangan, e(harga_teks), sumber, aksi)
    )


def _keterangan_produk(produk: baca.BarisProduk, *, baca_saja: bool) -> str:
    """Subjudul satu baris (mockup): jumlah pertemuan dan potongan deposit Peta (Private dan Mini).

    Tagihan bersih ada di lipatan Ubah (keputusan Pemilik 4 Des 2026); tanpa form (baca-saja) ia ikut di sini."""
    if produk.setelah_deposit is None:
        return ""
    tagihan = '<br><small class="admin-meta">%s</small>' % e(_teks_tagihan(produk)) if baca_saja else ""
    return '<br><small class="admin-meta">%s</small>%s' % (e(_teks_pertemuan(produk)), tagihan)


def _teks_tagihan(produk: baca.BarisProduk) -> str:
    return COPY_SETELAH_DEPOSIT % rupiah(produk.setelah_deposit)


def _tagihan_bersih(produk: baca.BarisProduk) -> str:
    if produk.setelah_deposit is None:
        return ""
    return '<span class="admin-meta">%s</span>' % e(_teks_tagihan(produk))


def _teks_pertemuan(produk: baca.BarisProduk) -> str:
    potongan = "potongan deposit Peta %s" % rupiah(a.RUPIAH_DEPOSIT)
    if produk.kode == katalog.KODE_MINI:
        return "%d pertemuan · maks %d anak" % (a.PERTEMUAN_PER_BULAN, katalog.KUOTA_MINI)
    return "%d pertemuan · %s" % (a.PERTEMUAN_PER_BULAN, potongan)


def _catatan_deposit(produk: baca.BarisProduk) -> str:
    """Rumus di lipatan Ubah Private (mockup): tagihan setelah potongan deposit Peta."""
    if produk.kode != katalog.KODE_PRIVATE:
        return ""
    return '<span class="admin-meta">%s</span>' % e(COPY_RUMUS_DEPOSIT % rupiah(a.RUPIAH_DEPOSIT))


def _tanggal_saja(nilai: str) -> str:
    """Tanggal WIB tanpa jam ("25 Nov 2026"), seperti kolom Diubah mockup."""
    waktu = L.waktu(nilai)
    return "%d %s %d" % (waktu.day, L.BULAN[waktu.month - 1], waktu.year) if waktu else "—"


def _sumber_diubah(diubah: Optional[str]) -> str:
    """Kolom Diubah: tanggal perubahan terakhir, atau "tetap" bila belum pernah diubah (mockup)."""
    if not diubah:
        return "tetap"
    return '<time datetime="%s">%s</time>' % (e(diubah), e(_tanggal_saja(diubah)))


def _sumber(produk: baca.BarisProduk) -> str:
    return _sumber_diubah(produk.diubah)


def _tabel(tampilan: baca.Tampilan, tokens: Optional[Mapping[str, Token]],
           harian: Optional[Token], *, terbuka_untuk: Optional[str] = None) -> str:
    baris = [_sel_produk(p, tokens.get(p.kode) if tokens else None, terbuka=p.kode == terbuka_untuk)
             for p in tampilan.produk if p.bisa_diubah]
    if tampilan.harian:
        isian = tampilan.isian_harian
        token_harian = harian if isian is not None else None
        baris.extend(_sel_harian(b, isian, token_harian, terbuka=b.medan == terbuka_untuk) for b in tampilan.harian)
    baris.extend(_sel_produk(p, None) for p in tampilan.produk if not p.bisa_diubah)
    return (
        '<section class="admin-kartu" id="produk" aria-label="Harga produk">'
        '<div class="admin-tabel-wrap"><table class="admin-tabel admin-tabel-kartu">'
        '<thead><tr><th>Produk</th><th data-angka>Harga aktif</th><th>Diubah</th><th>Aksi</th></tr></thead>'
        '<tbody>%s</tbody></table></div>%s</section>'
        % ("".join(baris), _kaki_tabel(tokens, tampilan.terpasang))
    )


def _kaki_tabel(tokens: Optional[Mapping[str, Token]], terpasang: bool) -> str:
    """Catatan di bawah tabel: aturan Latihan Harian, lalu status sesi (form atau baca-saja).

    Saat pengaturan harga belum terpasang, kotak peringatan di atas sudah menjelaskan; baris sesi
    ("masuk melalui formulir...") tidak ditampilkan karena bertentangan dengannya.
    """
    harian = '<p class="admin-meta">%s</p>' % e(COPY_HARIAN)
    if not terpasang:
        return harian
    sesi = COPY_TAGIHAN_BARU if tokens else COPY_TANPA_SESI
    return harian + '<p class="admin-meta">%s</p>' % e(sesi)


def _baris_riwayat(riwayat: harga.RiwayatHarga, peta_nama: Mapping[str, str]) -> str:
    lama = "nilai awal" if riwayat.lama is None else rupiah(riwayat.lama)
    return ('<tr><td data-l="Waktu">%s</td><td data-l="Produk">%s</td><td data-l="Perubahan">%s → %s</td>'
            '<td data-l="Oleh">%s</td></tr>'
            % (_time(riwayat.waktu), e(baca.LABEL_PRODUK.get(riwayat.kode, riwayat.kode)), e(lama),
               rupiah(riwayat.baru), e(nama_akun.nama(riwayat.oleh, peta_nama))))


def _riwayat(riwayat: Sequence[harga.RiwayatHarga], peta_nama: Mapping[str, str]) -> str:
    if not riwayat:
        return ('<section class="admin-kartu" id="riwayat"><h2>Riwayat perubahan harga</h2>'
                '<p class="admin-meta">Belum ada perubahan harga.</p></section>')
    baris = "".join(_baris_riwayat(r, peta_nama) for r in riwayat)
    return ('<section class="admin-kartu" id="riwayat"><h2>Riwayat perubahan harga</h2>'
            '<div class="admin-tabel-wrap">'
            '<table class="admin-tabel admin-tabel-kartu"><thead><tr><th>Waktu</th><th>Produk</th>'
            '<th>Perubahan</th><th>Oleh</th></tr></thead><tbody>%s</tbody></table></div></section>'
            % baris)


def _umpan_balik(hasil: Optional[str]) -> str:
    if hasil not in KODE_HASIL:
        return ""
    return '<p class="admin-kartu admin-catatan" role="status" aria-atomic="true">%s</p>' % e(COPY_HASIL[hasil])


def _banner_belum_dipasang() -> str:
    """Banner amber "Harga belum dipasang." (mockup B2), dipakai halaman normal dan galat 409."""
    return ('<div class="admin-kartu admin-catatan" role="note"><b>Harga belum dipasang.</b> %s</div>'
            % e(COPY_BELUM_DIPASANG))


def _peringatan_pasang(tampilan: baca.Tampilan) -> str:
    return "" if tampilan.terpasang else _banner_belum_dipasang()


def halaman(tampilan: baca.Tampilan, tokens: Optional[Mapping[str, Token]], hasil: Optional[str],
            *, harian: Optional[Token] = None, rekening: str = "", galat: Optional[str] = None,
            terbuka_untuk: Optional[str] = None, peta_nama: Optional[Mapping[str, str]] = None) -> str:
    """Isi section halaman Harga & rekening (tanpa kerangka admin).

    `tokens` None = baca-saja tanpa form harga; `harian` = token form Pengaturan les untuk harga Latihan Harian;
    `rekening` = kartu rekening transfer yang sudah dirakit pemanggil (dengan atau tanpa form). `galat` (pesan
    selisih besar) tampil di atas; `terbuka_untuk` = produk yang form-nya dibuka dengan centang `yakin`.
    """
    return "".join((
        "" if galat is None else galat_isian(galat),
        _umpan_balik(hasil),
        _peringatan_pasang(tampilan),
        _tabel(tampilan, tokens if tampilan.terpasang else None, harian if tampilan.terpasang else None,
               terbuka_untuk=terbuka_untuk),
        _riwayat(tampilan.riwayat, peta_nama or {}),
        rekening,
    ))


def _galat_kartu(judul: str, pesan: str) -> str:
    return ('<section class="admin-kartu admin-galat" role="alert"><h2>%s</h2><p>%s</p></section>'
            % (e(judul), e(pesan)))


def galat_isian(pesan: str) -> str:
    return _galat_kartu("Permintaan tidak dapat diproses", pesan)


def galat_belum_dipasang() -> str:
    """409 (mockup galat Harga): banner amber belum dipasang di atas kartu galat dengan Coba lagi."""
    return _banner_belum_dipasang() + admin_pola.galat_kartu("Harga tidak bisa dimuat", KALIMAT_GALAT_HARGA)


def galat_skema_rusak() -> str:
    return admin_pola.galat_kartu("Harga tidak bisa dimuat", KALIMAT_GALAT_HARGA)


def galat_layanan() -> str:
    return admin_pola.galat_kartu("Belum siap", COPY_LAYANAN)


def tautan_pengaturan() -> str:
    return ('<p class="admin-meta">Harga produk dan rekening transfer: <a class="admin-tautan-teks" href="%s">'
            'buka Harga &amp; rekening</a>.</p>' % RUTE)
