from fastapi import FastAPI

from app.api import document

app = FastAPI()

app.include_router(document.router, prefix="/api")
