from pathlib import Path
import os
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parents[1]
load_dotenv(BASE_DIR / ".env")
class settings(): 
    DATA_DIR = BASE_DIR / "data"
    UPLOADS_DIR = DATA_DIR / "uploads"
    VECTORS_DIR = DATA_DIR / "vectors"
    CONTEXT_DIR = DATA_DIR / "context"
    # AZURE_STORAGE_CONNECTION_STRING: str
    # AZURE_STORAGE_CONTAINER_NAME: str
    # OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
    GOOGLE_API_KEY= os.getenv("GOOGLE_API_KEY")


# Ensure directories exist
settings = settings()
for d in (settings.UPLOADS_DIR, settings.VECTORS_DIR, settings.CONTEXT_DIR):
    d.mkdir(parents=True, exist_ok=True)
