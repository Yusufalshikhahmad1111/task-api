
# Task API — تحليل وتوثيق كامل للمستودع

**المستودع:** Yusufalshikhahmad1111/task-api  
**الفرع:** main  
**عدد الـCommits المحللة:** 14  
**التقنيات:** Python, FastAPI, Pydantic, SQLite  
**وصف GitHub:** A simple CRUD API built with FastAPI — FlyRank Week 2

---

## 1. ملخص المشروع

هذا مشروع REST API تعليمي لإدارة قائمة Tasks/To-Do باستخدام FastAPI.

مرّ المشروع بمرحلتين رئيسيتين:

### Week 2 — بناء الـAPI
- تشغيل FastAPI.
- Root وHealth.
- نموذج Task.
- CRUD كامل.
- Validation.
- 404 handling.
- Swagger/OpenAPI.
- README والنشر.

### Week 3 — الانتقال إلى SQLite
- تهيئة SQLite.
- إنشاء جدول tasks.
- Seed أولي.
- SELECT.
- INSERT.
- UPDATE.
- DELETE.
- توثيق قاعدة البيانات.
- تحديث README ليعكس الـpersistence.

النسخة الحالية هي CRUD API كامل مع تخزين دائم عبر SQLite.

---

# 2. الحالة الحالية

الملفات الموجودة في main حاليًا:

- main.py
- README.md
- .gitignore
- database.png
- swagger1.png

ولا يوجد حاليًا:
- requirements.txt
- tests/
- pyproject.toml
- Alembic/migrations
- authentication
- CI/CD

هذا يجعل المشروع **تعليميًا صغيرًا single-file API** أكثر من كونه production backend.

---

# 3. المعمارية الحالية

~~~text
Client
  |
  v
FastAPI
  |
  +--> Pydantic models
  |
  +--> Endpoint handlers
  |
  +--> sqlite3
         |
         v
      tasks.db
         |
         v
       tasks
~~~

الملف الرئيسي main.py يحتوي تقريبًا على كل طبقات التطبيق:
- FastAPI app
- Database setup
- Pydantic models
- Routes
- Validation
- SQL

---

# 4. نموذج Task

~~~python
class Task(BaseModel):
    id: int
    title: str
    done: bool = False
~~~

| الحقل | النوع | المعنى |
|---|---|---|
| id | int | رقم المهمة |
| title | str | عنوان المهمة |
| done | bool | حالة الإنجاز |

---

# 5. SQLite Schema

المسار المستخدم:

~~~python
DB_PATH = "tasks.db"
~~~

إنشاء الجدول:

~~~python
cursor.execute("""
    CREATE TABLE IF NOT EXISTS tasks (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        done BOOLEAN NOT NULL DEFAULT 0
    )
""")
~~~

المخطط:

~~~text
tasks
├── id      INTEGER PRIMARY KEY AUTOINCREMENT
├── title   TEXT NOT NULL
└── done    BOOLEAN NOT NULL DEFAULT 0
~~~

مثال SQL موثق في README:

~~~sql
SELECT * FROM tasks WHERE done = 1;
~~~

---

# 6. Seed

عند التشغيل يتم التحقق من عدد الصفوف:

~~~python
cursor.execute("SELECT COUNT(*) FROM tasks")
count = cursor.fetchone()[0]
~~~

وعندما تكون القاعدة فارغة يتم إدخال:

~~~python
[
    ("Learn FastAPI", 0),
    ("Build CRUD API", 0),
    ("Push to GitHub", 0),
]
~~~

---

# 7. جميع الـEndpoints

| Method | Endpoint | الوظيفة | Status |
|---|---|---|---|
| GET | / | معلومات API | 200 |
| GET | /health | فحص السيرفر | 200 |
| GET | /tasks | كل المهام | 200 |
| GET | /tasks/{task_id} | مهمة واحدة | 200 / 404 |
| POST | /tasks | إنشاء | 201 / 400 |
| PUT | /tasks/{task_id} | تعديل | 200 / 400 / 404 |
| DELETE | /tasks/{task_id} | حذف | 204 / 404 |

