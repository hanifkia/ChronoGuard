"""
Main Streamlit dashboard entry point.

Run with: streamlit run dashboard/app.py
"""

import streamlit as st

st.set_page_config(
    page_title="TS-Monitor Dashboard",
    page_icon="⏱",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.title("⏱ Time Series Quality & Drift Monitor")
st.markdown(
    """
    **Welcome to the TS-Monitor Dashboard.**  
    Use the sidebar to navigate between monitoring views.  
    Upload your data or connect to an existing monitoring results store.
    """
)

with st.sidebar:
    st.image(
        "https://via.placeholder.com/200x60?text=TS+Monitor", use_column_width=True
    )
    st.markdown("---")
    st.markdown("### Navigation")
    st.markdown(
        """
        - 📊 Overview  
        - 🩺 Data Quality  
        - 📉 Drift Analysis  
        - 🎯 Forecast Performance  
        - 🚨 Alert History  
        - 🏆 Reliability Score  
        """
    )
    st.markdown("---")
    st.markdown("### Load Results")
    uploaded = st.file_uploader("Upload results.json", type=["json"])
    if uploaded:
        import json

        st.session_state["results"] = json.load(uploaded)
        st.success("Results loaded!")

    st.markdown("---")
    st.caption("ts-monitor v1.0.0 | Open Source")

if "results" not in st.session_state:
    st.info(
        "👆 Upload a `results.json` file via the sidebar, "
        "or run `ts-monitor run` to generate one."
    )
    st.markdown(
        """
    ### Quick Start
    ```bash  
    # Install  
    pip install ts-monitor  

    # Run monitoring pipeline  
    ts-monitor run --data data.csv --config configs/default.yaml --output reports/result.json  

    # Launch dashboard  
    streamlit run dashboard/app.py  """
    )
