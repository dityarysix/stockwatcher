"""Bangun halaman statis dari docs/data/semua.json.

Menghasilkan:
- docs/emiten/<kode>/index.html  (satu halaman per emiten, dapat diindeks mesin pencari)
- docs/tentang/index.html dan docs/kebijakan-privasi/index.html
- docs/sitemap.xml dan docs/robots.txt
- Menyisipkan kepala halaman bersama (Analytics + persetujuan cookie) dan footer ke docs/index.html

Dipanggil otomatis oleh scripts/build.py.
"""
import html, json, pathlib, re

ROOT = pathlib.Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
SITE = "https://ceksaham.live"
EMAIL = "info@ceksaham.live"

BULAN = ["Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli", "Agustus", "September", "Oktober", "November", "Desember"]
POS = [("aset", "Total aset"), ("pendapatan", "Pendapatan"), ("beban_usaha", "Beban usaha"),
       ("laba_bersih", "Laba (rugi) bersih"), ("liabilitas", "Utang (total liabilitas)")]
STATUS = {"lengkap": "Lengkap", "sebagian": "Sebagian", "tidak_dapat_diakses": "Situs tidak dapat diakses",
          "belum_dikumpulkan": "Belum dikumpulkan"}

e = lambda s: html.escape(str(s or ""), quote=True)


def tgl(iso):
    if not iso:
        return ""
    y, m, d = (int(x) for x in iso.split("-"))
    return f"{d} {BULAN[m - 1]} {y}"


def angka(x, digits):
    s = f"{x:,.{digits}f}"
    return s.replace(",", "_").replace(".", ",").replace("_", ".")


def money(v, satuan):
    if v is None:
        return "–"
    s = (satuan or "").lower()
    usd = any(k in s for k in ("usd", "dolar", "dollar", "us$"))
    mult = 1e12 if "triliun" in s else 1e9 if ("miliar" in s or "billion" in s) else 1e6 if ("juta" in s or "million" in s) else 1e3 if ("ribu" in s or "thousand" in s) else 1
    x = v * mult
    a, sign = abs(x), ("−" if x < 0 else "")
    if usd:
        if a >= 1e9: return f"{sign}US${angka(a / 1e9, 2)} miliar"
        if a >= 1e6: return f"{sign}US${angka(a / 1e6, 1)} juta"
        return f"{sign}US${angka(a / 1e3, 0)} ribu"
    if a >= 1e12: return f"{sign}Rp{angka(a / 1e12, 2)} T"
    if a >= 1e9: return f"{sign}Rp{angka(a / 1e9, 1)} M"
    return f"{sign}Rp{angka(a / 1e6, 0)} jt"


def change(cur, prev, colored):
    if cur is None or prev in (None, 0):
        return ""
    p = (cur - prev) / abs(prev) * 100
    cls = "flat" if not colored else ("up" if p >= 0 else "down")
    return f'<span class="d {cls}">{"+" if p >= 0 else "−"}{angka(abs(p), 1)}%</span>'


def sumber(arr):
    if not arr:
        return ""
    items = "".join(f'<li>Sumber: <a href="{e(s.get("url"))}" target="_blank" rel="noopener">{e(s.get("judul"))}</a>, diakses {e(tgl(s.get("diakses")))}</li>' for s in arr)
    return f'<ul class="src">{items}</ul>'


HEAD = """<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<script src="/consent.js"></script>
<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-4160138577851742" crossorigin="anonymous"></script>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Schibsted+Grotesk:wght@400;500;700;800&display=swap" rel="stylesheet">
<link rel="stylesheet" href="/style.css">"""

FOOT_NAV = """<ul class="foot-nav">
    <li><a href="/tentang/">Tentang</a></li>
    <li><a href="/panduan/">Panduan</a></li>
    <li><a href="/kebijakan-privasi/">Kebijakan privasi</a></li>
    <li><button type="button" onclick="window.cekSahamCookieSettings &amp;&amp; window.cekSahamCookieSettings()">Pengaturan cookie</button></li>
    <li><a href="mailto:""" + EMAIL + """">""" + EMAIL + """</a></li>
  </ul>"""

FOOT_TEXT = f"""<details class="foot-more"><summary>Sumber dan disclaimer</summary>
  <p>Sumber: situs resmi masing-masing emiten. Beberapa laporan keuangan diambil dari file laporan keuangan di situs IDX yang dikumpulkan manual. Setiap entri menautkan dokumen aslinya beserta tanggal akses. Angka laporan keuangan disalin dari laporan publikasi perusahaan; periksa dokumen aslinya sebelum mengambil keputusan.</p>
  <p>Menemukan data yang keliru atau kurang lengkap? Kirim koreksi beserta tautan sumbernya ke <a href="mailto:{EMAIL}">{EMAIL}</a>.</p>
  <p>Bukan saran investasi. Cek Saham dikelola secara independen, dapat menampilkan iklan, dan tidak berafiliasi dengan PT Bursa Efek Indonesia maupun emiten mana pun.</p></details>"""


