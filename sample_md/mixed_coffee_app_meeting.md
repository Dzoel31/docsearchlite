# Catatan Rapat Proyek Kopi Digital (Meeting Notes)

Hari ini tim kecil kami membahas aplikasi pemesanan kopi untuk kedai lokal. Tujuannya sederhana: customer bisa memesan lewat smartphone, lalu mengambil minuman tanpa antre. Kami sepakat bahwa fitur utama versi pertama adalah menu digital, keranjang pesanan, dan notifikasi ketika pesanan sudah ready.

Untuk bagian backend, kami memilih REST API dengan database relasional. Setiap order punya status: received, brewing, ready, dan completed. Tim backend akan membuat endpoint untuk membuat pesanan, melihat riwayat, dan membatalkan pesanan selama belum diproses barista. Validasi input harus ketat, misalnya jumlah item tidak boleh nol dan harga tidak boleh negatif.

Dari sisi desain, tampilan harus simple dan mudah dipakai oleh semua usia. Warna utama mengikuti identitas kedai, yaitu cokelat dan krem. Desainer akan menyiapkan prototype di akhir minggu ini, lalu kami lakukan user testing dengan sepuluh pengunjung kedai. Feedback dari pengunjung akan menjadi dasar prioritas fitur berikutnya.

Soal pembayaran, kami masih membandingkan beberapa payment gateway. Kriteria utamanya adalah biaya transaksi, kemudahan integrasi, dan dukungan untuk dompet digital serta transfer bank. Keputusan final akan diambil setelah tim mencoba sandbox masing-masing penyedia.

Risiko yang dicatat: koneksi internet di kedai kadang tidak stabil, sehingga aplikasi perlu menyimpan pesanan sementara dan mengirim ulang saat koneksi kembali. Selain itu, tim perlu memastikan data pelanggan disimpan secara aman dan hanya seperlunya.

Action items minggu ini: finalisasi skema database, menulis dokumentasi API, menyiapkan prototype, dan menjadwalkan sesi user testing. Rapat berikutnya dilakukan hari Jumat pukul sepuluh pagi, dan setiap anggota diminta membawa update progress masing-masing.
