FROM python:3.12-slim
WORKDIR /app
COPY server/requirements.txt /app/server/requirements.txt
RUN pip install --no-cache-dir -r server/requirements.txt && useradd -u 10001 -m tally && mkdir -p /data && chown tally /data
COPY server /app/server
COPY web /app/web
USER tally
ENV TALLY_DB=/data/tallymint.sqlite3
EXPOSE 8000
CMD ["sh","-c","python server/app.py init && gunicorn --bind 0.0.0.0:8000 --workers 2 --threads 2 --timeout 120 server.app:application"]
