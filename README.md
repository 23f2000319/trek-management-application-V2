# TrekMate Trekking Management Application (V2)

## Overview

TrekMate is a web-based trekking management application designed to simplify trek administration, booking management, and coordination between administrators, staff, and users.

The application provides role-based access and centralized management of trekking activities through an intuitive web interface.

## Features

### Admin
- Manage trekking activities.
- Create, update, and manage trek details.
- Manage user bookings.
- Assign staff to trekking activities.
- View and manage booking information.
- Generate reports and export relevant data.
- Trigger background tasks for reminders and monthly reports.

### Staff
- Access assigned trekking activities.
- View relevant trek and booking information.
- Manage assigned trek-related operations.

### User
- Register and log in.
- Browse available trekking activities.
- View trek details and availability.
- Make and manage bookings.
- Access relevant booking information.

## Technology Stack

| Component | Technologies |
|---|---|
| Backend | Python, Flask |
| Frontend | Vue.js, HTML, CSS, Bootstrap |
| Database | SQLite |
| ORM | Flask-SQLAlchemy |
| Background Processing | Celery |
| Message Broker / Cache | Redis |
| API Communication | REST API |

## Project Structure

```text
TrekMate/
│
├── backend/
│   ├── app.py
│   ├── config.py
│   ├── extensions.py
│   ├── models/
│   ├── routes/
│   ├── tasks/
│   └── requirements.txt
│
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   ├── App.vue
│   │   ├── api.js
│   │   └── main.js
│   │
│   └── templates/
│       └── index.html
│
└── .gitignore
```

## Background Tasks

TrekMate uses Celery and Redis to support asynchronous background operations, including:

- Booking-related reminders.
- Monthly report generation.
- Background task execution.

## Database

The application uses SQLite with Flask-SQLAlchemy for database operations and model management.

The database is created and initialized by the application when required. Database files and generated reports are not included in the source repository.

## Running the Project

The project requires Python and Redis.

1. Clone the repository.
2. Create and activate a Python virtual environment.
3. Install the dependencies listed in `backend/requirements.txt`.
4. Ensure Redis is available.
5. Start the Flask backend.
6. Start the Celery worker for background tasks.
7. Open the application in your browser using the local address displayed by the Flask server.

## Project Purpose

TrekMate demonstrates the development of a role-based web application integrating backend services, database management, frontend components, REST APIs, and asynchronous task processing.
