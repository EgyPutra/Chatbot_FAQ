import os
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel, Field

from engine import FAQEngine, normalize_text

ROOT = Path(__file__).resolve().parent


def load_engine() -> FAQEngine:
    model_path = Path(os.environ.get("FAQ_MODEL_DIR", ROOT / "model_indobert_faq")).expanduser()
    required = ("modules.json", "model.safetensors")
    if not all((model_path / name).is_file() for name in required):
        raise RuntimeError(
            f"Model hasil Colab belum ditemukan di {model_path}. "
            "Arahkan FAQ_MODEL_DIR ke folder model_indobert_faq yang sudah diekstrak."
        )
    from sentence_transformers import SentenceTransformer

    model = SentenceTransformer(str(model_path), device="cpu", local_files_only=True)
    return FAQEngine(ROOT / "bank_faq.json", model)


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.engine = load_engine()
    yield


app = FastAPI(title="Chatbot FAQ Pola Hidup Sehat", lifespan=lifespan)


class Pertanyaan(BaseModel):
    pertanyaan: str = Field(
        min_length=1,
        max_length=1000,
        examples=["Berapa maks garam buat dewasa sehari?"],
    )


class Sumber(BaseModel):
    id: str
    judul: str
    url: str


class Jawaban(BaseModel):
    status: Literal["terjawab", "di_luar_cakupan", "rujuk"]
    jawaban: str
    skor: float
    faq_id: str | None = None
    topik: str | None = None
    intent: str | None = None
    pertanyaan_baku: str | None = None
    sumber: list[Sumber] | None = None


@app.get("/health")
def health(request: Request) -> dict:
    return {"status": "siap", "jumlah_faq": len(request.app.state.engine.faq)}


@app.post("/tanya", response_model=Jawaban, response_model_exclude_none=True)
def tanya(payload: Pertanyaan, request: Request) -> dict:
    if not normalize_text(payload.pertanyaan):
        raise HTTPException(status_code=422, detail="Pertanyaan harus memuat teks.")
    return request.app.state.engine.answer(payload.pertanyaan)