---

# 8. Root وHealth

~~~python
@app.get("/", tags=["Info"], summary="API information")
def read_root():
    return {
        "name": "Task API",
        "version": "1.0",
        "endpoints": ["/tasks"]
    }


@app.get("/health", tags=["Info"], summary="Health check")
def health_check():
    return {"status": "ok"}
~~~

---

# 9. GET /tasks

~~~python
@app.get("/tasks", response_model=List[Task], tags=["Tasks"], summary="List all tasks")
def list_tasks():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT id, title, done FROM tasks")
    rows = cursor.fetchall()
    conn.close()

    return [Task(id=r[0], title=r[1], done=bool(r[2])) for r in rows]
~~~

المنطق:
1. فتح اتصال.
2. SELECT.
3. قراءة rows.
4. إغلاق الاتصال.
5. تحويل كل row إلى Pydantic model.

---

# 10. GET /tasks/{task_id}

~~~python
@app.get("/tasks/{task_id}", response_model=Task, tags=["Tasks"], summary="Get one task")
def get_task(task_id: int):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute(
        "SELECT id, title, done FROM tasks WHERE id = ?",
        (task_id,)
    )
    row = cursor.fetchone()
    conn.close()

    if row is None:
        raise HTTPException(
            status_code=404,
            detail=f"Task {task_id} not found"
        )

    return Task(
        id=row[0],
        title=row[1],
        done=bool(row[2])
    )
~~~

المهم هنا أن SQL يستخدم parameterized query عبر ? بدل تركيب قيمة المستخدم داخل النص.

---

# 11. POST /tasks

نموذج الإدخال:

~~~python
class TaskCreate(BaseModel):
    title: Optional[str] = None
~~~

التحقق:

~~~python
if not payload.title or not payload.title.strip():
    raise HTTPException(
        status_code=400,
        detail="Title is required and cannot be empty"
    )
~~~

الإدخال:

~~~python
cursor.execute(
    "INSERT INTO tasks (title, done) VALUES (?, ?)",
    (payload.title.strip(), 0),
)

new_id = cursor.lastrowid
conn.commit()
~~~

الناتج:

~~~json
{
  "id": 4,
  "title": "Buy milk",
  "done": false
}
~~~

---

# 12. PUT /tasks/{task_id}

نموذج التعديل:

~~~python
class TaskUpdate(BaseModel):
    title: Optional[str] = None
    done: Optional[bool] = None
~~~

يتم أولًا قراءة الحالة الحالية، ثم حساب القيم الجديدة، ثم:

~~~python
cursor.execute(
    "UPDATE tasks SET title = ?, done = ? WHERE id = ?",
    (new_title, int(new_done), task_id),
)
conn.commit()
~~~

بهذا يمكن تعديل title أو done أو الاثنين.

---

# 13. DELETE /tasks/{task_id}

~~~python
cursor.execute(
    "DELETE FROM tasks WHERE id = ?",
    (task_id,)
)
conn.commit()

if cursor.rowcount == 0:
    conn.close()
    raise HTTPException(
        status_code=404,
        detail=f"Task {task_id} not found"
    )
~~~

نجاح الحذف يعيد 204 No Content.

---

# 14. Swagger / OpenAPI

تم تحسين إنشاء FastAPI:

~~~python
app = FastAPI(
    title="Task API",
    version="1.0",
    description="A simple CRUD API for managing a to-do list, backed by SQLite.",
)
~~~

كما تمت إضافة tags وsummary وdocstrings، لذلك Swagger متاح على:

~~~text
http://localhost:8000/docs
~~~

---

# 15. التشغيل

وفق README الحالي:

~~~bash
git clone https://github.com/Yusufalshikhahmad1111/task-api.git
cd task-api
python -m venv venv
~~~

Windows:

