import uuid
from pathlib import Path
from fastapi import UploadFile
from src.utils.config import settings
import aiofiles
import google.generativeai as genai


async def unique_filename(original_name: str) -> str:
    """Generate a unique filename preserving extension."""
    ext = Path(original_name).suffix
    return f"{uuid.uuid4().hex}{ext}"

async def save_file(file:UploadFile)->Path:
    file_name = await unique_filename(file.filename)
    file_path = settings.UPLOADS_DIR/file_name
    async with aiofiles.open(file_path,'wb') as f:
        while chunk := await file.read(1024 * 1024):
            await f.write(chunk)
        
    return file_path

async def load_file(file_path:Path):
    if not file_path.exists():
        return FileNotFoundError(f"File not found:{file_path}")
    with open(file_path,'rb') as f:
        return f.read()



    