def page(title, desc, path, body, current="", robots=""):
    tabs = [("/", "ringkasan", "Ringkasan", ""), ("/#/aksi", "aksi", "Aksi korporasi", "c-aksi"),
            ("/#/keuangan", "keuangan", "Laporan keuangan", "c-keu"), ("/#/manajemen", "manajemen", "Perubahan manajemen", "c-man")]
    nav = "".join(f'<a href="{h}" class="{c}"{" aria-current=\"page\"" if t == current else ""}>{l}</a>' for h, t, l, c in tabs)
    return f"""<!DOCTYPE html>
<html lang="id">
<head>
{HEAD}
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{SITE}{path}">
{robots}
</head>
<body>
<header class="site">
  <div class="wrap bar">
    <a href="/" class="brand"><span class="mark" aria-hidden="true">CS</span>Cek Saham</a>
    <form class="cari" action="/" method="get" role="search">
      <input type="search" name="q" placeholder="Cari kode atau nama emiten" aria-label="Cari emiten" autocomplete="off">
    </form>
  </div>
  <div class="wrap">
    <nav class="tabs" aria-label="Bagian">{nav}</nav>
  </div>
</header>
<main class="wrap" id="app" tabindex="-1">
{body}
</main>
<footer class="wrap foot">
  {FOOT_NAV}
  {FOOT_TEXT}
</footer>
</body>
</html>
"""


def entries(items, key, cls):
    items = sorted(items, key=lambda x: x.get("tanggal") or "", reverse=True)
    out = []
    for x in items:
        judul = f'{x.get("nama")}, {x.get("jabatan")}' if key == "perubahan_manajemen" else x.get("judul")
        out.append(f"""<li class="entry"><time datetime="{e(x.get('tanggal'))}">{e(tgl(x.get('tanggal')))}</time>
      <div><span class="kind {cls}">{e(x.get('jenis'))}</span>
        <h3>{e(judul)}</h3>
        <p>{e(x.get('ringkasan'))}</p>{sumber(x.get('sumber'))}</div></li>""")
    return f'<ol class="entries">{"".join(out)}</ol>'


def slug_sektor(nama):
    import unicodedata
    t = unicodedata.normalize("NFKD", nama).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-")


def sektor_page(sektor, emiten_sektor):
    n = len(emiten_sektor)
    lengkap = sum(1 for x in emiten_sektor if x.get("status_data") == "lengkap")
    sebagian = sum(1 for x in emiten_sektor if x.get("status_data") == "sebagian")
    blok = sum(1 for x in emiten_sektor if x.get("status_data") == "tidak_dapat_diakses")
    ringkas = (f"{n} emiten sektor {sektor} dipantau di Cek Saham. "
               f"{lengkap} lengkap, {sebagian} sebagian, dan {blok} emiten belum dapat dirangkum dari situs resminya.")
    from collections import Counter
    jenis = Counter(a.get("jenis") for x in emiten_sektor for a in (x.get("aksi_korporasi") or []) if a.get("jenis") and a.get("jenis").lower() != "lainnya")
    top = ", ".join(f"{j.lower()} ({n})" for j, n in jenis.most_common(3))
    blok_semua = all(x.get("status_data") == "tidak_dapat_diakses" for x in emiten_sektor)
    if top:
        konteks = f"Jenis aksi korporasi yang paling sering tercatat di sektor ini: {top}. "
    elif blok_semua:
        konteks = "Data aksi korporasi di sektor ini belum tersedia, karena dokumen di situs resmi emitennya belum dapat dirangkum. "
    else:
        konteks = "Belum ada aksi korporasi yang tercatat di sektor ini sejak 1 Januari 2026. "
    konteks = konteks.rstrip()
    lk_list = [f"{x['kode']}: {x['laporan_keuangan'].get('periode')}" for x in sorted(emiten_sektor, key=lambda x: x["kode"])
               if x.get("laporan_keuangan") and x["laporan_keuangan"].get("periode")]
    mn_list = [f"{x['kode']}: {len(x['perubahan_manajemen'])} entri" for x in sorted(emiten_sektor, key=lambda x: x["kode"])
               if x.get("perubahan_manajemen")]
    if lk_list:
        preview = "; ".join(lk_list[:6]) + (f"; dan {len(lk_list) - 6} lainnya" if len(lk_list) > 6 else "")
        konteks += f" Laporan keuangan tersedia untuk {len(lk_list)} dari {n} emiten: {preview}."
    if mn_list:
        preview = "; ".join(mn_list[:6]) + (f"; dan {len(mn_list) - 6} lainnya" if len(mn_list) > 6 else "")
        konteks += f" Perubahan manajemen tercatat di {len(mn_list)} emiten: {preview}."
    konteks += " Setiap emiten yang punya data menautkan ke halaman detailnya, yang memuat sumber dan tanggal akses untuk setiap entri."
    baris = []
    for x in sorted(emiten_sektor, key=lambda x: x["kode"]):
        ak = len(x.get("aksi_korporasi") or [])
        mn = len(x.get("perubahan_manajemen") or [])
        st = STATUS.get(x.get("status_data"), x.get("status_data"))
        kode_html = (f'<a class="ticker" href="/emiten/{x["kode"].lower()}/">{e(x["kode"])}</a>' if not kosong(x)
                     else f'<span class="ticker">{e(x["kode"])}</span>')
        baris.append(f'<tr><td>{kode_html}<span class="co">{e(x.get("nama"))}</span></td>'
                     f'<td class="num">{ak}</td><td class="num">{mn}</td><td>{e(st)}</td></tr>')
    body = f"""<p class="crumb"><a href="/">Ringkasan</a> / Sektor {e(sektor)}</p>
<h1>Emiten sektor {e(sektor)}</h1>
<p class="intro">{e(ringkas)}</p>
<p>{e(konteks)}</p>
<div class="table-wrap"><table class="board"><thead><tr>
  <th scope="col">Emiten</th><th scope="col" class="num">Aksi korporasi</th><th scope="col" class="num">Perubahan manajemen</th><th scope="col">Status data</th>
</tr></thead><tbody>{''.join(baris)}</tbody></table></div>"""
    return page(f"Emiten sektor {sektor} | Cek Saham",
                f"Daftar {n} emiten sektor {sektor} di Bursa Efek Indonesia beserta jumlah aksi korporasi dan perubahan manajemen sejak Januari 2026.",
                f"/sektor/{slug_sektor(sektor)}/", body)


