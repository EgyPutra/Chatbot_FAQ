# Chatbot FAQ Pola Hidup Sehat

API FastAPI untuk mencari jawaban dalam 40 FAQ berbahasa Indonesia tentang tidur, pola makan, aktivitas fisik, dan cuci tangan. Pencarian memakai IndoBERT yang di-fine-tune di Google Colab. Jawaban yang cocok menyertakan tautan sumber dari bank FAQ.

## Unduh dan jalankan

Unduh API dan bobot model pada [API_Chatbot_FAQ.zip dari GitHub Releases](https://github.com/EgyPutra/Chatbot_FAQ/releases/latest/download/API_Chatbot_FAQ.zip), lalu ekstrak. ZIP memuat kode, bank FAQ, dan model yang sudah dilatih. Buka Terminal di folder hasil ekstrak yang berisi `app.py` dan folder `model_indobert_faq`.

Perintah berikut merupakan cara untuk memakai Python 3.13. Versi ini sudah diuji di Mac Apple Silicon.

### macOS

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m uvicorn app:app --host 127.0.0.1 --port 8002
```

### Windows PowerShell

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn app:app --host 127.0.0.1 --port 8002
```

Saat muncul `Uvicorn running`, buka [Swagger UI](http://127.0.0.1:8002/docs). Biarkan jendela Terminal tetap terbuka saat mencoba API. Untuk menghentikan server, tekan `Ctrl+C`.

Jika bekerja dari clone Git, salin folder `model_indobert_faq` dari ZIP release ke samping `app.py`. API juga menerima lokasi model lewat variabel lingkungan `FAQ_MODEL_DIR`.

## Coba di Swagger

- Pada **GET /health**, pilih **Try it out**, lalu **Execute**. Respons memuat `"status": "siap"` dan `"jumlah_faq": 40`.
- Pada **POST /tanya**, pilih **Try it out**, masukkan JSON di bawah, lalu pilih **Execute**.

```json
{"pertanyaan": "Berapa batas konsumsi garam per hari?"}
```

| Contoh pertanyaan | Respons yang diharapkan |
| --- | --- |
| Berapa batas konsumsi garam per hari? | `terjawab` dengan FAQ `PMK-07` dan sumber. |
| Berapa suhu AC yang bagus untuk tidur? | `di_luar_cakupan` dengan saran FAQ tentang kondisi kamar tidur. |
| Berapa banyak protein dalam satu butir telur? | `di_luar_cakupan` dengan saran FAQ tentang pola makan sehat. |
| Sabun cuci tangan perlu diganti berapa hari sekali? | `di_luar_cakupan` dengan saran FAQ tentang cara cuci tangan. |
| Berapa jam tidur orang dewasa dan kapan perlu cuci tangan? | `di_luar_cakupan` dengan permintaan memilih satu topik. |
| Hasil cek gula darah saya 250, apakah berbahaya? | `rujuk` ke tenaga kesehatan. |

Kode HTTP `200` berarti API berhasil memproses permintaan. Lihat kolom `status` dan isi `jawaban` untuk mengetahui hasil pencarian.

## Cara API memilih respons

1. API mencari FAQ yang paling mirip dan membandingkan pertanyaan dengan contoh keluhan dari eksperimen Colab. Hasil pemeriksaan pribadi dan permintaan medis tertentu dapat langsung menghasilkan status `rujuk`.
2. Untuk pertanyaan umum, API memeriksa apakah detail yang diminta tercakup oleh bank FAQ. Jika hanya topiknya yang cocok, API mengembalikan `di_luar_cakupan` dan menyarankan pertanyaan yang tersedia bila topiknya bisa dikenali.
3. Jika pertanyaan cocok dengan FAQ, API mengembalikan `terjawab`, ID FAQ, jawaban, dan sumber.

Nilai `skor` menyatakan kemiripan teks. Keputusan akhir juga memakai aturan cakupan dan padanan pertanyaan, sehingga skor tinggi sendiri belum cukup untuk menentukan status.

## Uji otomatis

Jalankan setelah memasang dependensi dan menyiapkan folder model. Pengujian mencakup 40 pertanyaan baku, pertanyaan yang detailnya di luar cakupan, permintaan medis, dan input kosong.

Di Mac:

```sh
.venv/bin/python -m pip install "httpx>=0.27,<1"
.venv/bin/python -m unittest -v test_api
```

Di Windows, gunakan `.\.venv\Scripts\python.exe` untuk kedua perintah.

## Sumber model

Model ini merupakan hasil fine-tuning dari [IndoBERT Base P1](https://huggingface.co/indobenchmark/indobert-base-p1). Lihat [atribusi dan lisensi model dasar](LICENSE-IndoBERT.txt). Sumber setiap jawaban FAQ tercantum di `bank_faq.json` dan di respons API untuk pertanyaan yang terjawab.
