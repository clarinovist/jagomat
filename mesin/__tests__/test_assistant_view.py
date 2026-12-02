"""Proyeksi UI privat Pendamping, terpisah dari muatan dan aksi belajar."""

from __future__ import annotations

from dataclasses import replace
import json
from pathlib import Path
import sqlite3
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import assistant_actions
import assistant_context
import assistant_policy
import assistant_schema
import assistant_service
import assistant_store
import database
import topics

import assistant_view as view


AKUN = "akun_" + "a" * 32
ASING = "akun_" + "b" * 32
PEMILIK = "ortu-sintetis"
NAMA = 'Nama UI Sintetis <b>&" panjang'


@pytest.fixture(autouse=True)
def isolasi(tmp_path, monkeypatch):
    monkeypatch.setattr(database, "BAWAAN", tmp_path / "tidak-disiapkan.db")
    monkeypatch.setattr(
        assistant_service, "panggil_provider_default",
        lambda *_: pytest.fail("Provider nyata tidak boleh dipanggil"),
    )


@pytest.fixture()
def privat(tmp_path):
    path = tmp_path / "pendamping-sintetis.db"
    assistant_schema.siapkan(path)
    kon = assistant_schema.buka(path)
    yield kon
    kon.close()


@pytest.fixture()
def db(tmp_path, monkeypatch):
    path = tmp_path / "belajar-sintetis.db"
    database.siapkan(path)
    monkeypatch.setattr(database, "BAWAAN", path)
    with database.buka(path) as kon:
        anak = database.tambah_siswa(kon, NAMA, "P3", pemilik=PEMILIK)
        sesi = database.buat_sesi(kon, anak, seed=42)
        soal = kon.execute(
            "SELECT id FROM sesi_soal WHERE sesi_id = ? AND nomor = 1", (sesi,)
        ).fetchone()[0]
    return path, anak, sesi, soal


def _riwayat_banyak(kon):
    chats = tuple(assistant_store.buat_chat(kon, AKUN, "aktif", sekarang=100)
                  for _ in range(45))
    assistant_store.buat_chat(kon, ASING, "aktif", sekarang=1000)
    dihapus = assistant_store.buat_chat(kon, AKUN, "aktif", sekarang=1001)
    assistant_store.hapus_chat(
        kon, AKUN, dihapus.id, versi_diharapkan=1, sekarang=1002, retensi_detik=30
    )
    kon.commit()
    return tuple(sorted(chats, key=lambda item: item.id, reverse=True))




@pytest.mark.parametrize("halaman,batas", [
    (0, 20), (-1, 20), (True, 20), ("1", 20), (1.0, 20), (502, 20),
    (1, 0), (1, 21), (1, True), (1, "20"), (10002, 1), (10 ** 100, 20),
])
def test_riwayat_invalid_tanpa_query(privat, halaman, batas):
    jejak = []
    privat.set_trace_callback(jejak.append)
    with pytest.raises(ValueError):
        view.riwayat(privat, AKUN, halaman=halaman, batas=batas)
    assert jejak == []




@pytest.mark.parametrize("jenis,resource", [
    (None, "7"), ("anak", None), ("asing", "7"), ("anak", ""),
])
def test_riwayat_scope_invalid_tanpa_query(privat, jenis, resource):
    jejak = []
    privat.set_trace_callback(jejak.append)
    with pytest.raises(ValueError):
        view.riwayat(privat, AKUN, jenis_resource=jenis, resource_id=resource)
    assert jejak == []








def _resource(jenis, db):
    _, anak, sesi, _ = db
    return str(anak) if jenis == "anak" else str(sesi) if jenis == "sesi" else f"{sesi}:1"


