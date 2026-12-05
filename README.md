# Task API

A learning-focused REST API built with **FastAPI** as part of the FlyRank Backend Engineering program.

The project was developed incrementally across the database, containerization, and authentication assignments:

- **A3 — Containerize your stack:** Replaced SQLite with PostgreSQL, introduced a repository layer, and containerized the database using Docker.
- **A4 — Auth: Login & Protect:** Added Supabase authentication, JWT verification, reusable protected-route dependencies, and Swagger Bearer authorization.

The original task CRUD functionality remains available alongside authentication.

## Features

### Task management

- Full CRUD operations: Create, Read, Update, and Delete tasks.
- Persistent PostgreSQL storage.
- Database operations isolated in `repository.py`.
- Parameterized SQL queries.
- Automatic table creation.
- Initial sample tasks inserted only when the table is empty.

### Authentication and authorization

- User registration through Supabase Auth.
- Email/password login.
- Access token and refresh token returned after login.
- Public API endpoint.
- Protected profile and dashboard endpoints.
- Supabase access-token verification.
- Reusable authentication dependency using FastAPI `Depends`.
- Protected logout endpoint.
- HTTP Bearer authentication integrated with Swagger UI.

### Development

- PostgreSQL runs in Docker.
- Docker Compose manages the API and database.
- Environment variables are loaded from `.env`.
- Interactive API documentation is available through Swagger UI.

## Technology Stack

- Python
- FastAPI
- Pydantic
- PostgreSQL
- Docker and Docker Compose
- Supabase Auth
- Supabase Python SDK
- psycopg

## Architecture

```text
                   Client
                     |
                     v
                FastAPI API
                /         \
               v           v
         Task Routes    Auth Routes
               |           |
               v           v
        TaskRepository  Supabase Client
               |           |
               v           v
          PostgreSQL   Supabase Auth
               |
               v
          Docker Volume
```

Task database operations are isolated in `repository.py`.

Supabase client initialization is handled by `supabase_client.py`.

Protected routes share the same `get_current_user` dependency, which extracts and verifies the Bearer access token.

## Requirements

- Python 3.10+
- Docker Desktop
- Docker Compose
- A Supabase project

## Setup and Installation

### 1. Clone the repository

```bash
git clone https://github.com/Yusufalshikhahmad1111/task-api.git
cd task-api
```

### 2. Create the environment file

Windows PowerShell:

```powershell
Copy-Item .env.example .env
```

macOS/Linux:

```bash
cp .env.example .env
```

### 3. Configure environment variables

Open `.env` and add your own values:

```env
POSTGRES_USER=postgres
POSTGRES_PASSWORD=your_local_database_password
POSTGRES_DB=tasks
DATABASE_URL=postgresql://postgres:your_local_database_password@localhost:5432/tasks

SUPABASE_URL=https://your-project-ref.supabase.co
SUPABASE_KEY=your_anon_or_publishable_key

PORT=8000
```

Get the Supabase Project URL and client-side key from your Supabase dashboard.

Use the anon/publishable key. Never put a `service_role` or secret key in this application configuration.

The `.env` file is local and must never be committed to GitHub. The repository includes `.env.example` with placeholder values.

### 4. Start the application and database

After filling in `.env`, run:

```bash
docker compose up --build
```

This starts the FastAPI application and PostgreSQL database.

The API will be available at:

- API: http://localhost:8000
- Swagger UI: http://localhost:8000/docs
- OpenAPI schema: http://localhost:8000/openapi.json

To stop the stack:

```bash
docker compose down
```

## Supabase Configuration

Create a Supabase project and configure email/password authentication.

For the assignment's signup and login exercise, email confirmation should be configured according to the assignment instructions so that a newly registered test user can log in immediately.

The application reads:

| Variable | Description |
|---|---|
| `SUPABASE_URL` | Supabase project URL |
| `SUPABASE_KEY` | Supabase client-side anon/publishable key |
| `PORT` | Application port setting |