def ringkasan_emiten(d):
    """Paragraf ringkasan yang disusun dari data emiten itu sendiri (bukan teks umum)."""
    kode, nama, sektor = d["kode"], d.get("nama"), d.get("sektor")
    ak = d.get("aksi_korporasi") or []
    mn = d.get("perubahan_manajemen") or []
    lk = d.get("laporan_keuangan")
    kalimat = [f"{nama} ({kode}) termasuk sektor {sektor}."]
    if ak:
        jenis = sorted({x.get("jenis") for x in ak if x.get("jenis")})
        kalimat.append(f"Sejak 1 Januari 2026 tercatat {len(ak)} aksi korporasi di situs resminya, meliputi {', '.join(j.lower() for j in jenis)}.")
    elif d.get("status_data") == "tidak_dapat_diakses" or d.get("situs_diblokir"):
        kalimat.append("Dokumen di situs resminya belum dapat dirangkum, sehingga aksi korporasinya belum tercatat.")
    else:
        kalimat.append("Belum ditemukan aksi korporasi di situs resminya sejak 1 Januari 2026.")
    if mn:
        kalimat.append(f"Ada {len(mn)} perubahan manajemen yang tercatat, terakhir pada {tgl(max(x.get('tanggal') or '' for x in mn))}.")
    if lk and (lk.get("pos") or {}).get("laba_bersih"):
        cur, prev = lk["pos"]["laba_bersih"]
        p_ = ((cur - prev) / abs(prev) * 100) if prev else None
        arah = "" if p_ is None else (f", {'naik' if p_ >= 0 else 'turun'} {angka(abs(p_), 1)}% dibanding periode yang sama tahun lalu" )
        kalimat.append(f"Laba bersih untuk {lk.get('periode')} tercatat {money(cur, lk.get('satuan'))}{arah}.")
    return " ".join(kalimat)


def highlights_static(d):
    items = [(x.get("tanggal") or "", f"{x.get('judul')}", x.get("jenis")) for x in (d.get("aksi_korporasi") or [])]
    items += [(x.get("tanggal") or "", f"{x.get('nama')}, {x.get('jabatan')}", x.get("jenis")) for x in (d.get("perubahan_manajemen") or [])]
    items.sort(key=lambda t: t[0], reverse=True)
    lis = "".join(f"<li><strong>{e(tgl(t))}:</strong> {e(txt)} <span class=\"co\">({e(jn)})</span></li>" for t, txt, jn in items[:3])
    if not lis:
        return ""
    return f'<section class="highlights" aria-labelledby="hl-h"><h2 id="hl-h">Yang perlu diketahui</h2><ul>{lis}</ul></section>'


def terkait(d, semua):
    """Emiten lain di sektor yang sama, sebagai tautan internal."""
    lain = [x for x in semua if x["sektor"] == d["sektor"] and x["kode"] != d["kode"] and not kosong(x)]
    lain.sort(key=lambda x: x["kode"])
    if not lain:
        return ""
    links = " · ".join(f'<a href="/emiten/{x["kode"].lower()}/">{e(x["kode"])}</a>' for x in lain[:8])
    return f'<section class="related"><h2>Emiten lain di sektor {e(d["sektor"])}</h2><p>{links}</p><p><a href="/sektor/{slug_sektor(d["sektor"])}/">Lihat semua emiten sektor {e(d["sektor"])}</a></p></section>'


def kosong(d):
    return not (d.get("aksi_korporasi") or d.get("perubahan_manajemen") or d.get("laporan_keuangan"))


