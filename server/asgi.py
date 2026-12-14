"""Opt-in FastAPI migration boundary. Not the production entry point yet.

Use existing locked WSGI transactions for every unported route. Do not duplicate
authentication, CSRF, ledger, receipt, entitlement or privacy rules here.
"""
from a2wsgi import WSGIMiddleware
from fastapi import FastAPI
from fastapi.responses import JSONResponse

try:
    from . import app as legacy
except ImportError:
    import app as legacy


def create_asgi(wsgi_application=None):
    api = FastAPI(
        title="Tallymint API (migration)",
        docs_url=None, redoc_url=None, openapi_url=None,
        redirect_slashes=False,
    )

    def public_json(content, status=200):
        return JSONResponse(content, status_code=status, headers={
            "Cache-Control": "no-store",
            "X-Content-Type-Options": "nosniff",
            "Referrer-Policy": "no-referrer",
        })

    @api.get("/api/health")
    def health():
        status, body = legacy.health_status()
        return public_json(body, status)

    @api.get("/api/signup/options")
    def signup_options():
        return public_json(legacy.signup_options())

    # Preserve all existing paths and method/origin checks, including web
    # assets, cookies and the raw Stripe webhook request. Register last.
    api.mount("/", WSGIMiddleware(wsgi_application or legacy.application))
    return api


application = create_asgi()