The Supabase client is initialized in `supabase_client.py`.

## Authentication Flow

The authentication flow works as follows:

1. A user signs up or logs in using an email and password.
2. Supabase Auth verifies the credentials.
3. Supabase returns an access token and refresh token after successful login.
4. The client sends the access token in the `Authorization` header.
5. The FastAPI backend verifies the access token using Supabase.
6. Protected routes return user information only after successful verification.

The application does not implement its own password hashing or token-signing system. Supabase handles account credentials and token issuance.

## API Reference — Authentication

These are the five main authentication routes required by the assignment.

| Method | Endpoint | Purpose | Authentication |
|---|---|---|---|
| POST | `/auth/signup` | Create a user account | No |
| POST | `/auth/login` | Authenticate and return tokens | No |
| POST | `/auth/logout` | Log out the current user | Bearer token |
| GET | `/protected/profile` | Read authenticated user profile | Bearer token |
| GET | `/public/info` | Read public information | No |

### Additional protected endpoint

| Method | Endpoint | Purpose | Authentication |
|---|---|---|---|
| GET | `/protected/dashboard` | Example protected dashboard | Bearer token |

The dashboard uses the same reusable authentication dependency as the profile route.

## Authentication Examples

### Sign up

`POST /auth/signup`

Request:

```json
{
  "email": "student@example.com",
  "password": "your-test-password"
}
```

A successful signup returns:

```text
201 Created
```

### Login

`POST /auth/login`

Request:

```json
{
  "email": "student@example.com",
  "password": "your-test-password"
}
```

A successful login returns:

```json
{
  "access_token": "<access-token>",
  "refresh_token": "<refresh-token>"
}
```

Use the access token for protected requests.

### Public information

```bash
curl -i http://localhost:8000/public/info
```

This route does not require authentication.

### Protected profile

```bash
curl -i http://localhost:8000/protected/profile \
  -H "Authorization: Bearer <ACCESS_TOKEN>"
```

A valid token returns the authenticated user's information.

A missing, malformed, invalid, or expired token returns:

```text
401 Unauthorized
```

### Protected dashboard

```bash
curl -i http://localhost:8000/protected/dashboard \
  -H "Authorization: Bearer <ACCESS_TOKEN>"
```

This route uses the same `get_current_user` dependency.

### Logout

```bash
curl -i -X POST http://localhost:8000/auth/logout \
  -H "Authorization: Bearer <ACCESS_TOKEN>"
```

A successful logout returns:

```text
204 No Content
```

## Task CRUD API

The original task-management routes are still available.

| Method | Path | Description | Expected Status |
|---|---|---|---|
| GET | `/` | API information | 200 |
| GET | `/health` | Health check | 200 |
| GET | `/tasks` | List all tasks | 200 |
| GET | `/tasks/{task_id}` | Get one task | 200, 404 |
| POST | `/tasks` | Create a task | 201, 400 |
| PUT | `/tasks/{task_id}` | Update a task | 200, 400, 404 |
| DELETE | `/tasks/{task_id}` | Delete a task | 204, 404 |

### Create a task

```bash
curl -i -X POST http://localhost:8000/tasks \
  -H "Content-Type: application/json" \
  -d '{"title":"Learn FastAPI"}'
```

### List tasks

```bash
curl -i http://localhost:8000/tasks
```

## Database

The application uses PostgreSQL instead of the earlier SQLite implementation.

PostgreSQL runs in Docker and stores its data in a named Docker volume.

### Database schema

```sql
CREATE TABLE IF NOT EXISTS tasks (
    id SERIAL PRIMARY KEY,
    title TEXT NOT NULL,
    done BOOLEAN NOT NULL DEFAULT FALSE
);
```

| Column | Type | Description |
|---|---|---|
| `id` | SERIAL | Primary key |
| `title` | TEXT | Required task title |
| `done` | BOOLEAN | Task completion state |

### Inspect PostgreSQL

