"""Run behind an HTTPS-only reverse proxy on a private port."""
import os

os.environ["DJANGO_SETTINGS_MODULE"] = "adproject.production"

from waitress import serve
from adproject.wsgi import application

if __name__ == "__main__":
    serve(application, host=os.getenv("BIND_HOST", "127.0.0.1"),
          port=int(os.getenv("PORT", "8000")), url_scheme="https",
          max_request_body_size=1048576)
