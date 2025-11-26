# API Documentation

## Base URL
```
http://localhost:8000/api
```

## Authentication

All endpoints (except registration and login) require JWT authentication.

Include the token in the Authorization header:
```
Authorization: Bearer <your_access_token>
```

---

## Endpoints

### Authentication

#### Register User
**POST** `/auth/register/`

Request Body:
```json
{
  "username": "john_doe",
  "email": "john@example.com",
  "password": "securepassword123",
  "password2": "securepassword123",
  "role": "staff",
  "department": "IT",
  "phone_number": "+1234567890",
  "first_name": "John",
  "last_name": "Doe"
}
```

Roles: `staff`, `approver_level_1`, `approver_level_2`, `finance`

Response: `201 Created`
```json
{
  "id": 1,
  "username": "john_doe",
  "email": "john@example.com",
  "role": "staff"
}
```

---

#### Login
**POST** `/auth/login/`

Request Body:
```json
{
  "username": "john_doe",
  "password": "securepassword123"
}
```

Response: `200 OK`
```json
{
  "access": "eyJ0eXAiOiJKV1QiLCJhbGc...",
  "refresh": "eyJ0eXAiOiJKV1QiLCJhbGc..."
}
```

---

#### Get Current User
**GET** `/auth/me/`

Headers: `Authorization: Bearer <token>`

Response: `200 OK`
```json
{
  "id": 1,
  "username": "john_doe",
  "email": "john@example.com",
  "role": "staff",
  "department": "IT",
  "phone_number": "+1234567890"
}
```

---

#### Refresh Token
**POST** `/auth/token/refresh/`

Request Body:
```json
{
  "refresh": "eyJ0eXAiOiJKV1QiLCJhbGc..."
}
```

Response: `200 OK`
```json
{
  "access": "eyJ0eXAiOiJKV1QiLCJhbGc..."
}
```

---

### Purchase Requests

#### Create Request
**POST** `/requests/`

Headers: 
- `Authorization: Bearer <token>`
- `Content-Type: multipart/form-data`

Request Body (form-data):
- `title`: string (required)
- `description`: string (required)
- `amount`: decimal (required)
- `proforma`: file (optional, PDF)
- `items`: JSON string (optional)
  ```json
  [
    {
      "description": "Laptop",
      "quantity": 2,
      "unit_price": "999.99"
    }
  ]
  ```

Response: `201 Created`
```json
{
  "id": 1,
  "title": "Office Equipment",
  "description": "Need new laptops for team",
  "amount": "1999.98",
  "status": "pending",
  "created_by": {
    "id": 1,
    "username": "john_doe"
  },
  "created_at": "2024-01-15T10:30:00Z",
  "level_1_approved": false,
  "level_2_approved": false
}
```

---

#### List Requests
**GET** `/requests/`

Headers: `Authorization: Bearer <token>`

Query Parameters:
- `status`: filter by status (`pending`, `approved`, `rejected`)
- `search`: search in title/description
- `ordering`: sort field (`created_at`, `amount`, `status`)
- `page`: page number (pagination)

Response: `200 OK`
```json
{
  "count": 10,
  "next": "http://localhost:8000/api/requests/?page=2",
  "previous": null,
  "results": [
    {
      "id": 1,
      "title": "Office Equipment",
      "amount": "1999.98",
      "status": "pending",
      "created_by": "john_doe",
      "created_at": "2024-01-15T10:30:00Z"
    }
  ]
}
```

**Note**: Results are filtered by user role:
- Staff: only own requests
- Approvers: pending requests + own approvals
- Finance: all requests

---

#### Get Request Details
**GET** `/requests/{id}/`

Headers: `Authorization: Bearer <token>`

