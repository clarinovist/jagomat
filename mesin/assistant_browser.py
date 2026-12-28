"""Enhancement browser berhash; form native tetap jalur fallback kanonik."""

import base64
import hashlib
import re


SKRIP_PILIHAN_ISI = r"""(function () {
'use strict';
if (!document.querySelectorAll) return;
document.querySelectorAll('[data-pilihan-isi-otomatis]').forEach(function (pilihan) {
  var form = pilihan.form;
  if (!form || typeof form.requestSubmit !== 'function' ||
      typeof form.querySelector !== 'function') return;
  var tombol = form.querySelector('button[data-pilihan-isi-fallback]');
  if (!tombol) return;
  pilihan.addEventListener('change', function () { form.requestSubmit(tombol); });
  tombol.hidden = true;
});
})();"""


SKRIP_BAGIKAN = r"""(function () {
'use strict';
if (!window.fetch || !document.querySelectorAll) return;
function kabar(form) {
  var bungkus = form.closest('.blok-bagikan-st');
  return bungkus && bungkus.querySelector('.kabar-bagikan-st');
}
function pilihManual(teks, status) {
  try { window.prompt('Salin tautan ini:', teks); } catch (galat) {}
  if (status) status.textContent = 'Tautan sudah dibuat, tetapi belum tersalin. Salin tautan yang tampil; berlaku 12 jam.';
}
function salinLama(teks) {
  var bidang = document.createElement('textarea');
  bidang.value = teks;
  bidang.readOnly = true;
  bidang.style.position = 'fixed';
  bidang.style.opacity = '0';
  document.body.appendChild(bidang);
  bidang.select();
  try { return document.execCommand('copy'); }
  catch (galat) { return false; }
  finally { bidang.remove(); }
}
async function salin(teks, status) {
  try {
    if (navigator.clipboard && typeof navigator.clipboard.writeText === 'function') {
      await navigator.clipboard.writeText(teks);
    } else if (!salinLama(teks)) {
      throw new Error('clipboard');
    }
  } catch (galat) {
    if (!salinLama(teks)) {
      pilihManual(teks, status);
      return false;
    }
  }
  if (status) status.textContent = 'Tautan sesi sudah disalin. Tempel di chat mana pun; berlaku 12 jam.';
  return true;
}
document.querySelectorAll('form[data-bagikan-sesi]').forEach(function (form) {
  form.addEventListener('submit', async function (kejadian) {
    kejadian.preventDefault();
    var tombol = kejadian.submitter || form.querySelector('button[type="submit"]');
    var status = kabar(form);
    if (!tombol || tombol.disabled) return;
    if (form.dataset.tautan) { await salin(form.dataset.tautan, status); return; }
    if (form.dataset.bagikanAktif === '1' &&
        !window.confirm('Membuat tautan baru akan menonaktifkan tautan sebelumnya. Lanjutkan?')) return;
    tombol.disabled = true;
    form.setAttribute('aria-busy', 'true');
    if (status) status.textContent = 'Membuat tautan…';
    try {
      var respons = await fetch(form.getAttribute('action'), {
        method: 'POST', credentials: 'same-origin', cache: 'no-store', redirect: 'error',
        headers: {'Content-Type': 'application/x-www-form-urlencoded', 'X-Requested-With': 'fetch'},
        body: ''
      });
      if (!respons.ok || !(respons.headers.get('Content-Type') || '').startsWith('application/json')) {
        throw new Error('respons');
      }
      var data = await respons.json();
      if (!data || typeof data.tautan !== 'string' || !data.tautan) throw new Error('tautan');
      form.dataset.tautan = data.tautan;
      form.dataset.bagikanAktif = '1';
      var label = tombol.querySelector('[data-label-bagikan]');
      if (label) label.textContent = 'Salin lagi';
      await salin(data.tautan, status);
    } catch (galat) {
      if (status) status.textContent = 'Tautan belum berhasil dibuat. Coba lagi.';
    } finally {
      tombol.disabled = false;
      form.removeAttribute('aria-busy');
    }
  });
});
})();"""


