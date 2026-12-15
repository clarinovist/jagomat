"""Blueprint cek kemampuan 20 soal per kelas: susunan tetap 5 materi x 4 tingkat berpikir (modul data murni).

Sumber tunggal urutan soal sesi blueprint dan peta template -> materi untuk laporan.
Kelas 4 (`docs/plan/2026-11-29-peta-b-kelas4-blueprint.md`), kelas 3, 5 dan 6
(`docs/plan/2026-11-29-peta-b-kelas-3-5-6.md`), kelas 1 dan 2 (`docs/plan/2026-11-30-blueprint-kelas-1-2-usulan.md`); kelas lain tetap komposisi 15 soal per topik. Urutan tampil: tingkat naik (lima materi tingkat 1, lalu
tingkat 2, 3, 4). Dua puluh template wajib berbeda supaya generator tidak mengacak urutan.

Pembeda sesi blueprint adalah id `sesi.topik` (gabungan topik pemilik) bersama `sesi.level`, bukan jumlah
soal (kelas 5 dan 6 memakai topik pemilik yang sama sehingga id gabungannya sama):
template bersama dengan sesi 15 soal lama (mis. `pecahan_bagian_dasar`) tidak boleh mengubah
tampilan cek lama.
"""
from __future__ import annotations

NAMA_MATERI = {
    "bilangan": "Bilangan dasar",
    "pecahan": "Pecahan",
    "pengukuran": "Pengukuran",
    "data": "Data & diagram",
    "geometri": "Geometri",
    # Kelas 1 (keputusan Pemilik 30 Nov 2026): materi Pecahan diganti Penjumlahan & pengurangan.
    "operasi": "Penjumlahan & pengurangan",
}
URUTAN_MATERI = ("bilangan", "pecahan", "pengukuran", "data", "geometri")
# Kelas dengan susunan materi sendiri; kelas lain memakai URUTAN_MATERI.
URUTAN_MATERI_KELAS = {1: ("bilangan", "operasi", "pengukuran", "data", "geometri")}
# Urutan gabungan semua materi (untuk mengurutkan label lintas kelas, mis. seri mayoritas kelompok).
URUTAN_MATERI_SEMUA = ("bilangan", "operasi", "pecahan", "pengukuran", "data", "geometri")


def urutan_materi(kelas=None) -> tuple:
    """Lima kunci materi untuk kelas ini (kelas 1: operasi menggantikan pecahan); kelas lain/None = URUTAN_MATERI."""
    return URUTAN_MATERI_KELAS.get(kelas, URUTAN_MATERI)

