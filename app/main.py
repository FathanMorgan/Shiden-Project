from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.routers import analyze, pages

BASE_DIR = Path(__file__).parent

app = FastAPI(title="Shiden", description="Cek pesan, link, screenshot, dan email yang mencurigakan.")
app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")
app.include_router(pages.router)
app.include_router(analyze.router)