SKRIP_CHAT = r"""(function () {
'use strict';
if (!window.fetch || !window.FormData || !window.DOMParser || !window.AbortController ||
    !window.URLSearchParams || !window.SubmitEvent || !('submitter' in SubmitEvent.prototype)) return;
var berjalan = null;
var pembuka = null;
var tertunda = null;
var generasi = 0;
var pengumuman = null;
function umumkanJawaban(panel) {
  if (!pengumuman) {
    pengumuman = document.createElement('p');
    pengumuman.className = 'pendamping-sr';
    pengumuman.setAttribute('role', 'status');
    pengumuman.setAttribute('aria-live', 'polite');
    document.body.appendChild(pengumuman);
  }
  var jawaban = panel.querySelectorAll('.pendamping-pesan.asisten .pendamping-teks');
  pengumuman.textContent = '';
  if (jawaban.length) {
    var teks = jawaban[jawaban.length - 1].textContent;
    window.requestAnimationFrame(function () { pengumuman.textContent = 'Pendamping menjawab. ' + teks; });
  }
}
var aksiPanel = /^(buka|persetujuan|mulai|riwayat|pilih-sumber|pesan|status)$/;
var identitas = ['inline_host', 'inline_host_id', 'inline_posisi', 'inline_nomor'];
var bidang = {
  buka: [], persetujuan: ['kebijakan', 'setuju'],
  mulai: ['resource_version', 'kategori', 'request_id', 'setuju_konteks', 'mode_chat'],
  riwayat: ['chat', 'pilih_chat', 'halaman'], 'pilih-sumber': ['pilih_nomor'],
  pesan: ['chat', 'request_id', 'pesan'], status: ['chat', 'request_id']
};
function jalurSah(aksi) {
  // Tidak menerima URL absolut, query, fragment, atau rute yang mirip.
  if (typeof aksi !== 'string' || !aksi.startsWith('/pendamping/inline/')) return '';
  var nama = aksi.slice('/pendamping/inline/'.length);
  if (aksiPanel.test(nama)) return nama;
  return /^buka\/sesi\/[1-9][0-9]{0,18}\/(sesi|soal\/[1-9][0-9]{0,18})$/.test(nama) ? 'buka' : '';
}
function binding(elemen) {
  var d = elemen.dataset;
  return {host: d.pendampingHost, id: d.pendampingHostId, posisi: d.pendampingPosisi,
    resource: d.pendampingResource, resourceId: d.pendampingResourceId,
    chat: d.pendampingChat || ''};
}
function cocokPanel(harap, baru, aksi, data) {
  if (!baru || !baru.classList.contains('pendamping-panel-kanan')) return false;
  var b = binding(baru);
  if (!harap.host || !harap.id || b.host !== harap.host || b.id !== harap.id) return false;
  var posisi = harap.posisi, resource = harap.resource, resourceId = harap.resourceId;
  if (aksi === 'pilih-sumber') {
    if (harap.host !== 'sesi' || harap.resource !== 'sesi') return false;
    var nomor = data.get('pilih_nomor');
    if (nomor === null || (nomor && !/^[1-9][0-9]{0,18}$/.test(nomor))) return false;
    posisi = resource = nomor ? 'soal' : 'sesi';
    resourceId = harap.id + (nomor ? ':' + nomor : '');
  }
  if (!resource || !resourceId || b.posisi !== posisi || b.resource !== resource ||
      b.resourceId !== resourceId) return false;
  if (aksi === 'mulai') return !b.chat || /^chat_[0-9a-f]{32}$/.test(b.chat);
  var chat = aksi === 'riwayat' ? (data.get('pilih_chat') || harap.chat) : harap.chat;
  if (b.chat !== chat) return false;
  return !['pesan', 'status'].includes(aksi) ||
    (!!chat && baru.dataset.pendampingRequest === data.get('request_id'));
}
function payload(form, tombol, batas, aksi) {
  var data = new URLSearchParams();
  var boleh = identitas.concat(bidang[aksi]);
  // Hanya kontrol panel/pembuka, bukan seluruh hidden atau FormData pekerjaan.
  batas.querySelectorAll('input, select, textarea').forEach(function (input) {
    if (input.form !== form || input.disabled || !boleh.includes(input.name) ||
        (['checkbox', 'radio'].includes(input.type) && !input.checked)) return;
    if (aksi === 'buka' && input.type !== 'hidden') return;
    data.append(input.name, input.value);
  });
  if (boleh.includes(tombol.name)) data.append(tombol.name, tombol.value);
  if (tombol.name === 'data_aksi') {
    new URLSearchParams(tombol.value).forEach(function (nilai, nama) {
      if (boleh.includes(nama)) data.set(nama, nilai);
    });
  }
  // Native dapat menyimpan identitas sekali di host; gunakan binding panel,
  // bukan membaca hidden pekerjaan di luar batas panel.
  if (aksi !== 'buka') {
    var b = binding(batas);
    data.set('inline_host', b.host);
    data.set('inline_host_id', b.id);
    data.set('inline_posisi', b.posisi);
    if (b.posisi === 'soal') data.set('inline_nomor', b.resourceId.split(':')[1]);
  }
  return data;
}
function formPekerjaan() {
  if (!pembuka) return null;
  var b = binding(pembuka.bungkus);
  var tab = document.querySelector('.tab-radio-st:checked');
  var jenis = tab && {'tab-baru': 'manual', 'tab-gabungan': 'gabungan'}[tab.id];
  return (b.host === 'anak' && b.posisi === 'latihan' && jenis &&
    document.getElementById('form-latihan-' + jenis + '-' + b.id)) || pembuka.form;
}
function lengkapiFallback(form) {
  // Aksi native dari panel enhanced tetap membawa draf request-local.
  // Hanya form panel yang dilengkapi, form pekerjaan tidak pernah diubah.
  var pekerjaan = formPekerjaan();
  if (!pekerjaan || form === pekerjaan) return;
  var draf = /^(inline_form|topik|jumlah_soal|mode|hadir_timer_mode|timer_mode|durasi_menit|timer_auto|format_jawaban|profil_parameter|versi_pilihan_isi|topik_dibandingkan|template_id|sumber_sesi_id|sertakan_pemetaan|hadir_sertakan_pemetaan|(?:jwb_|kode_|cara_|cek_pemahaman_|hadir_dilewati_|dilewati_|hadir_belum_|belum_|catatan_tinjauan_|provenance_|jawaban_bantuan_|versi_tinjauan_)\d+)$/;
  form.querySelectorAll('[data-draf-native]').forEach(function (item) { item.remove(); });
  Array.from(pekerjaan.elements).forEach(function (input) {
    if (!draf.test(input.name) || input.matches(':disabled') ||
        (['checkbox', 'radio'].includes(input.type) && !input.checked)) return;
    var salinan = document.createElement('input');
    salinan.type = 'hidden'; salinan.name = input.name; salinan.value = input.value;
    salinan.dataset.drafNative = '1'; form.appendChild(salinan);
  });
}
function siapkanPanel(panel) {
  var gulir = panel.querySelector('.pendamping-gulir');
  if (gulir) gulir.scrollTop = gulir.scrollHeight;
  panel.querySelectorAll('[data-contoh]').forEach(function (tombol) {
    tombol.hidden = false;
    var teks = tombol.parentElement.querySelector('.pendamping-contoh-native');
    if (teks) teks.hidden = true;
  });
  var b = binding(panel);
  if (b.host !== 'anak' || !/^[1-9][0-9]{0,18}$/.test(b.id)) return;
  document.querySelectorAll('[data-tab-profil]').forEach(function (tautan) {
    var tab = tautan.dataset.tabProfil;
    if (!['rencana', 'latihan', 'riwayat', 'perkembangan'].includes(tab)) return;
    var nilai = new URLSearchParams({bantuan: tab});
    if (/^chat_[0-9a-f]{32}$/.test(b.chat)) nilai.set('chat', b.chat);
    tautan.href = '/anak/' + b.id + '?' + nilai.toString() + '#bantuan-' + tab;
  });
}
function pesanStatus(panel, teks, permintaan) {
  var tempat = panel.querySelector('.pendamping-gulir') ||
    panel.querySelector('.pendamping-inline-isi') || panel;
  var status = tempat.querySelector('[data-status-browser]');
  if (!status) {
    status = document.createElement('p');
    status.className = 'pendamping-info';
    status.dataset.statusBrowser = '1';
    status.setAttribute('role', 'status');
    status.setAttribute('aria-live', 'polite');
    tempat.appendChild(status);
  }
  status.textContent = teks;
  if (tempat.classList.contains('pendamping-gulir')) tempat.scrollTop = tempat.scrollHeight;
  var lama = panel.querySelector('[data-ulang-browser]');
  if (lama) lama.remove();
  if (permintaan) {
    var ulang = document.createElement('button');
    ulang.type = 'button';
    ulang.className = 'pendamping-tombol pendamping-sekunder';
    ulang.dataset.ulangBrowser = '1';
    ulang.textContent = permintaan.aksi === 'status' ? 'Periksa status' : 'Coba lagi';
    ulang.addEventListener('click', function () { kirim(permintaan); });
    tempat.appendChild(ulang);
  }
}
function kunci(panel, nilai) {
  panel.querySelectorAll('button').forEach(function (tombol) {
    if (tombol.classList.contains('pendamping-tutup')) return;
    if (nilai && !tombol.disabled) { tombol.dataset.chatDikunci = '1'; tombol.disabled = true; }
    else if (!nilai && tombol.dataset.chatDikunci) {
      tombol.disabled = false; delete tombol.dataset.chatDikunci;
    }
  });
  var input = panel.querySelector('[name="pesan"]');
  if (input) input.readOnly = nilai;
  if (nilai) panel.setAttribute('aria-busy', 'true');
  else panel.removeAttribute('aria-busy');
}
function tutupLokal(panel) {
  generasi += 1;
  berjalan = tertunda = null;
  panel.remove();
  pembuka.bungkus.hidden = false;
  pembuka.tombol.setAttribute('aria-expanded', 'false');
  var tujuan = Array.from(document.querySelectorAll('.pendamping-pemicu')).find(function (item) {
    return item.getClientRects().length && getComputedStyle(item).visibility !== 'hidden';
  }) || pembuka.tombol;
  tujuan.focus({preventScroll: true});
  window.scrollTo(pembuka.x, pembuka.y);
  document.querySelectorAll('[data-tab-profil]').forEach(function (tautan) {
    var tab = tautan.dataset.tabProfil;
    if (['rencana', 'latihan', 'riwayat', 'perkembangan'].includes(tab)) {
      tautan.href = '/anak/' + binding(panel).id + '?section=' + tab;
    }
  });
  pembuka = null;
}
async function kirim(p) {
  if (berjalan || !p.panel.isConnected || p.generasi !== generasi || jalurSah(p.jalur) !== p.aksi) return;
  berjalan = p;
  var panel = p.panel, aksi = p.aksi;
  var chat = ['pesan', 'status'].includes(aksi);
  if (chat) tertunda = p;
  var fokusDiPanel = panel.contains(document.activeElement);
  var x = window.scrollX, y = window.scrollY;
  kunci(panel, true);
  pesanStatus(panel, chat ? 'Pendamping sedang menjawab…' : 'Membuka bantuan…');
  var pengendali = new AbortController();
  var tenggat = setTimeout(function () { pengendali.abort(); }, 90000);
  function masihAktif() { return panel.isConnected && p.generasi === generasi; }
  try {
    var respons = await fetch(p.jalur, {
      method: 'POST', credentials: 'same-origin', cache: 'no-store', redirect: 'error',
      headers: {'Content-Type': 'application/x-www-form-urlencoded', 'X-Pendamping-Panel': 'fragment'},
      body: p.data.toString(), signal: pengendali.signal
    });
    if (![200, 400, 409].includes(respons.status) ||
        !(respons.headers.get('Content-Type') || '').startsWith('text/html')) {
      throw new Error(respons.status === 401 ? 'login' :
        ([403, 404].includes(respons.status) ? 'akses' : 'respons'));
    }
    var dokumen = new DOMParser().parseFromString(await respons.text(), 'text/html');
    if (!masihAktif()) return;
    var semua = dokumen.querySelectorAll('.pendamping-panel-kanan');
    var baru = semua.length === 1 ? semua[0] : null;
    if (!cocokPanel(p.harap, baru, aksi, p.data)) throw new Error('respons');
    var selesai = chat && Array.from(baru.querySelectorAll('[data-request-id]')).some(function (item) {
      return item.dataset.requestId === p.data.get('request_id') + ':jawaban';
    });
    if (chat && !selesai && baru.querySelector('[formaction="/pendamping/inline/status"]')) {
      p.aksi = 'status'; p.jalur = '/pendamping/inline/status'; p.data.delete('pesan');
      pesanStatus(panel, 'Jawaban masih ditunggu. Periksa status tanpa mengirim pesan lagi.', p);
      return;
    }
    // Preferensi yang sedang disunting juga bukan hasil provider.
    panel.querySelectorAll('textarea[name^="isi_memori"]').forEach(function (lama) {
      var pasangan = Array.from(baru.querySelectorAll('textarea')).find(function (item) {
        var idLama = lama.form && lama.form.querySelector('[name="memori"]');
        var idBaru = item.form && item.form.querySelector('[name="memori"]');
        return item.name === lama.name && (!idLama || (idBaru && idLama.value === idBaru.value));
      });
      if (pasangan) pasangan.value = lama.value;
    });
    var input = baru.querySelector('[name="pesan"]');
    var drafLokal = panel.querySelector('[name="pesan"]');
    if (!chat && input && drafLokal && binding(baru).chat === p.harap.chat) input.value = drafLokal.value;
    if (chat && !selesai && p.teks) {
      if (!input) {
        var label = document.createElement('label');
        label.textContent = 'Balasan belum tersedia — salin pesanmu sebelum meninggalkan halaman';
        input = document.createElement('textarea'); input.readOnly = true;
        label.appendChild(input); baru.querySelector('.pendamping-inline-isi').appendChild(label);
      }
      input.value = p.teks;
    }
    if (aksi === 'buka') {
      pembuka = {tombol: p.tombol, form: p.tombol.form, bungkus: panel, x: x, y: y};
      panel.querySelectorAll('[data-status-browser]').forEach(function (item) { item.remove(); });
      panel.hidden = true;
      p.tombol.setAttribute('aria-expanded', 'true');
      (document.querySelector('.pendamping-editorial-st') || panel.parentElement).appendChild(baru);
    } else {
      // Hanya panel diganti, tidak form pekerjaan atau seluruh host.
      panel.replaceWith(baru);
    }
    tertunda = null;
    siapkanPanel(baru);
    if (chat) pesanStatus(baru, selesai ? 'Jawaban sudah tersedia.' : 'Balasan belum tersedia. Pesanmu tetap ada.');
    var gulir = baru.querySelector('.pendamping-gulir');
    if (chat && selesai && gulir) gulir.scrollTop = gulir.scrollHeight;
    if (chat && selesai) umumkanJawaban(baru);
    // Tidak autofocus composer/keyboard HP; fokus tetap pada kontrol panel.
    var tujuan = baru.querySelector('.pendamping-tutup');
    if ((fokusDiPanel || aksi === 'buka') && tujuan) tujuan.focus({preventScroll: true});
    window.scrollTo(x, y);
  } catch (galat) {
    if (!masihAktif()) return;
    pesanStatus(panel, galat.message === 'login' ?
      'Sesi masuk berakhir. Salin pesanmu sebelum masuk lagi; tidak ada pengiriman ulang otomatis.' :
      (galat.message === 'akses' ? 'Percakapan tidak dapat diakses. Isian pekerjaan tetap ada.' :
      'Balasan belum tersedia atau panel belum dapat diperbarui. Isian tetap ada; tidak ada pengiriman ulang otomatis.'),
      chat && !['login', 'akses'].includes(galat.message) ? p : null);
  } finally {
    clearTimeout(tenggat);
    if (masihAktif()) kunci(panel, false);
    if (berjalan === p) berjalan = null;
  }
}
document.querySelectorAll('.pendamping-panel-kanan').forEach(siapkanPanel);
document.addEventListener('click', function (kejadian) {
  var contoh = kejadian.target.closest('[data-contoh]');
  if (contoh) {
    var panel = contoh.closest('.pendamping-panel-kanan');
    var input = panel && panel.querySelector('[name="pesan"]');
    if (!input || input.readOnly || (input.value.trim() && !window.confirm('Ganti pesan yang belum dikirim dengan contoh ini?'))) return;
    input.value = contoh.dataset.contoh; input.focus();
    contoh.closest('details').open = false;
  }
  var tab = kejadian.target.closest('[data-tab-profil]');
  if (tab) {
    var pesan = document.querySelector('.pendamping-panel-kanan [name="pesan"]');
    if ((berjalan || tertunda || (pesan && pesan.value.trim())) &&
        !window.confirm('Pindah tab akan meninggalkan pesan yang belum terkirim. Lanjutkan?')) kejadian.preventDefault();
  }
});
document.addEventListener('keydown', function (kejadian) {
  if (kejadian.key !== 'Escape') return;
  var panel = document.querySelector('.pendamping-panel-kanan');
  if (!panel) return;
  var tombol = panel.querySelector('.pendamping-tutup');
  if (!tombol) return;
  kejadian.preventDefault(); tombol.click();
});
document.addEventListener('submit', function (kejadian) {
  var tombol = kejadian.submitter;
  if (!tombol) return;
  var panel = tombol.closest('.pendamping-panel-kanan');
  var jalur = tombol.getAttribute('formaction') || kejadian.target.getAttribute('action') || '';
  if (panel && jalur === '/pendamping/inline/tutup') {
    if (!pembuka) return; // Bookmark/fallback perlu POST native untuk mengembalikan entry point.
    kejadian.preventDefault(); tutupLokal(panel); return;
  }
  var buka = !panel && tombol.classList.contains('pendamping-pemicu');
  if (!panel && !buka) return;
  var aksi = jalurSah(jalur);
  // Aksi memori/usulan tetap native, tidak memperoleh izin fetch baru.
  if (!aksi) {
    if (panel && /^\/pendamping\/inline\/(tinjau|konfirmasi-usulan|tinjau-hapus-memori|batal-hapus-memori|konfirmasi-memori|ubah-memori|hapus-memori|aktifkan-memori|nonaktifkan-memori)$/.test(jalur)) {
      lengkapiFallback(kejadian.target);
    }
    return;
  }
  kejadian.preventDefault();
  if (berjalan || tertunda || (buka && document.querySelector('.pendamping-panel-kanan'))) return;
  if (buka) panel = tombol.closest('.pendamping-buka-inline');
  if (!panel || (buka && aksi !== 'buka')) return;
  var data = payload(kejadian.target, tombol, panel, aksi);
  var teks = data.get('pesan') || '';
  if (aksi === 'pesan' && !teks.trim()) {
    pesanStatus(panel, 'Tulis pesan dulu sebelum mengirim.'); return;
  }
  kirim({panel: panel, tombol: tombol, harap: binding(panel), generasi: generasi,
    jalur: jalur, aksi: aksi, data: data, teks: teks});
});
})();"""

