from datetime import datetime, timedelta, timezone

import streamlit as st

from api_client import APIClient, APIClientError
from data_manager import DataManager
from components.dashboard import render_dashboard

from config import (
    API_BASE_URL,
    DEFAULT_TIME_WINDOW,
    DEFAULT_REFRESH_INTERVAL
)


st.set_page_config(
    page_title="IoT Motion Dashboard",
    page_icon="📊",
    layout="wide"
)


# Initialize session resources
if "api_client" not in st.session_state:
    st.session_state.api_client = APIClient()

if "data_manager" not in st.session_state:
    st.session_state.data_manager = DataManager(
        st.session_state.api_client
    )


client = st.session_state.api_client
data_manager = st.session_state.data_manager


# Header
st.title("IoT Motion Dashboard")

st.caption(
    "Monitoring and analysis of Raspberry Pi sensor data"
)


# Sidebar
with st.sidebar:

    st.header("Settings")

    st.text_input(
        "Backend URL",
        value=API_BASE_URL,
        disabled=True
    )

    device_id = st.text_input(
        "Device ID",
        value="raspberry01"
    )

    monitoring_mode = st.radio(
        "Monitoring mode",
        options=[
            "Live Monitoring",
            "Historical Analysis"
        ]
    )

    st.divider()

    if monitoring_mode == "Live Monitoring":

        time_windows = {
            "30 seconds": 30,
            "1 minute": 60,
            "5 minutes": 300,
            "15 minutes": 900
        }

        default_window = list(
            time_windows.values()
        ).index(DEFAULT_TIME_WINDOW)

        selected_window = st.selectbox(
            "Time window",
            options=list(time_windows.keys()),
            index=default_window
        )

        window_seconds = time_windows[
            selected_window
        ]

        refresh_options = [1, 2, 5, 10]

        refresh_interval = st.selectbox(
            "Refresh interval",
            options=refresh_options,
            index=refresh_options.index(
                DEFAULT_REFRESH_INTERVAL
            ),
            format_func=lambda value: f"{value} s"
        )

        auto_refresh = st.toggle(
            "Automatic refresh",
            value=True
        )

        if st.button("Reset data buffer"):
            data_manager.reset()

        st.button("Refresh now")

    else:

        now = datetime.now(timezone.utc)
        default_start = now - timedelta(hours=1)

        st.caption("All times are in UTC.")

        start_date = st.date_input(
            "Start date",
            value=default_start.date()
        )

        start_time = st.time_input(
            "Start time",
            value=default_start.time()
        )

        end_date = st.date_input(
            "End date",
            value=now.date()
        )

        end_time = st.time_input(
            "End time",
            value=now.time()
        )

        load_data = st.button(
            "Load historical data",
            type="primary"
        )


# Live monitoring
if monitoring_mode == "Live Monitoring":

    run_interval = (
        refresh_interval
        if auto_refresh else None
    )

    @st.fragment(run_every=run_interval)
    def live_dashboard():

        try:
            df = data_manager.update_live_data(
                device_id=device_id,
                window_seconds=window_seconds
            )

            truncated = data_manager.truncated

            latest = client.get_latest_reading(
                device_id=device_id
            )

        except (APIClientError, ValueError) as exc:
            st.error(str(exc))
            return

        col1, col2 = st.columns(2)

        col1.success(
            "Live monitoring active"
            if auto_refresh
            else "Automatic refresh paused"
        )

        col2.caption(
            "Last update: "
            + datetime.now(timezone.utc).strftime(
                "%H:%M:%S UTC"
            )
        )

        if truncated:
            st.warning(
                "Reading limit reached. "
                "The displayed data may be incomplete."
            )

        render_dashboard(
            df=df,
            latest=latest,
            live=True,
            device_id=device_id,
            chart_revision=(
                f"live-{device_id}-{window_seconds}"
            )
        )

    live_dashboard()


# Historical analysis
else:

    start_datetime = datetime.combine(
        start_date,
        start_time,
        tzinfo=timezone.utc
    )

    end_datetime = datetime.combine(
        end_date,
        end_time,
        tzinfo=timezone.utc
    )

    if load_data:

        try:
            with st.spinner("Loading historical data..."):

                df = data_manager.load_historical_data(
                    device_id=device_id,
                    start_time=start_datetime,
                    end_time=end_datetime
                )

            st.session_state.historical_result = {
                "data": df,
                "device_id": device_id,
                "start": start_datetime,
                "end": end_datetime,
                "truncated": data_manager.truncated
            }

        except (APIClientError, ValueError) as exc:

            st.error(str(exc))

    result = st.session_state.get(
        "historical_result"
    )

    if result is None:

        st.info(
            "Select a time range and load historical data."
        )

    else:

        st.caption(
            f"Device: {result['device_id']} | "
            f"{result['start']} – {result['end']}"
        )

        if result["truncated"]:
            st.warning(
                "Reading limit reached. "
                "Select a smaller time range."
            )

        render_dashboard(
            df=result["data"],
            live=False,
            device_id=result["device_id"],
            chart_revision=(
                f"history-{result['device_id']}-"
                f"{result['start']}-{result['end']}"
            )
        )