# Backend Setup Guide

## Prerequisites

- Python 3.11 or higher
- PostgreSQL 15 or higher
- pip (Python package manager)

## Step 1: Create Virtual Environment

```bash
cd backend
python -m venv venv

# On Windows:
venv\Scripts\activate

# On macOS/Linux:
source venv/bin/activate
```

## Step 2: Install Dependencies

```bash
pip install -r requirements.txt
```

## Step 3: Set Up PostgreSQL Database

1. Create a PostgreSQL database:
```sql
CREATE DATABASE cms_poc;
```

2. Create a `.env` file in the `backend` directory:
```env
SECRET_KEY=your-secret-key-here-change-this
DEBUG=True
DB_NAME=cms_poc
DB_USER=postgres
DB_PASSWORD=your-postgres-password
DB_HOST=localhost
DB_PORT=5432
```

## Step 4: Run Migrations

```bash
# First, create the public schema migrations
python manage.py migrate_schemas --shared

# Then, create tenant app migrations
python manage.py makemigrations
python manage.py migrate_schemas
```

## Step 5: Create Superuser

```bash
python manage.py createsuperuser
```

## Step 6: Create Sample Organizations

You can create organizations via Django admin or using the management command (to be created).

## Step 7: Run Development Server

```bash
python manage.py runserver
```

The API will be available at `http://localhost:8000`

## Testing Multi-Tenant Setup

To test that multi-tenancy is working:

1. Create two organizations via admin
2. Each organization will have its own schema
3. Data created in one organization's schema will not be visible in another

## Troubleshooting

### Database Connection Issues
- Ensure PostgreSQL is running
- Check database credentials in `.env`
- Verify database exists

### Migration Issues
- Make sure you've run `migrate_schemas --shared` first
- Check that `django-tenants` is properly installed

### Import Errors
- Ensure virtual environment is activated
- Reinstall requirements: `pip install -r requirements.txt`

