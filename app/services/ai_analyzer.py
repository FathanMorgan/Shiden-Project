"""Analisis pola penipuan dengan Gemini (teks dan screenshot), output divalidasi jadi AIResult.

Pesan pengguna dibungkus sebagai data di antara <pesan>...</pesan>, dan prompt melarang AI
mengikuti perintah di dalamnya. Link tidak pernah dibuka; Gemini hanya membaca teks dan gambar.
"""

import logging
import re
from pathlib import Path

import httpx
from google import genai
from google.genai import errors, types
from pydantic import ValidationError

from app.config import settings
from app.schemas import AIResult
from app.services.extractor import extract

log = logging.getLogger(__name__)

PROMPT = (Path(__file__).parent.parent / "prompts" / "scam_analysis.txt").read_text(encoding="utf-8")
LANGS = {"id": "bahasa Indonesia sehari-hari", "en": "simple everyday English"}


def _wrap(text: str) -> str:
    # Buang tag pembungkus dari input, supaya isi pesan tidak bisa "keluar" dari blok data.
    return "<pesan>\n" + re.sub(r"<\s*/?\s*pesan\s*>", "", text, flags=re.I) + "\n</pesan>"


def _unavailable(reason: str) -> dict:
    # Sesuai ROADMAP: kalau AI gagal, anggap risiko sedang dan tampilkan bahwa analisis AI tidak tersedia.
    return {"risk_level": "sedang", "error": reason}


async def analyze(
    text: str = "",
    image: bytes | None = None,
    mime_type: str = "image/png",
    lang: str = "id",
    client: genai.Client | None = None,
) -> dict:
    """Kembalikan AIResult sebagai dict, atau {"risk_level": "sedang", "error": ...}. Tidak pernah raise."""
    key = settings.gemini_api_key.get_secret_value()
    if not key and client is None:
        return _unavailable("GEMINI_API_KEY belum diisi")

    contents: list = [_wrap(text)]
    if image is not None:
        contents.append(types.Part.from_bytes(data=image, mime_type=mime_type))
    config = types.GenerateContentConfig(
        system_instruction=PROMPT + f"\nTulis scam_type, reasons, dan advice dalam {LANGS.get(lang, LANGS['id'])}.",
        response_mime_type="application/json",
        response_schema=AIResult,
        temperature=0,
    )
    try:
        # Gemini kadang membalas 5xx sesaat; SDK mengulang sampai 3 kali dengan jeda bertambah.
        retry = types.HttpRetryOptions(attempts=3)
        client = client or genai.Client(api_key=key, http_options=types.HttpOptions(timeout=30_000, retry_options=retry))
        r = await client.aio.models.generate_content(model=settings.gemini_model, contents=contents, config=config)
        return AIResult.model_validate_json(r.text or "").model_dump()
    except ValidationError:
        log.warning("Output Gemini tidak sesuai skema AIResult")
        return _unavailable("Output AI tidak sesuai skema")
    except (errors.APIError, httpx.HTTPError) as e:
        # Jangan log isi pesan pengguna atau detail request.
        log.warning("Gemini gagal: %s %s", type(e).__name__, getattr(e, "code", ""))
        return _unavailable("Gemini tidak bisa dihubungi")


def iocs_from(ai: dict) -> dict[str, list[str]]:
    """URL yang dibaca AI (misalnya dari screenshot) jadi IOC untuk reputation.check_all()."""
    return extract("\n".join(ai.get("urls_found", [])))


if __name__ == "__main__":
    # Uji manual dengan API asli:
    #   python -m app.services.ai_analyzer "pesan"
    #   python -m app.services.ai_analyzer --image screenshot.png
    import asyncio
    import json
    import sys

    args = sys.argv[1:]
    if args[:1] == ["--image"]:
        path = Path(args[1])
        mime = "image/jpeg" if path.suffix.lower() in (".jpg", ".jpeg") else "image/png"
        res = asyncio.run(analyze(image=path.read_bytes(), mime_type=mime))
    else:
        res = asyncio.run(analyze(" ".join(args)))
    print(json.dumps(res, indent=2, ensure_ascii=False))
