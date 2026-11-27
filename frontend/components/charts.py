import pandas as pd
import plotly.express as px
import plotly.graph_objects as go


AXIS_COLORS = {
    "x": "#3B82F6",
    "y": "#EF4444",
    "z": "#22C55E"
}

MODE_COLORS = {
    "lying": "#3B82F6",
    "standing": "#22C55E",
    "shaking": "#F59E0B"
}


def apply_layout(
    fig: go.Figure,
    title: str,
    xaxis_title: str = "",
    yaxis_title: str = "",
    height: int = 350
) -> go.Figure:
    """Apply a consistent layout to a figure."""

    fig.update_layout(
        title=title,
        xaxis_title=xaxis_title,
        yaxis_title=yaxis_title,
        height=height,
        margin=dict(
            l=20,
            r=20,
            t=50,
            b=20
        ),
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1
        )
    )

    return fig

def create_acceleration_chart(
    df: pd.DataFrame
) -> go.Figure:
    """Visualize acceleration along all three axes."""

    fig = go.Figure()

    for axis in ["x", "y", "z"]:
        fig.add_trace(
            go.Scatter(
                x=df["timestamp"],
                y=df[axis],
                mode="lines",
                name=f"{axis.upper()}-axis",
                line=dict(
                    color=AXIS_COLORS[axis],
                    width=1.5
                )
            )
        )

    fig.update_layout(
        hovermode="x unified"
    )

    fig.update_xaxes(
        rangeslider_visible=True
    )

    return apply_layout(
        fig,
        title="Acceleration over time",
        xaxis_title="Time (UTC)",
        yaxis_title="Acceleration",
        height=450
    )

def create_magnitude_chart(
    df: pd.DataFrame
) -> go.Figure:
    """Visualize the acceleration vector magnitude."""

    fig = go.Figure()

    fig.add_trace(
        go.Scatter(
            x=df["timestamp"],
            y=df["magnitude"],
            mode="lines",
            name="Magnitude",
            line=dict(
                color="#8B5CF6",
                width=1.5
            ),
            fill="tozeroy",
            fillcolor="rgba(139, 92, 246, 0.12)"
        )
    )

    fig.update_layout(
        hovermode="x unified",
        showlegend=False
    )

    return apply_layout(
        fig,
        title="Acceleration magnitude",
        xaxis_title="Time (UTC)",
        yaxis_title="Magnitude"
    )


def create_mode_distribution_chart(
    df: pd.DataFrame
) -> go.Figure:
    """Visualize the distribution of motion modes."""

    mode_counts = (
        df["mode"]
        .fillna("unknown")
        .value_counts()
        .rename_axis("mode")
        .reset_index(name="count")
    )

    fig = px.pie(
        mode_counts,
        names="mode",
        values="count",
        color="mode",
        color_discrete_map=MODE_COLORS,
        hole=0.45
    )

    fig.update_traces(
        textposition="inside",
        textinfo="percent+label"
    )

    return apply_layout(
        fig,
        title="Motion distribution"
    )


def create_mode_timeline_chart(
    df: pd.DataFrame
) -> go.Figure:
    """Visualize motion mode changes over time."""

    fig = go.Figure()

    fig.add_trace(
        go.Scatter(
            x=df["timestamp"],
            y=df["mode"].fillna("unknown"),
            mode="lines",
            line=dict(
                shape="hv",
                color="#8B5CF6",
                width=2
            ),
            name="Motion mode"
        )
    )

    fig.update_yaxes(
        type="category",
        categoryorder="array",
        categoryarray=[
            "lying",
            "standing",
            "shaking",
            "unknown"
        ]
    )

    fig.update_layout(
        showlegend=False
    )

    return apply_layout(
        fig,
        title="Motion timeline",
        xaxis_title="Time (UTC)",
        yaxis_title="Motion mode",
        height=280
    )