```bash
docker compose exec db psql -U postgres -d tasks
```

Inside PostgreSQL:

```sql
\dt
SELECT * FROM tasks;
\q
```

### Persistence

The PostgreSQL service uses the named volume `taskdata`, allowing database rows to survive container recreation.

To test persistence:

```bash
docker compose down
docker compose up -d
docker compose exec db psql -U postgres -d tasks -c "SELECT * FROM tasks;"
```

Do not use `docker compose down -v` when testing persistence because that removes the named volume.

![PostgreSQL database](postgres.png)

## Swagger UI — Bearer Authentication

FastAPI automatically generates interactive API documentation.

Open:

http://localhost:8000/docs

The HTTP Bearer security scheme adds an **Authorize** button and lock icons to the protected endpoints.

To test authentication through Swagger:

1. Execute `POST /auth/login` and copy the returned access token.
2. Click **Authorize** in Swagger UI.
3. Paste the access token into the Bearer authentication field.
4. Click Authorize and close the dialog.
5. Execute `GET /protected/profile`.
6. Confirm that the endpoint returns the authenticated user's information.

The token should be pasted without manually adding the `Bearer ` prefix in Swagger's HTTP Bearer input.

![Swagger UI with Bearer authentication](screenshot/swagger-bearer-auth.png)

## Project Structure

```text
task-api/
├── main.py
├── repository.py
├── schema.sql
├── supabase_client.py
├── requirements.txt
├── Dockerfile
├── compose.yaml
├── .dockerignore
├── .env.example
├── .gitignore
├── README.md
├── postgres.png
├── swagger1.png
└── screenshot/
    └── swagger-bearer-auth.png
```

## Security Notes

- `.env` is ignored by Git.
- `.env.example` contains placeholders only.
- Never commit Supabase keys, passwords, access tokens, or refresh tokens.
- Use the Supabase anon/publishable key, not the `service_role` or secret key.
- SQL queries use parameters instead of concatenating user input.
- Protected routes validate the Bearer token with Supabase before returning user information.
- Screenshots must not expose credentials or tokens.

## Clean Clone Verification

The project was tested successfully from a fresh GitHub clone on Windows.

Verification steps:

1. Cloned the repository into a clean directory.
2. Created `.env` using `.env.example`.
3. Configured the required PostgreSQL and Supabase environment variables.
4. Started the application using:

   `docker compose up --build`

5. Confirmed that the application started successfully.

The clean-clone startup test passed.

## Assignment Progress

### A3 — Containerize Your Stack

- Stage 0 — PostgreSQL in Docker and Git ignore configuration.
- Stage 1 — Database connection through environment variables and table creation.
- Stage 2 — Read operations using PostgreSQL.
- Stage 3 — Full CRUD operations using PostgreSQL.
- Stage 4 — Docker Compose for the application and database.
- Stage 5 — One-command stack documentation and persistence proof.

### A4 — Auth: Login & Protect

- Stage 0 — Supabase project and client setup.
- Stage 1 — Signup and login.
- Stage 2 — Public and protected endpoints.
- Stage 3 — Supabase access-token verification.
- Stage 4 — Reusable authentication dependency and logout.
- Stage 5 — Swagger UI documentation with Bearer authentication.
- Stage 6 — Publish to GitHub and complete the documentation.

This project is built as a step-by-step learning exercise covering API development, database persistence, containerization, authentication, and protected routes.

---

## Copyright & Attribution

© 2026 **Yusuf Al Shikh Ahmad**. All rights reserved for the original implementation, configuration, tests, documentation, and project work created in this repository.

This repository was developed as coursework for the **FlyRank Backend Engineering program**. Course instructions, assignment specifications, and third-party technologies such as FastAPI, PostgreSQL, Docker, and Supabase remain the property of their respective owners. This notice does not claim ownership of those materials or trademarks.

Unless a separate license is explicitly provided, publication on GitHub does not grant permission to copy, redistribute, modify, or commercially reuse the author's original work.

