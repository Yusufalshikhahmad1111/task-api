# Task API

A simple CRUD API for managing a to-do list, built with **FastAPI** as part of the FlyRank Backend AI Engineering program (Week 3).

This project started as a simple CRUD API and gradually moved through different storage approaches. In A3, SQLite was replaced with **PostgreSQL running in Docker**, while the API endpoints and behaviour remain the same.

## Features

- Full CRUD operations on tasks (Create, Read, Update, Delete)
- **Persistent storage using PostgreSQL**
- PostgreSQL runs inside Docker
- Docker Compose starts the application and database together
- Database access is isolated in `repository.py`
- Input validation with proper HTTP status codes
- Parameterized SQL queries
- Automatic table creation on startup
- Three example tasks are seeded only when the table is empty
- Interactive API docs via Swagger UI
- Data persists across Docker container restarts through a Docker volume

## Requirements

- Python 3.10+
- Docker Desktop
- Docker Compose

## Project architecture

The project keeps the API layer separate from database access.

```text
FastAPI routes
      |
      v
TaskRepository
      |
      v
PostgreSQL
      |
      v
Docker volume
```

The API routes remain the same while the storage implementation changes.

## How to run

### 1. Clone the repo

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

The `.env` file contains the local database configuration and is intentionally ignored by Git.

### 3. Start the entire stack

```bash
docker compose up --build
```

This starts:

- the FastAPI application
- the PostgreSQL database
- the PostgreSQL persistent volume

The API will be available at:

- API root: http://localhost:8000
- Swagger UI: http://localhost:8000/docs

## Environment variables

The project uses the following variables:

```env
POSTGRES_USER=postgres
POSTGRES_PASSWORD=your_password_here
POSTGRES_DB=tasks
DATABASE_URL=postgresql://postgres:your_password_here@localhost:5432/tasks
```

`.env` contains local values and must not be committed.

`.env.example` contains placeholder values and is committed so another developer can create their own `.env`.

## Database

The application now uses **PostgreSQL** instead of SQLite.

PostgreSQL runs inside Docker and its data is stored in the `taskdata` Docker volume.

### Database schema

```sql
CREATE TABLE IF NOT EXISTS tasks (
    id SERIAL PRIMARY KEY,
    title TEXT NOT NULL,
    done BOOLEAN NOT NULL DEFAULT FALSE
);
```

### Database columns

| Column | Type | Notes |
|---|---|---|
| id | SERIAL | Primary key, auto-increment |
| title | TEXT | Task title (required) |
| done | BOOLEAN | `false` = open, `true` = completed |

### Example SQL query

```sql
SELECT * FROM tasks WHERE done = TRUE;
```

### Check the database from Docker

```bash
docker compose exec db psql -U postgres -d tasks
```

Inside PostgreSQL:

```sql
\dt
```

Then:

```sql
SELECT * FROM tasks;
```

Exit with:

```sql
\q
```

### Database screenshot

![PostgreSQL database screenshot](postgres.png)

## Repository layer

Database access is kept inside `repository.py`.

The repository is responsible for:

- connecting to PostgreSQL
- creating the database table
- seeding the initial tasks
- reading tasks
- creating tasks
- updating tasks
- deleting tasks

The FastAPI routes call the repository instead of containing SQL directly.

## Parameterized queries

PostgreSQL queries use parameters instead of building SQL strings with user input.

Example:

```python
cursor.execute(
    """
    SELECT id, title, done
    FROM tasks
    WHERE id = %s
    """,
    (task_id,),
)
```

This keeps user input separate from the SQL statement.

## Endpoints

| Method | Path | Description | Status Codes |
|---|---|---|---|
| GET | `/` | API information | 200 |
| GET | `/health` | Health check | 200 |
| GET | `/tasks` | List all tasks | 200 |
| GET | `/tasks/{id}` | Get one task | 200, 404 |
| POST | `/tasks` | Create a task | 201, 400 |
| PUT | `/tasks/{id}` | Update a task | 200, 400, 404 |
| DELETE | `/tasks/{id}` | Delete a task | 204, 404 |

## Example: list tasks

```bash
curl -i http://localhost:8000/tasks
```

Example:

```text
HTTP/1.1 200 OK
content-type: application/json

[
  {
    "id": 1,
    "title": "Learn FastAPI",
    "done": false
  },
  {
    "id": 2,
    "title": "Build CRUD API",
    "done": false
  },
  {
    "id": 3,
    "title": "Push to GitHub",
    "done": false
  }
]
```