Response: `200 OK`
```json
{
  "id": 1,
  "title": "Office Equipment",
  "description": "Need new laptops for team",
  "amount": "1999.98",
  "status": "pending",
  "created_by": {
    "id": 1,
    "username": "john_doe",
    "email": "john@example.com"
  },
  "created_at": "2024-01-15T10:30:00Z",
  "updated_at": "2024-01-15T10:30:00Z",
  "proforma": "/media/proformas/proforma_1.pdf",
  "purchase_order": null,
  "receipt": null,
  "level_1_approved": false,
  "level_1_approved_by": null,
  "level_1_approved_at": null,
  "level_2_approved": false,
  "level_2_approved_by": null,
  "level_2_approved_at": null,
  "rejection_reason": null,
  "rejected_by": null,
  "rejected_at": null,
  "items": [
    {
      "id": 1,
      "description": "Laptop",
      "quantity": 2,
      "unit_price": "999.99",
      "total_price": "1999.98"
    }
  ],
  "approval_history": [],
  "can_be_updated": true,
  "can_be_approved": true,
  "is_fully_approved": false
}
```

---

#### Update Request
**PUT** `/requests/{id}/`

Headers: 
- `Authorization: Bearer <token>`
- `Content-Type: multipart/form-data`

**Note**: Only allowed if request status is `pending` and user is the creator.

Request Body: Same as create request

Response: `200 OK` (updated request object)

---

#### Approve Request
**PATCH** `/requests/{id}/approve/`

Headers: `Authorization: Bearer <token>`

Request Body:
```json
{
  "comments": "Looks good, approved."
}
```

**Note**: 
- Level 1 approvers approve at level 1
- Level 2 approvers approve at level 2
- When both levels approve, status becomes `approved` and PO is generated automatically

Response: `200 OK` (updated request object)

---

#### Reject Request
**PATCH** `/requests/{id}/reject/`

Headers: `Authorization: Bearer <token>`

Request Body:
```json
{
  "reason": "Budget constraints",
  "comments": "Cannot approve due to budget limitations"
}
```

**Note**: `reason` is required. Any rejection sets status to `rejected`.

Response: `200 OK` (updated request object)

---

#### Submit Receipt
**POST** `/requests/{id}/submit_receipt/`

Headers: 
- `Authorization: Bearer <token>`
- `Content-Type: multipart/form-data`

Request Body (form-data):
- `receipt`: file (required, PDF/image)

**Note**: Only allowed for approved requests by staff members.

Response: `200 OK`
```json
{
  "message": "Receipt submitted successfully",
  "validation": {
    "valid": true,
    "discrepancies": [],
    "message": "Receipt validated"
  }
}
```

If discrepancies found:
```json
{
  "message": "Receipt submitted successfully",
  "validation": {
    "valid": false,
    "discrepancies": [
      "Amount mismatch: PO $1999.98 vs Receipt $2100.00"
    ],
    "message": "Discrepancies found"
  }
}
```

---

## Error Responses

### 400 Bad Request
```json
{
  "error": "Request cannot be approved in its current state"
}
```

### 401 Unauthorized
```json
{
  "detail": "Authentication credentials were not provided."
}
```

### 403 Forbidden
```json
{
  "error": "User does not have approval permissions"
}
```

### 404 Not Found
```json
{
  "detail": "Not found."
}
```

---

## Status Codes

- `200 OK`: Request successful
- `201 Created`: Resource created successfully
- `400 Bad Request`: Invalid request data
- `401 Unauthorized`: Authentication required
- `403 Forbidden`: Insufficient permissions
- `404 Not Found`: Resource not found
- `500 Internal Server Error`: Server error

---

## Rate Limiting

Currently no rate limiting implemented. For production, consider adding throttling.

---

## Pagination

List endpoints support pagination:
- Default page size: 20 items
- Use `?page=2` to get next page
- Response includes `count`, `next`, `previous`, `results`

---

## Filtering & Search

List requests endpoint supports:
- `?status=pending` - Filter by status
- `?search=laptop` - Search in title/description
- `?ordering=-created_at` - Sort by field (prefix with `-` for descending)

---

## File Uploads

Supported file types:
- Proforma: PDF
- Receipt: PDF, JPG, JPEG, PNG

Max file size: 10MB

File URLs are returned as relative paths. Access via:
```
http://localhost:8000/media/{file_path}
```

