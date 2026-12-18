"""POST /api/analyze: teks, link, screenshot, atau .eml -> halaman hasil.

Urutan sesuai docs/ROADMAP.md bagian "Alur kerja". Notifikasi Telegram dikirim lewat BackgroundTasks
setelah halaman hasil terkirim, jadi pengguna tidak ikut menunggu.
"""

import asyncio
import logging
from datetime import datetime

from fastapi import APIRouter, BackgroundTasks, File, Form, HTTPException, Request, UploadFile

from app.i18n import STRINGS, pick_lang
from app.routers.pages import templates
from app.services import ai_analyzer, email_parser, notifier, reputation
from app.services.extractor import extract
from app.services.scorer import score

log = logging.getLogger(__name__)
router = APIRouter()

# Jenis gambar dicek dari isi file, bukan dari Content-Type yang dikirim browser.
MAGIC = {b"\x89PNG\r\n\x1a\n": "image/png", b"\xff\xd8\xff": "image/jpeg"}


def _image_type(data: bytes) -> str | None:
    return next((mime for sig, mime in MAGIC.items() if data.startswith(sig)), None)


@router.post("/api/analyze")
async def analyze(
    request: Request,
    background: BackgroundTasks,
    kind: str = Form("text"),
    text: str = Form(""),
    url: str = Form(""),
    image: UploadFile | None = File(None),
    eml: UploadFile | None = File(None),
):
    lang = pick_lang(request.cookies.get("lang"))
    inp: dict = {"kind": kind}
    email = None

    if kind in ("text", "link"):
        content = (text if kind == "text" else url).strip()
        if not content:
            raise HTTPException(400, "Input kosong")
        inp["text"] = content
        iocs = extract(content)
        ai, rep = await asyncio.gather(ai_analyzer.analyze(content, lang=lang), reputation.check_all(iocs))
    elif kind == "image":
        data = await image.read() if image else b""
        mime = _image_type(data)
        if not mime:
            raise HTTPException(400, "Screenshot harus PNG atau JPG")
        inp["filename"] = image.filename
        # Screenshot: AI jalan dulu, karena URL-nya baru diketahui setelah gambar dibaca Gemini.
        ai = await ai_analyzer.analyze(image=data, mime_type=mime, lang=lang)
        iocs = ai_analyzer.iocs_from(ai)
        rep = await reputation.check_all(iocs)
    elif kind == "eml":
        if not eml or not eml.filename:
            raise HTTPException(400, "File .eml belum dipilih")
        inp["filename"] = eml.filename
        try:
            email = email_parser.parse(await eml.read())
        except Exception as e:  # charset aneh atau MIME rusak
            log.warning("Gagal parse .eml: %s", type(e).__name__)
            raise HTTPException(400, "File .eml tidak bisa dibaca") from e
        content = email.pop("text")  # isi email tidak ikut report.json, cukup metadata dan nama file
        iocs = extract(content)
        ai, rep = await asyncio.gather(ai_analyzer.analyze(content, lang=lang), reputation.check_all(iocs))
    else:
        raise HTTPException(400, "Jenis input tidak dikenal")

    result = {
        "time": datetime.now().astimezone().isoformat(timespec="seconds"),
        "input": inp,
        "iocs": iocs,
        "reputation": rep,
        "ai": ai,
        "email": email,
        **score(
            iocs,
            rep,
            ai_risk=ai.get("risk_level"),
            attachments=[a["filename"] for a in (email or {}).get("attachments", [])],
            email_auth_failed=bool(email and email["auth_failed"]),
        ),
    }
    background.add_task(notifier.send, result)
    return templates.TemplateResponse(request, "result.html", {"lang": lang, "t": STRINGS[lang], "r": result})
