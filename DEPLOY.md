# Ubuntu VPS Deployment Guide

Simple setup for **Email Checker** using Nginx, Gunicorn, PostgreSQL, Redis, Celery, and Let's Encrypt HTTPS.

Assumes the project lives at `/var/www/email-checker` and runs as user `ubuntu`. Replace `yourdomain.com` with your real domain.

## 1. Install system packages

```bash
sudo apt update
sudo apt install -y python3-venv python3-pip postgresql postgresql-contrib \
    redis-server nginx certbot python3-certbot-nginx nodejs npm git
```

## 2. Create the PostgreSQL database

```bash
sudo -u postgres psql
```

```sql
CREATE DATABASE email_checker;
CREATE USER email_user WITH PASSWORD 'replace-with-strong-password';
ALTER ROLE email_user SET client_encoding TO 'utf8';
ALTER ROLE email_user SET default_transaction_isolation TO 'read committed';
ALTER ROLE email_user SET timezone TO 'UTC';
GRANT ALL PRIVILEGES ON DATABASE email_checker TO email_user;
\q
```

## 3. Set up the backend

```bash
cd /var/www/email-checker/backend
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt gunicorn
```

Create `/var/www/email-checker/backend/.env` from `.env.example`:

```bash
cp .env.example .env
nano .env
```

Update at minimum:
- `DJANGO_SECRET_KEY` (generate with `python -c "import secrets; print(secrets.token_urlsafe(50))"`)
- `DJANGO_DEBUG=False`
- `DJANGO_ALLOWED_HOSTS=yourdomain.com,www.yourdomain.com`
- `CORS_ALLOWED_ORIGINS=https://yourdomain.com,https://www.yourdomain.com`
- `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST=localhost`, `DB_PORT=5432`
- `SMTP_CHECK_ENABLED=False` (set `True` only if your VPS allows outbound port 25)

Run migrations and create a superuser:

```bash
python manage.py migrate
python manage.py collectstatic --noinput
python manage.py createsuperuser
```

*(Note: if `collectstatic` asks for `STATIC_ROOT`, add `STATIC_ROOT = BASE_DIR / 'staticfiles'` to `backend/config/settings.py`.)*

## 4. Build the React frontend

```bash
cd /var/www/email-checker/frontend
npm ci
VITE_API_URL=https://yourdomain.com/api npm run build
```

## 5. Start Gunicorn and Celery with systemd

```bash
sudo cp /var/www/email-checker/deploy/gunicorn.service /etc/systemd/system/
sudo cp /var/www/email-checker/deploy/celery.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now gunicorn celery
sudo systemctl status gunicorn celery
```

Ensure Redis and PostgreSQL are enabled:

```bash
sudo systemctl enable --now postgresql redis-server
```

## 6. Configure Nginx

```bash
sudo cp /var/www/email-checker/deploy/nginx.conf /etc/nginx/sites-available/email-checker
sudo nano /etc/nginx/sites-available/email-checker   # replace yourdomain.com
sudo ln -s /etc/nginx/sites-available/email-checker /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl reload nginx
```

## 7. Enable HTTPS with Let's Encrypt

```bash
sudo certbot --nginx -d yourdomain.com -d www.yourdomain.com
```

Certbot automatically configures HTTPS and sets up auto-renewal.

## 8. Daily cleanup of old lists (30+ days)

```bash
crontab -e
```

Add:

```cron
0 3 * * * cd /var/www/email-checker/backend && /var/www/email-checker/backend/venv/bin/python manage.py delete_old_lists >> /var/log/delete_old_lists.log 2>&1
```

## Useful commands

```bash
# View logs
sudo journalctl -u gunicorn -f
sudo journalctl -u celery -f

# Restart after deploying updates
sudo systemctl restart gunicorn celery
sudo systemctl reload nginx
```
