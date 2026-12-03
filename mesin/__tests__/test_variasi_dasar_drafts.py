"""Draf bantuan tetap lokal dan tidak kehilangan pilihan materi dasar."""
import pytest
import assistant_inline
from test_assistant_inline_http import server, _origin
from test_assistant_runtime import _token_guru


def data_draf():
    return {'inline_form': 'manual', 'topik': 'bilangan-dasar', 'jumlah_soal': '15',
            'mode': 'diagnostik', 'hadir_timer_mode': '1', 'durasi_menit': '47',
            'timer_auto': '0', 'variasi_dasar': 'P1'}


@pytest.mark.parametrize('nilai', [['P3'], ['P1', 'P2']])
def test_draf_variasi_tidak_sah_ditolak(nilai):
    data = {k: [v] for k, v in data_draf().items() if k != 'inline_form'}
    data['variasi_dasar'] = nilai
    with pytest.raises(assistant_inline.GalatInline):
        assistant_inline.parse_draf_latihan(data, ['bilangan-dasar'])


