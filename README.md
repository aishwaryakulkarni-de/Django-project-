# Student Management System

A small Django project for learning how a real app is put together. It uses Django, Django REST Framework, SQLite, and JWT authentication.

You can record departments, teachers, courses, students, enrollments, and grades. A score such as `92` is stored as the letter `A` automatically.

## Run it

From this folder:

```powershell
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python manage.py migrate
.\.venv\Scripts\python manage.py seed_demo
.\.venv\Scripts\python manage.py runserver
```

Then open [http://127.0.0.1:8000/](http://127.0.0.1:8000/).

| Role | Username | Password | What they can do |
| --- | --- | --- | --- |
| Admin | `admin` | `AdminPass123` | Create and edit every record. Also signs in at `/admin/`. |
| Student | `alice` | `AlicePass123` | API token login, and the student portal at `/student/login/`. |
| Student | `bob` | `BobPass12345` | Same as Alice. Bob is enrolled in CS101 with no grade yet. |

Student browser pages (session login, not JWT):

- [http://127.0.0.1:8000/student/login/](http://127.0.0.1:8000/student/login/)
- [http://127.0.0.1:8000/student/](http://127.0.0.1:8000/student/) — courses and grades after login

The virtual environment is already in `.venv`. If you are on a new machine, create it first with `python -m venv .venv`.

Run the tests with:

```powershell
.\.venv\Scripts\python manage.py test
```

## Project map

```text
manage.py                 Django's command line
config/                   Project settings, root URLs, home page
  settings.py             SQLite, installed apps, JWT lifetimes
  urls.py                 Sends each URL to the right app
  pagination.py           10 rows per page
accounts/                 JWT auth plus the student HTML portal
  portal_views.py         Session login, logout, and student dashboard
  forms.py                Student login form
  portal_urls.py          /student/login/, /student/, /student/logout/
academics/                Departments, teachers, courses, students, enrollments, grades
  models.py               The database tables
  serializers.py          Translate models to and from JSON
  views.py                The API actions
  permissions.py          Staff may write. Students may read, enroll themselves, and drop an ungraded course.
  filters.py              django-filter rules for courses and grades
  grading.py              Letter grades and GPA
  admin.py                The /admin/ screens
templates/                Home page, base layout, student login and dashboard
static/css/home.css       Styles for the HTML pages
db.sqlite3                Created by migrate. Not in git.
```

Django splits a project into **apps**. `accounts` answers "who is this person?" `academics` answers "what is this school record?" `config` only wires them together.

The student portal uses **session login** (cookies) and Django templates. The API still uses **JWT**. Staff keep using `/admin/`.

## How the data connects

```text
Department
   |-- Teacher
   |-- Course ---- Teacher
   |-- Student ---- User (login)
           |
           Enrollment ---- Course
                |
                Grade (one score, letter is calculated)
```

- **Foreign key**: a course belongs to one department. A department has many courses. A teacher belongs to one department, and a course may point at one teacher from that same department.
- **One-to-one**: a student has one login user, and an enrollment has at most one grade.
- **PROTECT**: you cannot delete a department that still has courses. Django refuses instead of deleting the courses by accident.
- **Unique constraint**: the same student cannot be enrolled twice in the same course in the same term.

Letter cutoffs live in `academics/grading.py`: A from 90, B from 80, C from 70, D from 60, otherwise F. GPA is credit-weighted. Ungraded enrollments are left out.

## API

Every route except register and token requires a header:

```http
Authorization: Bearer <access token>
```

| Method | URL | Who |
| --- | --- | --- |
| POST | `/api/auth/register/` | Anyone. Creates a login, not a student profile. |
| POST | `/api/auth/token/` | Anyone with a username and password. Returns `access` and `refresh`. |
| POST | `/api/auth/token/refresh/` | Anyone with a refresh token. Returns a new access token and a new refresh token. The old refresh token is blacklisted. |
| POST | `/api/auth/logout/` | Signed-in user. Send `{"refresh": "..."}` to blacklist that refresh token. |
| GET | `/api/auth/me/` | The signed-in user. |
| GET, POST, PATCH, DELETE | `/api/departments/` | Read: any signed-in user. Write: staff. |
| GET, POST, PATCH, DELETE | `/api/teachers/` | Read: any signed-in user. Write: staff. Filter with `?department=<id>`. |
| GET, POST, PATCH, DELETE | `/api/courses/` | Same. Filter with django-filter: `?department=<id>` or `?teacher=<id>`. A course may include `"teacher": <id>`. |
| GET, POST, PATCH, DELETE | `/api/students/` | Students only see themselves. Only staff may create or edit a student. |
| GET | `/api/students/me/` | The signed-in student's profile and GPA. |
| GET, POST, PATCH, DELETE | `/api/enrollments/` | Students see their own. A student may enroll themselves and drop an ungraded enrollment. Staff may manage every enrollment. Filter with `?student=` or `?course=`. |
| GET, POST, PATCH, DELETE | `/api/grades/` | Students only see their own. Only staff may create or change a grade. Filter with django-filter: `?letter=A`, `?score_min=80`, `?student=<id>`, `?course=<id>`. |
| GET | `/api/grades/me/` | The signed-in student's grades. |

Lists are paginated. Use `?page=2`, `?page_size=20` (max 50), `?search=calculus`, and `?ordering=code`.

Course and grade list filters use `django-filter` (`academics/filters.py`). Examples:

- `/api/courses/?department=1`
- `/api/grades/?letter=A`
- `/api/grades/?score_min=80`

The browsable API at `/api/` is a built-in HTML form for trying routes. Log in at `/admin/` first if you want to click around without setting a token. API clients should use the Bearer token.

### Get a token

```powershell
curl.exe -X POST http://127.0.0.1:8000/api/auth/token/ `
  -H "Content-Type: application/json" `
  -d "{\"username\": \"alice\", \"password\": \"AlicePass123\"}"
```

### Read Alice's profile

```powershell
curl.exe http://127.0.0.1:8000/api/students/me/ `
  -H "Authorization: Bearer PASTE_ACCESS_TOKEN"
```

### Staff: add a department

```powershell
curl.exe -X POST http://127.0.0.1:8000/api/departments/ `
  -H "Authorization: Bearer PASTE_ADMIN_ACCESS_TOKEN" `
  -H "Content-Type: application/json" `
  -d "{\"name\": \"Physics\", \"code\": \"phy\", \"description\": \"Mechanics and waves.\"}"
```

`phy` is stored as `PHY`.

### Staff: add a student

This creates the login and the student record together.

```json
{
  "username": "cara",
  "password": "CaraPass123",
  "email": "cara@school.test",
  "first_name": "Cara",
  "last_name": "Diaz",
  "student_number": "s1003",
  "department": 1,
  "enrollment_year": 2025
}
```

POST that JSON to `/api/students/` with the admin token. Then enroll the student:

```json
{
  "student": 3,
  "course": 1,
  "semester": "Fall",
  "year": 2026
}
```

POST to `/api/enrollments/`. Semester must be `Fall`, `Spring`, or `Summer`. Then record a grade:

```json
{ "enrollment": 1, "score": 85, "remarks": "Good midterm." }
```

POST to `/api/grades/`. The response includes `"letter": "B"`. You do not send the letter.

## What each layer is for

1. **Model** (`models.py`) describes a table and the rules that must always be true.
2. **Migration** is the history of table changes. `migrate` applies it to `db.sqlite3`.
3. **Serializer** checks incoming JSON and chooses which fields go out.
4. **ViewSet** is the list, create, retrieve, update, and delete logic for one model.
5. **Router** turns a ViewSet into URLs so you do not write each path by hand.
6. **Permission** decides whether this user may do this action.
7. **Admin** is Django's built-in back office. It uses the same models as the API.

An access token lasts 60 minutes. A refresh token lasts 7 days. Send the refresh token to `/api/auth/token/refresh/` to get a new access token without asking for the password again. After refresh, the old refresh token is blacklisted. Call `POST /api/auth/logout/` with the refresh token to log out. An expired access token returns `401` until you refresh.

### Staff: add a teacher

```json
{
  "name": "Meera Shah",
  "email": "meera.shah@school.test",
  "department": 1
}
```

POST that JSON to `/api/teachers/` with the admin token. Then assign the teacher to a course in the same department:

```json
{ "teacher": 1 }
```

PATCH `/api/courses/1/` with the admin token. A teacher from another department is rejected.

### Student: enroll yourself

With Alice's token, POST to `/api/enrollments/`. The student id can be omitted, and the API uses Alice's own profile.

```json
{ "course": 1, "semester": "Spring", "year": 2026 }
```

Alice may delete that enrollment while it has no grade. She cannot enroll Bob, change the enrollment, or create a grade.

### Filter grades and courses

With a staff token:

```powershell
curl.exe "http://127.0.0.1:8000/api/grades/?letter=A" -H "Authorization: Bearer PASTE_TOKEN"
curl.exe "http://127.0.0.1:8000/api/grades/?score_min=80" -H "Authorization: Bearer PASTE_TOKEN"
curl.exe "http://127.0.0.1:8000/api/courses/?department=1" -H "Authorization: Bearer PASTE_TOKEN"
```

### Refresh and logout

```powershell
# New access token from the refresh token
curl.exe -X POST http://127.0.0.1:8000/api/auth/token/refresh/ `
  -H "Content-Type: application/json" `
  -d "{\"refresh\": \"PASTE_REFRESH_TOKEN\"}"

# Logout: blacklist the refresh token (send a still-valid access token too)
curl.exe -X POST http://127.0.0.1:8000/api/auth/logout/ `
  -H "Authorization: Bearer PASTE_ACCESS_TOKEN" `
  -H "Content-Type: application/json" `
  -d "{\"refresh\": \"PASTE_REFRESH_TOKEN\"}"
```

After logout, the same refresh token can no longer create access tokens.

### Student portal pages

1. Open [http://127.0.0.1:8000/student/login/](http://127.0.0.1:8000/student/login/).
2. Sign in as `alice` / `AlicePass123`.
3. You are sent to `/student/`, which lists Alice's courses, teachers, scores, letters, and GPA.
4. Use **Log out** in the header to end the browser session.

Staff accounts such as `admin` cannot use this login. They belong on `/admin/`.

## Ideas to try next

- Let a student enroll in a course from the HTML dashboard.
- Add password change for the student portal.
