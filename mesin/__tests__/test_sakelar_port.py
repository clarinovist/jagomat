"""Port sakelar untuk inti soal: pembaca DB dipasang oleh feature_switch (lewat pasang_inti); tanpa pembaca, aktif melempar galat."""
import basic_numbers_versions
import feature_switch
import pytest
import sakelar_port


def test_tanpa_pembaca_melempar_galat_bukan_env(monkeypatch):
    monkeypatch.setattr(sakelar_port, "_pembaca", None)
    with pytest.raises(RuntimeError, match="pasang_inti"):
        sakelar_port.aktif("OSN_X", lambda: True)


def test_pasang_inti_memasang_pembaca():
    import pasang_inti  # noqa: F401  (impor di titik masuk memasang pembaca)
    assert sakelar_port._pembaca is not None


def test_pembaca_terpasang_menggantikan_env(monkeypatch):
    monkeypatch.setattr(sakelar_port, "_pembaca", lambda nama, dari_env: nama == "OSN_X")
    assert sakelar_port.aktif("OSN_X", lambda: False) is True
    assert sakelar_port.aktif("OSN_Y", lambda: True) is False


def test_feature_switch_memasang_pembaca_saat_dimuat():
    # Pembaca dipasang saat feature_switch dimuat, dan lookup aktif dilakukan saat dipanggil.
    assert sakelar_port._pembaca is not None


def test_monkeypatch_feature_switch_aktif_tetap_berlaku(monkeypatch):
    monkeypatch.setattr(feature_switch, "aktif", lambda nama, dari_env: True)
    assert sakelar_port.aktif("OSN_X", lambda: False) is True


def test_palang_dasar_mengikuti_port(monkeypatch):
    monkeypatch.setattr(sakelar_port, "_pembaca", lambda nama, dari_env: True)
    assert basic_numbers_versions.dasar_lengkap_aktif() is True
    assert basic_numbers_versions.template_dibuka("kurang_dasar") is True
