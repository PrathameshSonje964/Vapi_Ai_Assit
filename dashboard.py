import datetime as dt

import requests
import streamlit as st

API_URL = "http://127.0.0.1:8000"

st.set_page_config(page_title="Appointments", page_icon="📅")
st.title("📅 Appointment Manager")

tab_book, tab_cancel, tab_all = st.tabs(["Book", "Cancel", "All appointments"])


def call_api(method: str, path: str, **kwargs):
    """Call the backend and return (ok, data_or_error_message)."""
    try:
        r = requests.request(method, f"{API_URL}{path}", timeout=10, **kwargs)
    except requests.exceptions.ConnectionError:
        return False, "Cannot reach the backend. Is `uvicorn backend:app` running?"
    except requests.exceptions.Timeout:
        return False, "The backend took too long to respond."

    if r.ok:
        return True, r.json()

    try:
        detail = r.json().get("detail", "Something went wrong")
    except ValueError:
        detail = "Something went wrong"
    if isinstance(detail, list):  # FastAPI validation errors
        detail = "Please check that all fields are filled in correctly."
    return False, detail


# ---------------- Book ----------------
with tab_book:
    st.subheader("Book an appointment")
    with st.form("book_form", clear_on_submit=True):
        name = st.text_input("Name")
        reason = st.text_area("Reason for appointment")
        col1, col2 = st.columns(2)
        date = col1.date_input("Date", min_value=dt.date.today(), key="book_date")
        time = col2.time_input("Time", value=dt.time(9, 0), step=900, key="book_time")
        submitted = st.form_submit_button("Book appointment")

    if submitted:
        if not name.strip() or not reason.strip():
            st.warning("Please enter your name and the reason.")
        else:
            ok, result = call_api(
                "POST",
                "/appointments",
                json={
                    "name": name,
                    "reason": reason,
                    "date": date.isoformat(),
                    "time": time.isoformat(),
                },
            )
            if ok:
                st.success(
                    f"Booked! {result['name']} on {result['date']} at {result['time'][:5]} "
                    f"(ID {result['id']})"
                )
            else:
                st.error(result)

# ---------------- Cancel ----------------
with tab_cancel:
    st.subheader("Cancel an appointment")
    st.caption("Enter the same name, date and time you used when booking.")
    with st.form("cancel_form", clear_on_submit=True):
        c_name = st.text_input("Name", key="cancel_name")
        c_reason = st.text_area("Reason for cancelling")
        col1, col2 = st.columns(2)
        c_date = col1.date_input("Date", min_value=dt.date.today(), key="cancel_date")
        c_time = col2.time_input("Time", value=dt.time(9, 0), step=900, key="cancel_time")
        cancelled = st.form_submit_button("Cancel appointment")

    if cancelled:
        if not c_name.strip() or not c_reason.strip():
            st.warning("Please enter your name and the reason for cancelling.")
        else:
            ok, result = call_api(
                "POST",
                "/appointments/cancel",
                json={
                    "name": c_name,
                    "reason": c_reason,
                    "date": c_date.isoformat(),
                    "time": c_time.isoformat(),
                },
            )
            if ok:
                st.success(
                    f"Cancelled the appointment for {result['name']} on "
                    f"{result['date']} at {result['time'][:5]}."
                )
            else:
                st.error(result)

# ---------------- All appointments ----------------
with tab_all:
    st.subheader("All appointments")
    status_filter = st.selectbox("Show", ["all", "booked", "cancelled"])
    params = {} if status_filter == "all" else {"status": status_filter}
    ok, result = call_api("GET", "/appointments", params=params)
    if ok:
        if result:
            st.dataframe(result, use_container_width=True, hide_index=True)
        else:
            st.info("No appointments yet.")
    else:
        st.error(result)
    st.button("Refresh")