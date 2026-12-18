FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY server/requirements.txt /app/server/requirements.txt
RUN pip install --no-cache-dir -r /app/server/requirements.txt && useradd --system --uid 10001 tally && mkdir -p /db && chown tally:tally /db
COPY server /app/server
COPY web /app/web
COPY core.js ui.js page.html public.json issuer.html build_frontend.py /app/
RUN chmod -R a+rX /app/server /app/web \
    && chmod a+r /app/core.js /app/ui.js /app/page.html /app/public.json /app/issuer.html /app/build_frontend.py \
    && python build_frontend.py && python -m compileall -q server && chown tally:tally /db
USER tally
ENV TALLY_DB=/db/tallymint.sqlite3 TALLY_DATA=/db
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --retries=3 CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/api/health',timeout=3)"
CMD ["sh","-c","python server/app.py init && exec gunicorn --bind 0.0.0.0:8000 --workers 2 --threads 2 --timeout 120 --access-logfile - --access-logformat 'status=%(s)s duration_us=%(D)s' server.app:application"]
