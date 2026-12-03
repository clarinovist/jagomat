"""penghubung_form.hubungkan_form (dipindah dari assistant_components): form mandiri utuh, kontrol lepas ikut form host, escape."""
from __future__ import annotations

import penghubung_form


def test_association_tidak_mengubah_form_mandiri_dan_tetap_escape():
    markup = '<input name="chat" value="aman&amp;&quot;"><textarea name="pesan">&lt;soal&gt; &amp; &#34;</textarea>'
    mandiri = '<form method="post"><input name="lain"><button>Mandiri</button></form>'
    hasil = penghubung_form.hubungkan_form(markup + mandiri, 'form"<&')
    assert mandiri in hasil
    assert 'form="form&quot;&lt;&amp;"' in hasil
    assert '&lt;soal&gt; &amp; &#34;' in hasil
    assert 'value="aman&amp;&quot;"' in hasil


def test_identitas_di_host_membuang_input_identitas_lepas_saja():
    markup = ('<input type="hidden" name="inline_host" value="anak"><input name="pesan">'
              '<form method="post"><input type="hidden" name="inline_host" value="tetap"></form>')
    hasil = penghubung_form.hubungkan_form(markup, "f1", identitas_di_host=True)
    assert 'name="inline_host" value="anak"' not in hasil
    assert '<input name="pesan" form="f1">' in hasil
    assert '<form method="post"><input type="hidden" name="inline_host" value="tetap"></form>' in hasil
