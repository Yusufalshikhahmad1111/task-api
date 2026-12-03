import os
from pathlib import Path

import psycopg
from dotenv import load_dotenv
from psycopg.rows import dict_row

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")

if not DATABASE_URL:
    raise RuntimeError("DATABASE_URL is not set")


class TaskRepository:
    def get_connection(self):
        return psycopg.connect(
            DATABASE_URL,
            row_factory=dict_row,
        )

    def init_db(self):
        schema_path = Path(__file__).with_name("schema.sql")
        schema_sql = schema_path.read_text(encoding="utf-8")

        with self.get_connection() as conn:
            with conn.cursor() as cursor:
                cursor.execute(schema_sql)

                cursor.execute("SELECT COUNT(*) AS count FROM tasks")
                count = cursor.fetchone()["count"]

                if count == 0:
                    cursor.executemany(
                        """
                        INSERT INTO tasks (title, done)
                        VALUES (%s, %s)
                        """,
                        [
                            ("Learn FastAPI", False),
                            ("Build CRUD API", False),
                            ("Push to GitHub", False),
                        ],
                    )

    def list_tasks(self):
        with self.get_connection() as conn:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT id, title, done
                    FROM tasks
                    ORDER BY id
                    """
                )
                return cursor.fetchall()

    def get_task(self, task_id: int):
        with self.get_connection() as conn:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT id, title, done
                    FROM tasks
                    WHERE id = %s
                    """,
                    (task_id,),
                )
                return cursor.fetchone()

    def create_task(self, title: str):
        with self.get_connection() as conn:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    INSERT INTO tasks (title, done)
                    VALUES (%s, %s)
                    RETURNING id, title, done
                    """,
                    (title, False),
                )
                return cursor.fetchone()

    def update_task(
        self,
        task_id: int,
        title: str,
        done: bool,
    ):
        with self.get_connection() as conn:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    UPDATE tasks
                    SET title = %s, done = %s
                    WHERE id = %s
                    RETURNING id, title, done
                    """,
                    (title, done, task_id),
                )
                return cursor.fetchone()

    def delete_task(self, task_id: int):
        with self.get_connection() as conn:
            with conn.cursor() as cursor:
                cursor.execute(
                    """
                    DELETE FROM tasks
                    WHERE id = %s
                    """,
                    (task_id,),
                )
                return cursor.rowcount > 0