# (tingkat, materi, template_id); urut tampil.
BLUEPRINT = {
    # Kelas 1 (Fase D sisa mockup, contoh soal disetujui Pemilik 30 Nov 2026; operasi <= 20, membilang <= 100;
    # materi Pecahan diganti Penjumlahan & pengurangan; butuh materi dasar aktif).
    1: (
        (1, "bilangan", "bilang_benda_awal"),
        (1, "operasi", "tambah_dasar"),
        (1, "pengukuran", "ukur_satuan_tak_baku"),
        (1, "data", "baca_diagram_gambar"),
        (1, "geometri", "kenali_bentuk"),
        (2, "bilangan", "nilai_tempat"),
        (2, "operasi", "kurang_dasar"),
        (2, "pengukuran", "lebih_panjang_berat_awal"),
        (2, "data", "turus_baca_awal"),
        (2, "geometri", "kenali_bangun_awal"),
        (3, "bilangan", "bandingkan_bilangan"),
        (3, "operasi", "tambah_kurang_20"),
        (3, "pengukuran", "urut_kejadian_waktu_awal"),
        (3, "data", "data_terbanyak_awal"),
        (3, "geometri", "posisi_benda_awal"),
        (4, "bilangan", "bilangan_hilang"),
        (4, "operasi", "cerita_tambah_kurang_awal"),
        (4, "pengukuran", "ukur_tak_baku_cerita"),
        (4, "data", "data_selisih_gambar_awal"),
        (4, "geometri", "pola_bangun_awal"),
    ),
    # Kelas 2 (Fase D sisa mockup, contoh soal disetujui Pemilik 30 Nov 2026; batas 100; butuh materi dasar aktif).
    2: (
        (1, "bilangan", "nilai_tempat"),
        (1, "pecahan", "pecahan_setengah"),
        (1, "pengukuran", "waktu_berat_awal"),
        (1, "data", "turus_gambar_awal"),
        (1, "geometri", "kenali_bentuk"),
        (2, "bilangan", "bandingkan_bilangan"),
        (2, "pecahan", "pecahan_bagian_sama"),
        (2, "pengukuran", "baca_jam_awal"),
        (2, "data", "baca_diagram_gambar"),
        (2, "geometri", "kenali_bangun_awal"),
        (3, "bilangan", "tambah_kurang_100"),
        (3, "pecahan", "pecahan_dari_kumpulan_awal"),
        (3, "pengukuran", "ukur_panjang_baku_awal"),
        (3, "data", "data_selisih_awal"),
        (3, "geometri", "pola_posisi"),
        (4, "bilangan", "bilangan_hilang"),
        (4, "pecahan", "pecahan_cerita_sisa_awal"),
        (4, "pengukuran", "lama_jam_penuh_awal"),
        (4, "data", "data_cerita_dua_langkah_awal"),
        (4, "geometri", "bangun_gabung_awal"),
    ),
    # Kelas 3 (Fase D sisa mockup, contoh soal disetujui Pemilik 30 Nov 2026; batas 1.000).
    3: (
        (1, "bilangan", "perkalian_dasar"),
        (1, "pecahan", "pecahan_baca_penyebut"),
        (1, "pengukuran", "satuan_baku_ingat"),
        (1, "data", "jangkauan_data"),
        (1, "geometri", "unsur_bangun_datar"),
        (2, "bilangan", "nilai_tempat_ribuan"),
        (2, "pecahan", "pecahan_bagian_dasar"),
        (2, "pengukuran", "ukur_konversi_awal"),
        (2, "data", "tabel_turus"),
        (2, "geometri", "luas_kotak_satuan"),
        (3, "bilangan", "pembagian_dasar"),
        (3, "pecahan", "pecahan_jumlah_cerita"),
        (3, "pengukuran", "lama_kegiatan_cerita"),
        (3, "data", "data_jumlah_selisih_p3"),
        (3, "geometri", "keliling_luas_datar"),
        (4, "bilangan", "hitung_dua_langkah_cerita"),
        (4, "pecahan", "pecahan_bandingkan_cerita"),
        (4, "pengukuran", "ukur_campuran_cerita"),
        (4, "data", "data_agar_sama_banyak"),
        (4, "geometri", "keliling_sisi_hilang"),
    ),
    4: (
        (1, "bilangan", "perkalian_dasar"),
        (1, "pecahan", "pecahan_baca_penyebut"),
        (1, "pengukuran", "satuan_baku_ingat"),
        (1, "data", "jangkauan_data"),
        (1, "geometri", "sudut_pelurus_berpenyiku"),
        (2, "bilangan", "nilai_tempat_ribuan"),
        (2, "pecahan", "pecahan_bagian_dasar"),
        (2, "pengukuran", "satuan_waktu_lama"),
        (2, "data", "tabel_turus"),
        (2, "geometri", "jumlah_sudut_segitiga"),
        (3, "bilangan", "pembagian_dasar"),
        (3, "pecahan", "pecahan_jumlah_cerita"),
        (3, "pengukuran", "jam_selesai"),
        (3, "data", "rata_rata"),
        (3, "geometri", "luas_segitiga_jajargenjang"),
        (4, "bilangan", "hitung_dua_langkah_cerita"),
        (4, "pecahan", "pecahan_dari_jumlah_cerita"),
        (4, "pengukuran", "tangga_satuan_campuran"),
        (4, "data", "rata_rata_nilai_hilang"),
        (4, "geometri", "keliling_luas_persegi_panjang_cerita"),
    ),
    5: (
        (1, "bilangan", "nilai_tempat_besar"),
        (1, "pecahan", "desimal_persen_ingat"),
        (1, "pengukuran", "satuan_baku_ingat"),
        (1, "data", "jangkauan_data"),
        (1, "geometri", "sudut_pelurus_berpenyiku"),
        (2, "bilangan", "urutkan_bilangan"),
        (2, "pecahan", "urut_pecahan_desimal_persen"),
        (2, "pengukuran", "satuan_konversi"),
        (2, "data", "diagram_batang_garis"),
        (2, "geometri", "jumlah_sudut_segitiga"),
        (3, "bilangan", "pembulatan_taksiran"),
        (3, "pecahan", "pecahan_jumlah_cerita"),
        (3, "pengukuran", "jam_selesai"),
        (3, "data", "rata_rata"),
        (3, "geometri", "luas_segiempat_lain"),
        (4, "bilangan", "hitung_dua_langkah_cerita"),
        (4, "pecahan", "pecahan_dari_jumlah_cerita"),
        (4, "pengukuran", "tangga_satuan_campuran"),
        (4, "data", "rata_rata_gabungan"),
        (4, "geometri", "luas_arsiran"),
    ),
    6: (
        (1, "bilangan", "nilai_tempat_besar"),
        (1, "pecahan", "desimal_persen_ingat"),
        (1, "pengukuran", "satuan_baku_ingat"),
        (1, "data", "jangkauan_data"),
        (1, "geometri", "sudut_pelurus_berpenyiku"),
        (2, "bilangan", "urutkan_bilangan"),
        (2, "pecahan", "urut_pecahan_desimal_persen"),
        (2, "pengukuran", "satuan_konversi"),
        (2, "data", "diagram_batang_garis"),
        (2, "geometri", "jumlah_sudut_segitiga"),
        (3, "bilangan", "pembulatan_taksiran"),
        (3, "pecahan", "pecahan_jumlah_cerita"),
        (3, "pengukuran", "kecepatan_jarak_waktu"),
        (3, "data", "rata_rata"),
        (3, "geometri", "lingkaran_keliling_luas"),
        (4, "bilangan", "hitung_dua_langkah_cerita"),
        (4, "pecahan", "pecahan_dari_jumlah_cerita"),
        (4, "pengukuran", "tangga_satuan_campuran"),
        (4, "data", "rata_rata_gabungan"),
        (4, "geometri", "luas_arsiran"),
    ),
}
# Susunan kelas 6 dari rilis sesudah ini (15 Des 2026). Image pemulihan TIDAK memakainya menyusun cek baru; hanya supaya
# sesi cek yang dibuat rilis itu tetap dikenali sebagai sesi blueprint dan materinya terpetakan.
BLUEPRINT_DIKENAL = {
    6: ((
            (1, "bilangan", "nilai_tempat_besar"),
            (1, "pecahan", "desimal_persen_ingat"),
            (1, "pengukuran", "satuan_baku_ingat"),
            (1, "data", "jangkauan_data"),
            (1, "geometri", "sudut_pelurus_berpenyiku"),
            (2, "bilangan", "urutan_operasi_1"),
            (2, "pecahan", "urut_pecahan_desimal_persen"),
            (2, "pengukuran", "satuan_luas_volume"),
            (2, "data", "diagram_batang_garis"),
            (2, "geometri", "sudut_luar_segitiga"),
            (3, "bilangan", "fpb_dua_bilangan"),
            (3, "pecahan", "pecahan_kali_bagi"),
            (3, "pengukuran", "kecepatan_jarak_waktu"),
            (3, "data", "rata_rata"),
            (3, "geometri", "lingkaran_keliling_luas"),
            (4, "bilangan", "hitung_dua_langkah_cerita"),
            (4, "pecahan", "pecahan_operasi_campuran"),
            (4, "pengukuran", "berpapasan"),
            (4, "data", "rata_rata_gabungan"),
            (4, "geometri", "perbandingan_ukuran"),
    ),),
}
LEVEL_KELAS = {1: "P1", 2: "P2", 3: "P3", 4: "P4", 5: "P5", 6: "P6"}


