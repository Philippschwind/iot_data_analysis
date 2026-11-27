from datetime import datetime, timezone

import pandas as pd
import streamlit as st

from config import DEVICE_TIMEOUT_SECONDS

from components.charts import (
    create_acceleration_chart,
    create_magnitude_chart,
    create_mode_distribution_chart,
    create_mode_timeline_chart
)


def get_device_status(
    latest: dict | None
) -> str:
    """Determine device status from its latest reading."""

    if not latest:
        return "Unknown"

    timestamp = pd.to_datetime(
        latest.get("timestamp"),
        utc=True,
        errors="coerce"
    )

    if pd.isna(timestamp):
        return "Unknown"

    age = (
        datetime.now(timezone.utc) - timestamp
    ).total_seconds()

    if age < 0:
        return "Clock mismatch"

    if age <= DEVICE_TIMEOUT_SECONDS:
        return "Online"

    return "Inactive"


def render_dashboard(
    df: pd.DataFrame,
    latest: dict | None = None,
    live: bool = False,
    device_id: str = "raspberry01",
    chart_revision: str = "default"
) -> None:
    """Render sensor metrics and charts."""

    col1, col2, col3, col4 = st.columns(4)

    if live:
        col1.metric(
            "Device status",
            get_device_status(latest)
        )

    else:
        col1.metric(
            "Analysis mode",
            "Historical"
        )

    col2.metric(
        "Samples",
        len(df)
    )

    if live:
        mode = (
            latest.get("mode", "Unknown")
            if latest else "Unknown"
        )

    else:
        mode = (
            df.iloc[-1]["mode"]
            if not df.empty else "Unknown"
        )

    col3.metric(
        "Latest mode",
        mode
    )

    col4.metric(
        "Average magnitude",
        f"{df['magnitude'].mean():.2f}"
        if not df.empty else "—"
    )

    if df.empty:
        st.info("No sensor data available.")
        return

    st.divider()
    st.header("Sensor data")

    acceleration = create_acceleration_chart(df)

    acceleration.update_layout(
        uirevision=chart_revision
    )

    st.plotly_chart(
        acceleration,
        use_container_width=True,
        key="acceleration_chart"
    )

    col1, col2 = st.columns([2, 1])

    with col1:
        magnitude = create_magnitude_chart(df)

        magnitude.update_layout(
            uirevision=chart_revision
        )

        st.plotly_chart(
            magnitude,
            use_container_width=True,
            key="magnitude_chart"
        )

    with col2:
        st.plotly_chart(
            create_mode_distribution_chart(df),
            use_container_width=True,
            key="distribution_chart"
        )

    st.header("Motion analysis")

    timeline = create_mode_timeline_chart(df)

    timeline.update_layout(
        uirevision=chart_revision
    )

    st.plotly_chart(
        timeline,
        use_container_width=True,
        key="timeline_chart"
    )

    with st.expander("Raw sensor data"):

        st.dataframe(
            df,
            use_container_width=True,
            hide_index=True
        )

        st.download_button(
            label="Download CSV",
            data=df.to_csv(index=False),
            file_name=f"{device_id}_readings.csv",
            mime="text/csv",
            on_click="ignore"
        )