# TrekMate : Trekking Management Application
TrekMate is a role-based web application for managing trekking events,
staff assignments, and participant bookings. It supports three roles:
**Admin**, **Trek Staff**, and **Trekker (User)**.

## Features

### Admin

-   View dashboard counts for treks, trekkers, staff, and bookings.
-   Create, edit, approve, and remove trekking events.
-   Create staff accounts and manage staff status.
-   Assign staff members to trekking events.
-   Search and view trekking and user information.
-   View activity statistics and booking information.

### Trek Staff

-   Log in using an account created by the Admin.
-   View treks assigned to their account.
-   View participants registered for assigned treks.
-   Update available slots and trek status.
-   Manage only their assigned treks.

### Trekker (User)

-   Register and log in.
-   Browse available treks and view trek information.
-   Book an open trek, subject to available capacity.
-   View and cancel their own bookings.
-   Update profile information.
-   Export booking history as a CSV file through an asynchronous job.

### supporting features

-   **Redis:** caches the open-treks API response for a short period
    (default: 300 seconds).
-   **Celery:** handles booking-history CSV exports and scheduled email
    jobs.
-   **Daily reminders:** scheduled for 08:00 (Asia/Kolkata) for booked
    treks starting the following day.
-   **Monthly activity report:** scheduled for the first day of each
    month at 08:15 (Asia/Kolkata), summarizing the previous month.
-   **Health endpoint:** reports application and Redis availability.

## Technology Stack

-   Python
-   Flask
-   Flask-SQLAlchemy and SQLite
-   Flask session-based authentication
-   Jinja2 templates
-   Bootstrap 5
-   Vue 3 (CDN) for the booking-history export interaction
-   Redis
-   Celery

The existing pages use Jinja2 templates and Bootstrap to retain the
original interface. Vue 3 is used for the asynchronous export
interaction in the user dashboard.

## Project Structure

``` text
TrekkingManagementApp_submission/
├── app.py
├── create_admin.py
├── extensions.py
├── tasks.py
├── requirements.txt
├── models/
│   ├── database.py
│   ├── user.py
│   ├── trek.py
│   └── booking.py
├── routes/
│   ├── auth.py
│   ├── admin.py
│   ├── staff.py
│   └── user.py
├── templates/
│   ├── admin/
│   ├── staff/
│   ├── user/
│   └── ...
├── static/
│   └── css/
├── instance/
│   └── trekking.db
└── Trekking_Management_Project_Report.pdf
```

The SQLite database is created programmatically by the application. No
manual database setup is required.

## Prerequisites

Install the following before running the application:

-   Python 3.10 or later
-   Redis server
-   pip

Redis is required for the Celery worker, scheduled jobs, and
asynchronous CSV export. The normal Flask pages can still be used when
Redis is unavailable, but Redis-backed features will not work.

## Installation and Setup

### 1. Extract the project

Extract the ZIP file and open a terminal in the
`TrekkingManagementApp_submission` directory.

### 2. Create a virtual environment

**Windows (PowerShell):**

``` powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

**Windows (Command Prompt):**

``` bat
python -m venv venv
venv\Scripts\activate
```

**macOS / Linux:**

``` bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Install Python dependencies

``` bash
pip install -r requirements.txt
```

### 4. Start Redis

Start the Redis server and make sure it is listening at:

``` text
redis://localhost:6379/0
```

If Redis uses a different address, set the `REDIS_URL` environment
variable before starting Flask and Celery.

### 5. Start the Flask application

``` bash
python app.py
```

Open the local application in your browser:

``` text
http://127.0.0.1:5000/
```

On first startup, Flask-SQLAlchemy creates the SQLite tables and the
application provisions the administrator account if one does not already
exist.

### 6. Start the Celery worker

Open a **second terminal**, activate the same virtual environment,
change to the project directory, and run:

``` bash
celery -A app.celery worker --loglevel=info
```

On Windows, Celery may need the solo pool:

``` bash
celery -A app.celery worker --pool=solo --loglevel=info
```

### 7. Start Celery Beat

Open a **third terminal**, activate the same virtual environment, change
to the project directory, and run:

``` bash
celery -A app.celery beat --loglevel=info
```

Keep Flask, the Celery worker, Celery Beat, and Redis running while
demonstrating the background-job features.

## Default Admin Account

The application creates one administrator automatically if no admin
account exists.

  Field      Default value
  ---------- ----------------------
  Email      `admin@trekmate.com`

Set the `ADMIN_PASSWORD` environment variable **before the first
application run** to choose a different initial admin password. If an
admin account already exists in the database, the startup process
retains the existing account and password.

Change the default password and set a strong `SECRET_KEY` before using
the application beyond a local demonstration.

