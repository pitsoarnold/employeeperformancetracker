# WPS Employee Performance Tracker

A lightweight desktop-style web application that replaces the Excel performance evaluation spreadsheet. It maintains the nine‑dimension evaluation framework, automates scoring, tracks history, and provides a professional dashboard and PDF reports.

## Features

- **Employee Profiles** – Store name, email, department, and job title.
- **Evaluations** – Nine‑dimension scoring (1–5) with comments and automatic weighted average.
- **Dashboard** – Total employees, average score, evaluation count, and department breakdown.
- **History** – Full evaluation history per employee.
- **PDF Reports** – Generate downloadable evaluation reports.
- **Authentication** – JWT‑based login with password hashing.
- **Data Persistence** – SQLite database with automatic backups.
- **Audit Trail** – Created/updated timestamps and soft deletes.

## Tech Stack

| Layer     | Technology                                       |
|-----------|--------------------------------------------------|
| Frontend  | React, Vite, TypeScript, Tailwind CSS, TanStack Router, TanStack Query |
| Backend   | FastAPI, SQLAlchemy, SQLite, Pydantic            |
| Auth      | JWT (python‑jose), bcrypt                        |
| Testing   | Playwright, pytest (optional)                    |

## Prerequisites

- Node.js (v18 or later)
- npm (v9+)
- Python (3.12 recommended; 3.11 also works)
- pip (usually bundled with Python)

## Setup Instructions

### 1. Clone the repository

```bash

text

git clone <your-repo-url>
cd employeepeformancetracker
