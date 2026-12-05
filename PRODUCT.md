# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Stack

Static HTML, CSS, dan JavaScript tanpa framework. Dibangun dari data JSON yang digabung oleh `scripts/build.py` dan dipublikasikan lewat GitHub Pages di `docs/`.

## Users

Investor ritel pemula di Indonesia. Mereka ingin tahu apa yang sedang terjadi pada suatu emiten, misalnya dividen, buyback, laporan keuangan, atau pergantian direksi, tanpa harus membaca dokumen keterbukaan informasi yang panjang.

## Product Purpose

Cek Saham merangkum keterbukaan informasi 100 emiten Bursa Efek Indonesia sejak 1 Januari 2026 ke dalam tiga bagian: aksi korporasi, laporan keuangan, dan perubahan manajemen. Keberhasilannya diukur dari seberapa cepat pembaca memahami apa yang terjadi pada sebuah emiten dan dari mana informasinya berasal.

## Positioning

Setiap entri berasal dari situs resmi emiten dan menautkan dokumen aslinya beserta tanggal aksesnya. Cek Saham tidak memberi rekomendasi investasi dan tidak menampilkan harga saham.

## Operating Context

Pembaruan data dilakukan setiap minggu oleh proses terjadwal, lalu ditinjau manual melalui pull request sebelum tayang. Website dibaca di ponsel dan desktop. Pengunjung datang dari pencarian Google dan tautan bersama.

## Capabilities and Constraints

- Pencarian emiten berdasarkan kode atau nama, serta filter sektor dan jenis.
- Tabel ringkasan yang bisa diurutkan, dan halaman detail per emiten.
- Halaman statis per emiten untuk pengindeksan mesin pencari.
- Data tidak mencakup harga saham. Menampilkannya memerlukan lisensi data dari IDX.
- Sebagian situs emiten tidak bisa dibaca otomatis, sehingga datanya ditandai belum tersedia.

## Brand Commitments

- Nama "Cek Saham" dan monogram "CS" tetap dipakai.
- Seluruh teks antarmuka dan konten dalam Bahasa Indonesia.
- Disclaimer "bukan saran investasi" dan tautan sumber wajib ditampilkan.
- Kontak koreksi info@ceksaham.live tetap ditampilkan.

## Evidence on Hand

- Data emiten dalam `data/emiten/*.json`, dengan tautan sumber dan tanggal akses untuk setiap entri.
- Laporan keuangan dari file IDX yang diunduh manual untuk beberapa emiten, dicatat di `data/manual/`.
- Tidak ada testimoni, studi kasus, atau angka pengguna. Jangan dibuat-buat.

## Product Principles

- Tampilkan sumber dan tanggal di setiap angka atau klaim.
- Jelaskan istilah keuangan dengan bahasa sederhana.
- Jangan terkesan memberi rekomendasi beli atau jual.
- Tandai dengan jujur data yang belum tersedia, jangan disembunyikan.

## Accessibility & Inclusion

Pengguna ponsel dengan layar kecil dan koneksi terbatas. Teks harus mudah dibaca dan tabel harus tetap bisa digulir di layar sempit.
