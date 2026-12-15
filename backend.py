import datetime as dt
import json

from fastapi import Depends, FastAPI, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field, ValidationError
from sqlalchemy import Column, Date, Integer, String, Time, func
from sqlalchemy.orm import Session

from database import Base, SessionLocal, engine


# ---------- Database table ----------
class Appointment(Base):
    __tablename__ = "appointments"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    reason = Column(String, nullable=False)
    date = Column(Date, nullable=False)
    time = Column(Time, nullable=False)
    status = Column(String, nullable=False, default="booked")  # booked / cancelled
    cancel_reason = Column(String, nullable=True)


Base.metadata.create_all(bind=engine)


# ---------- Data contracts (Pydantic) ----------
class AppointmentCreate(BaseModel):
    name: str = Field(min_length=1)
    reason: str = Field(min_length=1)
    date: dt.date
    time: dt.time


class CancelRequest(BaseModel):
    name: str = Field(min_length=1)
    reason: str = Field(min_length=1)  # reason for cancelling
    date: dt.date
    time: dt.time


class AppointmentResponse(BaseModel):
    id: int
    name: str
    reason: str
    date: dt.date
    time: dt.time
    status: str
    cancel_reason: str | None = None

    model_config = ConfigDict(from_attributes=True)


# ---------- App ----------
app = FastAPI(title="Vapi AI Assist API")


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@app.get("/")
def root():
    return {"message": "API is running"}


@app.post("/appointments", response_model=AppointmentResponse)
def book_appointment(data: AppointmentCreate, db: Session = Depends(get_db)):
    # Block double booking of the same slot
    taken = (
        db.query(Appointment)
        .filter(
            Appointment.date == data.date,
            Appointment.time == data.time,
            Appointment.status == "booked",
        )
        .first()
    )
    if taken:
        raise HTTPException(status_code=409, detail="That date and time is already booked")

    appt = Appointment(
        name=data.name.strip(),
        reason=data.reason.strip(),
        date=data.date,
        time=data.time,
        status="booked",
    )
    db.add(appt)
    db.commit()
    db.refresh(appt)
    return appt


@app.post("/appointments/cancel", response_model=AppointmentResponse)
def cancel_appointment(data: CancelRequest, db: Session = Depends(get_db)):
    appt = (
        db.query(Appointment)
        .filter(
            func.lower(Appointment.name) == data.name.strip().lower(),
            Appointment.date == data.date,
            Appointment.time == data.time,
            Appointment.status == "booked",
        )
        .first()
    )
    if not appt:
        raise HTTPException(
            status_code=404,
            detail="No booked appointment found for that name, date and time",
        )

    appt.status = "cancelled"
    appt.cancel_reason = data.reason.strip()
    db.commit()
    db.refresh(appt)
    return appt


@app.get("/appointments", response_model=list[AppointmentResponse])
def list_appointments(status: str | None = None, db: Session = Depends(get_db)):
    query = db.query(Appointment)
    if status:
        query = query.filter(Appointment.status == status)
    return query.order_by(Appointment.date, Appointment.time).all()


# ---------- Vapi webhook ----------
# Vapi sends every tool call to this ONE url and expects {"results": [...]} back.
@app.post("/vapi/tools")
async def vapi_tools(request: Request, db: Session = Depends(get_db)):
    body = await request.json()
    message = body.get("message", {})
    results = []

    for call in message.get("toolCallList", []):
        call_id = call.get("id")
        fn = call.get("function", {})
        name = call.get("name") or fn.get("name")
        args = call.get("arguments") or fn.get("arguments") or {}
        if isinstance(args, str):  # sometimes arrives as a JSON string
            args = json.loads(args or "{}")

        try:
            if name == "book_appointment":
                a = book_appointment(AppointmentCreate(**args), db)
                text = f"Booked appointment for {a.name} on {a.date} at {a.time.strftime('%H:%M')}."
            elif name == "cancel_appointment":
                a = cancel_appointment(CancelRequest(**args), db)
                text = f"Cancelled the appointment for {a.name} on {a.date} at {a.time.strftime('%H:%M')}."
            else:
                text = f"Unknown tool: {name}"
        except HTTPException as e:
            text = f"Failed: {e.detail}"
        except ValidationError:
            text = "Failed: please provide name, reason, date (YYYY-MM-DD) and time (HH:MM)."

        results.append({"toolCallId": call_id, "result": text})

    return {"results": results}