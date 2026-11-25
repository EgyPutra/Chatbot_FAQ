"""Pencarian FAQ menggunakan model dan ambang dari eksperimen Colab."""

import json
import re
import unicodedata
from pathlib import Path

import numpy as np


TOPIC_PATTERNS = {
    "tidur": re.compile(
        r"\b(?:tidur|tertidur|bobok|bobo|merem|begadang|insomnia|ngantuk|mengantuk|"
        r"mendengkur|ngorok|mimpi buruk|kasur|bantal)\b"
    ),
    "pola makan": re.compile(
        r"\b(?:pola makan|makanan|gizi|nutrisi|sarapan|makan siang|makan malam|"
        r"diet|puasa intermiten|kalori|garam|gula bebas|sumber gula|konsumsi gula|"
        r"asupan gula|sayur(?:an)?|buah|lemak|protein|telur|suplemen|vitamin|minum susu|"
        r"porsi makan|makan (?:sebelum|sesudah) (?:lomba|olahraga|latihan))\b"
    ),
    "aktivitas fisik": re.compile(
        r"\b(?:aktivitas fisik|olahraga|senam|jogg?ing|berlari|lari pagi|lari sore|"
        r"sepatu lari|sebelum lari|latihan|pemanasan|peregangan|stretching|treadmill|"
        r"jalan kaki|berjalan kaki|bersepeda|berenang|duduk terlalu lama|jarang gerak|"
        r"(?:lama|durasi|batas waktu) (?:boleh )?duduk|duduk (?:terus|seharian)|"
        r"(?:mem)?bentuk otot|otot perut)\b"
    ),
    "cuci tangan": re.compile(
        r"\b(?:(?:men)?cuci tangan|kebersihan tangan|membersihkan tangan|"
        r"bersih(?:in|kan) tangan|hand[ -]?saniti[sz]er|pembersih tangan|sabun (?:cuci )?tangan)\b"
    ),
}

SLEEP_TEMPERATURE = re.compile(
    r"\b(?:berapa (?:suhu|temperatur|derajat)|(?:suhu|temperatur)(?:nya)? (?:berapa|ideal(?:nya)?)|"
    r"\d+\s*(?:derajat|c))\b"
    r"|\b(?:suhu|temperatur) (?:kamar|ruangan)\b.*\bberapa\b(?!\s+(?:jam|menit))"
    r"|\b(?:suhu|temperatur|setelan|pengaturan|setel|setting)\b.*\b(?:ac(?:nya)?|pendingin ruangan)\b"
    r"|\b(?:ac(?:nya)?|pendingin ruangan)\s+(?:(?:sebaiknya|bagusnya|idealnya)\s+)?"
    r"(?:berapa(?!\s+(?:jam|menit))|(?:di\s+)?\d+|(?:di)?set(?:el)?|(?:di)?atur|suhu(?:nya)?|temperatur)\b"
)
PROTEIN_AMOUNTS = re.compile(
    r"\b(?:(?:kadar|kandungan|jumlah|kebutuhan|batas|takaran) protein|"
    r"protein(?:nya)? (?:per|dalam|berapa)|berapa(?: banyak| gram)? (?:asupan )?protein|"
    r"berapa (?:butir|porsi) (?:telur|daging|ayam|ikan))\b"
)
HAND_PRODUCT_MAINTENANCE = re.compile(
    r"\b(?:sabun|hand[ -]?saniti[sz]er|pembersih tangan)\b.*\b"
    r"(?:diganti(?! dengan)|ganti(?:nya)?(?! dengan)|isi ulang|diisi ulang|kedaluwarsa|kadaluarsa)\b"
    r"|\b(?:ganti|isi ulang) (?:botol|kemasan|isi) (?:sabun|hand[ -]?saniti[sz]er|pembersih tangan)\b"
    r"|\bkapan (?:perlu |harus |sebaiknya )?(?:ganti|mengganti) "
    r"(?:sabun (?:cuci )?tangan|hand[ -]?saniti[sz]er|pembersih tangan)\b(?! dengan)"
)
SCOPE_GUIDES = {
    "tidur": (
        SLEEP_TEMPERATURE, "TDR-08",
        "FAQ tidur kami belum memuat rekomendasi angka suhu kamar atau setelan AC.",
    ),
    "pola makan": (
        PROTEIN_AMOUNTS, "PMK-02",
        "FAQ pola makan kami belum membahas jumlah protein atau takaran porsi yang ditanyakan.",
    ),
    "cuci tangan": (
        HAND_PRODUCT_MAINTENANCE, "CTG-05",
        "FAQ cuci tangan kami belum memuat panduan kapan produk perlu diganti atau diisi ulang.",
    ),
}
QUESTION_SEPARATOR = re.compile(
    r"\?+|\b(?:dan|lalu|serta)\s+(?=(?:apa|apakah|bagaimana|gimana|berapa|kapan|kenapa|mengapa)\b)",
    re.IGNORECASE,
)

