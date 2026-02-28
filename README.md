# SOC2 Tracker Backend

Django REST Framework backend for the SOC2 Compliance Tracker application.

## Setup

1. Create a virtual environment:
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Copy the environment file and configure:
```bash
cp .env.example .env
# Edit .env with your database settings
```

4. Create the PostgreSQL database:
```bash
createdb soc2tracker
# Or via psql: CREATE DATABASE soc2tracker;
```

5. Run migrations:
```bash
python manage.py migrate
```

5. Create a superuser (optional):
```bash
python manage.py createsuperuser
```

6. Load initial integration data:
```bash
python manage.py loaddata integrations
```

7. Run the development server:
```bash
python manage.py runserver
```

## API Documentation

Once running, visit:
- Swagger UI: http://localhost:8000/api/docs/
- ReDoc: http://localhost:8000/api/redoc/

## API Endpoints

### Authentication
- `POST /api/v1/auth/register/` - Register new user
- `POST /api/v1/auth/login/` - Login
- `POST /api/v1/auth/refresh/` - Refresh JWT token

### Intake
- `POST /api/v1/intake/` - Submit intake form
- `GET /api/v1/intake/` - Get intake data

### Integrations
- `GET /api/v1/integrations/` - List all integrations
- `GET /api/v1/integrations/{id}/` - Get integration details
- `POST /api/v1/integrations/{id}/connect/` - Connect integration
- `DELETE /api/v1/integrations/{id}/disconnect/` - Disconnect integration
- `POST /api/v1/integrations/{id}/sync/` - Trigger sync
- `GET /api/v1/integrations/{id}/sync-status/` - Get sync status
- `GET /api/v1/integrations/{id}/checks/` - Get integration checks

### Compliance Checks
- `GET /api/v1/checks/` - List all checks
- `POST /api/v1/checks/{id}/run/` - Run a check
- `POST /api/v1/checks/{id}/acknowledge/` - Acknowledge a check

### Webhooks
- `GET /api/v1/integrations/oauth/callback/{id}/` - OAuth callback
- `POST /api/v1/webhooks/{id}/` - Receive webhooks
