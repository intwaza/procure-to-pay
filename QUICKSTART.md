# Quick Start Guide

Get the Procure-to-Pay system up and running in 5 minutes!

## Prerequisites

- Docker and Docker Compose installed
- Git (optional)

## Steps

### 1. Clone or Navigate to Project

```bash
cd procure-to-pay
```

### 2. Create Environment File

Create a `.env` file in the root directory:

```bash
# Copy this content to .env file
SECRET_KEY=your-secret-key-change-this-in-production
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1

DB_NAME=procure_to_pay
DB_USER=postgres
DB_PASSWORD=postgres
DB_HOST=db
DB_PORT=5432

# Optional: For advanced document processing
OPENAI_API_KEY=your-openai-api-key-here
```

Or copy from `.env.example`:
```bash
cp .env.example .env
# Then edit .env with your values
```

### 3. Start with Docker

```bash
docker-compose up --build
```

This will:
- Build Docker images
- Start PostgreSQL database
- Start Django backend
- Start React frontend

### 4. Create Database Tables

In a new terminal:

```bash
docker-compose exec web python manage.py migrate
```

### 5. Create Sample Users

```bash
docker-compose exec web python manage.py create_sample_users
```

This creates:
- `staff1` / `staff123` (Staff role)
- `approver1` / `approver123` (Approver Level 1)
- `approver2` / `approver123` (Approver Level 2)
- `finance1` / `finance123` (Finance role)

### 6. Access the Application

- **Frontend**: http://localhost:3000
- **Backend API**: http://localhost:8000
- **Admin Panel**: http://localhost:8000/admin

### 7. Create Admin User (Optional)

```bash
docker-compose exec web python manage.py createsuperuser
```

## Testing the Workflow

1. **Login as Staff** (`staff1` / `staff123`)
   - Create a new purchase request
   - Upload a proforma invoice (optional)

2. **Login as Approver Level 1** (`approver1` / `approver123`)
   - View pending requests
   - Approve the request

3. **Login as Approver Level 2** (`approver2` / `approver123`)
   - View pending requests
   - Approve the request (PO will be auto-generated)

4. **Login as Staff** again
   - View approved request
   - Submit receipt for validation

5. **Login as Finance** (`finance1` / `finance123`)
   - View all requests
   - Access all details

## Common Commands

```bash
# View logs
docker-compose logs -f

# Stop containers
docker-compose down

# Restart containers
docker-compose restart

# Access Django shell
docker-compose exec web python manage.py shell

# Run migrations
docker-compose exec web python manage.py migrate

# Create superuser
docker-compose exec web python manage.py createsuperuser
```

## Troubleshooting

**Port already in use?**
- Change ports in `docker-compose.yml`

**Database connection error?**
- Wait a few seconds for database to start
- Check database is running: `docker-compose ps`

**Frontend not loading?**
- Check frontend container is running
- Verify API URL in frontend config

**Static files 404?**
- Run: `docker-compose exec web python manage.py collectstatic`

## Next Steps

- Read [README.md](README.md) for detailed documentation
- Check [API_DOCUMENTATION.md](API_DOCUMENTATION.md) for API details

## Need Help?

- Check logs: `docker-compose logs -f web`
- Review error messages in browser console
- Verify environment variables are set correctly