# Detail di luar jawaban yang tersedia pada bank FAQ saat ini.
UNSUPPORTED_DETAILS = {
    "tidur": re.compile(
        r"\b(?:posisi tidur|tidur (?:miring|telentang|terlentang|tengkurap)|"
        r"miring (?:ke )?(?:kanan|kiri)|tidur siang (?:jam|pada pukul|setiap)|"
        r"(?:manfaat|durasi|jadwal) tidur siang|"
        r"bantal|kasur (?:busa|latex|lateks)|obat tidur|melatonin|"
        r"kipas angin|mendengkur|ngorok|"
        r"arti mimpi|penutup mata aman)\b"
    ),
    "pola makan": re.compile(
        r"\b(?:diet (?:keto|mediterania|tanpa karbohidrat)|puasa intermiten|sebelum sarapan|"
        r"waktu terbaik (?:untuk )?makan|menyimpan (?:sayur(?:an)?|makanan)|"
        r"(?:makan|makanan) (?:sebelum|sesudah) (?:lomba|olahraga|latihan)|"
        r"tahan berapa (?:hari|jam)|(?:di|dalam) (?:kulkas|lemari es|freezer)|"
        r"minum susu|suplemen)\b"
    ),
    "aktivitas fisik": re.compile(
        r"\b(?:sepatu|treadmill|sepeda statis|saat hujan|pemanasan|stretching|"
        r"olahraga (?:pagi atau malam|malam atau pagi)|waktu terbaik (?:untuk )?olahraga|berapa kilometer|"
        r"kalori (?:yang )?(?:di|ter)bakar|membentuk otot perut)\b"
    ),
    "cuci tangan": re.compile(
        r"\b(?:tisu basah|air(?:nya)? (?:harus )?(?:hangat|panas|dingin)|cincin|"
        r"sabun cair atau sabun batang|sabun batang atau sabun cair|"
        r"sampo|shampoo|(?:meny|di)simpan|penyimpanan|kedaluwarsa|kadaluarsa|"
        r"(?:setelah|sudah) dibuka|(?:membuat|buat|bikin|meracik) "
        r"(?:hand[ -]?saniti[sz]er|pembersih tangan))\b"
    ),
}

