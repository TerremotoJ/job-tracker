import sqlite3
import pandas as pd
import streamlit as st
import plotly.express as px

from db import connect

# --- Configuration ---
st.set_page_config(page_title="Job Tracker", page_icon="💼", layout="wide")

# --- Custom Styling ---
st.markdown("""
    <style>
    .metric-card {
        background-color: #1E1E1E;
        padding: 20px;
        border-radius: 10px;
        text-align: center;
        box-shadow: 0 4px 6px rgba(0, 0, 0, 0.3);
        transition: transform 0.2s;
    }
    .metric-card:hover {
        transform: translateY(-5px);
    }
    .metric-value {
        font-size: 36px;
        font-weight: bold;
        color: #E0E0E0;
    }
    .metric-label {
        font-size: 16px;
        color: #A0A0A0;
        text-transform: uppercase;
        letter-spacing: 1px;
        margin-top: 5px;
    }
    </style>
""", unsafe_allow_html=True)

# --- Data Handling ---
@st.cache_data
def load_data() -> pd.DataFrame:
    """Loads application data from the SQLite database."""
    try:
        conn = connect()
        try:
            return pd.read_sql_query(
                "SELECT company, position, work_type, status, first_date, last_date FROM applications",
                conn,
            )
        finally:
            conn.close()
    except sqlite3.Error as e:
        st.error(f"Database error: {e}")
        return pd.DataFrame()
    except Exception as e:
        st.error(f"Failed to load data: {e}")
        return pd.DataFrame()

def preprocess_data(df: pd.DataFrame) -> pd.DataFrame:
    """Cleans and prepares data for visualization."""
    if "date" in df.columns:
        df["date"] = pd.to_datetime(df["date"], errors='coerce')
    
    if "first_date" in df.columns:
        df["first_date"] = pd.to_datetime(df["first_date"], errors='coerce')
    
    if "last_date" in df.columns:
        df["last_date"] = pd.to_datetime(df["last_date"], errors='coerce')
    
    # Calculate duration if possible
    if "last_date" in df.columns and "first_date" in df.columns:
        df["duration_days"] = (df["last_date"] - df["first_date"]).dt.days
    else:
        df["duration_days"] = 0

    if "status" not in df.columns:
        df["status"] = "Unknown"
        
    return df

# --- Main Application ---
def main():
    st.title("💼 Job Application Dashboard")
    st.markdown("A professional tracking system for your job search journey.")

    df_raw = load_data()

    if df_raw.empty:
        st.info("No applications found. Connect your email to start tracking!")
        return

    df = preprocess_data(df_raw)

    # --- Key Performance Indicators (KPIs) ---
    total_apps = len(df)
    rejections = (df["status"].str.lower() == "rejected").sum()
    in_progress = (df["status"].str.lower() == "in progress").sum()
    offers = (df["status"].str.lower() == "offered").sum()

    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.markdown(f'<div class="metric-card"><div class="metric-value">{total_apps}</div><div class="metric-label">Total Applications</div></div>', unsafe_allow_html=True)
    with col2:
        st.markdown(f'<div class="metric-card"><div class="metric-value" style="color: #FF5252;">{rejections}</div><div class="metric-label">Rejections</div></div>', unsafe_allow_html=True)
    with col3:
        st.markdown(f'<div class="metric-card"><div class="metric-value" style="color: #FFC107;">{in_progress}</div><div class="metric-label">In Progress</div></div>', unsafe_allow_html=True)
    with col4:
        st.markdown(f'<div class="metric-card"><div class="metric-value" style="color: #4CAF50;">{offers}</div><div class="metric-label">Offers</div></div>', unsafe_allow_html=True)

    st.divider()

    # --- Visualizations ---
    col_chart1, col_chart2 = st.columns(2)

    with col_chart1:
        st.subheader("📊 Status Distribution")
        status_counts = df["status"].value_counts().reset_index()
        status_counts.columns = ["Status", "Count"]
        
        fig_pie = px.pie(
            status_counts, 
            names="Status", 
            values="Count", 
            hole=0.4,
            color_discrete_sequence=px.colors.qualitative.Pastel
        )
        fig_pie.update_layout(margin=dict(t=20, b=20, l=20, r=20))
        st.plotly_chart(fig_pie, use_container_width=True)

    with col_chart2:
        st.subheader("📈 Application Timeline")
        if "first_date" in df.columns:
            timeline = df.groupby(df["first_date"].dt.date).size().reset_index(name="Count")
            fig_line = px.line(
                timeline, 
                x="first_date", 
                y="Count", 
                markers=True, 
                line_shape="spline",
                color_discrete_sequence=["#2196F3"]
            )
            fig_line.update_layout(
                xaxis_title="Date Applied", 
                yaxis_title="Number of Applications",
                margin=dict(t=20, b=20, l=20, r=20)
            )
            st.plotly_chart(fig_line, use_container_width=True)
        else:
            st.info("Timeline data not available.")

    # --- Additional Metrics ---
    st.subheader("⏱️ Time to Last Contact")
    fig_hist = px.histogram(
        df, 
        x="duration_days", 
        nbins=20, 
        color_discrete_sequence=["#9C27B0"],
        labels={"duration_days": "Days Since First Contact"}
    )
    fig_hist.update_layout(
        xaxis_title="Days", 
        yaxis_title="Frequency",
        margin=dict(t=20, b=20, l=20, r=20)
    )
    st.plotly_chart(fig_hist, use_container_width=True)

    # --- Detailed Table ---
    st.subheader("📋 Application Details")
    sort_col = "last_date" if "last_date" in df.columns else "date" if "date" in df.columns else df.columns[0]
    
    # Optional styling for the dataframe
    st.dataframe(
        df.sort_values(sort_col, ascending=False, na_position='last'),
        use_container_width=True,
        hide_index=True
    )

if __name__ == "__main__":
    main()
