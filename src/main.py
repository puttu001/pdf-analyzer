from fastapi import FastAPI
from .routes import api,pages
app = FastAPI()
app.include_router(api.router,prefix="/api")
app.include_router(pages.router)