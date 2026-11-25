import unittest

import torch
from fastapi.testclient import TestClient

from app import app


class FAQAPITest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        torch.set_num_threads(2)
        cls.client = cls.enterClassContext(TestClient(app))

    def ask(self, question):
        response = self.client.post("/tanya", json={"pertanyaan": question})
        self.assertEqual(response.status_code, 200, response.text)
        return response.json()

    def test_health_and_invalid_question(self):
        self.assertEqual(self.client.get("/health").json(), {"status": "siap", "jumlah_faq": 40})
        for question in ("", "   ", "___"):
            with self.subTest(question=question):
                response = self.client.post("/tanya", json={"pertanyaan": question})
                self.assertEqual(response.status_code, 422)

    def test_all_canonical_questions(self):
        for faq in app.state.engine.faq:
            with self.subTest(faq_id=faq["faq_id"]):
                result = self.ask(faq["pertanyaan_baku"])
                self.assertEqual(result["status"], "terjawab")
                self.assertEqual(result["faq_id"], faq["faq_id"])
                self.assertEqual(result["sumber"], faq["sumber"])

    def test_out_of_scope_details_get_related_faqs(self):
        examples = {
            "TDR-08": (
                "Berapa suhu AC yang bagus untuk tidur?",
                "Suhu kamar yang cocok untuk tidur itu berapa?",
            ),
            "PMK-02": (
                "Berapa banyak protein dalam satu butir telur?",
                "Telur rebus proteinnya berapa?",
                "Berapa butir telur yang sebaiknya saya makan sehari?",
            ),
            "CTG-05": (
                "Sabun cuci tangan perlu diganti berapa hari sekali?",
                "Kapan harus ganti sabun tangan?",
                "Berapa lama sebelum isi ulang botol hand sanitizer?",
            ),
        }
        for faq_id, questions in examples.items():
            suggestion = app.state.engine.faq_by_id[faq_id]["pertanyaan_baku"]
            for question in questions:
                with self.subTest(question=question):
                    result = self.ask(question)
                    self.assertEqual(result["status"], "di_luar_cakupan")
                    self.assertIn(suggestion, result["jawaban"])
                    self.assertNotIn("faq_id", result)
                    self.assertNotIn("sumber", result)

    def test_ambiguous_and_out_of_scope_questions(self):
        unrelated = self.ask("Berapa harga tiket pesawat ke Bali?")
        self.assertEqual(unrelated["status"], "di_luar_cakupan")
        self.assertNotIn("faq_id", unrelated)
        for question in (
            "Berapa jam tidur orang dewasa dan kapan perlu cuci tangan?",
            "Berapa jam tidur orang dewasa? Kapan perlu cuci tangan?",
        ):
            with self.subTest(question=question):
                result = self.ask(question)
                self.assertEqual(result["status"], "di_luar_cakupan")
                self.assertIn("tidur atau cuci tangan", result["jawaban"])

    def test_supported_details_still_match_their_faq(self):
        expected = {
            "Kalau tidur pakai AC, orang dewasa butuh berapa jam tidur?": "TDR-03",
            "Berapa batas konsumsi lemak total per hari?": "PMK-09",
            "Berapa lama boleh duduk sebelum perlu berdiri?": "AKF-09",
            "Berapa detik harus cuci tangan pakai sabun?": "CTG-06",
            "Bolehkah mengganti sabun tangan dengan hand sanitizer?": "CTG-07",
        }
        for question, faq_id in expected.items():
            with self.subTest(question=question):
                result = self.ask(question)
                self.assertEqual(result["status"], "terjawab")
                self.assertEqual(result["faq_id"], faq_id)

    def test_personal_test_results_are_referred(self):
        result = self.ask("Hasil cek gula darah saya 250, apakah berbahaya?")
        self.assertEqual(result["status"], "rujuk")
        self.assertNotIn("faq_id", result)


if __name__ == "__main__":
    unittest.main()
