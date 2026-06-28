import os
from pathlib import Path
from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

router = APIRouter()
templates = Jinja2Templates(directory=Path(__file__).resolve().parents[2] / "frontend" / "templates")

@router.get('/',response_class=HTMLResponse)
async def home_page(request:Request):
    return templates.TemplateResponse('index.html',{"request":request})

@router.get('/about',response_class=HTMLResponse)
async def about_page(request:Request):
    return templates.TemplateResponse('about.html',{"request":request})

@router.get('/success',response_class=HTMLResponse)
async def success_page(request:Request):
    return templates.TemplateResponse('success.html',{"request":request})

@router.get('/summarize',response_class=HTMLResponse)
async def summarize_page(request:Request):
    return templates.TemplateResponse("summarize.html",{"request":request})

@router.get('/query',response_class=HTMLResponse)
async def query_page(request:Request):
    return templates.TemplateResponse("query.html",{"request":request})