PANDUAN_INDEX = f"""<div class="prose">
<h1>Panduan membaca Cek Saham</h1>
<p>Halaman ini menjelaskan cara membaca data di Cek Saham: apa arti setiap istilah, cara membaca laporan keuangan, dan dari mana data berasal.</p>
<ul>
<li><a href="/panduan/cara-membaca-laporan-keuangan/">Cara membaca laporan keuangan</a></li>
<li><a href="/panduan/glosarium/">Glosarium istilah</a></li>
<li><a href="/panduan/metode-data/">Dari mana data berasal</a></li>
</ul>
<h2>Cara memakai Cek Saham</h2>
<ol>
<li>Cari emiten lewat kolom pencarian, atau pilih dari tabel di beranda.</li>
<li>Baca ringkasan singkat di halaman emiten, serta bagian "Yang perlu diketahui" bila tersedia.</li>
<li>Periksa setiap entri dan klik tautan sumbernya untuk membaca dokumen aslinya.</li>
<li>Bandingkan dengan emiten lain di sektor yang sama lewat tautan di bagian bawah halaman.</li>
</ol>
<h2>Pertanyaan umum</h2>
<p><strong>Apakah Cek Saham memberi rekomendasi beli atau jual?</strong> Tidak. Cek Saham hanya merangkum keterbukaan informasi. Keputusan investasi tetap di tangan Anda.</p>
<p><strong>Mengapa ada emiten dengan data kosong?</strong> Dokumen di sebagian situs resmi emiten belum dapat kami rangkum. Emiten itu ditandai, dan datanya belum lengkap.</p>
<p><strong>Seberapa sering data diperbarui?</strong> Secara berkala. Tanggal pembaruan terakhir tampil di beranda.</p>
</div>"""

PANDUAN_LAPORAN = """<div class="prose">
<h1>Cara membaca laporan keuangan</h1>
<p>Laporan keuangan perusahaan terbuka dibuat setiap kuartal dan memuat tiga hal utama. Neraca menunjukkan aset, liabilitas, dan ekuitas: aset sama dengan liabilitas ditambah ekuitas. Laporan laba rugi menunjukkan pendapatan, beban, dan laba atau rugi. Laporan arus kas menunjukkan uang yang masuk dan keluar, dan laporan perubahan ekuitas menunjukkan pergerakan modal. Catatan atas laporan keuangan menjelaskan angka-angka tersebut.</p>
<h2>Angka yang paling sering dibahas</h2>
<ul>
<li><strong>Pendapatan:</strong> penjualan atau pendapatan usaha selama periode itu. Untuk bank, yang ditampilkan adalah pendapatan bunga bruto, sebelum beban bunga. Angkanya tidak sebanding langsung dengan penjualan perusahaan nonbank.</li>
<li><strong>Beban usaha:</strong> biaya untuk menjalankan usaha, umumnya seperti gaji, pemasaran, dan administrasi. Beban pokok penjualan umumnya tidak termasuk. Komposisinya tertulis di catatan tiap halaman emiten.</li>
<li><strong>Laba bersih:</strong> sisa pendapatan setelah semua beban dan pajak. Label angka di tiap halaman emiten menyebut angka yang dipakai, dan umumnya itu laba yang dapat diatribusikan ke pemilik entitas induk.</li>
<li><strong>Total aset dan liabilitas:</strong> ukuran besarnya perusahaan dan seberapa banyak utangnya.</li>
</ul>
<h2>Cara membandingkan</h2>
<p>Angka di Cek Saham umumnya dibandingkan dengan periode yang sama tahun lalu, atau dengan akhir tahun buku sebelumnya untuk neraca. Perubahan persentase membantu melihat arah, tetapi tidak cukup untuk menilai kesehatan perusahaan. Lihat juga satuan yang tertulis di laporan, karena ada yang dalam juta rupiah, ribuan, atau dolar AS.</p>
<h2>Contoh membaca</h2>
<p>Misalnya sebuah emiten mencatat laba bersih naik dibanding tahun lalu, tetapi pendapatannya turun. Itu bisa berarti beban berhasil ditekan atau ada pendapatan dari pos lain. Untuk memastikannya, buka catatan atas laporan keuangan di dokumen asli lewat tautan sumber.</p>
<h2>Yang perlu diingat</h2>
<ul>
<li>Laporan kuartal belum tentu sudah diaudit. Lihat keterangan audit di setiap halaman emiten.</li>
<li>Satu laporan tidak menceritakan seluruh cerita. Bandingkan beberapa periode bila memungkinkan.</li>
<li>Cek Saham tidak memberi rekomendasi beli atau jual. Keputusan tetap ada di tangan Anda.</li>
</ul>
</div>"""

