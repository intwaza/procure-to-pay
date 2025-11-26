# Procure-to-Pay System

A comprehensive Django-based procurement management system with multi-level approval workflow, document processing, and React frontend.

## Features

- **Multi-level Approval Workflow**: Two-level approval system with role-based access control
- **Document Processing**: Automatic extraction from proforma invoices, PO generation, and receipt validation
- **Role-based Access**: Staff, Approver Level 1, Approver Level 2, and Finance roles
- **RESTful API**: Complete Django REST Framework API with JWT authentication
- **Modern Frontend**: React-based UI with role-specific dashboards
- **Docker Support**: Fully containerized with docker-compose
- **File Upload**: Support for proforma invoices, purchase orders, and receipts

## Tech Stack

### Backend
- Django 4.2.7
- Django REST Framework
- PostgreSQL
- JWT Authentication
- Document processing (pdfplumber, PyPDF2, OpenAI)

### Frontend
- React 18
- React Router
- Axios
- Vite

## Project Structure

```
procure-to-pay/
├── procure_to_pay/      # Main Django project
├── users/               # User management app
├── requests/            # Purchase request app
├── documents/           # Document processing service
├── frontend/            # React frontend
├── Dockerfile
├── docker-compose.yml
└── requirements.txt
```

## Setup Instructions

### Prerequisites

- Docker and Docker Compose
- Or Python 3.11+, Node.js 18+, PostgreSQL

### Option 1: Docker (Recommended)

1. Clone the repository:
```bash
git clone <repository-url>
cd procure-to-pay
```

2. Create `.env` file:
```bash
cp .env.example .env
# Edit .env with your settings
```

3. Build and run with Docker:
```bash
docker-compose up --build
```

4. Create superuser (in another terminal):
```bash
docker-compose exec web python manage.py createsuperuser
```

5. Access the application:
   - Frontend: http://localhost:3000
   - Backend API: http://localhost:8000
   - Admin Panel: http://localhost:8000/admin

### Option 2: Local Development

#### Backend Setup

1. Create virtual environment:
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Setup PostgreSQL database:
```bash
# Create database
createdb procure_to_pay
```

4. Configure environment:
```bash
cp .env.example .env
# Edit .env with your database credentials
```

5. Run migrations:
```bash
python manage.py migrate
```

6. Create superuser:
```bash
python manage.py createsuperuser
```

7. Run development server:
```bash
python manage.py runserver
```

#### Frontend Setup

1. Navigate to frontend directory:
```bash
cd frontend
```

2. Install dependencies:
```bash
npm install
```

3. Start development server:
```bash
npm run dev
```

## API Documentation

### Authentication

All API endpoints require JWT authentication except registration and login.

#### Register User
```
POST /api/auth/register/
Body: {
  "username": "string",
  "email": "string",
  "password": "string",
  "password2": "string",
  "role": "staff|approver_level_1|approver_level_2|finance"
}
```

#### Login
```
POST /api/auth/login/
Body: {
  "username": "string",
  "password": "string"
}
Response: {
  "access": "jwt_token",
  "refresh": "refresh_token"
}
```

### Purchase Requests

#### Create Request
```
POST /api/requests/
Headers: Authorization: Bearer <token>
Body (multipart/form-data):
  - title: string
  - description: string
  - amount: decimal
  - proforma: file (optional)
  - items: JSON array (optional)
```

#### List Requests
```
GET /api/requests/
Headers: Authorization: Bearer <token>
Query params: ?status=pending&search=keyword
```

#### Get Request Details
```
GET /api/requests/{id}/
Headers: Authorization: Bearer <token>
```

#### Update Request
```
PUT /api/requests/{id}/
Headers: Authorization: Bearer <token>
Body: (same as create, only if status is pending)
```

#### Approve Request
```
PATCH /api/requests/{id}/approve/
Headers: Authorization: Bearer <token>
Body: {
  "comments": "string (optional)"
}
```

#### Reject Request
```
PATCH /api/requests/{id}/reject/
Headers: Authorization: Bearer <token>
Body: {
  "reason": "string (required)",
  "comments": "string (optional)"
}
```

#### Submit Receipt
```
POST /api/requests/{id}/submit_receipt/
Headers: Authorization: Bearer <token>
Body (multipart/form-data):
  - receipt: file
```

### API Documentation

Interactive API documentation available at:
- Swagger UI: http://localhost:8000/api/docs/

## User Roles

### Staff
- Create purchase requests
- View own requests
- Update pending requests
- Submit receipts for approved requests

### Approver Level 1
- View pending requests
- Approve/reject at level 1
- View approval history

### Approver Level 2
- View pending requests
- Approve/reject at level 2
- View approval history

### Finance
- View all requests
- Access all request details
- Upload and manage files

## Workflow

1. **Staff creates request** → Status: PENDING
2. **Level 1 Approver reviews** → Approves/Rejects
3. **If approved, Level 2 Approver reviews** → Approves/Rejects
4. **If both approve** → Status: APPROVED, PO generated automatically
5. **If any rejection** → Status: REJECTED
6. **Staff submits receipt** → Validated against PO

## Document Processing

The system includes AI-powered document processing:

- **Proforma Extraction**: Extracts vendor, items, prices, and terms from uploaded proforma invoices
- **PO Generation**: Automatically generates Purchase Orders when requests are fully approved
- **Receipt Validation**: Compares receipts against POs to flag discrepancies

Uses OpenAI API (if configured) or fallback text extraction methods.

## Deployment

### Production Considerations

1. Set `DEBUG=False` in `.env`
2. Configure proper `ALLOWED_HOSTS`
3. Use strong `SECRET_KEY`
4. Setup proper database backups
5. Configure static file serving (S3, CloudFront, etc.)
6. Use environment variables for sensitive data
7. Enable HTTPS

### Deploy to AWS EC2

1. Launch EC2 instance
2. Install Docker and Docker Compose
3. Clone repository
4. Configure `.env` file
5. Run `docker-compose up -d`

### Deploy to Render/Railway/Fly.io

1. Connect GitHub repository
2. Configure environment variables
3. Set build command: `docker build -t app .`
4. Set start command: `gunicorn --bind 0.0.0.0:$PORT procure_to_pay.wsgi:application`

## Testing

Create test users with different roles:

```python
python manage.py shell

from users.models import User

# Create staff user
User.objects.create_user(username='staff1', password='pass123', role='staff')

# Create approver level 1
User.objects.create_user(username='approver1', password='pass123', role='approver_level_1')

# Create approver level 2
User.objects.create_user(username='approver2', password='pass123', role='approver_level_2')

# Create finance user
User.objects.create_user(username='finance1', password='pass123', role='finance')
```

## Troubleshooting

### Database Connection Issues
- Check PostgreSQL is running
- Verify database credentials in `.env`
- Ensure database exists

### Static Files Not Loading
- Run `python manage.py collectstatic`
- Check `STATIC_ROOT` in settings
- Verify WhiteNoise middleware is enabled

### CORS Issues
- Add frontend URL to `CORS_ALLOWED_ORIGINS` in settings
- Check API URL in frontend `.env`

### Document Processing Not Working
- Install Tesseract OCR: `apt-get install tesseract-ocr`
- Configure OpenAI API key for advanced features
- Check file upload permissions

## License

This project is created for assessment purposes.

## Contact

For questions or issues, please contact the development team.

