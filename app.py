import os, shutil, subprocess, uuid
from pathlib import Path
from fastapi import FastAPI, Form
from fastapi.responses import HTMLResponse, FileResponse, JSONResponse
import yt_dlp

app = FastAPI(title="TikTok Video Tools")
BASE = Path("/tmp/tiktok_tools")
BASE.mkdir(parents=True, exist_ok=True)

HTML = '''
<!doctype html><html lang="ar" dir="rtl"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>TikTok Video Tools</title>
<style>
body{font-family:Arial;background:#111;color:#fff;max-width:720px;margin:auto;padding:22px}
.card{background:#1b1b1b;border-radius:18px;padding:20px;margin:14px 0}
input,button{width:100%;box-sizing:border-box;padding:14px;border-radius:12px;border:1px solid #444;margin-top:10px;font-size:16px}
input{background:#0d0d0d;color:#fff}button{background:#22c55e;color:#000;font-weight:700;border:0}
.small{color:#aaa;font-size:14px;line-height:1.6}
</style></head><body>
<h1>🎬 TikTok Video Tools</h1>
<div class="card"><h2>تحميل فيديو أو حساب</h2>
<form action="/download" method="post">
<input name="url" placeholder="ضع رابط فيديو أو حساب TikTok" required>
<input name="max_videos" type="number" min="1" max="30" value="10">
<button>بدء التحميل</button></form>
<p class="small">نسخة تجريبية. استخدم المحتوى المسموح لك بتنزيله.</p></div>
<div class="card"><h2>دمج الملفات</h2>
<form action="/merge" method="post">
<input name="job_id" placeholder="ضع Job ID الناتج من التحميل" required>
<button>دمج الفيديوهات</button></form></div>
</body></html>
'''

@app.get("/", response_class=HTMLResponse)
def home():
    return HTML

@app.post("/download")
def download(url: str = Form(...), max_videos: int = Form(10)):
    job = uuid.uuid4().hex[:12]
    out = BASE / job
    out.mkdir(parents=True, exist_ok=True)
    max_videos = max(1, min(max_videos, 30))
    opts = {
        "outtmpl": str(out / "%(playlist_index)03d_%(id)s.%(ext)s"),
        "format": "bv*+ba/b",
        "merge_output_format": "mp4",
        "noplaylist": False,
        "playlistend": max_videos,
        "quiet": True,
        "no_warnings": True
    }
    try:
        with yt_dlp.YoutubeDL(opts) as ydl:
            ydl.download([url])
        files = sorted(p for p in out.iterdir() if p.is_file() and p.suffix.lower() in {".mp4",".mkv",".webm",".mov"})
        return {"ok": True, "job_id": job, "files": len(files), "message": f"تم تحميل {len(files)} ملف"}
    except Exception as e:
        shutil.rmtree(out, ignore_errors=True)
        return JSONResponse({"ok": False, "error": str(e)}, status_code=400)

@app.post("/merge")
def merge(job_id: str = Form(...)):
    folder = BASE / job_id
    if not folder.exists():
        return JSONResponse({"ok": False, "error": "Job ID غير موجود"}, status_code=404)
    files = sorted(p for p in folder.iterdir() if p.suffix.lower() in {".mp4",".mkv",".webm",".mov"})
    if not files:
        return JSONResponse({"ok": False, "error": "لا توجد فيديوهات"}, status_code=400)
    listing = folder / "concat.txt"
    with listing.open("w", encoding="utf-8") as f:
        for p in files:
            f.write("file '" + str(p).replace("\\","/").replace("'","'\\''") + "'\n")
    output = folder / "merged.mp4"
    result = subprocess.run(["ffmpeg","-y","-f","concat","-safe","0","-i",str(listing),"-c","copy",str(output)], capture_output=True, text=True)
    if result.returncode != 0:
        return JSONResponse({"ok": False, "error": result.stderr[-2000:]}, status_code=400)
    return FileResponse(output, filename="merged.mp4", media_type="video/mp4")

@app.get("/health")
def health():
    return {"status": "ok"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=int(os.environ.get("PORT","10000")))
