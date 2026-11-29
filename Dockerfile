# שימוש בתמונת בסיס רשמית של פייתון
FROM python:3.11-slim

# הגדרת תיקיית העבודה בתוך הקונטיינר
WORKDIR /app

# התקנת כלים חיצוניים נדרשים: Tesseract, חבילת שפה עברית ו-Poppler לצורך עיבוד PDF
RUN apt-get update && apt-get install -y \
    tesseract-ocr \
    tesseract-ocr-heb \
    poppler-utils \
    && rm -rf /var/lib/apt/lists/*

# העתקת קובץ הדרישות והתקנת ספריות הפייתון
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# העתקת שאר קבצי הפרויקט
COPY . .