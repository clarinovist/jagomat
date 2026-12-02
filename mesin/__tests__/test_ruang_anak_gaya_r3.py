"""Tes sinkron gaya Ruang Anak Fase R3 (Terkirim & Paket selesai, data sintetis)."""
from __future__ import annotations

import database
import guru_catatan_dasar as catatan
import guru_tugas_aturan as aturan
import guru_tugas_dasar as dasar
import guru_tugas_pertemuan as gtp
import jadwal_anak_kartu
import lencana_les
import paket_selesai_pages
import perjalanan_les_kartu as pk
import reports
import students
import tugas_anak_pages

GURU = "akun_" + "a" * 32
AKUN = "akun_" + "b" * 32
KLP = "klp_" + "c" * 32
ORDER = "kor_" + "d" * 32
TERLARANG = ("kunci", "jawaban benar", "malrule", "diagnosis", "pembahasan")


def _siapkan_env(tmp_path, monkeypatch):
    jalur = tmp_path / "belajar.db"
    monkeypatch.setenv(dasar.ENV_DB, str(tmp_path / "guru-tugas.db"))
    monkeypatch.setenv(catatan.ENV_DB, str(tmp_path / "guru-catatan.db"))
    monkeypatch.setenv("GURU_PERTEMUAN_DB", str(tmp_path / "guru-pertemuan.db"))
    monkeypatch.setattr(aturan, "GURU_TUGAS_AKTIF", True)
    database.siapkan(jalur)
    return jalur


def _buat_tugas_selesai(kon, sid, ke, benar_idx, salah_idx, seed, *, tenggat="2026-12-20"):
    sesi = database.buat_sesi(kon, sid, seed=seed, level="P4", jumlah_soal=4)
    dasar.catat(sesi_id=sesi, siswa_id=sid, guru_akun=GURU, topik="pola-bilangan",
                tenggat=tenggat, dibuat="2026-12-01T09:00:00")
    gtp.tautkan(sesi_id=sesi, pertemuan_ref=f"{KLP}:{ke}", mulai="2026-12-01T09:00:00",
                pertemuan_ke=ke, siswa_id=sid, tenggat=f"{tenggat}T08:00:00",
                dibuat="2026-12-01T09:00:00")
    butir = database.isi_sesi(kon, sesi)
    cara = students.PILIHAN_CARA[0][0]
    data = {}
    for idx in benar_idx:
        b = butir[idx]
        data[f"jwb_{b['sesi_soal_id']}"] = b["kunci"]
        data[f"pilih_{b['sesi_soal_id']}"] = cara
    for idx in salah_idx:
        b = butir[idx]
        data[f"jwb_{b['sesi_soal_id']}"] = "999999"
        data[f"pilih_{b['sesi_soal_id']}"] = cara
    students.simpan_jawaban_murid(kon, sid, sesi, data)
    reports.diagnosa_murid(kon, sesi)
    database.tandai_selesai(kon, sesi)
    return sesi


def test_terkirim_bintang_sesuai_jumlah_dan_tanpa_palang(tmp_path, monkeypatch):
    jalur = _siapkan_env(tmp_path, monkeypatch)
    monkeypatch.setattr(jadwal_anak_kartu, "nama_guru", lambda _g: "Mutia")
    with database.buka(jalur) as kon:
        sid = database.tambah_siswa(kon, "Raka", tingkat="P4", pemilik="guru")
        # 3 dari 4 benar (75%) -> 2 bintang; 4 dari 4 benar (100%) -> 3 bintang
        s2 = _buat_tugas_selesai(kon, sid, 1, (0, 1, 2), (3,), 11)
        s3 = _buat_tugas_selesai(kon, sid, 2, (0, 1, 2, 3), (), 12)
        isi2 = tugas_anak_pages.halaman_terkirim(kon, sid, s2).decode()
        isi3 = tugas_anak_pages.halaman_terkirim(kon, sid, s3).decode()

    badan2 = isi2.split("</style>")[-1]
    badan3 = isi3.split("</style>")[-1]
    assert badan2.count("la-bintang-isi") == 2 and badan2.count("la-bintang-kosong") == 1
    assert badan3.count("la-bintang-isi") == 3 and badan3.count("la-bintang-kosong") == 0
    assert "Mantap, Jagoan!" in isi2 and "Kak Mutia" in isi2
    assert 'class="la-btn teal" href="/murid">Kembali ke beranda</a>' in isi2
    for kata in TERLARANG:
        assert kata not in badan2.lower()


