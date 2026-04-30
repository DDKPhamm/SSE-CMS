# Fix for psycopg2-binary Installation Issue

## Problem
`psycopg2-binary` fails to build on Windows because it can't find `pg_config`.

## Solution 1: Install psycopg2-binary separately (Easiest)

Try installing psycopg2-binary separately first, which may find a pre-built wheel:

```powershell
# Make sure you're in the backend directory with venv activated
pip install psycopg2-binary
```

If that works, then install the rest:
```powershell
pip install -r requirements.txt
```

## Solution 2: Use a specific version with wheels

If Solution 1 doesn't work, try installing a specific version that has pre-built wheels:

```powershell
pip install psycopg2-binary==2.9.7
pip install -r requirements.txt
```

## Solution 3: Install PostgreSQL development tools

If you need to build from source, you'll need PostgreSQL development libraries:

1. Download PostgreSQL from: https://www.postgresql.org/download/windows/
2. During installation, make sure to install "Command Line Tools"
3. Add PostgreSQL bin directory to PATH:
   - Usually: `C:\Program Files\PostgreSQL\15\bin` (or your version)
4. Restart terminal and try again

## Solution 4: Use SQLite for development (Quick workaround)

If you just want to test the application quickly, you can temporarily use SQLite:

1. In `cms_project/settings.py`, change the database configuration to:
```python
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
    }
}
```

**Note:** This won't work with django-tenants multi-tenancy, but you can test basic functionality.

## Recommended Approach

Try Solution 1 first. If that doesn't work, try Solution 2. Only use Solution 3 if you need full PostgreSQL features.

