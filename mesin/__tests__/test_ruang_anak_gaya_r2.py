"""Tes sinkron gaya Ruang Anak Fase R2 (Kirim tugas & sapaan beranda les, data sintetis)."""
from __future__ import annotations

import re
from datetime import date

import database
import domain_clock
import guru_catatan_dasar as catatan
import guru_tugas_aturan as aturan
import guru_tugas_dasar as dasar
import guru_tugas_pertemuan as gtp
import reports
import student_pages
import students
import tugas_anak_pages
import tugas_ragu

GURU = "akun_" + "a" * 32
KLP = "klp_" + "b" * 32


def _siapkan_tugas(tmp_path, monkeypatch):
    jalur = tmp_path / "belajar.db"
    monkeypatch.setenv(dasar.ENV_DB, str(tmp_path / "guru-tugas.db"))
    monkeypatch.setenv(catatan.ENV_DB, str(tmp_path / "guru-catatan.db"))
    monkeypatch.setenv("GURU_PERTEMUAN_DB", str(tmp_path / "guru-pertemuan.db"))
    monkeypatch.setenv("LAMPIRAN_DIR", str(tmp_path / "lampiran"))
    monkeypatch.setattr(aturan, "GURU_TUGAS_AKTIF", True)
    database.siapkan(jalur)
    with database.buka(jalur) as kon:
        sid = database.tambah_siswa(kon, "Raka", tingkat="P4", pemilik="guru")
        sesi = database.buat_sesi(kon, sid, seed=11, level="P4", jumlah_soal=4)
        dasar.catat(sesi_id=sesi, siswa_id=sid, guru_akun=GURU, topik="pola-bilangan",
                    tenggat="2026-12-10", dibuat="2026-12-01T09:00:00")
        gtp.tautkan(sesi_id=sesi, pertemuan_ref=f"{KLP}:3", mulai="2026-12-01T09:00:00",
                    pertemuan_ke=3, siswa_id=sid, tenggat="2026-12-10T08:00:00",
                    dibuat="2026-12-01T09:00:00")
        butir = database.isi_sesi(kon, sesi)
        cara = students.PILIHAN_CARA[0][0]
        # Soal 1 benar, soal 2 salah + ragu, soal 3 benar, soal 4 kosong
        data = {
            f"jwb_{butir[0]['sesi_soal_id']}": butir[0]["kunci"],
            f"pilih_{butir[0]['sesi_soal_id']}": cara,
            f"jwb_{butir[1]['sesi_soal_id']}": "999999",
            f"pilih_{butir[1]['sesi_soal_id']}": cara,
            f"jwb_{butir[2]['sesi_soal_id']}": butir[2]["kunci"],
            f"pilih_{butir[2]['sesi_soal_id']}": cara,
        }
        students.simpan_jawaban_murid(kon, sid, sesi, data)
        tugas_ragu.simpan_dari_form(kon, sesi, {
            f"hadir_ragu_{butir[1]['sesi_soal_id']}": "1",
            f"ragu_{butir[1]['sesi_soal_id']}": "on",
        })
        reports.diagnosa_murid(kon, sesi)
        kon.commit()
    return jalur, sid, sesi


def test_kirim_ubin_dijawab_ragu_belum_dan_tanpa_kebenaran(tmp_path, monkeypatch):
    jalur, sid, sesi = _siapkan_tugas(tmp_path, monkeypatch)
    with database.buka(jalur) as kon:
        isi = tugas_anak_pages.halaman_kirim(kon, sid, sesi).decode()
    badan = isi.split("</style>")[-1]

    # Topbar dan kepala
    assert "<b>Tugas pertemuan 3</b><span>Siap dikirim</span>" in badan
    assert "1 soal masih kosong" in badan
    assert "· 4 soal" in badan

    # Ubin 3 keadaan: dijawab, ragu, belum (tanpa label 'kosong')
    assert '<li class="la-nomor"><b>1</b><span>dijawab</span></li>' in badan
    assert '<li class="la-nomor ragu"><b>2</b><span>ragu</span></li>' in badan
    assert '<li class="la-nomor kosong"><b>4</b><span>belum</span></li>' in badan
    assert "<span>kosong</span>" not in badan

    # Ajakan ragu + tombol aksi
    assert "Soal nomor 2 kamu tandai <b>ragu</b>." in badan
    assert f'href="/murid/kerjakan/{sesi}#soal-2">Periksa soal nomor 2</a>' in badan
    assert "Boleh dilewati" in badan
    assert 'name="aksi" value="selesai" class="la-btn koral">Kirim ke ' in badan

    # Palang murid: tidak ada kebenaran/kunci/malrule/kode diagnosis/pembahasan
    assert "benar" not in badan.lower()
    assert re.search(r"[0-9]+/[0-9]+ soal", badan) is None
    for kata in ("kunci", "malrule", "diagnosis", "pembahasan"):
        assert kata not in badan.lower()


def test_kirim_input_foto_dalam_label_dengan_atribut_sama(tmp_path, monkeypatch):
    jalur, sid, sesi = _siapkan_tugas(tmp_path, monkeypatch)
    with database.buka(jalur) as kon:
        isi = tugas_anak_pages.halaman_kirim(kon, sid, sesi).decode()
    badan = isi.split("</style>")[-1]

    assert f'action="/murid/tugas/{sesi}/foto"' in badan
    assert 'enctype="multipart/form-data"' in badan
    pola = (
        r'<label class="la-foto" for="foto-tugas">.*?'
        r'<input class="la-sr" type="file" id="foto-tugas" name="foto" '
        r'accept="image/jpeg,image/png" capture="environment"></label>'
    )
    assert re.search(pola, badan, flags=re.DOTALL) is not None


def test_sapaan_beranda_les_vs_tanpa_paket(tmp_path, monkeypatch):
    monkeypatch.setattr(domain_clock, "hari_wib", lambda: date(2026, 12, 9))
    jalur = tmp_path / "belajar.db"
    database.siapkan(jalur)
    with database.buka(jalur) as kon:
        sid = database.tambah_siswa(kon, "Raka", tingkat="P4", pemilik="guru")
        database.buat_sesi(kon, sid, seed=5, level="P4", jumlah_soal=4)

        tanpa_param = student_pages.halaman_daftar_sesi_baru(kon, sid, "Raka", orang_tua=True)
        dengan_false = student_pages.halaman_daftar_sesi_baru(kon, sid, "Raka", orang_tua=True, ada_paket=False)
        assert tanpa_param == dengan_false

        html_tanpa = tanpa_param.decode()
        assert "Sedikit demi sedikit" in html_tanpa
        assert "Bukan kamu?" in html_tanpa

        html_les = student_pages.halaman_daftar_sesi_baru(
            kon, sid, "Raka", orang_tua=True, ada_paket=True, info_les="Private · Kak Mutia"
        ).decode()
        assert "Halo, Raka!" in html_les
        assert "Rabu, 9 Des" in html_les
        assert "Sedikit demi sedikit" not in html_les
        assert "Bukan kamu?" not in html_les
        assert 'class="la-sapa"' in html_les