PANDUAN_GLOSARIUM = """<div class="prose">
<h1>Glosarium istilah</h1>
<dl>
<dt><strong>Aksi korporasi</strong></dt><dd>Keputusan perusahaan yang berdampak pada pemegang saham, misalnya dividen, buyback, akuisisi, atau penambahan modal.</dd>
<dt><strong>Buyback</strong></dt><dd>Pembelian kembali saham sendiri oleh perusahaan. Saham hasil buyback menjadi saham treasuri dan tidak otomatis dibatalkan.</dd>
<dt><strong>Dividen</strong></dt><dd>Pembagian sebagian laba kepada pemegang saham, biasanya dalam rupiah per saham.</dd>
<dt><strong>Dividen interim</strong></dt><dd>Dividen yang dibagikan sebelum tahun buku berakhir, atas keputusan direksi dengan persetujuan dewan komisaris, sepanjang diatur anggaran dasar.</dd>
<dt><strong>Rights issue (PMHMETD)</strong></dt><dd>Penambahan modal dengan memberi hak kepada pemegang saham lama untuk membeli saham baru terlebih dahulu.</dd>
<dt><strong>RUPS / RUPST / RUPSLB</strong></dt><dd>Rapat Umum Pemegang Saham. RUPST adalah rapat tahunan, RUPSLB adalah rapat luar biasa untuk keputusan khusus.</dd>
<dt><strong>Cum date dan ex date</strong></dt><dd>Cum date adalah hari bursa terakhir pembelian saham yang masih memberi hak atas dividen. Ex date adalah hari bursa berikutnya, saat saham diperdagangkan tanpa hak dividen. Hak ditetapkan dari daftar pemegang saham pada recording date, yaitu T+2 setelah cum date.</dd>
<dt><strong>Transaksi material</strong></dt><dd>Transaksi yang nilainya cukup besar sehingga wajib diumumkan kepada publik. Ambang umumnya 20% dari ekuitas perusahaan (POJK 17/2020).</dd>
<dt><strong>Perubahan manajemen</strong></dt><dd>Pengangkatan, pengunduran diri, atau pemberhentian direksi dan komisaris.</dd>
<dt><strong>Komisaris utama</strong></dt><dd>Pimpinan dewan komisaris, yang mengawasi jalannya perusahaan.</dd>
<dt><strong>Direksi</strong></dt><dd>Pengurus yang menjalankan operasi harian perusahaan. Direktur utama adalah pimpinannya.</dd>
<dt><strong>Laba yang dapat diatribusikan ke entitas induk</strong></dt><dd>Bagian laba yang menjadi milik pemegang saham perusahaan induk, setelah dikurangi bagian pemegang saham nonpengendali di anak usaha. Jika laporan tidak memisahkannya, label di halaman emiten menyebut laba periode berjalan.</dd>
<dt><strong>BUMN</strong></dt><dd>Badan Usaha Milik Negara. Sebagian emiten di Cek Saham termasuk BUMN atau anak usahanya.</dd>
</dl>
</div>"""

PANDUAN_METODE = f"""<div class="prose">
<h1>Dari mana data berasal</h1>
<p>Cek Saham mengambil data dari situs resmi masing-masing perusahaan dan, untuk sebagian laporan keuangan, dari file laporan keuangan di situs IDX yang dikumpulkan manual, termasuk halaman hubungan investor, laporan keuangan, dan ringkasan risalah RUPS. Setiap entri menautkan dokumen aslinya beserta tanggal aksesnya.</p>
<h2>Yang kami lakukan</h2>
<ul>
<li>Angka laporan keuangan dicocokkan dengan teks dokumen sumbernya sebelum ditayangkan, bila dokumen sumbernya tersedia dalam bentuk teks.</li>
<li>Entri yang hanya berupa simpulan ditandai di ringkasannya.</li>
<li>Data diperbarui secara berkala. Kalau ada dokumen baru, kami tinjau sebelum tayang.</li>
</ul>
<h2>Pertanyaan umum</h2>
<p><strong>Kenapa ada emiten yang datanya belum lengkap?</strong> Karena dokumen di situs resminya belum dapat kami rangkum saat pengumpulan.</p>
<p><strong>Apakah data bisa dipakai ulang?</strong> Ringkasan dan tautan di Cek Saham ditulis ulang dengan kata-kata sendiri. Dokumen aslinya tetap milik perusahaan dan penerbitnya.</p>
<h2>Yang tidak kami lakukan</h2>
<ul>
<li>Tidak menembus pemblokiran situs. Ketika dokumen di situs sebuah perusahaan belum dapat kami rangkum, emitennya ditandai dan datanya belum tersedia.</li>
<li>Tidak mengambil data harga saham, karena itu memerlukan lisensi terpisah.</li>
</ul>
<p>Menemukan kesalahan? Kirim koreksi ke <a href="mailto:info@ceksaham.live">info@ceksaham.live</a>.</p>
</div>"""

