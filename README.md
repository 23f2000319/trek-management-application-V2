
# TrekMate – Trekking Management Application (Version 2)

## Technology
- Flask API and server
- Vue 3 (CDN) for the asynchronous booking-history export interaction
- Jinja2 is used to serve the page entry/templates; Bootstrap 5 remains the styling framework
- SQLite database, created automatically with SQLAlchemy
- Redis for caching open treks (5-minute expiry) and as the Celery broker/result backend
- Celery for CSV exports and scheduled reminder/report jobs

## Run locally
1. Create and activate a virtual environment.
2. Install dependencies: `pip install -r requirements.txt`
3. Start Redis locally (default: `redis://localhost:6379/0`).
4. Start the Flask app: `python app.py`
5. In a second terminal start the worker: `celery -A app.celery worker --loglevel=info`
6. In a third terminal start the scheduler: `celery -A app.celery beat --loglevel=info`

The SQLite database is created automatically on first run. A single admin is provisioned automatically:
- Email: `admin@trekmate.com`
- Password: `Admin123`

Set `ADMIN_PASSWORD` before the first run to choose a different initial admin password. Change `SECRET_KEY` before deployment.

## Email configuration
Scheduled jobs log an email preview to the Flask console when SMTP is not configured. To send real email, set:
`MAIL_SERVER`, `MAIL_PORT` (default 587), `MAIL_USERNAME`, `MAIL_PASSWORD`, and optionally `MAIL_DEFAULT_SENDER`.

## Version 2 functionality added
- Admin dashboard totals for treks, trekkers, staff and bookings; staff creation; trek approval; activity statistics.
- Only Admin-created staff accounts can log in. Trekker self-registration is retained.
- Staff can manage only treks assigned to their own account, update slots and set Open/Closed/Completed status.
- Trek booking checks Open status, remaining capacity and duplicate active/completed bookings. Users can cancel only their own bookings.
- Redis cache for frequently requested open-trek API data, with expiry and invalidation on booking/approval.
- Celery user-triggered CSV export and task-status polling in the user dashboard. Export includes user ID, trek, location, booking status and dates.
- Daily upcoming-trek reminder task (08:00) and monthly activity report task (day 1, 08:15). Both use email; local mode prints a preview if SMTP is not configured.

## Useful endpoints
- `GET /user/api/treks` – cached list of open treks
- `POST /user/export-history` – queue the logged-in user's CSV export
- `GET /user/export-status/<task_id>` – poll export state
- `GET /health` – application and Redis status
- `GET /admin/reports` – admin-only activity statistics

## Notes
Redis and Celery must be running for background jobs and the CSV export. The regular Flask pages continue to load without Redis, but the async export will display a helpful message if the worker/broker is unavailable. The daily reminder task selects treks starting tomorrow. The monthly report summarizes the previous calendar month.

The original `Trekking_Management_Project_Report.pdf` from Version 1 is retained as a reference; update the submitted project report with the Version 2 architecture, ER diagram, endpoints, and AI/LLM declaration before final submission.

To preserve the existing visual design, the current Jinja-rendered screens are retained and Vue 3 is used for the new interactive CSV-export workflow. If your evaluator requires every screen to be a Vue-rendered SPA, that would need a separate full frontend migration.
