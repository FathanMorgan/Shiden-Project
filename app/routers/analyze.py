"""POST /api/analyze: teks, link, IP, subdomain, teks tersandi, screenshot, atau .eml -> halaman hasil.

Urutan sesuai docs/ROADMAP.md bagian "Alur kerja". Notifikasi Telegram dikirim lewat BackgroundTasks
setelah halaman hasil terkirim, jadi pengguna tidak ikut menunggu.
"""

import asyncio
import logging
import os
from datetime import datetime

from fastapi import APIRouter, BackgroundTasks, File, Form, HTTPException, Request, UploadFile
from slowapi import Limiter
from slowapi.util import get_remote_address

from app.i18n import STRINGS, pick_lang
from app.routers.pages import templates
from app.services import ai_analyzer, brand_check, decoder, email_parser, notifier, reputation, subdomains
from app.services.extractor import extract
from app.services.redactor import redact, redact_deep
from app.services.scorer import score

log = logging.getLogger(__name__)
router = APIRouter()

# Jenis gambar dicek dari isi file, bukan dari Content-Type yang dikirim browser.
MAGIC = {b"\x89PNG\r\n\x1a\n": "image/png", b"\xff\xd8\xff": "image/jpeg"}


MAX_UPLOAD = 5 * 1024 * 1024


def _client_ip(request: Request) -> str:
    # Di Render (di belakang Cloudflare) IP asli ada di True-Client-IP, yang ditimpa edge Render jadi tidak bisa
    # dipalsukan. X-Forwarded-For tidak dipakai karena entri paling kirinya bisa diisi pengirim.
    return (os.getenv("RENDER") and request.headers.get("true-client-ip")) or get_remote_address(request)


limiter = Limiter(key_func=_client_ip)


def _image_type(data: bytes) -> str | None:
    return next((mime for sig, mime in MAGIC.items() if data.startswith(sig)), None)


async def _read(file: UploadFile) -> bytes:
    data = await file.read(MAX_UPLOAD + 1)
    if len(data) > MAX_UPLOAD:
        raise HTTPException(413, "File maksimal 5 MB")
    return data


@router.post("/api/analyze")
@limiter.limit("10/hour")
async def analyze(
    request: Request,
    background: BackgroundTasks,
    kind: str = Form("text"),
    text: str = Form(""),
    url: str = Form(""),
    ip: str = Form(""),
    domain: str = Form(""),
    encoded: str = Form(""),
    image: UploadFile | None = File(None),
    eml: UploadFile | None = File(None),
):
    lang = pick_lang(request.cookies.get("lang"))
    inp: dict = {"kind": kind}
    email = None

    if kind in ("text", "link", "ip", "decode"):
        content = {"text": text, "link": url, "ip": ip, "decode": encoded}[kind].strip()
        if not content:
            raise HTTPException(400, "Input kosong")
        if kind == "decode":
            dec = decoder.decode(content)
            if not dec["steps"]:
                raise HTTPException(400, STRINGS[lang]["decode_none"])
            # Sandi asli tidak disimpan: redaksi tidak bisa melihat data pribadi di dalamnya.
            content, inp["steps"] = dec["text"], dec["steps"]
        inp["text"] = content
        iocs = extract(content)
        if kind == "ip" and not iocs["ips"]:
            raise HTTPException(400, STRINGS[lang]["ip_none"])
        ai, rep = await asyncio.gather(ai_analyzer.analyze(redact(content), lang=lang), reputation.check_all(iocs))
    elif kind == "image":
        data = await _read(image) if image else b""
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
            email = email_parser.parse(await _read(eml))
        except Exception as e:  # charset aneh atau MIME rusak
            log.warning("Gagal parse .eml: %s", type(e).__name__)
            raise HTTPException(400, "File .eml tidak bisa dibaca") from e
        content = email.pop("text")  # isi email tidak ikut report.json, cukup metadata dan nama file
        iocs = extract(content)
        ai, rep = await asyncio.gather(ai_analyzer.analyze(redact(content), lang=lang), reputation.check_all(iocs))
    elif kind == "subdomain":
        target = subdomains.normalize(domain)
        if not target:
            raise HTTPException(400, STRINGS[lang]["subdomain_none"])
        inp["text"] = target
        iocs = {"urls": [], "domains": [target], "ips": []}
        # Tidak ada pesan untuk dinilai, jadi Gemini tidak dipanggil.
        ai, rep = {"skipped": True}, await reputation.check_subdomains(target)
    else:
        raise HTTPException(400, "Jenis input tidak dikenal")

    # Di tab Subdomain, brand dicek di seluruh daftar crt.sh plus host yang diketik
    # (domain karangan tidak ada di crt.sh, jadi login.bca.co.id.akun-aman.xyz harus dicek sendiri).
    if kind == "subdomain":
        impersonation = rep["crtsh"].get("flagged", [])
        impersonation = impersonation + [f for f in brand_check.impersonations([subdomains.host(domain)]) if f not in impersonation]
    else:
        impersonation = brand_check.impersonations(iocs["domains"])
    result = {
        "time": datetime.now().astimezone().isoformat(timespec="seconds"),
        "input": inp,
        "iocs": iocs,
        "reputation": rep,
        "ai": ai,
        "email": email,
        "impersonation": impersonation,
        **score(
            # Di tab IP, "memakai IP mentah" bukan sinyal: yang dicek memang IP.
            {**iocs, "ips": []} if kind == "ip" else iocs,
            rep,
            ai_risk=ai.get("risk_level"),
            attachments=[a["filename"] for a in (email or {}).get("attachments", [])],
            email_auth_failed=bool(email and email["auth_failed"]),
            impersonation=impersonation,
        ),
    }
    # Halaman hasil menampilkan data asli ke pemiliknya; Telegram hanya menerima versi yang sudah diredaksi.
    background.add_task(notifier.send, redact_deep(result))
    return templates.TemplateResponse(request, "result.html", {"lang": lang, "t": STRINGS[lang], "r": result})
