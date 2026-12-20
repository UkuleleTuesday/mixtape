FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg && apt-get clean
WORKDIR /app
COPY editor/requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY --chmod=u=rwX,go=rX . .
USER 65534
CMD ["gunicorn","--bind=0.0.0.0:8080","--workers=1","--timeout=600","editor.app:app"]