~~~powershell
venv\Scripts\activate
~~~

ثم:

~~~bash
pip install fastapi uvicorn
uvicorn main:app --reload
~~~

العناوين الأساسية:

~~~text
http://localhost:8000
http://localhost:8000/health
http://localhost:8000/tasks
http://localhost:8000/docs
~~~

---

# 16. سجل كل Commit بالتفصيل

## 01 — 846a3ce — 2026-09-13 13:58 UTC
**الرسالة:** Stage 0: hello server

كانت نقطة البداية.

التغييرات:
- إنشاء .gitignore.
- إنشاء main.py.
- إنشاء FastAPI app.
- إنشاء GET /.

الكود الأساسي:

~~~python
from fastapi import FastAPI

app = FastAPI()

@app.get("/")
def read_root():
    return {"message": "Hello, World!"}
~~~

**النتيجة:** أول FastAPI server يعمل.

---

## 02 — 9900ef2 — 2026-09-13 14:07 UTC
**الرسالة:** Stage 1: root and health endpoints

تم استبدال Hello World بمعلومات المشروع:

~~~python
return {
    "name": "Task API",
    "version": "1.0.0",
    "endpoints": ["/tasks"]
}
~~~

وتمت إضافة:

~~~python
@app.get("/health")
def health_check():
    return {"status": "ok"}
~~~

**النتيجة:** Root + Health.

---

## 03 — 2b9dd57 — 2026-09-13 14:38 UTC
**الرسالة:** Stage 2: read endpoints with 404

تمت إضافة Task model:

~~~python
class Task(BaseModel):
    id: int
    title: str
    done: bool = False
~~~

والتخزين في الذاكرة:

~~~python
tasks_db = [
    Task(id=1, title="Learn FastAPI", done=False),
    Task(id=2, title="Build CRUD API", done=False),
    Task(id=3, title="Push to GitHub", done=False),
]
~~~

وتمت إضافة:
- GET /tasks
- GET /tasks/{task_id}
- 404 عندما لا توجد المهمة.

**النتيجة:** Read operations أصبحت موجودة.

---

## 04 — 9c87582 — 2026-09-13 15:31 UTC
**الرسالة:** Stage 3: create with validation

تمت إضافة TaskCreate:

~~~python
class TaskCreate(BaseModel):
    title: Optional[str] = None
~~~

وPOST /tasks.

التحقق:

~~~python
if not payload.title or not payload.title.strip():
    raise HTTPException(
        status_code=400,
        detail="Title is required and cannot be empty"
    )
~~~

وتوليد ID جديد من القائمة.

**النتيجة:** أصبح Create مدعومًا.

---

## 05 — 08fd404 — 2026-09-13 15:50 UTC
**الرسالة:** Stage 4: full CRUD

تمت إضافة:

~~~python
class TaskUpdate(BaseModel):
    title: Optional[str] = None
    done: Optional[bool] = None
~~~

ثم:
- PUT /tasks/{task_id}
- DELETE /tasks/{task_id}

**النتيجة:** اكتمل CRUD على التخزين المؤقت In-Memory.

---

## 06 — 9e3eea4 — 2026-09-13 16:02 UTC
**الرسالة:** Stage 5: Swagger UI documentation

تم تحسين FastAPI metadata:

~~~python
app = FastAPI(
    title="Task API",
    version="1.0",
    description="A simple CRUD API for managing a to-do list.",
)
~~~

وإضافة:
- tags
- summaries
- docstrings

كما تمت إضافة swagger1.png.

**النتيجة:** توثيق وتجربة الـAPI عبر Swagger.

---

## 07 — a031c61 — 2026-09-13 16:12 UTC
**الرسالة:** Stage 6: publish and docs

تم إنشاء README.md شامل.

احتوى على:
- Features
- Requirements
- Run instructions
- Endpoint table
- curl examples
- Swagger
- Project structure
- Notes

**النتيجة:** المشروع أصبح منظمًا وقابلًا للنشر والتسليم.

