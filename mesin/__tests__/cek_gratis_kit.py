"""Pembantu bersama tes cek gratis: data sintetis di basis sementara.

Cek BARU di aplikasi selalu cek 20 soal (5 materi x 4 tingkat) untuk kelas 1-6. Cek lama 15 soal per topik hanya
masih ada sebagai data tersimpan; tes yang menguji data lama itu membuatnya lewat `pakai_cek_lama_15` +
`mulai_cek_lama`.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import cek_gratis  # noqa: E402
import cek_gratis_skor  # noqa: E402
import cek_materi  # noqa: E402
import database  # noqa: E402
import learning_profile  # noqa: E402

ID_A = "akun_" + "a1" * 16
ID_B = "akun_" + "b2" * 16
ID_C = "akun_" + "c3" * 16
SEKARANG = "2026-11-18T10:00:00"
SELESAI_SESI = "2026-11-18 09:00:00"
TABEL_BUKTI_SIKLUS = (
    "putaran_fokus", "anggota_fokus", "bukti_fokus", "konfirmasi_hasil",
    "snapshot_outcome", "kejadian_belajar",
)
JUMLAH_CEK = cek_gratis_skor.JUMLAH_SOAL_BLUEPRINT  # cek baru kelas 1-6
JUMLAH_CEK_LAMA = cek_gratis_skor.JUMLAH_SOAL       # cek lama per topik yang masih tersimpan


def tambah_anak(kon, nama: str, pemilik: str, kelas, tingkat: str = "P3") -> int:
    siswa_id = database.tambah_siswa(kon, nama, tingkat, pemilik=pemilik)
    if kelas is not None:
        learning_profile.simpan_kelas(kon, siswa_id, kelas, revisi=0, pemilik=pemilik)
    return siswa_id


def mulai_cek(kon, id_akun, siswa_id, pemilik, *, seed=7) -> int:
    return cek_gratis.mulai(kon, id_akun, siswa_id, pemilik, True, SEKARANG, seed=seed)["sesi_id"]


def pakai_cek_lama_15(monkeypatch) -> None:
    """Cek yang dibuat SETELAH ini berbentuk cek lama 15 soal (tiga topik x lima), seperti sebelum cek 20 soal.

    Hanya untuk menyiapkan data sintetis sesi lama yang masih tersimpan dan tetap harus terbaca, ternilai,
    tersapu, dan tampil. `cek_gratis` mengimpor nama `blueprint_dipakai` langsung, jadi keduanya ditambal.
    """
    monkeypatch.setattr(cek_gratis_skor, "blueprint_dipakai", lambda kelas: False)
    monkeypatch.setattr(cek_gratis, "blueprint_dipakai", lambda kelas: False)


def mulai_cek_lama(kon, id_akun, siswa_id, pemilik, *, seed=7) -> int:
    """`mulai_cek` di bawah `pakai_cek_lama_15`; gagal keras bila sesinya bukan cek lama 15 soal."""
    sesi_id = mulai_cek(kon, id_akun, siswa_id, pemilik, seed=seed)
    jumlah = len(database.isi_sesi(kon, sesi_id))
    if jumlah != JUMLAH_CEK_LAMA or cek_materi.peta_materi_untuk_sesi(kon, sesi_id) is not None:
        raise AssertionError("pakai_cek_lama_15 belum terpasang: sesi berisi %d soal" % jumlah)
    return sesi_id


def hitung(kon, tabel: str) -> int:
    return kon.execute("SELECT COUNT(*) FROM %s" % tabel).fetchone()[0]


def _peta_jawab(kon, sesi_id: int, benar_per_topik, benar_per_materi):
    """(peta template -> kunci, target {kunci: n}) atau (None, None) untuk mode `semua_benar`."""
    if benar_per_topik is not None and benar_per_materi is not None:
        raise ValueError("pilih benar_per_topik atau benar_per_materi, bukan keduanya")
    peta_materi = cek_materi.peta_materi_untuk_sesi(kon, sesi_id)
    if benar_per_topik is not None:
        if peta_materi is not None:
            raise ValueError("benar_per_topik hanya untuk cek lama 15 soal; cek 20 soal memakai benar_per_materi")
        peta, target = cek_gratis._peta_template_ke_topik(), benar_per_topik
    elif benar_per_materi is not None:
        if peta_materi is None:
            raise ValueError("benar_per_materi hanya untuk cek 20 soal; cek lama memakai benar_per_topik")
        peta, target = peta_materi, benar_per_materi
    else:
        return None, None
    asing = set(target) - set(peta.values())
    if asing:
        raise ValueError("kunci tidak ada di cek ini: %s" % ", ".join(sorted(asing)))
    return peta, target


def jawab(kon, sesi_id: int, benar_per_topik=None, *, benar_per_materi=None, semua_benar: int = 0) -> None:
    """Isi jawaban PG sintetis: n benar per topik (cek lama), per materi (cek 20 soal), atau n soal pertama.

    `benar_per_topik` {topik_id: n} hanya untuk cek lama 15 soal; `benar_per_materi` {nama materi: n} hanya
    untuk cek 20 soal (nama dari `cek_materi.peta_template_materi`, mis. "Bilangan"). Jenis cek yang salah atau
    kunci yang tidak ada di cek itu gagal keras, supaya data uji yang salah susun tidak diam-diam membuat semua
    jawaban salah. Soal yang tidak dibenarkan dijawab kosong (pilihan belum dipilih), bukan dibiarkan
    tanpa baris, supaya jalur "jawaban kosong = salah" ikut teruji.
    """
    peta, target = _peta_jawab(kon, sesi_id, benar_per_topik, benar_per_materi)
    sisa = dict(target or {})
    for nomor, baris in enumerate(database.isi_sesi(kon, sesi_id)):
        if peta is None:
            benar = nomor < semua_benar
        else:
            kunci = peta[baris["template_id"]]
            benar = sisa.get(kunci, 0) > 0
            sisa[kunci] = sisa.get(kunci, 0) - 1
        database.simpan_jawaban(kon, baris["sesi_soal_id"], jawaban=baris["kunci"] if benar else "")


def tandai_selesai(kon, sesi_id: int, waktu: str = SELESAI_SESI) -> None:
    kon.execute("UPDATE sesi SET selesai = ? WHERE id = ?", (waktu, sesi_id))
