"""Laporan sesi v2: topik pertemuan berupa pil ketuk (mockup), payload sama dengan select v1 (data sintetis, murni render)."""
import guru_pertemuan_pages as pert
from form_serial_kit import nama_kontrol, serialisasi_form

OPSI = [("pecahan", "Pecahan"), ("geometri_datar", "Geometri Datar"), ("lainnya", "Topik lain")]


def _tampilan(terkini):
    return {"opsi_topik": OPSI, "topik_terkini": terkini}


def test_v2_topik_berupa_pil_dengan_payload_sama_dengan_select_lama():
    for terkini in ("geometri_datar", "lainnya"):
        lama = pert._pilih_topik(_tampilan(terkini), v2=False)
        baru = pert._pilih_topik(_tampilan(terkini), v2=True)
        assert "<select" not in baru and 'class="pil"' in baru
        assert serialisasi_form("<form>%s</form>" % baru) == serialisasi_form("<form>%s</form>" % lama)
        assert nama_kontrol(baru) == {"topik"}


def test_v2_tanpa_topik_tersimpan_tidak_ada_pil_tercentang_dan_wajib_dipilih():
    baru = pert._pilih_topik(_tampilan(None), v2=True)
    assert " checked" not in baru and baru.count(" required") == len(OPSI)
    assert serialisasi_form("<form>%s</form>" % baru) == []


def test_v1_tetap_select():
    lama = pert._pilih_topik(_tampilan("pecahan"), v2=False)
    assert '<select id="topik" name="topik" required>' in lama and '<option value="pecahan" selected>' in lama