HASH_CSP = base64.b64encode(hashlib.sha256(SKRIP_CHAT.encode("utf-8")).digest()).decode("ascii")
HASH_PILIHAN_ISI = base64.b64encode(
    hashlib.sha256(SKRIP_PILIHAN_ISI.encode("utf-8")).digest()
).decode("ascii")
HASH_BAGIKAN = base64.b64encode(
    hashlib.sha256(SKRIP_BAGIKAN.encode("utf-8")).digest()
).decode("ascii")


def memiliki_panel(isi: bytes) -> bool:
    """Deteksi markup nyata, bukan nama kelas di stylesheet halaman murid."""
    return bool(re.search(
        rb'<(?:aside|span)\b[^>]*\bclass="[^"]*\bpendamping-(?:panel-kanan|buka-inline)\b', isi
    ) or re.search(rb'<aside\b[^>]*data-pendamping-chat="', isi))


def memiliki_pilihan_isi(isi: bytes) -> bool:
    """Deteksi atribut select aktual, bukan teks pengguna yang kebetulan sama."""
    return bool(re.search(
        rb'<select\b[^>]*\bdata-pilihan-isi-otomatis(?:\s|=|>)', isi
    ))


def memiliki_bagikan(isi: bytes) -> bool:
    """Deteksi form salin tautan; bearer link tidak pernah ditanam di HTML awal."""
    return bool(re.search(rb'<form\b[^>]*\bdata-bagikan-sesi(?:\s|=|>)', isi))