def test_terkirim_kartu_beruntun_muncul_hanya_bila_minimal_2(tmp_path, monkeypatch):
    jalur = _siapkan_env(tmp_path, monkeypatch)
    with database.buka(jalur) as kon:
        sid = database.tambah_siswa(kon, "Raka", tingkat="P4", pemilik="guru")
        s1 = _buat_tugas_selesai(kon, sid, 1, (0, 1, 2, 3), (), 21)
        monkeypatch.setattr(lencana_les, "beruntun_tepat", lambda _d: 1)
        isi_satu = tugas_anak_pages.halaman_terkirim(kon, sid, s1).decode()
        monkeypatch.setattr(lencana_les, "beruntun_tepat", lambda _d: 3)
        isi_tiga = tugas_anak_pages.halaman_terkirim(kon, sid, s1).decode()

    assert "kali berturut-turut!" not in isi_satu
    assert "Tepat waktu 3 kali berturut-turut!" in isi_tiga
    assert "Pertahankan sampai pertemuan 8." in isi_tiga


def _paket_sintetis(hadir_ke2="hadir"):
    titik = []
    for i in range(1, 9):
        titik.append({
            "ke": i,
            "mulai": f"2026-12-{10 + i:02d}T09:00:00",
            "sudah_mulai": True,
            "hadir": "hadir" if i != 2 else hadir_ke2,
            "topik": "Pola Bilangan" if i == 1 else None,
            "topik_id": None,
        })
    return {"order_id": ORDER, "id_awal": KLP, "titik": titik}


def test_paket_selesai_lencana_belum_diraih_bergembok_dan_palang(tmp_path, monkeypatch):
    jalur = _siapkan_env(tmp_path, monkeypatch)
    monkeypatch.setattr(jadwal_anak_kartu, "nama_guru", lambda _g: "Mutia")
    # Hadir tidak penuh + ada tugas belum dikerjakan -> lencana rajin & tepat_waktu belum diraih
    monkeypatch.setattr(pk, "paket_anak", lambda *_a: _paket_sintetis(hadir_ke2="tidak_hadir"))
    with database.buka(jalur) as kon:
        sid = database.tambah_siswa(kon, "Raka", tingkat="P4", pemilik="guru")
        _buat_tugas_selesai(kon, sid, 1, (0, 1, 2, 3), (), 31)
        isi = paket_selesai_pages.halaman(
            kon, AKUN, sid, "2026-12-25T09:00:00", cek_ulang_href=None, orang_tua=True,
        ).decode()

    assert "Kamu berhasil!" in isi
    assert "8 pertemuan bersama Kak Mutia selesai." in isi
    assert "Lencana Raka" in isi
    assert '<li class="belum">' in isi
    assert '<rect x="5" y="11" width="14" height="9" rx="2"/>' in isi
    assert "Ikut cek kemampuan ulang" not in isi
    assert "Tunjukkan ke Ayah/Bunda" in isi
    badan = isi.split("</style>")[-1].lower()
    for kata in TERLARANG:
        assert kata not in badan


def test_paket_selesai_dengan_cek_ulang_dan_tanpa_guru_fallback(tmp_path, monkeypatch):
    jalur = _siapkan_env(tmp_path, monkeypatch)
    monkeypatch.setattr(jadwal_anak_kartu, "nama_guru", lambda _g: None)
    monkeypatch.setattr(pk, "paket_anak", lambda *_a: _paket_sintetis())
    with database.buka(jalur) as kon:
        sid = database.tambah_siswa(kon, "Raka", tingkat="P4", pemilik="guru")
        _buat_tugas_selesai(kon, sid, 1, (0, 1, 2, 3), (), 41, tenggat="2026-12-30")
        isi = paket_selesai_pages.halaman(
            kon, AKUN, sid, "2026-12-25T09:00:00", cek_ulang_href="/murid/cek-ulang", orang_tua=False,
        ).decode()

    assert "8 pertemuan bersama gurumu selesai." in isi
    assert "Kamu dapat lencana <b>Jagoan Rajin</b>." in isi
    assert 'class="la-btn koral" href="/murid/cek-ulang">Ikut cek kemampuan ulang</a>' in isi
    assert "Tunjukkan ke Ayah/Bunda" not in isi
