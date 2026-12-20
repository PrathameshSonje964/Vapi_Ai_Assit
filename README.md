
# Vapi AI Assist

An AI voice assistant that books and cancels doctor appointments over the phone. Patients can speak to the assistant (or the assistant can call them), and every booking is saved to a database. A Streamlit dashboard lets staff book, cancel, view appointments and start outbound calls.

## Features

- Voice agent built on [Vapi](https://vapi.ai) that collects name, reason, date and time
- Book and cancel appointments by voice, with double-booking protection
- Check free time slots for a given date
- Outbound calls: the agent phones a patient, asks for the details and saves the booking
- Phone numbers stored with each appointment
- Streamlit dashboard for booking, cancelling, calling and viewing appointments
- SQLite database (`appoinment_db.db`) through SQLAlchemy
  
## 🚀 Live Deployment

**Backend URL:** https://vapi-ai-assit.onrender.com

**API Documentation (Swagger):** https://vapi-ai-assit.onrender.com/docs

**Appointments API:** https://vapi-ai-assit.onrender.com/appointments

**Hosting:** Render (Free Tier)

**Database:** Supabase PostgreSQL

## How it works

```
Caller / patient  <->  Vapi voice agent  --(tool calls over HTTPS)-->  ngrok  -->  FastAPI backend  -->  SQLite (appoinment_db.db)
                                                                                         ^
                                                      Streamlit dashboard ---------------+
```

Vapi runs the conversation. When the agent needs to book, cancel or check availability, it calls your FastAPI backend, which is exposed to the internet with ngrok during development.

## Tech stack

Python 3.10+, FastAPI, SQLAlchemy, SQLite, Streamlit, Vapi, ngrok, [uv](https://docs.astral.sh/uv/)

## Project structure

```
.
├── backend.py        # FastAPI app: endpoints, database model, Vapi call trigger
├── database.py       # SQLAlchemy engine and session setup
├── dashboard.py      # Streamlit dashboard
├── pyproject.toml    # Dependencies
└── uv.lock           # Locked dependency versions
```

## Setup

### 1. Clone and install

```bash
git clone https://github.com/YOUR-USERNAME/YOUR-REPO.git
cd YOUR-REPO
uv sync
```

### 2. Configure environment variables

Create a file named `.env` in the project folder with these lines and fill in your values:

```
VAPI_API_KEY=your-vapi-private-api-key
VAPI_ASSISTANT_ID=your-assistant-id
VAPI_PHONE_NUMBER_ID=your-vapi-phone-number-id
```

`VAPI_PHONE_NUMBER_ID` is only needed for outbound calls. Never commit `.env`.

### 3. Run the backend

```bash
uv run uvicorn backend:app --reload
```

The API runs at http://127.0.0.1:8000 and interactive docs are at http://127.0.0.1:8000/docs. The database file `appoinment_db.db` is created automatically on first run.

### 4. Run the dashboard

```bash
uv run streamlit run dashboard.py
```

### 5. Expose the backend to Vapi

```bash
ngrok http 8000
```

Copy the `https://....ngrok-free.app` address. On the free plan it changes every time ngrok restarts, so update it in your Vapi tools when it does.

## Vapi configuration

Create three **API Request** tools in the Vapi dashboard, attach them to your assistant, and use your ngrok address as the base URL. All use the **POST** method and string parameters with lowercase names.

| Tool name                     | URL                      | Body parameters                                     |
| ----------------------------- | ------------------------ | --------------------------------------------------- |
| `book_appointment`          | `/appointments`        | `name`, `phone`, `reason`, `date`, `time` |
| `Cancel_Appointment`        | `/appointments/cancel` | `name`, `reason`, `date`, `time`            |
| `Check_Doctor_Availability` | `/availability`        | `date`                                            |

Format rules: `date` is `YYYY-MM-DD` and `time` is 24-hour `HH:MM`.

Suggested lines for the assistant's system prompt:

```
Today's date is {{now}}. Pass date as YYYY-MM-DD and time as 24-hour HH:MM.
The patient's phone number is {{customer.number}}; always pass it as phone.
Check availability before booking, and confirm all details before calling a tool.
```

For outbound calls, import a number from a provider such as Twilio into Vapi and put its ID in `.env`.

## API endpoints

| Method     | Endpoint                        | Purpose                                                   |
| ---------- | ------------------------------- | --------------------------------------------------------- |
| GET        | `/`                           | Health check                                              |
| POST       | `/appointments`               | Book an appointment                                       |
| POST       | `/appointments/cancel`        | Cancel an appointment (matched by name, date and time)    |
| GET        | `/appointments?status=booked` | List appointments (`booked` or `cancelled`, optional) |
| POST / GET | `/availability`               | Free and booked slots for a date                          |
| POST       | `/call-patient`               | Start an outbound call to a phone number                  |
| POST       | `/vapi/tools`                 | Optional adapter for Vapi Function tools                  |

## Notes

- Clinic hours and slot length are set at the bottom of `backend.py` (`CLINIC_OPEN`, `CLINIC_CLOSE`, `SLOT_MINUTES`).
- The backend has no authentication. Do not expose it publicly with real patient data until you add it.
- `appoinment_db.db` holds personal data, so it is excluded from version control.
