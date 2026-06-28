import chromadb
from sentence_transformers import SentenceTransformer
from src.utils.config import settings

chroma_client = chromadb.PersistentClient(path=str(settings.VECTORS_DIR))

embedding_model_name = "sentence-transformers/all-mpnet-base-v2"
embedder = SentenceTransformer(embedding_model_name)


collection = chroma_client.get_or_create_collection(name="pdf_chunks_mpnet_v2")

def get_embedding(text: str) -> list[float]:
    """Generate 768-dimensional embedding for a given text."""
    return embedder.encode(text).tolist()
