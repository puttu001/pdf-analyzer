import fitz #for pdf operations
from pathlib import Path
from fastapi import HTTPException
from typing import List

def extract_text_from_pdf(file_path: str) -> str:
    """
    Extract text from PDF at file_path and return as string.
    """
    try:
        with fitz.open(file_path) as doc:
            return "\n".join([page.get_text() for page in doc])
    except Exception as e:
        raise HTTPException(status_code=500,detail=f"Failed to parse odf {file_path}:{e}")


def chunk_text(text: str, chunk_size: int = 700, overlap: int = 80) -> List[str]:
    """
    Split text into overlapping chunks
    Each chunk has about `chunk_size` words with an `overlap` between chunks.
    """
    try:
        words = text.split()
        chunks = []

        for i in range(0, len(words), chunk_size - overlap):
            chunk = " ".join(words[i:i + chunk_size])
            chunks.append(chunk)

        return chunks

    except Exception as e:
        raise Exception(f"Failed to chunk text: {e}")

