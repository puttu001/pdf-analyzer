from fastapi import APIRouter, UploadFile, File, HTTPException
from fastapi.responses import JSONResponse
from src.utils.helpers import save_file
from src.services.pdf_reader import extract_text_from_pdf, chunk_text
from src.services.vector_store import collection, get_embedding
from src.utils.config import settings
from src.schema import QueryRequest,SummarizeRequest,EmbeddingRequest
import aiofiles
from pathlib import Path




# from openai import OpenAI
# client = OpenAI(api_key=settings.GOOGLE_API_KEY)

import google.generativeai as genai
genai.configure(api_key=settings.GOOGLE_API_KEY) 
model = genai.GenerativeModel("gemini-2.5-flash")
conversation_history = {}

router = APIRouter()

@router.get('/')
def home():
    return {'status':'Running fine✅'} 


@router.post('/upload')
async def upload_pdf(file: UploadFile = File(...)):
    try:
        file_path = await save_file(file)   
        text = extract_text_from_pdf(str(file_path))

        text_path = Path(file_path).with_suffix(".txt")
        with open(text_path,"w", encoding="utf-8") as f:
            f.write(text)
        chunks = chunk_text(text,chunk_size=500,overlap=50) 
        
        return {
            'file_path':str(file_path),
            "text_path": str(text_path),
            "characters_extracted": len(text),
            "num_chunks": len(chunks),  
            'message':f'Uploaded successfully.'}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"File upload error: {e}")

@router.post('/query')
async def query_pdf(req:QueryRequest):
    try:
        text_path = Path(settings.UPLOADS_DIR)/Path(req.file_name).with_suffix(".txt")
        if not text_path.exists():
            raise HTTPException(status_code=404, detail="File not found")
        
        async with aiofiles.open(text_path, "r", encoding="utf-8") as f:
            context =await f.read()

        # prompt = f"Answer the following question based on the PDF content:\n\nContext:\n{context}\n\nQuestion: {req.question}"
        # response = client.chat.completions.create(
        #     model="google/gemini-2.5-flash:free",
        #     messages=[{"role": "user", "content": prompt}]
        # )
        # answer = response.choices[0].message.content.strip()

        prompt = f"Answer the following question based on the PDF content:\n\nContext:\n{context}\n\nQuestion: {req.question}"
        model = genai.GenerativeModel("gemini-2.5-flash") 
        response = model.generate_content(prompt)
        answer = response.text.strip()


        return JSONResponse(status_code=200, content={"file_name":req.file_name,"Question":req.question, "answer":answer})

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Query Failed {e}")


@router.post('/summarize')
async def summarize_pdf(req:SummarizeRequest):
    try:
        text_path = Path(settings.UPLOADS_DIR)/Path(req.file_name).with_suffix(".txt")
        if not text_path.exists():
            raise HTTPException(status_code=404, detail="File not found")
        async with aiofiles.open(text_path,"r",encoding="utf-8") as f:
            context =await f.read()

        context = context[:10000]
        
        prompt = f"""You are an assistant that summarizes PDFs.
                    The user wants a {req.summary_type} summary.
                    Summarize the following text:{context}"""
        
        # response = client.chat.completions.create(
        #     model="gpt-4o-mini",
        #     messages=[{"role": "user", "content": prompt}]
        # )

        model = genai.GenerativeModel("gemini-2.5-flash")  
        response = model.generate_content(prompt)
        summary = response.text.strip()

        # summary = response.choices[0].message.content.strip()
        return JSONResponse(status_code=200,content={"file_name":req.file_name,"Summary":summary})

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Summarization failed: {e}")
    

@router.post('/embed_pdf')
async def embed_pdf(req:EmbeddingRequest):
    """
    Create embeddings for chunked text of the given file and store them in ChromaDB.
    """

    try:
        text_path = Path(settings.UPLOADS_DIR)/Path(req.file_name).with_suffix(".txt")
        if not text_path.exists():
            raise HTTPException(status_code=404, detail="File not found")
        async with aiofiles.open(text_path,"r",encoding="utf-8") as f:
            text =await f.read()
        chunks = chunk_text(text,chunk_size=500,overlap=50)

        for i, chunk in enumerate(chunks):
            embedding = get_embedding(chunk)
            collection.add(
                ids=[f"{req.file_name}_chunk_{i}"],
                embeddings=[embedding],
                documents=[chunk],
                metadatas=[{"file_name": req.file_name, "chunk_index": i}]
            )

        return {"message": f"Indexed {len(chunks)} chunks for {req.file_name}."}

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Embedding error: {e}")

@router.post('/query_rag')
async def query_rag(req:QueryRequest):
    """
    Retrieve most relevant chunks from Chroma and query Gemini with conversation memory.
    """

    try:
        history = conversation_history.get(req.file_name, [])
        q_emb = get_embedding(req.question)
        results = collection.query(
            query_embeddings=[q_emb],
            n_results=5
        )
        if not results["documents"]:
            raise HTTPException(status_code=404, detail="No context found for this file.")
        context_chunks = results["documents"][0]
        context_text = "\n".join(context_chunks)

        chat_history_text = "\n".join([
            f"User: {msg['message']}" if msg['role'] == 'user' else f"Assistant: {msg['message']}"
            for msg in history[-5:]  # include only last 5 exchanges for context
        ])

        prompt = f"""
        You are an intelligent assistant. Use the provided PDF context and conversation history to answer.
        If the provided context and conversation history doesn't provide any valid answer, Use general knowledge 
        to answer but mention it clearly, that is from general knowledge not from the provided context.

        --- Conversation so far ---
        {chat_history_text}

        --- Document context ---
        {context_text}

        --- User's new question ---
        {req.question}
        """


        #<---------------------------to include general knowledge too------------------------------>
        # prompt = f"""
        # You are an intelligent assistant. Use the provided document context to answer the user's question accurately.
        # If the context doesn't mention something, you may use your general knowledge to give a helpful answer,
        # but mention clearly that it is from your general knowledge.

        # Context:
        # {context_text}

        # Question:
        # {req.question}
        # """

        response = model.generate_content(prompt)
        answer = response.text.strip()

        history.append({"role": "user", "message": req.question})
        history.append({"role": "assistant", "message": answer})
        conversation_history[req.file_name] = history[-10:]  # keeping last 10 turns only

        return JSONResponse(
            status_code=200,
            content={
                "file_name": req.file_name,
                "question": req.question,
                "answer": answer,
                "context_used": len(context_chunks)
            }
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"RAG Query Failed: {e}")