def emiten_page(d, semua=()):
    kode, lk = d["kode"], d.get("laporan_keuangan")
    blocked = d.get("status_data") == "tidak_dapat_diakses" or d.get("situs_diblokir")
    note = ""
    if d.get("status_data") != "lengkap":
        msg = {"sebagian": "Dokumen di situs resmi emiten ini belum dapat kami rangkum, jadi aksi korporasi dan perubahan manajemen belum tersedia." if d.get("situs_diblokir") else "Data emiten ini belum lengkap.",
               "tidak_dapat_diakses": "Dokumen di situs resmi emiten ini belum dapat kami rangkum.",
               "belum_dikumpulkan": "Data emiten ini belum dikumpulkan."}.get(d.get("status_data"), "")
        note = f'<p class="notice">{e(msg)} {e(d.get("catatan"))}</p>'

    def sec(key, cls, title, empty):
        arr = d.get(key) or []
        inner = entries(arr, key, cls) if arr else f'<p class="empty">{"Situs resmi tidak dapat diakses." if blocked else empty}</p>'
        return f'<section class="section s-{cls.split("-")[1]}"><h2>{title}</h2>{inner}</section>'

    if lk:
        rows = []
        for k, l in POS:
            v = (lk.get("pos") or {}).get(k)
            if not v or all(x is None for x in v):
                continue
            lab = (lk.get("label") or {}).get(k) or l
            cmp_ = lk.get("pembanding_neraca") if k in ("aset", "liabilitas") else lk.get("pembanding_lr")
            col = k in ("laba_bersih", "pendapatan")
            rows.append(f'<tr><th scope="row">{e(lab)}</th><td class="num">{money(v[0], lk.get("satuan")) if v else "–"}</td>'
                        f'<td class="num">{money(v[1], lk.get("satuan")) if v else "–"}<span class="co">{e(cmp_)}</span></td>'
                        f'<td class="num">{change(v[0], v[1], col) if v else ""}</td></tr>')
        fin = f"""<table class="kv"><thead><tr><th scope="col">Pos</th><th scope="col" class="num">{e(lk.get('periode'))}</th><th scope="col" class="num">Pembanding</th><th scope="col" class="num">Perubahan</th></tr></thead>
      <tbody>{''.join(rows)}</tbody></table>
      <p class="unit-note">{e(lk.get('audit'))}. Satuan di laporan asli: {e(lk.get('satuan'))}. {e(lk.get('catatan'))}</p>{sumber(lk.get('sumber'))}"""
    else:
        fin = '<p class="empty">Laporan keuangan terbaru belum tersedia.</p>'

    host = re.sub(r"^https?://([^/]+).*$", r"\1", d.get("situs_resmi") or "")
    situs = f'Situs resmi: <a href="{e(d.get("situs_resmi"))}" target="_blank" rel="noopener">{e(host)}</a>' if d.get("situs_resmi") else ""
    body = f"""<p class="crumb"><a href="/">Ringkasan</a> / {e(kode)}</p>
<div class="detail-head"><span class="big">{e(kode)}</span><h1>{e(d.get('nama'))}</h1></div>
<p class="detail-meta">{e(d.get('sektor'))}. Status data: {e(STATUS.get(d.get('status_data'), d.get('status_data')))}. {situs}</p>
<p class="summary">{e(ringkasan_emiten(d))}</p>
{note}
{highlights_static(d)}
{sec('aksi_korporasi', 'k-aksi', 'Aksi korporasi', 'Tidak ada aksi korporasi yang ditemukan di situs resmi sejak 1 Januari 2026.')}
<section class="section s-keu"><h2>Laporan keuangan</h2>{fin}</section>
{sec('perubahan_manajemen', 'k-man', 'Perubahan manajemen', 'Tidak ada perubahan manajemen yang ditemukan di situs resmi sejak 1 Januari 2026.')}
{terkait(d, semua)}"""

    bagian = []
    if lk and (lk.get("pos") or {}).get("laba_bersih"):
        lb = lk["pos"]["laba_bersih"][0]
        bagian.append(f"laba bersih {money(lb, lk.get('satuan'))} ({lk.get('periode')})")
    n_ak, n_mn = len(d.get("aksi_korporasi") or []), len(d.get("perubahan_manajemen") or [])
    bagian.append(f"{n_ak} aksi korporasi dan {n_mn} perubahan manajemen sejak Januari 2026")
    desc = f"{d.get('nama')} ({kode}): " + ", ".join(bagian) + ". Ringkasan dari situs resmi emiten beserta sumbernya."
    title = f"{kode} {d.get('nama')}: aksi korporasi, laporan keuangan, manajemen | Cek Saham"
    robots = '<meta name="robots" content="noindex,follow">' if kosong(d) else ""
    return page(title, desc, f"/emiten/{kode.lower()}/", body, robots=robots)


TENTANG = f"""<div class="prose">
<h1>Tentang Cek Saham</h1>
<p>Cek Saham merangkum keterbukaan informasi emiten Bursa Efek Indonesia ke dalam tiga bagian: aksi korporasi (dividen, pembelian kembali saham, akuisisi, penambahan modal, dan lainnya), laporan keuangan (aset, pendapatan, beban usaha, laba atau rugi, dan utang), serta perubahan direksi dan komisaris. Cakupan saat ini adalah 116 emiten sejak 1 Januari 2026.</p>
<h2>Dari mana datanya</h2>
<ul>
<li>Sumber utama adalah situs resmi masing-masing emiten, misalnya halaman hubungan investor, laporan keuangan, dan ringkasan risalah RUPS.</li>
<li>Untuk sebagian emiten, laporan keuangan diambil dari file laporan keuangan di situs Bursa Efek Indonesia yang dikumpulkan secara manual.</li>
<li>Setiap entri mencantumkan tautan ke dokumen asli dan tanggal akses. Isi ditulis ulang sebagai ringkasan; dokumen asli tidak disalin.</li>
<li>Entri yang merupakan simpulan, misalnya pengurus yang tidak lagi tercantum dalam susunan baru, ditandai di ringkasannya.</li>
<li>Angka laporan keuangan dicocokkan dengan teks dokumen sumbernya sebelum ditayangkan, bila dokumen sumbernya tersedia dalam bentuk teks.</li>
</ul>
<h2>Batasan</h2>
<ul>
<li>Dokumen di sebagian situs emiten belum dapat kami rangkum. Emiten tersebut ditandai dan datanya bisa belum lengkap.</li>
<li>Data diperbarui secara berkala, sehingga informasi terbaru bisa belum tercantum.</li>
<li>Cek Saham bukan saran investasi. Selalu periksa dokumen asli sebelum mengambil keputusan.</li>
</ul>
<h2>Kontak dan koreksi</h2>
<p>Menemukan data yang keliru atau kurang lengkap? Kirim koreksi beserta tautan sumbernya ke <a href="mailto:{EMAIL}">{EMAIL}</a>.</p>
<p>Cek Saham dikelola secara independen, dapat menampilkan iklan, dan tidak berafiliasi dengan PT Bursa Efek Indonesia maupun emiten mana pun.</p>
</div>"""

