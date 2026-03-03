from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi import Request

from .models import ParseUrlRequest, ParseTextRequest, Song
from .parsers import parse_song_from_url, parse_text_to_song

app = FastAPI(title="Capo Offset", version="1.0.0")

# Static + templates
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")


@app.get("/", response_class=HTMLResponse)
def index(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})


@app.post("/api/parse/url", response_model=Song)
async def api_parse_url(payload: ParseUrlRequest):
    try:
        return await parse_song_from_url(payload.url)
    except ValueError as e:
        # validation errors (e.g. blocked/private hosts)
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch/parse: {e}")


@app.post("/api/parse/text", response_model=Song)
def api_parse_text(payload: ParseTextRequest):
    try:
        return parse_text_to_song(payload.text, source_url=payload.sourceUrl)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to parse text: {e}")