@pytest.mark.parametrize("jenis", ["anak", "sesi", "soal"])
def test_sumber_owner_minimal_readonly_dan_level_snapshot(db, jenis):
    path, anak, sesi, soal = db
    with database.buka(path) as kon:
        kon.execute("UPDATE siswa SET tingkat = 'P4' WHERE id = ?", (anak,))
        kon.commit()
        jejak = []
        kolom = []

        def authorizer(aksi, tabel, kol, *_):
            if aksi == sqlite3.SQLITE_READ:
                kolom.append((tabel, kol))
            if aksi in (sqlite3.SQLITE_INSERT, sqlite3.SQLITE_UPDATE, sqlite3.SQLITE_DELETE):
                return sqlite3.SQLITE_DENY
            return sqlite3.SQLITE_OK

        kon.set_authorizer(authorizer)
        kon.set_trace_callback(jejak.append)
        sebelum = kon.total_changes
        sumber = view.sumber_tampilan(kon, jenis, _resource(jenis, db), pemilik=PEMILIK)
        assert sumber == {
            "jenis": jenis, "nama": NAMA,
            "level": "P4" if jenis == "anak" else "P3",
            "label": {"anak": "Ringkasan anak", "sesi": f"Sesi #{sesi}",
                      "soal": f"Soal 1 · Sesi #{sesi}"}[jenis],
            "url": {"anak": f"/anak/{anak}?section=rencana", "sesi": f"/sesi/{sesi}",
                    "soal": f"/sesi/{sesi}"}[jenis],
            "kategori": "soal_resmi" if jenis == "soal" else "ringkasan_netral",
        }
        assert len(jejak) == 1
        assert set(kolom) <= {
            ("siswa", "nama"), ("siswa", "tingkat"), ("siswa", "id"),
            ("siswa", "pemilik"), ("sesi", "id"), ("sesi", "siswa_id"),
            ("sesi", "level"), ("sesi", "selesai"), ("sesi_soal", "sesi_id"),
            ("sesi_soal", "nomor"), ("sesi_soal", "id"),
        }
        assert kon.total_changes == sebelum


@pytest.mark.parametrize("jenis", ["anak", "sesi", "soal"])
def test_sumber_asing_hilang_identik_tanpa_write(db, jenis):
    with database.buka(db[0]) as kon:
        sebelum = kon.total_changes
        resource = _resource(jenis, db)
        hilang = "999999:1" if jenis == "soal" else "999999"
        assert view.sumber_tampilan(kon, jenis, resource, pemilik="asing") is None
        assert view.sumber_tampilan(kon, jenis, hilang, pemilik=PEMILIK) is None
        assert kon.total_changes == sebelum


@pytest.mark.parametrize("terkirim", [False, True])
def test_tautan_soal_memakai_anchor_render_existing(db, terkirim):
    import teacher_pages
    with database.buka(db[0]) as kon:
        if terkirim:
            kon.execute("UPDATE sesi SET selesai = '2026-09-12 07:00:00' WHERE id = ?", (db[2],))
        sumber = view.sumber_tampilan(kon, "soal", f"{db[2]}:1", pemilik=PEMILIK)
        halaman = teacher_pages.halaman_sesi_stitch(kon, db[2], pengguna=PEMILIK).decode()
    if terkirim:
        path, anchor = sumber["url"].split("#")
        assert path == f"/sesi/{db[2]}"
        assert f'id="{anchor}"' in halaman
    else:
        assert sumber["url"] == f"/sesi/{db[2]}"


def test_sumber_soal_harus_ada_nomornya(db):
    with database.buka(db[0]) as kon:
        assert view.sumber_tampilan(kon, "soal", f"{db[2]}:99", pemilik=PEMILIK) is None


@pytest.mark.parametrize("jenis,resource", [
    ("anak", None), ("anak", 1), ("anak", "01"), ("anak", "0"), ("sesi", "-1"),
    ("sesi", "1/"), ("anak", "١"), ("anak", "1\n"), ("anak", " 1"),
    ("anak", str(2 ** 63)), ("anak", "9" * 100), ("soal", "1"),
    ("soal", "1:01"), ("soal", "1:0"), ("soal", "1:2:3"),
    ("soal", "1;DROP TABLE siswa:1"), ("lain", "1"),
])
def test_sumber_invalid_tanpa_sql(db, jenis, resource):
    with database.buka(db[0]) as kon:
        jejak = []
        kon.set_trace_callback(jejak.append)
        assert view.sumber_tampilan(kon, jenis, resource, pemilik=PEMILIK) is None
        assert jejak == []


@pytest.mark.parametrize("pemilik", ["", None, False])
def test_sumber_pemilik_wajib(db, pemilik):
    with database.buka(db[0]) as kon:
        jejak = []
        kon.set_trace_callback(jejak.append)
        assert view.sumber_tampilan(kon, "anak", str(db[1]), pemilik=pemilik) is None
        assert jejak == []


def _aktifkan_memori(kon):
    assistant_store.atur_penggunaan_memori(
        kon, AKUN, True, versi_diharapkan=assistant_store.versi_memori(kon, AKUN),
        sekarang=100,
    )


def _catatan(kon, *, account_id=AKUN, dikonfirmasi=True):
    return assistant_store.tambah_memori(
        kon, account_id, "Jawab ringkas dengan contoh konkret.", sumber_chat_id=None,
        dikonfirmasi=dikonfirmasi, sekarang=100,
    )










def _payload(template_ids=None, jumlah=10):
    return {"topik_id": "pola-bilangan", "template_ids": template_ids or ["deret_aritmetika"],
            "level": "P3", "jumlah_soal": jumlah}


