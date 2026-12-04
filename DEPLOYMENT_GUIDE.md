# Deployment Guide

## Native verified local deployment

From the repository root:

```bash
python -m pip install -e .[dev]
cd apps/web-next && npm ci && npm run build && cd ../..
LAWGUARD_SECRET_KEY="$(python -c 'import secrets; print(secrets.token_urlsafe(48))')" \
  uvicorn services.api.app:app --host 127.0.0.1 --port 3001
```

In a second terminal:

```bash
cd apps/web-next
HOSTNAME=127.0.0.1 PORT=3000 LAWGUARD_API_INTERNAL_URL=http://127.0.0.1:3001 npm start
```

Open `http://127.0.0.1:3000`. For first local use, POST `/api/v3/auth/bootstrap` while `LAWGUARD_ALLOW_BOOTSTRAP=1`; disable it immediately afterwards. API documentation is at `/api/docs` on port 3001.

## Compose deployment

Copy `.env.example` to `.env`, generate independent random secrets, and set bootstrap to `1` only for first-user provisioning:

```bash
docker compose build
docker compose up -d
docker compose ps
curl --fail http://127.0.0.1:3000/
```

Compose provides PostgreSQL 16, the API and the web app, persistent database/upload volumes and health checks. It does not publish datasets or deploy externally.

Backup: `infrastructure/backup.sh ./backups`. Restore to a stopped/maintenance application with `infrastructure/restore.sh BACKUP.dump`. Test restoration before relying on backups. Protect dumps as sensitive case data and apply the authorised retention schedule.

## Verification status

Native API/web startup and Chromium journeys passed. The backend image built. Full Compose run is not verified on this host because rootless Docker VFS exhausted the limited disk while creating a writable copy of the 852 MB image. This is an environment constraint, not a successful deployment claim.

Production requires a privacy-approved target, TLS termination, managed secrets, central rate limiting, log retention, encrypted storage, backup monitoring, malware scanning, database migration orchestration and an authorised administrator/reviewer provisioning process.
