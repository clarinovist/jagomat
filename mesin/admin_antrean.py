"""Kumpulan antrean "Perlu ditangani" per item; read-only, tanpa migrasi atau tulis."""
from __future__ import annotations

import dataclasses
from typing import Optional, Tuple

import admin_labels as L
import admin_operations
import admin_pembayaran_semua
import admin_queries as Q
import admin_store
import admin_antrean_bayar
import admin_antrean_guru
import admin_antrean_izin
import admin_antrean_jurnal
import admin_antrean_private
import admin_antrean_surel
import admin_antrean_tunggu
import admin_antrean_murid_baru
import admin_antrean_nama
import admin_antrean_wa
import admin_transfer_menunggu
import admin_verifikasi_pages
import harian_langganan_admin_pages
import kelas_admin_pages
import lomba_paket_bukti_admin_pages
import kelas_tunggakan as kt
from admin_antrean_pages import AntreanAdmin, BATAS_BARIS, ItemAntrean
from pesanan_transfer_pages import rupiah

JALUR_PERHATIAN = "/admin?section=perhatian"
JALUR_ANAK = "/admin?section=siswa"
JALUR_KELUARGA = "/admin?section=siswa&status=perlu_perhatian"  # daftar Keluarga diganti Anak & orang tua
STATUS_LOGIN_ANTREAN = ("legacy_same_name_ambiguous", "orphan_login", "legacy_orphan_login")
PERINGATAN_LUNAS = "Periksa hasil operasinya; jangan mengulang atau memaksa status lunas."
CATATAN_BACKUP = "Bukti ini tidak menyatakan jadwal atau salinan di luar server."
JALUR_KESIAPAN = "/admin/sakelar#kesiapan"  # Pengaturan layanan, bagian Kesiapan layanan
JALUR_SISWA_TANPA_LOGIN = "/admin?section=siswa&status=student_without_login"
KALIMAT_TINDAK_LANJUT_TUNGGAKAN = "Hubungi orang tua: ajak ikut kelas lagi atau tanyakan umpan balik."
JALUR_BELUM_BAYAR = "/admin/pesanan?status=belum_bayar"
JALUR_PETA_BELUM_TERBIT = "/admin/pesanan?status=dibayar"
KALIMAT_PETA_BELUM_TERBIT = "Laporan belum terbit otomatis; periksa bahan cek atau terbitkan manual."
JALUR_GURU_BARU = "/admin?section=guru&status=belum_lembaga"
KALIMAT_GURU_BARU = ("Guru ini mendaftar sendiri dan belum dimasukkan ke lembaga mana pun. Buka Guru, lalu pakai Tambah ke "
                     "lembaga bila perlu; boleh dibiarkan bila memang tidak bergabung.")
JALUR_BELUM_DITEMPATKAN = kelas_admin_pages.RUTE
KALIMAT_BELUM_DITEMPATKAN = ("Sudah bayar dan disetujui, tetapi jadwal belum ada. Buka Paket belajar, tempatkan anak ke kelompok atau "
                            "jadwalkan Private, atau hubungi orang tua bila jadwalnya perlu dicocokkan.")
KALIMAT_BELUM_BAYAR = ("Peta Kemampuan, Latihan Harian, atau Paket Belajar yang sudah dipesan tetapi belum ada bukti "
                       "transfer (jendela 72 jam belum lewat). Belum perlu diperiksa; hubungi orang tua bila lama menggantung.")
PERINGKAT_TINGKAT = {"mendesak": 0, "penting": 1, "tinjau": 2}
CATATAN_TANPA_LOGIN = ("Normal: anak masuk lewat QR atau tautan HP dari guru. "
                       "Buka daftar hanya bila perlu membuat login.")


DETIK_PER_JAM = 3600