def test_ringkasan_memakai_nama_tipe_bukan_judul_kartu_umum():
    assert view.ringkasan_usulan(json.dumps(_payload())) == {
        "topik": "Pola Bilangan", "level": "P3", "jumlah": 10,
        "materi": (("Deret aritmetika", 10, "deret_aritmetika"),),
    }


@pytest.mark.parametrize("jumlah", [10, 15, 20, 25, 30])
def test_ringkasan_distribusi_sama_eksekusi_tanpa_generator(jumlah, monkeypatch):
    monkeypatch.setenv('OSN_MATERI_DASAR', '1')
    import generator
    from template_labels import nama_tipe_soal
    monkeypatch.setattr(generator, "buat_lembar", lambda *_a, **_k: pytest.fail("generator"))
    monkeypatch.setattr(database, "buat_sesi", lambda *_a, **_k: pytest.fail("buat sesi"))
    for topik_id in topics.daftar_topik():
        if topik_id == "campuran":
            continue
        topik = topics.ambil(topik_id)
        if topik.hanya_manual:
            continue  # palang manual-saja: Pendamping tidak menawarkan (test_hanya_manual_palang)
        for level in topik.komposisi:
            # Yang ditawarkan adalah isi writer, bukan inventaris pembaca.
            dasar = list(dict.fromkeys(topik.komposisi_untuk(level)))[:8]
            if not dasar:
                continue
            data = {"topik_id": topik_id, "template_ids": dasar,
                    "level": level, "jumlah_soal": jumlah}
            ringkasan = view.ringkasan_usulan(json.dumps(data))
            urutan = assistant_actions._urutan(assistant_actions.validasi_usulan(data))
            assert ringkasan["topik"] == topik.nama
            assert ringkasan["materi"] == tuple(
                (nama_tipe_soal(tid), urutan.count(tid), tid) for tid in dasar
            )
            assert sum(item[1] for item in ringkasan["materi"]) == jumlah


@pytest.mark.parametrize("mentah", [
    None, b"{}", "{", "null", "[]", "{}", "[" * 1100,
    json.dumps({**_payload(), "nama": "Tidak boleh"}),
    json.dumps({**_payload(), "jumlah_soal": True}),
    json.dumps({**_payload(), "jumlah_soal": 11}),
    json.dumps({**_payload(), "topik_id": "asing"}),
    json.dumps({**_payload(), "level": "P0"}),
    json.dumps({**_payload(), "template_ids": ["deret_aritmetika", "deret_aritmetika"]}),
    json.dumps({**_payload(), "template_ids": ["asing"]}),
    json.dumps(_payload())[:-1] + ',"jumlah_soal":20}',
])
def test_ringkasan_invalid_ditolak_tanpa_echo(mentah):
    with pytest.raises(ValueError, match="^Isi usulan tidak sah[.]$"):
        view.ringkasan_usulan(mentah)


def _provider(kon, **kwargs):
    return assistant_store.beri_persetujuan(
        kon, AKUN, policy_version=kwargs.get("policy_version", assistant_policy.VERSI_KEBIJAKAN),
        provider_id=kwargs.get("provider_id", assistant_policy.PROVIDER_ID),
        kategori=kwargs.get("kategori", "chat_umum"), sekarang=100,
    )


def _chat_konteks(kon, db, jenis="anak"):
    with database.buka(db[0]) as belajar:
        konteks = assistant_context.ambil(belajar, jenis, _resource(jenis, db), pemilik=PEMILIK)
    izin = assistant_store.beri_persetujuan_konteks(
        kon, AKUN, jenis=jenis, resource_id=konteks.resource_id,
        resource_version=konteks.versi, kategori=konteks.kategori, sekarang=100,
    )
    chat = assistant_store.buat_chat(
        kon, AKUN, "aktif", sekarang=100, context_kind=jenis,
        context_id=konteks.resource_id, context_version=izin.versi,
        context_resource_version=konteks.versi, context_category=konteks.kategori,
    )
    kon.commit()
    return chat, konteks, izin






















@pytest.mark.parametrize("account_id", ["ortu", "", None, "akun_" + "A" * 32])
def test_account_id_kanonik_wajib(privat, account_id):
    jejak = []
    privat.set_trace_callback(jejak.append)
    for fungsi in (lambda: view.riwayat(privat, account_id),
                   lambda: view.status_memori(privat, account_id),
                   lambda: view.hak_baca_chat(privat, account_id, None, pemilik=PEMILIK)):
        with pytest.raises(ValueError):
            fungsi()
    assert jejak == []
