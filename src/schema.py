from pydantic import BaseModel, Field
from typing import Optional, Annotated,Literal

class QueryRequest(BaseModel):
    file_name:Annotated[str,Field(...)]
    question:Annotated[str,Field(...)]

class SummarizeRequest(BaseModel):
    file_name:Annotated[str,Field(...)]
    summary_type: Optional[Literal["short", "bullet_points", "detailed"]] = "short"

class EmbeddingRequest(BaseModel):
    file_name: Annotated[str,Field(..., description="Name of the uploaded PDF")]
    chunk_size: Optional[int] = Field(500, description="Number of words per chunk")
    overlap: Optional[int] = Field(50, description="Overlap between consecutive chunks")