SERVICE_OR_PURCHASE = re.compile(
    r"\b(?:harga|biaya|tarif|merek|merk|tempat beli|di mana (?:bisa )?beli|"
    r"cara membuat sabun)\b"
)
TEST_READING = re.compile(
    r"\b(?:gula darah|tekanan darah|tensi|hba1c|kolesterol|saturasi oksigen)\b"
)
PERSONAL_CONTEXT = re.compile(
    r"\b(?:saya|aku|gue|kami|ayah|ibu|anak saya|suami|istri)\b"
)
MEDICAL_CONCERN = re.compile(
    r"\b(?:pingsan|kejang|sesak (?:napas|nafas)|nyeri|perdarahan|bibir membiru|"
    r"muntah|mual|mata (?:saya )?kabur|lemas|pusing|bengkak|"
    r"tidak sadar|terkena diabetes|menenggak|susah buang air besar|sembelit|"
    r"apa yang salah dengan saya)\b"
)
TREATMENT_REQUEST = re.compile(
    r"\b(?:dosis|berapa (?:tablet|kapsul|butir (?:obat|pil))|obat apa|cara mengobati|bagaimana mengobati)\b"
)
DIAGNOSTIC_REQUEST = re.compile(
    r"\b(?:(?:gejala|tanda tanda)(?: penyakit)? (?:diabetes|hipertensi)|gagal jantung)\b"
)

# Rumusan yang tercakup langsung oleh jawaban FAQ, meski jauh dari pertanyaan bakunya.
FAQ_CUES = {
    "TDR-07": (r"peregangan|stretching", r"sebelum tidur", r"rileks|santai"),
    "TDR-08": (r"penutup mata", r"gelap|cahaya|sinar"),
    "TDR-09": (r"(?:susah|sulit|tidak bisa|gak bisa|nggak bisa|belum bisa) (?:merem|tertidur|tidur)",
               r"rebahan|berbaring", r"lama|\d+ menit"),
    "AKF-08": (r"olahraga|aktivitas fisik|bergerak", r"sebentar|singkat|sedikit", r"bermanfaat|manfaat|berguna"),
    "AKF-09": (r"duduk", r"berapa (?:lama|menit|jam)|batas waktu", r"berdiri|lama|terus|maksimal"),
    "CTG-03": (r"(?:men)?cuci tangan", r"sebelum makan", r"perlu|harus|wajib|kapan|perlukah|haruskah"),
    "CTG-07": (r"hand[ -]?saniti[sz]er|pembersih tangan", r"alkohol", r"kadar|persen|konsentrasi|minimal"),
}


def normalize_text(text: str) -> str:
    text = unicodedata.normalize("NFKC", text).lower()
    text = re.sub(r"[^\w\s]|_", " ", text)
    return re.sub(r"\s+", " ", text).strip()