def _umur_hari(waktu, sekarang: float) -> Optional[int]:
    dt = L.waktu(waktu)
    return None if dt is None else max(0, int((sekarang - dt.timestamp()) // 86400))


def _umur_jam(waktu, sekarang: float) -> Optional[int]:
    dt = L.waktu(waktu)
    return None if dt is None else max(0, int((sekarang - dt.timestamp()) // DETIK_PER_JAM))


def _sejak(waktu) -> str:
    dt = L.waktu(waktu)
    return "" if dt is None else " sejak %d %s %d" % (dt.day, L.BULAN[dt.month - 1], dt.year)


def _ringkas_ref(ref) -> str:
    teks = str(ref)
    return teks if len(teks) <= 16 else "%s…%s" % (teks[:8], teks[-6:])


MIME_PDF = "application/pdf"


def _judul_bukti(baris) -> str:
    return "%s · %s (#%s)" % (admin_pembayaran_semua.label_jenis(baris.jenis), baris.nama_anak, baris.siswa_id)


def _sub_bukti(baris) -> str:
    """Nominal, lalu "diunggah ulang" bila bukti lebih dari satu, lalu "PDF" bila berkasnya PDF (mockup Hari ini)."""
    bagian = [rupiah(baris.nominal) if baris.nominal else "nominal belum tercatat"]
    if (baris.jumlah_bukti or 0) > 1:
        bagian.append("diunggah ulang")
    if baris.mime_bukti == MIME_PDF:
        bagian.append("PDF")
    return " · ".join(bagian)


def _deskripsi_lama(transfer, waktu_unggah) -> str:
    nominal = rupiah(transfer.nominal) if transfer.nominal else "nominal belum tercatat"
    unggah = ("bukti diunggah %s" % L.tanggal(waktu_unggah) if L.waktu(waktu_unggah)
              else "waktu unggah bukti tidak tercatat")
    return "%s · %s. Cocokkan dengan mutasi rekening sebelum menyetujui." % (nominal, unggah)


def _teks_bukti(transfer, waktu_unggah, judul: str, baris) -> Tuple[str, str]:
    """Judul dan sub baris bukti. Tanpa baris pembayaran (order di luar batas baca) judul dan sub lama dipakai."""
    if baris is None:
        return judul, _deskripsi_lama(transfer, waktu_unggah)
    return _judul_bukti(baris), _sub_bukti(baris)


def _item_transfer_satu(transfer, sekarang: float, judul: str = "Transfer menunggu verifikasi",
                       rute: str = admin_verifikasi_pages.RUTE_VERIFIKASI, baris=None) -> ItemAntrean:
    waktu_unggah = transfer.diunggah + "Z" if transfer.diunggah else None  # ledger UTC naif; L.waktu menganggap WIB
    judul_tampil, deskripsi = _teks_bukti(transfer, waktu_unggah, judul, baris)
    return ItemAntrean(
        "mendesak", judul_tampil, deskripsi,
        "%s?order=%s" % (rute, transfer.order_id),
        "Periksa", "Order", _ringkas_ref(transfer.order_id), _umur_hari(waktu_unggah, sekarang),
        umur_jam=_umur_jam(waktu_unggah, sekarang),
    )


def _pengayaan_bukti(path_admin, sekarang: float) -> dict:
    """Order menunggu verifikasi -> baris pembayaran semua dengan nama anak. Galat baca = {} (judul lama dipakai)."""
    try:
        baris, _gagal = admin_pembayaran_semua.baca(path_admin, admin_transfer_menunggu.waktu_iso(sekarang))
    except admin_transfer_menunggu.GALAT_BACA:
        return {}
    ids = sorted({b.siswa_id for b in baris if b.siswa_id is not None})
    kamus = admin_antrean_nama.nama_siswa(ids)
    return {b.order_id: dataclasses.replace(b, nama_anak=admin_antrean_nama.nama_anak(kamus, b.siswa_id))
            for b in baris if b.status == admin_pembayaran_semua.S_MENUNGGU and b.siswa_id is not None}


def _item_transfer(path_admin, sekarang: float, pembayaran: dict) -> Tuple[ItemAntrean, ...]:
    """Satu item mendesak per transfer menunggu, terlama dulu. Transfer belum terpasang/galat baca = ()."""
    try:
        menunggu = admin_transfer_menunggu.baca(path_admin, admin_transfer_menunggu.waktu_iso(sekarang))
    except admin_transfer_menunggu.GALAT_BACA:
        return ()
    return tuple(_item_transfer_satu(t, sekarang, baris=pembayaran.get(t.order_id)) for t in menunggu)


def _item_bayar_lain(path_admin, sekarang: float, pembayaran: dict):
    """(item Latihan Harian, item Paket Belajar, item Paket Lomba): bukti menunggu di jalur selain Peta, terlama dulu."""
    harian = admin_antrean_bayar.harian_menunggu(admin_transfer_menunggu.waktu_iso(sekarang))
    kelas = admin_antrean_bayar.kelas_menunggu(path_admin)
    lomba = admin_antrean_bayar.lomba_menunggu(admin_transfer_menunggu.waktu_iso(sekarang))
    return (
        tuple(_item_transfer_satu(t, sekarang, admin_antrean_bayar.JUDUL_HARIAN,
                                  harian_langganan_admin_pages.RUTE_VERIFIKASI,
                                  baris=pembayaran.get(t.order_id)) for t in harian),
        tuple(_item_transfer_satu(t, sekarang, admin_antrean_bayar.JUDUL_KELAS,
                                  kelas_admin_pages.RUTE_VERIFIKASI,
                                  baris=pembayaran.get(t.order_id)) for t in kelas),
        tuple(_item_transfer_satu(t, sekarang, admin_antrean_bayar.JUDUL_LOMBA,
                                  lomba_paket_bukti_admin_pages.RUTE_VERIFIKASI,
                                  baris=pembayaran.get(t.order_id)) for t in lomba),
    )


def _item_tunggakan_satu(tunggakan: kt.Tunggakan) -> ItemAntrean:
    """Paket kelas habis dan belum diperpanjang; 60 hari ke atas naik jadi penting. Tanpa nama atau kontak."""
    penting = tunggakan.hari_lewat >= kt.HARI_TUNGGAKAN_PENTING
    return ItemAntrean(
        "penting" if penting else "tinjau",
        "Paket %s anak #%d belum diperpanjang" % (tunggakan.nama_paket, tunggakan.siswa_id),
        "berakhir %d hari lalu. %s" % (tunggakan.hari_lewat, KALIMAT_TINDAK_LANJUT_TUNGGAKAN),
        kelas_admin_pages.RUTE, "Tinjau paket", umur_hari=tunggakan.hari_lewat,
    )


def _item_tunggakan(path_admin, sekarang: float) -> Tuple[ItemAntrean, ...]:
    daftar = admin_antrean_bayar.kelas_tunggakan(path_admin, admin_transfer_menunggu.waktu_iso(sekarang))
    return tuple(_item_tunggakan_satu(t) for t in daftar)


def _item_belum_bayar(path_admin, sekarang: float) -> Tuple[ItemAntrean, ...]:
    """Satu butir tinjau bila ada pesanan menggantung; terpisah dari hitungan transfer menunggu verifikasi."""
    jumlah = admin_antrean_bayar.belum_bayar(path_admin, admin_transfer_menunggu.waktu_iso(sekarang))
    if not jumlah:
        return ()
    return (ItemAntrean("tinjau", "%d pembayaran belum dibayar" % jumlah, KALIMAT_BELUM_BAYAR,
                        JALUR_BELUM_BAYAR, "Lihat daftar"),)


def _item_belum_ditempatkan(peserta) -> Tuple[ItemAntrean, ...]:
    """Satu baris per anak yang paket aktifnya belum ditempatkan; pembeli sudah membayar dan menunggu tindak lanjut."""
    nama = admin_antrean_nama.nama_siswa(p.siswa_id for p in peserta)
    return tuple(
        ItemAntrean("penting", "%s · %s belum ditempatkan" % (admin_antrean_nama.nama_anak(nama, p.siswa_id),
                                                             p.nama_paket),
                    KALIMAT_BELUM_DITEMPATKAN, JALUR_BELUM_DITEMPATKAN, "Tempatkan")
        for p in peserta)


KALIMAT_PRIVATE = "Orang tua memilih slot Private; setujui yang masih hidup, tolak yang basi."
JALUR_PRIVATE = "/admin/kelas/private"


def _butir_pengajuan_private(jumlah: int) -> Tuple[ItemAntrean, ...]:
    """Satu butir tinjau bila ada pengajuan jadwal Private yang masih hidup; tanpa nama anak atau guru."""
    if not jumlah:
        return ()
    return (ItemAntrean("tinjau", "%d pengajuan jadwal Private menunggu" % jumlah, KALIMAT_PRIVATE,
                        JALUR_PRIVATE, "Lihat jadwal"),)


def _item_pengajuan_private(path_admin, sekarang: float) -> Tuple[ItemAntrean, ...]:
    return _butir_pengajuan_private(admin_antrean_private.jumlah(path_admin, sekarang))


KALIMAT_TUNGGU_MINI = "Anak menunggu kursi di kelompok Mini Class yang penuh; tempatkan bila ada kursi, atau hapus dari daftar."
JALUR_TUNGGU_MINI = "/admin/kelas"


def _item_tunggu_mini(path_admin, sekarang: float) -> Tuple[ItemAntrean, ...]:
    """Satu butir tinjau bila ada anak yang menunggu kursi Mini Class; tanpa nama anak, orang tua, atau order."""
    jumlah = admin_antrean_tunggu.jumlah(path_admin)
    if not jumlah:
        return ()
    return (ItemAntrean("tinjau", "%d anak menunggu kursi Mini Class" % jumlah, KALIMAT_TUNGGU_MINI,
                        JALUR_TUNGGU_MINI, "Lihat kelompok"),)


# Daftar jurnal khusus sudah dihapus (P2-E, 2 Des 2026); koreksi per pertemuan dibuka dari detail kelompok.
JALUR_JURNAL = "/admin/kelas"
PENANDA_JUDUL_JURNAL = "tanpa jurnal"
KALIMAT_JURNAL = ("Guru belum mencatat kehadiran dan jurnal untuk pertemuan yang sudah lewat. "
                  "Guru masih bisa mengisinya sampai 7 hari setelah pertemuan.")


def _item_jurnal(path_admin, sekarang: float) -> Tuple[ItemAntrean, ...]:
    """Satu butir tinjau bila ada pertemuan lewat tanpa jurnal (aturan R6); tanpa nama anak, guru, atau order."""
    jumlah = admin_antrean_jurnal.jumlah(path_admin, sekarang)
    if not jumlah:
        return ()
    return (ItemAntrean("tinjau", "%d pertemuan lewat %s" % (jumlah, PENANDA_JUDUL_JURNAL), KALIMAT_JURNAL,
                        JALUR_JURNAL, "Lihat kelompok"),)


def _item_peta_belum_terbit(path_admin, sekarang: float) -> Tuple[ItemAntrean, ...]:
    """Satu butir penting bila ada Peta dibayar yang laporannya belum terbit otomatis; tanpa masa tunggu."""
    menanti, _terlambat = admin_antrean_bayar.peta_belum_terbit(path_admin, admin_transfer_menunggu.waktu_iso(sekarang))
    if not menanti:
        return ()
    return (ItemAntrean("penting", "%d Peta dibayar, laporan belum terbit" % menanti, KALIMAT_PETA_BELUM_TERBIT,
                        JALUR_PETA_BELUM_TERBIT, "Lihat pembayaran"),)


def _item_guru_baru() -> Tuple[ItemAntrean, ...]:
    """Satu butir tinjau bila ada guru yang mendaftar sendiri dan belum dimasukkan ke lembaga (tanpa nama akun)."""
    jumlah = admin_antrean_guru.jumlah()
    if not jumlah:
        return ()
    return (ItemAntrean("tinjau", "%d guru baru belum masuk lembaga" % jumlah, KALIMAT_GURU_BARU,
                        JALUR_GURU_BARU, "Buka akun guru"),)


def _urutkan_tingkat(item: Tuple[ItemAntrean, ...]) -> Tuple[ItemAntrean, ...]:
    """Mendesak, lalu penting, lalu tinjau; dalam satu tingkat urutan asal dipertahankan (sort stabil)."""
    return tuple(sorted(item, key=lambda i: PERINGKAT_TINGKAT.get(i.tingkat, PERINGKAT_TINGKAT["tinjau"])))


def _item_operasi(baris, sekarang: float) -> ItemAntrean:
    umur = _umur_hari(baris["waktu"], sekarang)
    ref = _ringkas_ref(baris["ref"])
    sumber = baris["sumber"]
    if sumber == "pembayaran":
        return ItemAntrean(
            "mendesak", "Pembayaran perlu diperiksa",
            "menunggu pemeriksaan%s. %s" % (_sejak(baris["waktu"]), PERINGATAN_LUNAS),
            JALUR_PERHATIAN, "Periksa invoice", "Invoice", ref, umur,
        )
    status = L.label_status(baris["status"]).lower()
    if sumber == "layanan":
        return ItemAntrean(
            "mendesak", "Operasi layanan perlu diperiksa",
            "berstatus %s%s. %s" % (status, _sejak(baris["waktu"]), PERINGATAN_LUNAS),
            JALUR_PERHATIAN, "Tinjau operasi", "Operasi", ref, umur,
        )
    return ItemAntrean(
        "mendesak", "Tindakan admin %s" % status,
        "belum selesai dipastikan%s. Periksa hasilnya sebelum mengulang tindakan." % _sejak(baris["waktu"]),
        JALUR_PERHATIAN, "Tinjau operasi", "Tindakan", ref, umur,
    )


def _item_operasi_semua(path_admin, sekarang: float):
    """(item, total, tersedia). Sumber hilang dibedakan dari antrean kosong."""
    try:
        baris, total = admin_operations.antrean(path_admin)
    except admin_store.StoreBelumSiap:
        return (), 0, False
    return tuple(_item_operasi(b, sekarang) for b in baris), total, True


def _fallback_operasi(path_admin) -> Tuple[ItemAntrean, ...]:
    try:
        belum_pasti = admin_store.daftar_riwayat(path_admin, status="uncertain", per_halaman=1).total
        tertunda = admin_store.daftar_riwayat(path_admin, status="reserved", per_halaman=1).total
    except admin_store.StoreBelumSiap:
        return ()
    if not (belum_pasti or tertunda):
        return ()
    return (ItemAntrean(
        "mendesak", "Operasi perlu diperiksa",
        "%d belum pasti · %d menunggu hasil (tindakan admin). %s" % (belum_pasti, tertunda, PERINGATAN_LUNAS),
        "/admin?section=riwayat", "Tinjau operasi",
    ),)


def _item_backup(sekarang: float):
    label, cutoff = admin_operations.bukti_backup(sekarang)
    if cutoff is not None:
        return (), label, True
    if label == "Bukti backup tidak valid":
        item = ItemAntrean(
            "penting", "Bukti cadangan tidak valid",
            "Bundle cadangan tidak lolos validasi. " + CATATAN_BACKUP,
            JALUR_KESIAPAN, "Periksa",
        )
    else:
        item = ItemAntrean(
            "penting", "Cadangan belum terverifikasi",
            "Belum ada cutoff cadangan yang tercatat. " + CATATAN_BACKUP,
            JALUR_KESIAPAN, "Periksa",
        )
    return (item,), label, False


def item_pengguna(konteks: Q.KonteksAdmin) -> Tuple[ItemAntrean, ...]:
    """Satu baris per keluarga/login bermasalah; siswa tanpa login diringkas jadi satu baris. Tanpa I/O."""
    pasangan = sorted(Q.status_per_siswa(konteks), key=lambda p: (p[0].nama.casefold(), p[0].id))
    pemilik_tanpa_akun = {}
    jumlah_tanpa_pemilik = 0
    for siswa, status in pasangan:
        if "owner_without_account" in status:
            pemilik_tanpa_akun[siswa.pemilik] = pemilik_tanpa_akun.get(siswa.pemilik, 0) + 1
        if "owner_empty" in status:
            jumlah_tanpa_pemilik += 1
    keluarga = [
        ItemAntrean(
            "penting", "Keluarga %s belum punya akun pemilik" % pemilik,
            "%d siswa terkait. Konfirmasi kaitan keluarga sebelum akun digunakan." % jumlah,
            JALUR_KELUARGA, "Tinjau keluarga",
        )
        for pemilik, jumlah in sorted(pemilik_tanpa_akun.items(), key=lambda p: (p[0].casefold(), p[0]))
    ]
    if jumlah_tanpa_pemilik:
        keluarga.append(ItemAntrean(
            "penting", "%d siswa belum punya pemilik" % jumlah_tanpa_pemilik,
            "Konfirmasi kaitan keluarga sebelum akun digunakan.", JALUR_KELUARGA, "Tinjau keluarga",
        ))
    jumlah_tanpa_login = sum(1 for _siswa, status in pasangan if "student_without_login" in status)
    ringkasan_tanpa_login = [] if not jumlah_tanpa_login else [ItemAntrean(
        "tinjau", "%d siswa belum punya login" % jumlah_tanpa_login, CATATAN_TANPA_LOGIN,
        JALUR_SISWA_TANPA_LOGIN, "Lihat daftar",
    )]
    login = [
        ItemAntrean(
            "tinjau", "Login %s perlu ditinjau" % masalah.pengguna,
            "%s · %d kandidat nama. Daftar ini tidak memperbaiki atau mengaitkan akun otomatis."
            % (L.label_status(masalah.status), masalah.jumlah_kandidat),
            JALUR_ANAK, "Buka anak & orang tua",
        )
        for masalah in konteks.login_bermasalah if masalah.status in STATUS_LOGIN_ANTREAN
    ]
    return tuple(keluarga + ringkasan_tanpa_login + login)


def kumpulkan(konteks: Q.KonteksAdmin, path_admin, *, sekarang: float) -> AntreanAdmin:
    """Antrean diurutkan per tingkat (mendesak, penting, tinjau); di dalam tingkat: transfer, operasi, backup, email orang tua, tunggakan paket, pengguna.

    `semua` memuat seluruh butir; `item` dipotong ``BATAS_BARIS`` untuk tampilan lama. `total` menghitung baris
    (operasi memakai jumlah sebenarnya dari sumbernya, bukan baris yang terbaca; WA dan Guru = satu baris per butir).
    """
    pembayaran = _pengayaan_bukti(path_admin, sekarang)
    transfer = _item_transfer(path_admin, sekarang, pembayaran)
    harian, kelas, lomba = _item_bayar_lain(path_admin, sekarang, pembayaran)
    operasi, total_operasi, tersedia = _item_operasi_semua(path_admin, sekarang)
    if not tersedia:
        operasi = _fallback_operasi(path_admin)
        total_operasi = len(operasi)
    backup, bukti, terverifikasi = _item_backup(sekarang)
    surel = admin_antrean_surel.butir(sekarang)
    tunggakan = _item_tunggakan(path_admin, sekarang)
    belum_bayar = _item_belum_bayar(path_admin, sekarang)
    belum_tempat_peserta = admin_antrean_bayar.peserta_belum_ditempatkan(
        path_admin, admin_transfer_menunggu.waktu_iso(sekarang))
    belum_tempat = _item_belum_ditempatkan(belum_tempat_peserta)
    belum_tempat_jumlah = len(belum_tempat_peserta)
    jumlah_privat = admin_antrean_private.jumlah(path_admin, sekarang)
    privat = _butir_pengajuan_private(jumlah_privat)
    guru_baru = _item_guru_baru()
    peta_belum = _item_peta_belum_terbit(path_admin, sekarang)
    lain = item_pengguna(konteks)
    jurnal = _item_jurnal(path_admin, sekarang)
    tunggu_mini = _item_tunggu_mini(path_admin, sekarang)
    wa_siap = admin_antrean_wa.daftar_siap(sekarang)
    jumlah_wa = len(wa_siap)
    wa = admin_antrean_wa.butir(wa_siap, sekarang)
    izin_menunggu = admin_antrean_izin.jumlah_izin_menunggu()
    perubahan = admin_antrean_izin.jumlah_perubahan()
    tanpa = admin_antrean_izin.jumlah_izin_tanpa_pengganti(sekarang)
    guru = admin_antrean_izin.butir_guru(sekarang, izin_menunggu, perubahan=perubahan, tanpa=tanpa)
    guru += admin_antrean_murid_baru.butir(sekarang)
    semua = _urutkan_tingkat(transfer + harian + kelas + lomba + operasi + backup + surel + tunggakan + belum_bayar + belum_tempat + peta_belum + guru_baru + privat + lain + jurnal + tunggu_mini + wa + guru)
    menunggu_semua = len(transfer) + len(harian) + len(kelas) + len(lomba)
    mendesak = total_operasi + menunggu_semua
    penting = sum(1 for i in backup + tunggakan + belum_tempat + peta_belum + lain if i.tingkat == "penting")
    penting += sum(1 for i in guru + surel if i.tingkat == "penting")
    return AntreanAdmin(
        item=semua[:BATAS_BARIS],
        semua=semua,
        total=len(wa) + len(guru) + menunggu_semua + total_operasi + len(backup) + len(surel) + len(tunggakan) + len(belum_bayar) + len(belum_tempat) + len(peta_belum) + len(guru_baru) + len(privat) + len(lain) + len(jurnal) + len(tunggu_mini),
        wa_siap=jumlah_wa,
        izin_menunggu=izin_menunggu,
        jadwal_menunggu=perubahan + tanpa,
        mendesak=mendesak,
        layanan_tersedia=tersedia,
        bukti_backup=bukti,
        backup_terverifikasi=terverifikasi,
        transfer_menunggu=len(transfer),
        harian_menunggu=len(harian),
        kelas_menunggu=len(kelas),
        lomba_menunggu=len(lomba),
        private_menunggu=jumlah_privat,
        belum_ditempatkan=belum_tempat_jumlah,
        perlu_keputusan=mendesak + penting,
    )
