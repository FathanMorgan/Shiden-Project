from pathlib import Path

from fastapi import APIRouter, Request
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates

from app.i18n import STRINGS, pick_lang

APP_DIR = Path(__file__).parent.parent
# static/icons ikut dimuat supaya SVG Pixelarticons bisa di-include inline (warna ikut currentColor).
templates = Jinja2Templates(directory=[APP_DIR / "templates", APP_DIR / "static" / "icons"])
router = APIRouter()


@router.get("/", include_in_schema=False)
def index(request: Request, lang: str | None = None):
    # ?lang= dari pilihan bahasa di layar pembuka: simpan di cookie, lalu kembali ke URL bersih.
    if lang is not None:
        response = RedirectResponse("/", status_code=303)
        response.set_cookie("lang", pick_lang(lang), max_age=365 * 24 * 3600, samesite="lax")
        return response
    lang = pick_lang(request.cookies.get("lang"))
    return templates.TemplateResponse(request, "index.html", {"lang": lang, "t": STRINGS[lang]})
