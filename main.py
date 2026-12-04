from fastapi import FastAPI, HTTPException, Header, Depends
from pydantic import BaseModel
from typing import List, Optional
from repository import TaskRepository
from supabase_client import supabase


app = FastAPI(
    title="Task API",
    version="1.0",
    description="A simple CRUD API for managing a to-do list, backed by PostgreSQL.",
)

repo = TaskRepository()


@app.on_event("startup")
def startup():
    repo.init_db()
    print("Server running and connected to Supabase")


# ---------- Pydantic models ----------
class Task(BaseModel):
    id: int
    title: str
    done: bool = False


@app.get("/", tags=["Info"], summary="API information")
def read_root():
    """Returns basic information about this API."""
    return {
        "name": "Task API",
        "version": "1.0",
        "endpoints": ["/tasks"]
    }


@app.get("/health", tags=["Info"], summary="Health check")
def health_check():
    """Returns `ok` if the server is alive."""
    return {"status": "ok"}

@app.get(
    "/public/info",
    tags=["Public"],
    summary="Public information",
)
def public_info():
    return {
        "message": "This is public information",
        "authenticated": False,
    }
def get_current_user(
    authorization: Optional[str] = Header(default=None),
):
    if not authorization:
        raise HTTPException(
            status_code=401,
            detail="Authorization header is required",
        )

    if not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=401,
            detail="Bearer token is required",
        )

    token = authorization.removeprefix("Bearer ").strip()

    if not token:
        raise HTTPException(
            status_code=401,
            detail="Bearer token is required",
        )

    try:
        response = supabase.auth.get_user(token)

        if response.user is None:
            raise HTTPException(
                status_code=401,
                detail="Invalid or expired token",
            )

        return response.user

    except HTTPException:
        raise

    except Exception:
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired token",
        )
    
@app.get(
    "/protected/profile",
    tags=["Protected"],
    summary="Protected user profile",
)
def protected_profile(
    user=Depends(get_current_user),
):
    return {
        "authenticated": True,
        "user_id": str(user.id),
        "email": user.email,
    }


@app.get(
    "/protected/dashboard",
    tags=["Protected"],
    summary="Protected dashboard",
)
def protected_dashboard(
    user=Depends(get_current_user),
):
    return {
        "message": "Welcome to your protected dashboard",
        "user_id": str(user.id),
        "email": user.email,
    }

@app.post(
    "/auth/logout",
    status_code=204,
    tags=["Auth"],
    summary="Log out the current user",
)
def logout(
    user=Depends(get_current_user),
):
    try:
        supabase.auth.sign_out()
    except Exception as exc:
        raise HTTPException(
            status_code=401,
            detail="Logout failed",
        )

    return None



@app.get("/tasks", response_model=List[Task], tags=["Tasks"], summary="List all tasks")
def list_tasks():
    """Returns the full list of tasks from the database."""
    return repo.list_tasks()


@app.get(
    "/tasks/{task_id}",
    response_model=Task,
    tags=["Tasks"],
    summary="Get one task",
)
def get_task(task_id: int):
    """Returns a single task by its ID. Returns 404 if not found."""
    task = repo.get_task(task_id)
    if task is None:
        raise HTTPException(
            status_code=404,
            detail=f"Task {task_id} not found",
        )
    return task


class TaskCreate(BaseModel):
    title: Optional[str] = None


@app.post(
    "/tasks",
    response_model=Task,
    status_code=201,
    tags=["Tasks"],
    summary="Create a task",
)
def create_task(payload: TaskCreate):
    """Creates a new task. Returns 400 if title is missing or empty."""
    if not payload.title or not payload.title.strip():
        raise HTTPException(
            status_code=400,
            detail="Title is required and cannot be empty",
        )
    return repo.create_task(payload.title.strip())


class TaskUpdate(BaseModel):
    title: Optional[str] = None
    done: Optional[bool] = None


@app.put(
    "/tasks/{task_id}",
    response_model=Task,
    tags=["Tasks"],
    summary="Update a task",
)
def update_task(task_id: int, payload: TaskUpdate):
    """Updates a task's title and/or done. Returns 404 if not found, 400 if title is empty."""
    current = repo.get_task(task_id)
    if current is None:
        raise HTTPException(
            status_code=404,
            detail=f"Task {task_id} not found",
        )

    new_title = current["title"]
    new_done = current["done"]

    if payload.title is not None:
        if not payload.title.strip():
            raise HTTPException(
                status_code=400,
                detail="Title cannot be empty",
            )
        new_title = payload.title.strip()

    if payload.done is not None:
        new_done = payload.done

    return repo.update_task(
        task_id,
        new_title,
        new_done,
    )


@app.delete(
    "/tasks/{task_id}",
    status_code=204,
    tags=["Tasks"],
    summary="Delete a task",
)
def delete_task(task_id: int):
    """Deletes a task by ID. Returns 404 if not found."""
    deleted = repo.delete_task(task_id)
    if not deleted:
        raise HTTPException(
            status_code=404,
            detail=f"Task {task_id} not found",
        )
    return None

class AuthRequest(BaseModel):
    email: Optional[str] = None
    password: Optional[str] = None

@app.post(
    "/auth/signup",
    status_code=201,
    tags=["Auth"],
    summary="Sign up a new user",
)
def signup(payload: AuthRequest):
    if not payload.email or not payload.email.strip():
        raise HTTPException(
            status_code=400,
            detail="Email is required",
        )

    if not payload.password or not payload.password.strip():
        raise HTTPException(
            status_code=400,
            detail="Password is required",
        )

    try:
        response = supabase.auth.sign_up(
            {
                "email": payload.email.strip(),
                "password": payload.password,
            }
        )

        if response.user is None:
            raise HTTPException(
                status_code=400,
                detail="Signup failed",
            )

        return {
            "user": response.user.model_dump()
            if hasattr(response.user, "model_dump")
            else response.user,
        }

    except HTTPException:
        raise

    except Exception as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        )

@app.post(
    "/auth/login",
    tags=["Auth"],
    summary="Log in a user",
)
def login(payload: AuthRequest):
    if not payload.email or not payload.email.strip():
        raise HTTPException(
            status_code=400,
            detail="Email is required",
        )

    if not payload.password or not payload.password.strip():
        raise HTTPException(
            status_code=400,
            detail="Password is required",
        )

    try:
        response = supabase.auth.sign_in_with_password(
            {
                "email": payload.email.strip(),
                "password": payload.password,
            }
        )

        if response.session is None:
            raise HTTPException(
                status_code=401,
                detail="Invalid login credentials",
            )

        return {
            "access_token": response.session.access_token,
            "refresh_token": response.session.refresh_token,
        }

    except HTTPException:
        raise

    except Exception:
        raise HTTPException(
            status_code=401,
            detail="Invalid login credentials",
        )