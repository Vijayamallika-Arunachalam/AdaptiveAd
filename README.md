# AdaptiveAd

Use Python 3.13 in a virtual environment. From the repository root run
`python -m pip install -r requirements.txt`.

## Local use

Run `python adproject/manage.py migrate` then `python adproject/manage.py runserver`.
Open http://127.0.0.1:8000/ or run `python tkinter_app.py` separately.
Local settings allow anonymous access. Keep the development server on loopback.
Run tests from adproject with `python manage.py test predictor`.

## Production web app

Use a single process behind a trusted HTTPS reverse proxy. Forward the original
Host header and redirect HTTP at the proxy. The server assumes HTTPS for every
request. Keep its port private. Staff login is required for all dashboard and API
requests. The desktop client is local only.

Set these environment variables in your host's configuration before running commands.

- DJANGO_SETTINGS_MODULE=adproject.production
- DJANGO_SECRET_KEY set to a persistent random secret generated once with
  `python -c "import secrets; print(secrets.token_urlsafe(64))"`
- DJANGO_ALLOWED_HOSTS set to comma-separated public hostnames without schemes
- AD_DATA_DIR set to an absolute writable persistent directory outside the web root
- PORT defaults to 8000. BIND_HOST defaults to 127.0.0.1. Use 0.0.0.0 only on an isolated private network.

Run from the extracted package root after installing dependencies.

```
python adproject/manage.py migrate --noinput
python adproject/manage.py collectstatic --noinput
python adproject/manage.py check --deploy
python adproject/manage.py createsuperuser
python adproject/serve.py
```

Create the administrator once. Use the last command as the service start command.
Verify / redirects to login and /static/predictor/style.css loads over HTTPS.
HSTS applies to the current host only. Review subdomains and preload eligibility
before expanding it. SMTP delivery requires separate provider configuration.

The package starts with no user data. Back up the SQLite database and CSV in
AD_DATA_DIR. History includes age and behavior. Restrict directory access.
The model trains on synthetic data. Feedback updates are in memory and reset
on restart even though the history and CSV persist.

The previous implementation is preserved in legacy/ with separate dependencies and migrations. Use a new database for the current app.