def memiliki_tinjauan(isi: bytes) -> bool:
    """Deteksi form tinjauan nyata, bukan isi teks pengguna atau stylesheet."""
    return bool(re.search(rb'<form\b[^>]*\bdata-tinjauan-ringkas(?:\s|=|>)', isi))


def lengkapi_respons(isi: bytes):
    """Sisipkan hanya enhancement yang ditandai, dengan hash CSP masing-masing."""
    if b'</body>' not in isi:
        return isi, ""
    skrip = []
    hash_skrip = []
    izin_koneksi = ""
    if memiliki_pilihan_isi(isi):
        skrip.append(SKRIP_PILIHAN_ISI)
        hash_skrip.append(HASH_PILIHAN_ISI)
    if memiliki_bagikan(isi):
        skrip.append(SKRIP_BAGIKAN)
        hash_skrip.append(HASH_BAGIKAN)
        izin_koneksi = "connect-src 'self'; "
    if memiliki_panel(isi):
        skrip.append(SKRIP_CHAT)
        hash_skrip.append(HASH_CSP)
        izin_koneksi = "connect-src 'self'; "
    if memiliki_tinjauan(isi):
        from review_browser import SKRIP_TINJAUAN, HASH_TINJAUAN
        skrip.append(SKRIP_TINJAUAN)
        hash_skrip.append(HASH_TINJAUAN)
    from practice_browser import memiliki_latihan, SKRIP_LATIHAN, HASH_LATIHAN
    if memiliki_latihan(isi):
        skrip.append(SKRIP_LATIHAN)
        hash_skrip.append(HASH_LATIHAN)
    from guru_panel_v2_browser import (
        HASH_CARI_MURID, HASH_FILTER_MURID, SKRIP_CARI_MURID, SKRIP_FILTER_MURID,
        memiliki_cari_murid, memiliki_filter_murid,
    )
    if memiliki_cari_murid(isi):
        skrip.append(SKRIP_CARI_MURID)
        hash_skrip.append(HASH_CARI_MURID)
        izin_koneksi = "connect-src 'self'; "
    if memiliki_filter_murid(isi):
        skrip.append(SKRIP_FILTER_MURID)
        hash_skrip.append(HASH_FILTER_MURID)
    from guru_panel_v2_browser import HASH_HITUNG_KARAKTER, SKRIP_HITUNG_KARAKTER, memiliki_hitung_karakter
    if memiliki_hitung_karakter(isi):
        skrip.append(SKRIP_HITUNG_KARAKTER)
        hash_skrip.append(HASH_HITUNG_KARAKTER)
    from guru_panel_v2_browser import HASH_KELAS_UNTUK, SKRIP_KELAS_UNTUK, memiliki_kelas_untuk
    if memiliki_kelas_untuk(isi):
        skrip.append(SKRIP_KELAS_UNTUK)
        hash_skrip.append(HASH_KELAS_UNTUK)
    from guru_panel_v2_browser import HASH_KOMPETENSI_TOPIK, SKRIP_KOMPETENSI_TOPIK, memiliki_kompetensi_topik
    if memiliki_kompetensi_topik(isi):
        skrip.append(SKRIP_KOMPETENSI_TOPIK)
        hash_skrip.append(HASH_KOMPETENSI_TOPIK)
    from guru_panel_v2_browser import HASH_TOPIK_LEVEL, SKRIP_TOPIK_LEVEL, memiliki_topik_level
    if memiliki_topik_level(isi):
        skrip.append(SKRIP_TOPIK_LEVEL)
        hash_skrip.append(HASH_TOPIK_LEVEL)
    from guru_panel_v2_browser import HASH_DRAF_TUGAS, SKRIP_DRAF_TUGAS, memiliki_draf_tugas
    if memiliki_draf_tugas(isi):
        skrip.append(SKRIP_DRAF_TUGAS)
        hash_skrip.append(HASH_DRAF_TUGAS)
    from guru_jadwal_grid_browser import HASH_GRID_JADWAL, SKRIP_GRID_JADWAL, memiliki_grid_jadwal
    if memiliki_grid_jadwal(isi):
        skrip.append(SKRIP_GRID_JADWAL)
        hash_skrip.append(HASH_GRID_JADWAL)
    from lembaga_browser import HASH_HITUNG_CENTANG, SKRIP_HITUNG_CENTANG, memiliki_hitung_centang
    if memiliki_hitung_centang(isi):
        skrip.append(SKRIP_HITUNG_CENTANG)
        hash_skrip.append(HASH_HITUNG_CENTANG)
    if not skrip:
        return isi, ""
    markup = ''.join('<script>' + item + '</script>' for item in skrip).encode("utf-8")
    izin = "script-src " + " ".join("'sha256-" + item + "'" for item in hash_skrip) + "; "
    return isi.replace(b"</body>", markup + b"</body>", 1), izin + izin_koneksi
