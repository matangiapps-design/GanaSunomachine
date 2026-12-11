import os, shutil, tempfile, zipfile, subprocess
from pathlib import Path
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from starlette.background import BackgroundTask

APP_DIR=Path(__file__).parent
MAX_BYTES=int(os.getenv("MAX_UPLOAD_MB","100"))*1024*1024
ALLOWED={".mp3",".wav",".m4a",".flac",".ogg",".aac"}
app=FastAPI(title="ManasXair Audio API",version="0.1.0")
origins=[x.strip() for x in os.getenv("CORS_ORIGINS","*").split(",") if x.strip()]
app.add_middleware(CORSMiddleware,allow_origins=origins,allow_credentials=False,allow_methods=["GET","POST"],allow_headers=["*"])

@app.get("/health")
def health():
    return {"ok":True,"service":"ManasXair Audio API","vocal_separation":"demucs"}

@app.post("/api/separate")
async def separate_audio(file: UploadFile=File(...)):
    suffix=Path(file.filename or "audio.wav").suffix.lower()
    if suffix not in ALLOWED:
        raise HTTPException(415,"Upload an MP3, WAV, M4A, FLAC, OGG or AAC file.")
    work=Path(tempfile.mkdtemp(prefix="manasxair-"))
    try:
        source=work/f"input{suffix}"
        size=0
        with source.open("wb") as out:
            while chunk:=await file.read(1024*1024):
                size+=len(chunk)
                if size>MAX_BYTES: raise HTTPException(413,f"Maximum upload size is {MAX_BYTES//(1024*1024)} MB.")
                out.write(chunk)
        output=work/"stems"
        cmd=["python","-m","demucs","--two-stems=vocals","-n","htdemucs","-o",str(output),str(source)]
        proc=subprocess.run(cmd,capture_output=True,text=True,timeout=3600)
        if proc.returncode:
            raise HTTPException(502,"Audio separation failed. Check backend logs and available memory.")
        candidates=list(output.rglob("vocals.wav"))
        if not candidates: raise HTTPException(502,"The separator did not return vocal stems.")
        stem_dir=candidates[0].parent
        archive=work/"manasxair-karaoke-stems.zip"
        with zipfile.ZipFile(archive,"w",zipfile.ZIP_DEFLATED) as z:
            for name in ("vocals.wav","no_vocals.wav"):
                p=stem_dir/name
                if p.exists(): z.write(p,arcname=name)
        return FileResponse(archive,media_type="application/zip",filename="manasxair-karaoke-stems.zip",background=BackgroundTask(shutil.rmtree,work,ignore_errors=True))
    except HTTPException:
        shutil.rmtree(work,ignore_errors=True); raise
    except subprocess.TimeoutExpired:
        shutil.rmtree(work,ignore_errors=True); raise HTTPException(504,"Audio processing timed out.")
    except Exception as exc:
        shutil.rmtree(work,ignore_errors=True); raise HTTPException(500,"Audio processing failed.") from exc