---

## 08 — 20aa020 — 2026-09-13 16:17 UTC
**الرسالة:** Fix README: complete docs

تم تحسين README وإضافة تفاصيل تشغيل كاملة:

~~~bash
git clone https://github.com/Yusufalshikhahmad1111/task-api.git
cd task-api
python -m venv venv
venv\Scripts\activate
pip install fastapi uvicorn
uvicorn main:app --reload
~~~

كما تم توثيق endpoints وأمثلة curl و404.

**النتيجة:** README أفضل، لكن المشروع وقتها كان لا يزال In-Memory.

---

# Week 3 — SQLite

## 09 — b12136b — 2026-10-14 23:34 UTC
**الرسالة:** Stage 0: create SQLite database

التغيير الفعلي في هذا الـcommit كان في .gitignore:

~~~text
tasks.db
~~~

أُضيفت حتى لا يتم تتبع ملف قاعدة البيانات المحلية.

**ملاحظة مهمة:** رغم أن رسالة الـcommit تقول create SQLite database، الـdiff نفسه لم يضف كود SQLite في main.py. كان هذا Commit تحضيريًا.

---

## 10 — 02f8131 — 2026-10-14 23:34 UTC
**الرسالة:** Stage 1: database read endpoints

هنا حدث الانتقال الحقيقي إلى SQLite.

تمت إضافة:

~~~python
import sqlite3

DB_PATH = "tasks.db"
~~~

وinit_db:

