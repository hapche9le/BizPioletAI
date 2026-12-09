# BizPilot AI

BizPilot AI is a desktop retail and inventory management application built with:

- Python
- PySide6
- SQLite
- Google Gemini
- SMTP/Gmail email notifications
- PyMuPDF for invoice PDF text extraction
- Matplotlib for dashboard charts

## Features

- Dashboard and inventory analytics
- Product and stock management
- Stock movement history
- Supplier management
- Invoice PDF import and review
- Gemini AI assistant
- Low-stock email alerts
- User authentication and role-based navigation
- Application settings
- Database backup and reset

## Setup

Create a virtual environment and activate it. An existing `.venv` is already
excluded by Git and is used by this project.

On Windows:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Copy `.env.example` to `.env`, then provide the local SMTP and Gemini values.
The `.env` file is ignored by Git and must not be committed.

```powershell
Copy-Item .env.example .env
```

## Run

Start the application from the project root:

```powershell
python Main.py
```

The application creates or updates `bizpilot.db` under the project root.

## Dependencies

- `PySide6`: desktop interface and background worker support.
- `google-genai`: Gemini API client.
- `python-dotenv`: loads local environment configuration.
- `matplotlib`: renders dashboard charts.
- `PyMuPDF`: extracts selectable text from invoice PDFs.

SQLite and the remaining standard-library functionality do not require external packages.

## Testing

Database integrity can be checked without modifying business data:

```powershell
python test_database.py
```

External Gemini and email test scripts require the corresponding local
configuration. They must not be run in automated tests or with real delivery
enabled unless explicitly intended.
