FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY app.py /app/app.py
RUN pip install --no-cache-dir fastapi uvicorn[standard] yt-dlp python-multipart
ENV PORT=10000
EXPOSE 10000
CMD ["python","app.py"]