~~~python
def init_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            done BOOLEAN NOT NULL DEFAULT 0
        )
    """)
~~~

وتم نقل:
- GET /tasks
- GET /tasks/{task_id}

من list في الذاكرة إلى SQL SELECT.

**النتيجة:** بداية الـpersistent storage الحقيقي.

---

## 11 — 74b63f3 — 2026-10-14 23:50 UTC
**الرسالة:** Stage 2: insert into database

تم تحويل POST /tasks إلى SQLite:

~~~sql
INSERT INTO tasks (title, done) VALUES (?, ?)
~~~

ثم:

~~~python
new_id = cursor.lastrowid
conn.commit()
~~~

**النتيجة:** Create أصبح persistent.

---

## 12 — b4ae3ea — 2026-10-18 16:37 UTC
**الرسالة:** Stage 3: update and delete with SQL

تم نقل Update إلى:

~~~sql
UPDATE tasks SET title = ?, done = ? WHERE id = ?
~~~

ونقل Delete إلى:

~~~sql
DELETE FROM tasks WHERE id = ?
~~~

مع استخدام rowcount للتأكد من وجود المهمة.

**النتيجة:** أصبح CRUD كاملًا مع SQLite.

الصورة المنطقية الآن:

~~~text
POST   -> INSERT
GET    -> SELECT
PUT    -> UPDATE
DELETE -> DELETE
~~~

---

## 13 — b4e2394 — 2026-10-18 19:14 UTC
**الرسالة:** Stage 5: database documentation and final cleanup

تمت إضافة:

~~~text
tasks.db-journal
~~~

إلى .gitignore.

كما تمت إضافة:

~~~text
database.png
~~~

لتوثيق شكل قاعدة البيانات.

**النتيجة:** تحسين توثيق SQLite وتنظيف الملفات.

---

## 14 — 88f0420 — 2026-10-18 19:21 UTC
**الرسالة:** Fix README to reflect Week 3 SQLite database

تم تحديث README ليعكس:
- Week 3 بدل Week 2.
- SQLite persistent storage بدل In-Memory.
- قسم Database.
- Schema.
- SQL example.
- database.png.
- swagger1.png.

كما تم تحديث project structure والـnotes.

**النتيجة:** README الحالي متوافق مع النسخة SQLite.

---

# 17. ملاحظة مهمة عن ترقيم الـStages

الـGit history يحتوي على:

~~~text
Stage 0
Stage 1
Stage 2
Stage 3
Stage 5
~~~

ضمن Week 3، ولا يوجد Commit مستقل اسمه Stage 4.

لذلك لا يصح افتراض وجود Stage 4 في التاريخ إلا إذا كان المقصود خطوة غير مسجلة في Git.

كذلك Commit Week 3 Stage 0 لم ينفذ SQLite implementation نفسه؛ الكود الحقيقي بدأ في Stage 1.

---

# 18. خط زمني للمشروع

~~~text
2026-09-13
|
+-- Stage 0 ........ FastAPI Hello World
+-- Stage 1 ........ Root + Health
+-- Stage 2 ........ Read + 404
+-- Stage 3 ........ Create + validation
+-- Stage 4 ........ Update + Delete
+-- Stage 5 ........ Swagger/OpenAPI
+-- Stage 6 ........ Publish + README
+-- README fix ..... Docs cleanup
|
2026-10-14
|
+-- Week 3 Stage 0 . DB preparation / gitignore
+-- Week 3 Stage 1 . SQLite SELECT
+-- Week 3 Stage 2 . SQLite INSERT
|
2026-10-18
|
+-- Week 3 Stage 3 . SQLite UPDATE + DELETE
+-- Week 3 Stage 5 . DB docs + cleanup
+-- README fix ..... Week 3 + SQLite docs
~~~

---

# 19. نقاط القوة

- CRUD كامل.
- Pydantic models.
- Validation للعنوان.
- 404 handling.
- Status codes مناسبة: 201, 204, 400, 404.
- Swagger/OpenAPI.
- SQLite persistence.
- SQL parameterization.
- مراحل Git واضحة نسبيًا.
- README جيد لمشروع تعليمي.

---

# 20. النواقص الحالية

## لا يوجد requirements.txt

الاعتماد على تثبيت الحزم يدويًا:

~~~bash
pip install fastapi uvicorn
~~~

الأفضل لاحقًا إضافة requirements.txt.

## لا توجد Automated Tests

لا يوجد:
- pytest
- TestClient
- tests/

وهذا أهم نقص تقني حاليًا إذا كان الهدف تطوير المشروع خارج نطاق الواجب البسيط.

## كل شيء في main.py

لا توجد طبقات:
- routers
- services
- repositories
- database module
- schemas module

## لا توجد migrations

إنشاء الجدول يتم عبر CREATE TABLE IF NOT EXISTS فقط.

## لا يوجد authentication

أي عميل قادر على الوصول للـAPI يستطيع CRUD.

## لا يوجد pagination/filter/search

GET /tasks يعيد جميع المهام.

## SQLite connection management بسيط

كل endpoint يفتح ويغلق connection يدويًا.

---

# 21. التقييم النهائي

المشروع **ناجح جدًا كنموذج تعليمي صغير**، ومسار التطور فيه منطقي:

~~~text
FastAPI
  ↓
Routing
  ↓
Pydantic
  ↓
Read
  ↓
Create
  ↓
Update/Delete
  ↓
Validation + Errors
  ↓
Swagger
  ↓
SQLite
  ↓
Persistent CRUD
~~~

النسخة الحالية تحقق النطاق الأساسي بشكل واضح، لكنها ليست Production-ready.

### الحالة الحالية

~~~text
✅ FastAPI
✅ Pydantic
✅ CRUD
✅ Validation
✅ 404
✅ HTTP status codes
✅ Swagger
✅ SQLite
✅ SELECT
✅ INSERT
✅ UPDATE
✅ DELETE
✅ Database documentation

❌ Tests
❌ requirements file
❌ migrations
❌ auth
❌ pagination/filtering
❌ separated architecture
❌ CI/CD
~~~

**الخلاصة:** المستودع يمثل رحلة تعليمية واضحة من Hello World إلى CRUD API persistent باستخدام SQLite، وسجل الـ14 Commit يثبت هذا التطور فعليًا من خلال التغييرات البرمجية وليس فقط عناوين الـCommits.