PRIVASI = f"""<div class="prose">
<h1>Kebijakan privasi</h1>
<p class="muted">Berlaku sejak 23 November 2026.</p>
<p>Kebijakan ini menjelaskan data apa yang dikumpulkan saat Anda mengunjungi ceksaham.live, untuk apa data itu dipakai, dan pilihan yang Anda miliki.</p>
<h2>Data yang kami kumpulkan</h2>
<ul>
<li><strong>Statistik kunjungan (Google Analytics).</strong> Jika Anda menyetujui cookie, Google Analytics mencatat halaman yang dibuka, perkiraan lokasi tingkat kota atau negara, jenis perangkat dan peramban, serta sumber kunjungan. Kami memakai data ini hanya untuk memahami penggunaan situs dan memperbaikinya.</li>
<li><strong>Iklan (Google AdSense), jika ditampilkan.</strong> Google dan mitranya dapat memakai cookie untuk menampilkan iklan berdasarkan kunjungan Anda ke situs ini dan situs lain. Iklan yang dipersonalisasi hanya aktif jika Anda menyetujui cookie.</li>
<li><strong>Email yang Anda kirim.</strong> Jika Anda menghubungi {EMAIL}, kami menyimpan alamat email dan isi pesan untuk menjawab dan menindaklanjuti koreksi.</li>
</ul>
<p>Cek Saham tidak memiliki fitur akun atau formulir, dan tidak meminta nama, nomor telepon, atau data keuangan pribadi Anda.</p>
<h2>Persetujuan cookie</h2>
<p>Saat pertama kali berkunjung, Anda dapat memilih <em>Setuju</em> atau <em>Tolak</em>. Sebelum Anda setuju, Google Analytics dan iklan berjalan dalam mode persetujuan terbatas: cookie analitik dan iklan tidak dipasang, dan Google hanya menerima sinyal tanpa cookie. Pilihan Anda disimpan di peramban Anda dan dapat diubah kapan saja melalui tautan <em>Pengaturan cookie</em> di bagian bawah setiap halaman.</p>
<h2>Pihak ketiga</h2>
<ul>
<li>Google LLC sebagai penyedia Google Analytics dan Google AdSense. Penggunaan data oleh Google dijelaskan di <a href="https://policies.google.com/technologies/partner-sites" target="_blank" rel="noopener">Cara Google menggunakan informasi dari situs yang memakai layanannya</a>.</li>
<li>Anda dapat mengatur iklan yang dipersonalisasi di <a href="https://adssettings.google.com" target="_blank" rel="noopener">Setelan Iklan Google</a>.</li>
<li>Huruf (font) dimuat dari Google Fonts.</li>
<li>Situs ini dihosting di GitHub Pages, yang dapat mencatat alamat IP pengunjung untuk keperluan keamanan dan operasional.</li>
</ul>
<h2>Hak Anda</h2>
<p>Sesuai Undang-Undang Nomor 27 Tahun 2022 tentang Pelindungan Data Pribadi, Anda dapat meminta akses, koreksi, atau penghapusan data pribadi yang kami simpan, serta menarik persetujuan kapan saja. Kirim permintaan ke <a href="mailto:{EMAIL}">{EMAIL}</a>.</p>
<h2>Perubahan kebijakan</h2>
<p>Kebijakan ini dapat diperbarui. Tanggal berlaku di bagian atas halaman akan ikut diubah.</p>
</div>"""


