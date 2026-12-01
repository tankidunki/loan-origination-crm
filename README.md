# Loan Origination CRM

A Django-based CRM for managing customer loan applications, channel partners, lender records, disbursements, and bank analytics.

## Features

- Customer and loan application management
- Loan pipeline status and next-follow-up tracking
- Channel partner and commission management
- Sanction and multi-tranche disbursement records
- Search, date filtering, CSV import, and CSV export
- Bank and lender analytics
- Authentication-protected operational views

## Technology

- Python 3.14+
- Django 6.1
- SQLite for local development
- Bootstrap-based server-rendered templates

## Local setup

```powershell
cd loan-origination-crm
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
copy .env.example .env
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Open `http://127.0.0.1:8000/` and sign in.

## Environment variables

| Variable | Description | Default |
| --- | --- | --- |
| `DJANGO_SECRET_KEY` | Secret used for cryptographic signing | Development-only fallback |
| `DJANGO_DEBUG` | Enables Django debug mode | `True` |

For production, set a strong secret and disable debug mode:

```powershell
$env:DJANGO_SECRET_KEY = "<long-random-secret>"
$env:DJANGO_DEBUG = "False"
```

## Tests

```powershell
python manage.py test
python manage.py check
```

## Demo data

The project includes a seed command for local demonstration data:

```powershell
python manage.py seed_loan_data
python manage.py seed_loan_data --reset
```

## Security

- Do not commit `.env` files or production secrets.
- Do not commit `db.sqlite3`; use migrations and seed commands for reproducible setup.
- Configure HTTPS, a restrictive `ALLOWED_HOSTS` value, and production database settings before deployment.
