FROM python:3.11-slim
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg libsndfile1 \
 && rm -rf /var/lib/apt/lists/*
# CPU-only PyTorch first, so pip skips the huge CUDA download
RUN pip install --no-cache-dir torch==2.6.0 torchaudio==2.6.0 \
    --index-url https://download.pytorch.org/whl/cpu
RUN pip install --no-cache-dir chatterbox-tts==0.1.7
WORKDIR /app
COPY app.py style.css ./
COPY assets assets
ENV HF_HOME=/models
EXPOSE 7860
CMD ["python", "app.py"]
