# Async Notification Service v2

A production-grade asynchronous notification system built with
**FastAPI**, **MongoDB (Atlas)**, **PostgreSQL**, **RabbitMQ**, and a
**React UI**.

## 🚀 Features Implemented

### 1. Authentication & Authorization

-   **MongoDB Atlas** stores users.
-   JWT-based login via FastAPI `/auth/login`.
-   Two roles:
    -   **Admin**: can see all jobs, add jobs.
    -   **User**: can add jobs and view only their own.

### 2. Job Handling (Notifications)

-   **PostgreSQL** stores notification jobs.
-   Supported channels: `email`, `sms`, `push`.
-   `/api/notify`: create new job with idempotency check.
-   `/api/status/{id}`: get job status (RBAC protected).
-   `/api/jobs`: list jobs (RBAC protected).
-   **Idempotency key** ensures no duplicate jobs.

### 3. Message Queue

-   **RabbitMQ** handles async processing.
-   Jobs are published to the `notifications` queue.
-   Worker consumes jobs, processes them, updates status.

### 4. Worker

-   Built with `aio-pika` + SQLAlchemy async.
-   Retries with **exponential backoff + jitter**.
-   Supports **DLQ state** if max attempts reached.
-   **Email channel** integrated with Mailtrap sandbox (SMTP).
-   **SMS/Push channels** mocked as success.

### 5. React UI

-   Built with **Vite + React Router**.
-   **Login** page (admin/user).
-   **Create Notification** page.
-   **Jobs Dashboard** with polling every 3s.
    -   Shows job ID, Created By, Channel, Status, Attempts, Last Error.

### 6. Observability

-   Exposes **Prometheus metrics** at `/metrics`:
    -   `notif_requests_total{channel}`
    -   `notif_published_total{channel}`

### 7. Infra

-   **Docker Compose** runs Postgres + RabbitMQ.
-   API & Worker can run locally or be containerized.
-   MongoDB Atlas runs externally.

------------------------------------------------------------------------

## 🛠️ Tech Stack

-   **Backend**: FastAPI, SQLAlchemy 2.0 async, Motor (MongoDB),
    RabbitMQ (aio-pika).
-   **Frontend**: React (Vite, React Router).
-   **Databases**: MongoDB Atlas (users), PostgreSQL (jobs).
-   **Messaging**: RabbitMQ.
-   **Email**: Mailtrap SMTP sandbox.
-   **Monitoring**: Prometheus client.

------------------------------------------------------------------------

## ✅ Current Status

-   Core loop (login → notify → queue → worker → update → UI) **working
    end-to-end**.
-   Emails are sent to **Mailtrap sandbox** (captured, not delivered).
-   RBAC verified (admin vs user).
-   Prometheus counters exposed.

------------------------------------------------------------------------

## 📦 Next Steps (Future Work)

-   Add real email sending (Mailtrap Sending, Gmail, or SendGrid/SES).
-   Add Grafana dashboards from Prometheus metrics.
-   Add Alembic migrations for Postgres schema.
-   Containerize API + Worker in Compose for one-command deploy.
-   Expand notification channels beyond mocks.
