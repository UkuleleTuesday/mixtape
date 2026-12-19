FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg && apt-get clean
WORKDIR /app
COPY editor/requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY editor/ ./editor/
COPY scripts/mixtape scripts/covers.py ./scripts/
COPY site/fonts/ ./site/fonts/
COPY site/mixtape.css ./site/
COPY site/advent-2026/index.html site/advent-2026/theme.css ./site/advent-2026/
COPY site/advent-2026/assets/ ./site/advent-2026/assets/
USER 65534
CMD ["gunicorn","--bind=0.0.0.0:8080","--workers=1","--timeout=600","editor.app:app"]