def patch_index():
    p = DOCS / "index.html"
    s = p.read_text(encoding="utf-8")
    meta = ("<title>Cek Saham: keterbukaan informasi emiten BEI</title>\n"
            "<meta name=\"description\" content=\"Ringkasan aksi korporasi, laporan keuangan, dan perubahan manajemen 116 emiten "
            "Bursa Efek Indonesia sejak Januari 2026, diambil dari situs resmi emiten beserta sumbernya.\">\n"
            f"<link rel=\"canonical\" href=\"{SITE}/\">")
    s = re.sub(r"<head>.*?</head>", lambda m: f"<head>\n{HEAD}\n{meta}\n</head>", s, count=1, flags=re.S)
    s = re.sub(r'<footer class="wrap foot">.*?<p class="muted" id="built"></p>',
               lambda m: f'<footer class="wrap foot">\n  {FOOT_NAV}\n  {FOOT_TEXT}\n  <p class="muted" id="built"></p>', s, count=1, flags=re.S)
    s = s.replace('<script src="app.js"></script>', '<script src="/app.js"></script>')
    sek = sorted({x["sektor"] for x in json.loads((DOCS / "data/semua.json").read_text(encoding="utf-8"))["emiten"] if x.get("sektor")})
    grup_sek = {x: [y for y in json.loads((DOCS / "data/semua.json").read_text(encoding="utf-8"))["emiten"] if y.get("sektor") == x] for x in sek}
    sek = [x for x in sek if not all(kosong(y) for y in grup_sek[x])]
    daftar = "".join(f'<li><a href="/sektor/{slug_sektor(x)}/">{e(x)}</a></li>' for x in sek)
    statis = ('<h1>Cek Saham: keterbukaan informasi emiten BEI</h1>'
              '<p>Cek Saham merangkum aksi korporasi, laporan keuangan, dan perubahan manajemen 116 emiten Bursa Efek Indonesia sejak 1 Januari 2026. '
              'Setiap entri menautkan sumber resminya. Cek Saham bukan rekomendasi jual atau beli.</p>'
              f'<h2>Sektor</h2><ul>{daftar}</ul>')
    s = re.sub(r'(<main class="wrap" id="app" tabindex="-1">)(.*?)(</main>)',
               lambda m: m.group(1) + '\n  ' + statis + '\n' + m.group(3), s, count=1, flags=re.S)
    p.write_text(s, encoding="utf-8")


def main():
    data = json.loads((DOCS / "data/semua.json").read_text(encoding="utf-8"))
    urls = [f"{SITE}/", f"{SITE}/tentang/", f"{SITE}/kebijakan-privasi/"]
    for d in data["emiten"]:
        out = DOCS / "emiten" / d["kode"].lower() / "index.html"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(emiten_page(d, data["emiten"]), encoding="utf-8")
        if not kosong(d):
            urls.append(f"{SITE}/emiten/{d['kode'].lower()}/")
    for slug, title, desc, body in (
        ("tentang", "Tentang Cek Saham", "Apa itu Cek Saham, dari mana datanya, dan bagaimana mengirim koreksi.", TENTANG),
        ("kebijakan-privasi", "Kebijakan privasi | Cek Saham", "Data yang dikumpulkan ceksaham.live, penggunaan cookie Google Analytics dan iklan, serta hak Anda.", PRIVASI),
    ):
        out = DOCS / slug / "index.html"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(page(title, desc, f"/{slug}/", body), encoding="utf-8")
    for slug, title, desc, body in (
        ("panduan", "Panduan membaca Cek Saham", "Cara membaca laporan keuangan, glosarium istilah pasar modal, dan dari mana data Cek Saham berasal.", PANDUAN_INDEX),
        ("panduan/cara-membaca-laporan-keuangan", "Cara membaca laporan keuangan | Cek Saham", "Panduan singkat membaca neraca, laba rugi, dan angka yang paling sering dibahas.", PANDUAN_LAPORAN),
        ("panduan/glosarium", "Glosarium istilah pasar modal | Cek Saham", "Arti istilah seperti aksi korporasi, buyback, dividen, dan RUPS.", PANDUAN_GLOSARIUM),
        ("panduan/metode-data", "Dari mana data Cek Saham berasal", "Sumber data, cara pencocokan, dan batasan data di Cek Saham.", PANDUAN_METODE),
    ):
        out = DOCS / slug / "index.html"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(page(title, desc, f"/{slug}/", body), encoding="utf-8")
        urls.append(f"{SITE}/{slug}/")
    sektor_set = sorted({x["sektor"] for x in data["emiten"] if x.get("sektor")})
    for sek in sektor_set:
        out = DOCS / "sektor" / slug_sektor(sek) / "index.html"
        out.parent.mkdir(parents=True, exist_ok=True)
        grup = [x for x in data["emiten"] if x.get("sektor") == sek]
        semua_kosong = all(kosong(x) for x in grup)
        robots = '<meta name="robots" content="noindex,follow">' if semua_kosong else ""
        html_sektor = sektor_page(sek, grup)
        if robots:
            html_sektor = html_sektor.replace("</head>", robots + "\n</head>", 1)
        out.write_text(html_sektor, encoding="utf-8")
        if not semua_kosong:
            urls.append(f"{SITE}/sektor/{slug_sektor(sek)}/")
    lastmod = data["dibangun"]
    (DOCS / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "".join(f"  <url><loc>{u}</loc><lastmod>{lastmod}</lastmod></url>\n" for u in urls) + "</urlset>\n", encoding="utf-8")
    (DOCS / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {SITE}/sitemap.xml\n", encoding="utf-8")
    patch_index()
    print(f"{len(urls)} halaman di sitemap")


if __name__ == "__main__":
    main()