## Example: creating a task

```bash
curl -i -X POST http://localhost:8000/tasks \
  -H "Content-Type: application/json" \
  -d '{"title":"Learn Docker"}'
```

Example response:

```text
HTTP/1.1 201 Created
content-type: application/json

{
  "id": 4,
  "title": "Learn Docker",
  "done": false
}
```

## Example: updating a task

```bash
curl -i -X PUT http://localhost:8000/tasks/4 \
  -H "Content-Type: application/json" \
  -d '{"title":"Learn Docker Compose","done":true}'
```

Example response:

```text
HTTP/1.1 200 OK
content-type: application/json

{
  "id": 4,
  "title": "Learn Docker Compose",
  "done": true
}
```

## Example: deleting a task

```bash
curl -i -X DELETE http://localhost:8000/tasks/4
```

Expected response:

```text
HTTP/1.1 204 No Content
```

## Example: 404 on unknown task

```bash
curl -i http://localhost:8000/tasks/999
```

Example response:

```text
HTTP/1.1 404 Not Found
content-type: application/json

{
  "detail": "Task 999 not found"
}
```

## Swagger UI

FastAPI automatically provides interactive API documentation.

Open:

http://localhost:8000/docs

![Swagger UI screenshot](swagger1.png)

## Docker Compose

The whole application can be started with:

```bash
docker compose up --build
```

The Compose stack contains two services:

```text
api
 └── FastAPI application

db
 └── PostgreSQL
```

The database uses a named Docker volume:

```text
taskdata
```

This volume is what allows database rows to survive container recreation.

## Persistence test

Persistence was tested by:

1. Starting the stack:

```bash
docker compose up --build
```

2. Creating a task.

3. Stopping the full stack:

```bash
docker compose down
```

4. Starting it again:

```bash
docker compose up -d
```

5. Checking the database:

```bash
docker compose exec db psql -U postgres -d tasks -c "SELECT * FROM tasks;"
```

The previously created task remains in PostgreSQL because the database uses the `taskdata` volume.

Do not use:

```bash
docker compose down -v
```

during the persistence test because that also removes the volume.

## One-command startup

A fresh setup should only require:

```bash
git clone https://github.com/Yusufalshikhahmad1111/task-api.git
cd task-api
```

Then:

Windows PowerShell:

```powershell
Copy-Item .env.example .env
docker compose up --build
```

macOS/Linux:

```bash
cp .env.example .env
docker compose up --build
```

No manual PostgreSQL installation or database setup is required.

## Project structure

```text
task-api/
├── main.py             # FastAPI application and routes
├── repository.py       # PostgreSQL repository
├── schema.sql          # Database schema
├── requirements.txt    # Python dependencies
├── Dockerfile          # FastAPI Docker image
├── compose.yaml        # API + PostgreSQL stack
├── .env.example        # Environment variable template
├── .gitignore          # Ignored local files
├── README.md           # Project documentation
├── postgres.png        # PostgreSQL database screenshot
└── swagger1.png        # Swagger UI screenshot
```

## Security and configuration notes

- `.env` is ignored by Git.
- `.env.example` contains placeholder values only.
- Database passwords are not stored directly in the repository.
- SQL queries use parameters instead of concatenating user input.
- PostgreSQL credentials are provided through environment variables.

## Storage evolution

The project was built progressively:

```text
A1
Memory
   ↓
A2
SQLite
   ↓
A3
PostgreSQL + Docker
```

The API behaviour remains the same while the storage implementation changes.

This demonstrates the purpose of the repository layer: database storage can be replaced without changing the public API routes.

## Assignment stages

This assignment was completed step by step:

```text
Stage 0 — Postgres in Docker + gitignore
Stage 1 — Connect via .env and create table
Stage 2 — Read from Postgres
Stage 3 — Full CRUD on Postgres
Stage 4 — Docker Compose the whole stack
Stage 5 — One-command stack + documentation
```

## Stage 5 verification

The final checks are:

- PostgreSQL runs in Docker
- the application starts with Docker Compose
- `.env` is ignored
- `.env.example` is committed
- CRUD endpoints work against PostgreSQL
- parameterized queries are used
- database data survives `docker compose down` followed by `docker compose up`
- the project can be started from a clean clone using the documented commands

## Notes

- PostgreSQL is the database used in A3.
- SQLite was used in the previous version of the project.
- `tasks.db` is no longer required for the A3 PostgreSQL stack.
- The API remains a simple educational CRUD application built with FastAPI.
- Swagger UI is available at `/docs`.