def kelas_blueprint() -> tuple:
    """Kelas yang punya blueprint 20 soal."""
    return tuple(sorted(BLUEPRINT))


def urutan_template(kelas: int) -> tuple:
    """Dua puluh template_id berurutan untuk kelas ini; KeyError bila kelas tanpa blueprint."""
    return tuple(t for _, _, t in BLUEPRINT[kelas])


def peta_template_materi(kelas: int) -> dict:
    """template_id -> nama materi awam untuk kelas ini."""
    peta = {t: NAMA_MATERI[m] for _, m, t in BLUEPRINT[kelas]}
    for susunan in BLUEPRINT_DIKENAL.get(kelas, ()):
        for _, m, t in susunan:
            peta.setdefault(t, NAMA_MATERI[m])
    return peta


def _pemilik(template_ids) -> tuple:
    import topics

    hasil = []
    for t in template_ids:
        pemilik = topics.pemilik_template(t)
        if pemilik is None:
            raise ValueError("template blueprint tanpa topik pemilik")
        if pemilik not in hasil:
            hasil.append(pemilik)
    return tuple(hasil)


def pemilik_topik(kelas: int) -> tuple:
    """Topik pemilik template blueprint, urut kemunculan pertama (untuk id `gabungan:`)."""
    return _pemilik(urutan_template(kelas))