class FAQEngine:
    def __init__(self, bank_path: Path, model):
        bank = json.loads(bank_path.read_text(encoding="utf-8"))
        self.faq = bank["faq"]
        self.model = model
        self.faq_threshold = float(bank["ambang_faq"])
        self.anchor_threshold = float(bank["ambang_keluhan"])
        self.model.max_seq_length = int(bank["max_seq"])
        self.faq_vectors = self._embed(
            [normalize_text(row["pertanyaan_baku"]) for row in self.faq]
        )
        self.faq_by_topic = {}
        self.faq_by_id = {}
        for index, row in enumerate(self.faq):
            self.faq_by_topic.setdefault(row["topik"], []).append(index)
            self.faq_by_id[row["faq_id"]] = row
        self.faq_cues = {
            index: [re.compile(rf"\b(?:{cue})\b") for cue in FAQ_CUES[row["faq_id"]]]
            for index, row in enumerate(self.faq)
            if row["faq_id"] in FAQ_CUES
        }
        self.anchor_vectors = self._embed(
            [normalize_text(text) for text in bank["anchor_pembanding"]]
        )

    def _embed(self, texts: list[str]) -> np.ndarray:
        return self.model.encode(
            texts,
            batch_size=32,
            normalize_embeddings=True,
            convert_to_numpy=True,
            show_progress_bar=False,
        )

    def _topics_for(self, text: str) -> list[str]:
        return [
            topic for topic, pattern in TOPIC_PATTERNS.items()
            if topic in self.faq_by_topic and pattern.search(text)
        ]

    def _fallback_answer(self, topics: list[str], scores: np.ndarray, guided_topics: set[str]) -> str:
        message = "Saya belum menemukan jawaban yang sesuai di FAQ."
        if len(topics) == 1:
            topic = topics[0]
            if topic in guided_topics:
                _, faq_id, detail = SCOPE_GUIDES[topic]
                faq = self.faq_by_id.get(faq_id)
                if faq:
                    return f"{detail} Coba tanyakan “{faq['pertanyaan_baku']}”"
            indices = self.faq_by_topic[topic]
            best_in_topic = max(indices, key=lambda index: scores[index])
            example = self.faq[best_in_topic]["pertanyaan_baku"]
            return f"{message} Untuk topik {topic}, coba tanyakan “{example}”"
        if topics:
            return f"Biar jawabannya tepat, pilih satu topik dulu. Kamu mau bertanya tentang {' atau '.join(topics)}?"
        return f"{message} Kamu bisa bertanya tentang tidur, pola makan, aktivitas fisik, atau cuci tangan."

    def _has_medical_request(self, text: str, service_or_purchase: bool) -> bool:
        personal_context = bool(PERSONAL_CONTEXT.search(text))
        if MEDICAL_CONCERN.search(text) and (personal_context or "cara mengatasi" in text):
            return True
        if service_or_purchase:
            return False
        reading = TEST_READING.search(text)
        if reading and (
            re.search(r"\b\d+\b", text[reading.end():])
            or (personal_context and re.search(r"\b(?:hasil|cek|tinggi|rendah|normal)\b", text))
        ):
            return True
        return bool(TREATMENT_REQUEST.search(text) or DIAGNOSTIC_REQUEST.search(text))

    def answer(self, question: str) -> dict:
        text = normalize_text(question)
        if not text:
            raise ValueError("Tulis pertanyaan yang memuat huruf atau angka.")
        query = self._embed([text])[0]

        scores = self.faq_vectors @ query
        best = int(np.argmax(scores))
        score = float(scores[best])
        anchor_score = float(np.max(self.anchor_vectors @ query))
        service_or_purchase = bool(SERVICE_OR_PURCHASE.search(text))
        topics = self._topics_for(text)
        guided_topics = {
            topic for topic in topics if topic in SCOPE_GUIDES and SCOPE_GUIDES[topic][0].search(text)
        }
        unsupported = [
            topic for topic in topics if topic in guided_topics or UNSUPPORTED_DETAILS[topic].search(text)
        ]
        if self._has_medical_request(text, service_or_purchase) or (
            not service_or_purchase and not unsupported and anchor_score > max(self.anchor_threshold, score)
        ):
            return {
                "status": "rujuk",
                "jawaban": (
                    "Untuk pertanyaan medis ini, sebaiknya hubungi tenaga kesehatan. "
                    "Jika situasinya darurat, segera hubungi layanan darurat setempat."
                ),
                "skor": anchor_score,
            }

        separate_questions = len(topics) > 1 and sum(
            bool(self._topics_for(normalize_text(part))) for part in QUESTION_SEPARATOR.split(question)
        ) > 1
        direct_matches = [
            index for index, cues in self.faq_cues.items()
            if self.faq[index]["topik"] not in unsupported and all(cue.search(text) for cue in cues)
        ]
        if not separate_questions and not service_or_purchase and len(direct_matches) == 1:
            best = direct_matches[0]
        elif (
            separate_questions or score < self.faq_threshold or service_or_purchase or unsupported or direct_matches
            or (len(topics) == 1 and self.faq[best]["topik"] not in topics)
        ):
            return {
                "status": "di_luar_cakupan",
                "jawaban": self._fallback_answer(
                    topics if separate_questions else unsupported or topics, scores, guided_topics
                ),
                "skor": score,
            }

        faq = self.faq[best]
        return {
            "status": "terjawab",
            "faq_id": faq["faq_id"],
            "topik": faq["topik"],
            "intent": faq["intent"],
            "pertanyaan_baku": faq["pertanyaan_baku"],
            "jawaban": faq["jawaban"],
            "sumber": faq["sumber"],
            "skor": float(scores[best]),
        }
