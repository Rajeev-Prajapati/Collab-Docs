# CollabDocs

CollabDocs is a Django REST Framework backend for collaborative document
management.

Video link for API demo:
https://www.loom.com/share/8561db581766422194614f911619896f

## Technologies

- Python
- Django
- Django REST Framework
- PostgreSQL
- JWT Authentication

## Project Setup

### 1. Clone the repository

git clone <repository-url>

cd Collab-Docs

### 2. Create virtual environment

python -m venv .venv

### 3. Activate virtual environment

Windows PowerShell:

.\.venv\Scripts\Activate.ps1

### 4. Install dependencies

pip install -r requirements.txt

### 5. Configure environment variables

Create a `.env` file in the project root.

Example:

SECRET_KEY=your-secret-key
DEBUG=True

DB_NAME=collabdb
DB_USER=postgres
DB_PASSWORD=postgres
DB_HOST=localhost
DB_PORT=5433

### 6. Apply migrations

python manage.py makemigrations
python manage.py migrate

### 7. Create superuser

python manage.py createsuperuser

### 8. Run development server

python manage.py runserver

Server:

http://127.0.0.1:8000/

## API

The API endpoints are documented in the Postman collection.

Import:

Postman_Collection.json

into Postman.

## Testing

Run:

python manage.py test

## Middleware

The project includes custom request logging middleware that logs:

- HTTP method
- Endpoint path
- Response status
- Response time

## Database

PostgreSQL is configured using environment variables from `.env`.
Database credentials are not stored in source code.