def id_topik_sesi(kelas: int) -> str:
    """Nilai `sesi.topik` sesi blueprint kelas ini (id gabungan yang asli)."""
    import topics

    return topics.gabungan(list(pemilik_topik(kelas))).id


def _id_topik_dikenal(kelas: int) -> tuple:
    """Id `sesi.topik` susunan image ini dan susunan rilis sesudahnya."""
    import topics

    lain = tuple(topics.gabungan(list(_pemilik(t for _, _, t in susunan))).id
                 for susunan in BLUEPRINT_DIKENAL.get(kelas, ()))
    return (id_topik_sesi(kelas),) + lain


def kelas_dari_topik_sesi(topik_sesi, level) -> "int | None":
    """Kelas blueprint bila `sesi.topik` dan `sesi.level` cocok dengan sesi blueprint; selain itu None.

    Level wajib ikut dicocokkan: id gabungan kelas 5 dan kelas 6 sama.
    """
    if not isinstance(topik_sesi, str):
        return None
    for kelas in BLUEPRINT:
        if level == LEVEL_KELAS[kelas] and topik_sesi in _id_topik_dikenal(kelas):
            return kelas
    return None


def kelas_untuk_sesi(kon, sesi_id: int) -> "int | None":
    """Kelas blueprint sesi ini (dari `sesi.topik` + `sesi.level`); None untuk sesi biasa atau sesi tak ada."""
    baris = kon.execute("SELECT topik, level FROM sesi WHERE id = ?", (sesi_id,)).fetchone()
    return None if baris is None else kelas_dari_topik_sesi(baris["topik"], baris["level"])


def peta_materi_untuk_sesi(kon, sesi_id: int) -> "dict | None":
    """Peta template -> materi bila sesi ini sesi blueprint; None untuk sesi biasa (pakai peta topik lama)."""
    kelas = kelas_untuk_sesi(kon, sesi_id)
    return None if kelas is None else peta_template_materi(kelas)


def periksa_blueprint() -> None:
    """Invariant: tiap kelas 20 template berbeda, tiap (materi, tingkat) tepat satu."""
    for kelas, baris in BLUEPRINT.items():
        template = [t for _, _, t in baris]
        sel = {(m, tk) for tk, m, _ in baris}
        if len(template) != 20 or len(set(template)) != 20:
            raise ValueError(f"blueprint kelas {kelas} harus 20 template berbeda")
        if sel != {(m, tk) for m in urutan_materi(kelas) for tk in (1, 2, 3, 4)}:
            raise ValueError(f"blueprint kelas {kelas} harus mengisi tiap materi x tingkat")