## Environment Configuration

The application supports these environment variables:

  ----------------------------------------------------------------------------
  Variable                Purpose                 Default
  ----------------------- ----------------------- ----------------------------
  `SECRET_KEY`            Flask session signing   Development fallback in
                          key                     `app.py`

  `REDIS_URL`             Redis connection used   `redis://localhost:6379/0`
                          by caching and Celery   

  `ADMIN_PASSWORD`        Initial admin password  `Admin123`
                          when the admin is first 
                          created                 

  `MAIL_SERVER`           SMTP server hostname    Not set

  `MAIL_PORT`             SMTP server port        `587`

  `MAIL_USERNAME`         SMTP username           Not set

  `MAIL_PASSWORD`         SMTP password           Not set

  `MAIL_DEFAULT_SENDER`   Sender email address    `trekmate@localhost`
  ----------------------------------------------------------------------------

Configure SMTP variables to send real email notifications. If
`MAIL_SERVER` is not configured, the application writes an email preview
to the Flask application log instead of sending an email.

Example configuration in PowerShell:

``` powershell
$env:REDIS_URL = "redis://localhost:6379/0"
$env:SECRET_KEY = "replace-with-a-long-random-secret"
$env:MAIL_SERVER = "smtp.example.com"
$env:MAIL_PORT = "587"
$env:MAIL_USERNAME = "your-email@example.com"
$env:MAIL_PASSWORD = "your-app-password"
$env:MAIL_DEFAULT_SENDER = "your-email@example.com"
```

Use the SMTP settings provided by your email provider. Do not commit
real passwords or secret keys to source control.

## Important Application URLs and Endpoints

The application uses Flask blueprints for authentication, Admin, Staff,
and User pages.

  ---------------------------------------------------------------------------------
  Method                  Endpoint                          Purpose
  ----------------------- --------------------------------- -----------------------
  `GET`                   `/`                               Home page

  `GET/POST`              `/login`                          Trekker login

  `GET/POST`              `/register`                       Trekker registration

  `GET/POST`              `/admin-login`                    Admin login

  `GET`                   `/admin/dashboard`                Admin dashboard

  `GET`                   `/admin/reports`                  Admin activity
                                                            statistics

  `GET`                   `/staff/dashboard`                Staff dashboard

  `GET`                   `/user/dashboard`                 Trekker dashboard

  `GET`                   `/user/api/treks`                 Open treks API
                                                            (Redis-cached)

  `POST`                  `/user/export-history`            Queue booking-history
                                                            CSV export

  `GET`                   `/user/export-status/<task_id>`   Check CSV export task
                                                            status

  `GET`                   `/user/exports/<filename>`        Download generated CSV

  `GET`                   `/health`                         Application and Redis
                                                            health status
  ---------------------------------------------------------------------------------

Role-protected pages require the appropriate account to be logged in.

## Background Jobs

### Daily trek reminders

Celery Beat schedules `tasks.send_daily_reminders` every day at 08:00
Asia/Kolkata time. The task finds treks starting the following day and
sends a reminder to users with a `Booked` booking. The email includes
the trek name, location, start date, and instructions.

### Monthly activity report

Celery Beat schedules `tasks.send_monthly_activity_report` on the first
day of each month at 08:15 Asia/Kolkata time. The report summarizes the
previous calendar month and includes: - Number of completed treks
conducted. - Number of distinct users with completed bookings for those
treks. - Up to five popular treks by booking count.

The report is sent to the administrator by email.

### Booking-history CSV export

A logged-in trekker can request an export from the user dashboard.
Celery generates the CSV asynchronously. The CSV contains: - User ID -
Trek name - Location - Booking status - Booking date - Trek start date -
Trek end date

The dashboard checks the task status and provides the download link when
the export is ready. The Celery worker must be running for this feature.

## Redis Cache

The `GET /user/api/treks` endpoint caches the list of open treks in
Redis. The default cache expiry is 300 seconds (five minutes). The
application also attempts to invalidate the cached data when relevant
trek or booking changes occur.

## Troubleshooting

-   **Cannot connect to Redis:** make sure the Redis server is running
    and that `REDIS_URL` points to the correct host and port.
-   **CSV export remains queued or fails:** confirm that Redis and the
    Celery worker are running, and check the worker terminal for errors.
-   **Scheduled emails are not received:** configure valid SMTP
    environment variables. Without `MAIL_SERVER`, email content is
    logged locally.
-   **Admin login does not accept the default password:** an existing
    admin account may already be present in the SQLite database. The
    default password is only used when the application creates the first
    admin account.
-   **Database changes do not appear:** stop the application and check
    that you are running it from the extracted project directory so the
    intended SQLite instance database is used.
