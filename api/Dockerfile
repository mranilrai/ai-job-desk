FROM python:3.14-slim
WORKDIR /srv
ENV PYTHONUNBUFFERED=1
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY alembic.ini .
COPY migrations migrations
COPY app app
RUN useradd --system jobdesk
USER jobdesk
EXPOSE 8000
# Run "alembic upgrade head" with this same image before each release.
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
