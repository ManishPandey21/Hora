FROM python:3.12-slim

WORKDIR /app

# System deps: gcc for pyswisseph; Pango/Cairo/GDK-Pixbuf for WeasyPrint PDF;
# Noto fonts so Hindi, Telugu, Tamil and Kannada PDFs render (no missing glyphs)
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libpango-1.0-0 libpangocairo-1.0-0 libcairo2 libgdk-pixbuf-2.0-0 \
    libffi-dev fonts-dejavu-core fonts-noto-core \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app

EXPOSE 8000
ENV CORS_ORIGINS=http://localhost:3000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
