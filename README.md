# CarePoint – AI-Powered Hospital Management System

CarePoint is a full-stack web application that digitizes hospital operations: patient registration, appointments, clinical records, inpatient/bed management, lab diagnostics, billing, pharmacy inventory, and AI-assisted administrative analytics, all behind role-based access control.

> **AI disclaimer:** AI features are for **administrative support only**. They do not diagnose patients, prescribe medication, or replace clinicians. All AI output must be reviewed by a human before action.

---

## Table of Contents

1. [Objectives](#1-objectives)
2. [Technology Stack](#2-technology-stack)
3. [User Roles & Permissions](#3-user-roles--permissions)
4. [Modules & Features](#4-modules--features)
5. [Cross-Cutting Features](#5-cross-cutting-features)
6. [Routes](#6-routes)
7. [Project Structure](#7-project-structure)
8. [System Architecture](#8-system-architecture)
9. [Application Workflow](#9-application-workflow)
10. [Database Design](#10-database-design)
11. [Security & Data Protection](#11-security--data-protection)
12. [Configuration](#12-configuration)
13. [Setup & Run](#13-setup--run)
14. [Testing](#14-testing)
15. [Development Roadmap](#15-development-roadmap)
16. [Expected Outcome](#16-expected-outcome)

---

## 1. Objectives

- Digitize hospital administration and daily operations.
- Simplify patient registration and appointment booking.
- Manage doctors, staff, departments, wards, and patient records.
- Support clinical workflows: consultations, prescriptions, lab orders and results.
- Organize billing, insurance, invoices, and pharmacy inventory.
- Provide AI-assisted analytics and report generation.
- Enforce role-based access, privacy, and auditability.

---

## 2. Technology Stack

| Layer | Technology |
|---|---|
| Frontend | Next.js 16 (App Router), React, TypeScript, Tailwind CSS, Lucide Icons |
| Legacy / Admin SSR | Jinja2, Bootstrap 5, HTMX, Alpine.js, Chart.js |
| Real-time | Flask-SocketIO (live queue & bed updates) |
| Backend | Python 3.11+, Flask (Blueprints, application factory) |
| Auth & forms | Flask-Login, Flask-WTF (CSRF), Werkzeug password hashing |
| Database & ORM | MySQL 8, Flask-SQLAlchemy, Flask-Migrate (Alembic), PyMySQL |
| Background jobs | APScheduler (reminders, stock alerts, async reports) |
| Email | Flask-Mail (SMTP) for reminders and password resets |
| Reports / QR / export | ReportLab or WeasyPrint (PDF), CSV export, `qrcode` |
| AI layer | Pluggable LLM SDK (`google-genai` / `openai`) + Pydantic (API key in `.env`) |
| Config & Containers | python-dotenv, Docker & Docker Compose |
| Testing | pytest |
| Production server | Gunicorn (eventlet/gevent) behind Nginx |
| IDE / VCS | PyCharm, Git and GitHub |

---

## 3. User Roles & Permissions

| Role | Description | Created by |
|---|---|---|
| **Admin** | Full control of hospital operations, users, settings, audit logs | Authorized setup / seed script |
| **Doctor** | Schedules, patient records, consultations, prescriptions, lab orders | Admin |
| **Patient** | Self-service registration, appointments, history, bills | Public registration |
| **Receptionist** | Front desk: registration, appointments, walk-ins, admissions desk | Admin |
| **Nurse** | Vitals, ward patients, bed status, medication administration notes | Admin |
| **Lab Technician** | Lab orders, sample tracking, result entry | Admin |
| **Billing Staff** | Invoices, payments, insurance claims | Admin |
| **Pharmacist** | Medicines, stock, prescription dispensing, suppliers | Admin |
| **AI Assistant** | Not a login role; a feature set available to authorized roles (Admin by default, others by permission) | n/a |

**Single login:** all users sign in at `/login`; the system reads the role from the `users` table and redirects to the matching dashboard.

Access is enforced with a `@role_required(...)` decorator on every protected route. Doctors only see their own patients; patients only see their own data.

---

## 4. Modules & Features

### Module 1: Admin
**Pages:** Dashboard, Manage Doctors, Patients, Staff, Departments, Appointments, Wards & Beds, Users & Roles, Reports & Analytics, Audit Logs, System Settings

- Hospital statistics (patients, appointments, revenue, bed occupancy).
- Add, update, deactivate doctors, staff, and departments.
- View and manage patient information.
- Monitor and override appointments.
- Create and manage user accounts, reset passwords, activate/deactivate users.
- View the audit log (who did what, when).
- Configure system settings (hospital name, working hours, slot length, tax rate).
- Export reports to PDF/CSV.

### Module 2: Doctor
**Pages:** Dashboard, Schedule, Appointments, Patient Records, Consultation Notes, Prescriptions, Lab Orders, Profile

- View assigned appointments and today's queue.
- Manage availability, working hours, leave and time-off.
- Access authorized patient records and visit history.
- Add consultation notes, diagnosis entries, and follow-up dates.
- Write prescriptions (sent to the pharmacy queue).
- Order lab tests and review results.
- Record patient vitals review and allergies flagged.

### Module 3: Patient
**Pages:** Registration, Login, Dashboard, Book Appointment, My Appointments, Medical History, Prescriptions, Lab Reports, Billing & Payments, Profile, Feedback

- Create an account, verify email, reset forgotten password.
- Update personal information and emergency contact.
- Browse doctors by department/specialty and see available slots.
- Book, **reschedule, and cancel** appointments; see status.
- View medical history, prescriptions, and lab reports.
- View and **download invoices (PDF)**; pay online (gateway-ready).
- Submit feedback and ratings for a visit.

### Module 4: Receptionist
**Pages:** Dashboard, Patient Registration, Patient Search, Appointment Management, Walk-in & Queue, Admissions

- Register new patients (including walk-ins) and search records.
- Schedule, reschedule, cancel appointments; update status.
- Manage the daily queue and token numbers.
- Handle patient admission and discharge requests.
- Print appointment slips and patient ID cards.

### Module 5: Nurse & Ward Management *(new)*
**Pages:** Ward Dashboard, Bed Management, Admissions, Vitals

- Maintain wards, rooms, and beds with live availability.
- Admit, transfer, and discharge inpatients.
- Record vitals (BP, pulse, temperature, SpO₂, weight) per visit/admission.
- Add nursing notes and medication-administration records.

### Module 6: Laboratory *(new)*
**Pages:** Lab Dashboard, Test Catalog, Orders, Results

- Maintain a catalog of tests with price and reference ranges.
- Receive doctor orders, track sample status (ordered → collected → processing → completed).
- Enter results; flag out-of-range values; attach report files.
- Push completed results to doctor and patient views and to billing.

### Module 7: AI Assistant
**Pages:** Hospital AI Assistant, AI Analytics, Appointment Insights, AI Report Generator

- Answer general hospital administrative questions.
- Summarize authorized, **de-identified** hospital information.
- Identify appointment trends (peak hours, no-show rates, department load).
- Generate administrative reports (daily, weekly, monthly) with export.
- Provide insights on revenue, bed occupancy, and pharmacy stock.
- Keep a log of AI queries for auditing; show a visible disclaimer on every output.

### Module 8: Billing
**Pages:** Billing Dashboard, Invoice Management, Payments, Insurance Claims, Refunds

- Generate invoices from consultations, lab tests, pharmacy sales, and admissions.
- Apply taxes and discounts; track payment status (pending, partial, paid, refunded).
- Record payments (cash, card, UPI/online) and issue receipts.
- Manage insurance providers, policies, and claim status.
- Process refunds with reason and approval.
- Financial summaries and export.

### Module 9: Pharmacy
**Pages:** Pharmacy Dashboard, Medicines, Prescription Queue, Stock Alerts, Suppliers, Purchase Orders

- Maintain medicine inventory with batch number and **expiry date**.
- Dispense doctor prescriptions and reduce stock automatically.
- Low-stock and **near-expiry** alerts.
- Manage suppliers and purchase orders; record stock-in on receipt.
- Full stock transaction history.

---

## 5. Cross-Cutting Features

These were missing from the original plan and are now part of the project scope.

**Authentication & accounts**
- Forgot/reset password via emailed token; email verification for patients.
- Change password and profile pages for every role.
- Session timeout, "remember me" (optional), and account lockout after repeated failed logins.
- Optional two-factor authentication for Admin.
- Secure first-admin creation via a one-time seed command (`flask seed-admin`).

**Appointments**
- Slot-based scheduling with double-booking prevention.
- Status lifecycle: `scheduled → confirmed → checked-in → completed / cancelled / no-show`.
- Email/SMS reminders and confirmation notifications.
- Waitlist and walk-in token queue.

**Data handling**
- Search, filter, sort, and pagination on all list pages.
- Export to CSV/PDF where relevant.
- Soft delete (deactivate) instead of hard delete for clinical and financial records.
- Patient file attachments (reports, scans) with type and size validation.

**Auditing & compliance**
- `audit_logs` table recording user, action, entity, timestamp, and IP.
- Access logging for patient record views.
- Data retention and backup procedure documented.

**Notifications**
- In-app notification center plus email (SMTP) for reminders, results ready, low stock, and invoice due.

**UX & platform**
- Custom 403 / 404 / 500 error pages.
- Flash messages and client-side + server-side form validation.
- Responsive layout (Bootstrap) and accessible forms.
- Dashboard charts (Chart.js).
- Structured logging to file.
- Environment-based configuration (`.env`), never committed.
- Internal JSON endpoints (REST-style) for charts and AJAX actions.

---

## 6. Routes

### Public
| Route | Page | Status |
|---|---|---|
| `/` | Landing page | Implemented |
| `/login` | Login | Implemented |
| `/admin` | Admin dashboard (UI) | Implemented |
| `/register` | Patient registration | Planned |
| `/forgot-password`, `/reset-password/<token>` | Password recovery | Planned |
| `/verify-email/<token>` | Email verification | Planned |
| `/logout` | Logout | Planned |

### Admin
`/admin/doctors`, `/admin/patients`, `/admin/staff`, `/admin/departments`, `/admin/appointments`, `/admin/wards`, `/admin/users`, `/admin/reports`, `/admin/audit-logs`, `/admin/settings`

### Doctor
`/doctor/dashboard`, `/doctor/schedule`, `/doctor/appointments`, `/doctor/patients`, `/doctor/consultations`, `/doctor/prescriptions`, `/doctor/lab-orders`, `/doctor/profile`

### Patient
`/patient/dashboard`, `/patient/appointments`, `/patient/appointments/<id>/cancel`, `/patient/history`, `/patient/prescriptions`, `/patient/lab-reports`, `/patient/billing`, `/patient/invoices/<id>/pdf`, `/patient/feedback`, `/patient/profile`

### Receptionist
`/receptionist/dashboard`, `/receptionist/patients`, `/receptionist/appointments`, `/receptionist/queue`, `/receptionist/admissions`

### Nurse / Ward
`/nurse/dashboard`, `/nurse/beds`, `/nurse/admissions`, `/nurse/vitals`

### Laboratory
`/lab/dashboard`, `/lab/tests`, `/lab/orders`, `/lab/results`

### AI
`/ai/assistant`, `/ai/analytics`, `/ai/appointments`, `/ai/reports`

### Billing & Pharmacy
`/billing/dashboard`, `/billing/invoices`, `/billing/payments`, `/billing/insurance`, `/billing/refunds`, `/pharmacy`, `/pharmacy/medicines`, `/pharmacy/prescriptions`, `/pharmacy/alerts`, `/pharmacy/suppliers`, `/pharmacy/purchase-orders`

*Only `/`, `/login`, and `/admin` are implemented today. All other routes are the planned structure.*

---

## 7. Project Structure

Blueprints keep each module isolated and maintainable.

```text
Hospital Managment/
│
├── app.py                    # entry point
├── config.py                 # config classes (dev / prod / test)
├── extensions.py             # db, migrate, login_manager, mail, csrf, socketio
├── requirements.txt
├── docker-compose.yml        # Flask + MySQL 8 + Adminer/Redis
├── .env.example              # sample environment variables
├── .gitignore
├── README.md
│
├── migrations/               # Alembic migrations (Flask-Migrate)
│
├── database/
│   ├── schema.sql            # reference CREATE TABLE statements
│   └── seed.sql              # departments, test catalog, sample data
│
├── app/
│   ├── __init__.py           # create_app() factory
│   ├── models/               # SQLAlchemy models
│   ├── auth/                 # login, register, reset password
│   ├── admin/
│   ├── doctor/
│   ├── patient/
│   ├── receptionist/
│   ├── nurse/
│   ├── lab/
│   ├── billing/
│   ├── pharmacy/
│   ├── ai/                   # routes + LLM service + Pydantic de-identification
│   ├── jobs/                 # APScheduler background tasks
│   ├── utils/                # decorators, validators, pdf, qr, mailer, audit
│   └── errors.py
│
├── static/
│   ├── css/style.css
│   ├── js/script.js
│   ├── uploads/              # validated patient files (outside VCS)
│   └── images/
│
├── templates/
│   ├── base.html
│   ├── index.html
│   ├── login.html
│   ├── register.html
│   ├── forgot_password.html
│   ├── errors/               # 403.html, 404.html, 500.html
│   ├── admin/                # dashboard, doctors, patients, staff, departments,
│   │                         # appointments, wards, users, reports, audit_logs, settings
│   ├── doctor/               # dashboard, schedule, appointments, patients,
│   │                         # consultations, prescriptions, lab_orders
│   ├── patient/              # dashboard, appointments, history, prescriptions,
│   │                         # lab_reports, billing, feedback, profile
│   ├── receptionist/         # dashboard, patients, appointments, queue, admissions
│   ├── nurse/                # dashboard, beds, admissions, vitals
│   ├── lab/                  # dashboard, tests, orders, results
│   ├── ai/                   # assistant, analytics, appointment_insights, reports
│   ├── billing/              # dashboard, invoices, payments, insurance, refunds
│   └── pharmacy/             # dashboard, medicines, prescriptions, stock_alerts,
│                             # suppliers, purchase_orders
│
└── tests/
    ├── test_auth.py
    ├── test_appointments.py
    ├── test_billing.py
    └── test_rbac.py
```

---

## 8. System Architecture

Three-layer architecture:

**Presentation layer** – HTML, CSS, Bootstrap 5, HTMX, Alpine.js, Chart.js, and Jinja templates render pages, live fragments, and charts.

**Application layer** – Flask routes (organized as Blueprints) run business logic, authentication, role-based authorization, SocketIO real-time updates, APScheduler jobs, PDF/QR generation, and the AI service.

**Database layer** – MySQL 8 stores all data; Flask accesses it via Flask-SQLAlchemy ORM and Flask-Migrate (Alembic) with parameterized queries.

```text
        USER / WEB BROWSER
                |
   HTML + CSS + Bootstrap + JavaScript
                |
          FLASK SERVER
   (Blueprints, Auth, RBAC, Audit)
                |
   +------+------+------+------+------+
   |      |      |      |      |      |
 Admin  Doctor Patient Recept. Nurse  Lab ... Billing/Pharmacy
   |      |      |      |      |      |
   +------+------+------+------+------+
                |
          MYSQL DATABASE
                |
  Patients · Appointments · Clinical · Billing · Pharmacy · Audit

   AI SUPPORT LAYER (reads de-identified data)
     Analytics · Insights · Report generation
```

---

## 9. Application Workflow

1. **Public access** – visitor sees the landing page and chooses Login or Register.
2. **Registration** – patient registers, verifies email, and logs in.
3. **Authentication** – credentials are validated, failed attempts are counted, the role is identified, and the user is redirected to their dashboard.
4. **Role-based operations**
   - Admin manages users, departments, wards, and settings.
   - Receptionist registers patients and books appointments or admissions.
   - Doctor consults, writes notes and prescriptions, and orders lab tests.
   - Lab technician processes orders and uploads results.
   - Pharmacist dispenses prescriptions and updates stock.
   - Billing staff generates invoices, records payments, and handles insurance.
   - Patient views appointments, reports, prescriptions, and bills.
5. **Database operations** – every request is authorized, validated, and executed with parameterized queries; sensitive actions are written to `audit_logs`.
6. **Notifications** – confirmations, reminders, and alerts are sent by email and in-app.
7. **AI assistance** – authorized users query de-identified data; AI returns summaries and reports; a human reviews before action.
8. **Logout** – session ends; protected pages require login again.

---

## 10. Database Design

| Table | Purpose |
|---|---|
| `users` | Credentials, role, status, failed-login count, email-verified flag |
| `password_resets` | Reset tokens and expiry |
| `patients` | Patient profile, emergency contact, blood group, allergies |
| `doctors` | Doctor profile, specialization, department, fees |
| `staff` | Employee details and role |
| `departments` | Hospital departments |
| `doctor_schedules` | Weekly availability and slot length |
| `doctor_leaves` | Time-off and unavailability |
| `appointments` | Bookings, status, token number |
| `consultations` | Notes, diagnosis, follow-up date |
| `vitals` | Recorded vitals per visit/admission |
| `medical_records` | Patient history and attachments |
| `allergies` | Patient allergy records |
| `prescriptions` | Prescription header (doctor, patient, consultation) |
| `prescription_items` | Medicines, dosage, duration per prescription |
| `lab_tests` | Test catalog, price, reference range |
| `lab_orders` | Ordered tests and sample status |
| `lab_results` | Results, flags, report file |
| `wards` | Ward definitions and type |
| `beds` | Bed number, ward, status |
| `admissions` | Admission, transfer, and discharge records |
| `invoices` | Billing header, totals, tax, discount, status |
| `invoice_items` | Line items (consultation, lab, pharmacy, bed) |
| `payments` | Payment transactions and method |
| `refunds` | Refund requests and approvals |
| `insurance_providers` | Insurance companies |
| `insurance_claims` | Claims, amounts, status |
| `medicines` | Inventory, batch, expiry, reorder level |
| `stock_transactions` | Stock in/out history |
| `suppliers` | Pharmacy suppliers |
| `purchase_orders` | Orders to suppliers and receipt status |
| `notifications` | In-app notifications |
| `feedback` | Patient ratings and comments |
| `audit_logs` | User actions, entity, timestamp, IP |
| `ai_query_logs` | AI prompts/responses metadata for auditing |
| `system_settings` | Hospital configuration values |

The schema uses primary keys, foreign keys, `NOT NULL`/`UNIQUE`/`CHECK` constraints, indexes on search columns (patient name, phone, appointment date), and `ON DELETE` rules chosen to protect clinical and financial history.

---

## 11. Security & Data Protection

- Hash passwords (Werkzeug/bcrypt); never store plain text.
- Role-based access control on every protected route; object-level checks (a patient can only open their own records).
- CSRF protection on all forms; secure, `HttpOnly`, `SameSite` session cookies.
- Server-side validation and sanitization of all input.
- Parameterized SQL queries only (no string-built SQL).
- Login rate limiting, account lockout, and session timeout.
- File uploads: allowed types, size limits, randomized filenames, stored outside the code path.
- **AI privacy:** strip names, phone numbers, addresses, and IDs before data reaches any AI prompt; never send raw clinical notes; log AI usage.
- Audit logging of sensitive reads and all writes.
- Secrets in `.env`; `.env` excluded from Git.
- HTTPS in production; database user with least privilege.
- Regular database backups and a tested restore procedure.

---

## 12. Configuration

Copy `.env.example` to `.env` and fill in values:

```env
FLASK_ENV=development
SECRET_KEY=change-me

DB_HOST=localhost
DB_PORT=3306
DB_USER=carepoint_user
DB_PASSWORD=change-me
DB_NAME=carepoint

MAIL_SERVER=smtp.example.com
MAIL_PORT=587
MAIL_USERNAME=
MAIL_PASSWORD=
MAIL_DEFAULT_SENDER=noreply@carepoint.local

```

---

## 13. Setup & Run

### Requirements
- Python 3.11 or newer
- MySQL Server 8 and MySQL Workbench
- PyCharm (or any editor)
- Modern web browser

### Install

```bash
git clone <your-repo-url>
cd "Hospital Managment"

python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate

python -m pip install -r requirements.txt
```

Suggested `requirements.txt`:

```text
Flask
Flask-Login
Flask-WTF
Flask-Mail
Flask-SQLAlchemy
Flask-Migrate
Flask-SocketIO
PyMySQL
python-dotenv
Werkzeug
APScheduler
pydantic
qrcode[pil]
reportlab
pytest
gunicorn
```

### Set up the database

Option A — Docker Compose (recommended):
```bash
docker compose up -d db
flask db upgrade
```

Option B — Local MySQL 8:
```bash
mysql -u root -p -e "CREATE DATABASE carepoint CHARACTER SET utf8mb4;"
flask db upgrade
```

### Create the first admin

```bash
flask seed-admin
```

### Start the app

```bash
python app.py
```

- Home: http://127.0.0.1:5000/
- Login: http://127.0.0.1:5000/login
- Admin dashboard: http://127.0.0.1:5000/admin

### Production (outline)

```bash
gunicorn -w 4 "app:create_app()"
```

Run behind Nginx with HTTPS, `FLASK_ENV=production`, and a strong `SECRET_KEY`.

For a hosted deployment, set `DATABASE_URL` to a persistent MySQL-compatible
database and keep `SECRET_KEY` stable across deploys. For TiDB Cloud, use its
MySQL connection details and enable TLS with `DB_SSL=1`. Initialize an empty
database with `flask --app wsgi:app init-db` using the deployment environment.
This creates tables without adding demo users.

For the Render Docker service, saving a TiDB connection as
`CAREPOINT_TIDB_URL` stages it until a deploy of this code. The container then
uses that connection in preference to `DATABASE_URL` and initializes missing
tables before serving requests. The startup step creates schema only.

Before switching an existing site, back up and migrate any accounts and records
that still exist in its old database. Verify the database with `/api/ready`, then
sign in with a test account, redeploy, and check that the same browser can still
open the dashboard. Cookies issued before the account-bound session update require
one fresh sign-in.

---

## 14. Testing

```bash
pytest
```

Test coverage targets: authentication and lockout, role-based access (403 on forbidden routes), appointment conflict prevention, invoice totals, stock deduction on dispensing, and AI de-identification.

---

## 15. Development Roadmap

| Phase | Work | Status |
|---|---|---|
| 1 | Project setup and environment | Completed |
| 2 | Landing page | Completed |
| 3 | Login page UI | Completed |
| 4 | Patient registration + password recovery UI | Completed |
| 5 | Admin dashboard and module UIs | Completed |
| 6 | Remaining role-based UIs (doctor, patient, receptionist, nurse, lab, billing, pharmacy) | Completed |
| 7 | MySQL database design (schema + seed) | Completed |
| 8 | Flask backend integration (Blueprints, CRUD) | Completed |
| 9 | Authentication, authorization, audit logging | Completed |
| 10 | Appointments engine, notifications, PDF/CSV export | Completed |
| 11 | AI functionality with de-identification | Completed |
| 12 | Testing and validation | Completed |
| 13 | Deployment and documentation | Completed |

---

## 16. Expected Outcome

A centralized platform covering hospital administration, patient services, clinical workflows, inpatient management, laboratory, billing and insurance, pharmacy inventory, and AI-assisted reporting.

The project demonstrates practical skills in:

- Python and Flask development (Blueprints, application factory)
- MySQL schema design and database integration
- Frontend development with Bootstrap and JavaScript
- REST-style routing and AJAX
- Authentication, authorization, and auditing
- Secure handling of sensitive data
- AI-assisted data analysis with privacy safeguards
- Testing and deployment

**Project:** CarePoint – AI-Powered Hospital Management System
**Type:** Full-Stack Web Application
**Backend:** Python Flask  |  **Database:** MySQL  |  **Frontend:** HTML, CSS, Bootstrap, JavaScript
