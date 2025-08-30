import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
from pv_code import calc_pv_production  # Import your function

# Streamlit UI setup
st.title("PV Production Calculator")

# User inputs for PV production calculation
longitude = st.number_input("Longitude", value=10.0)
latitude = st.number_input("Latitude", value=50.0)
start_date = st.text_input("Start Date (YYYY-MM-DD)", "2023-01-01")
end_date = st.text_input("End Date (YYYY-MM-DD)", "2023-12-31")
timezone = st.text_input("Timezone", "Europe/Berlin")
tilt = st.slider("Tilt Angle", 0, 90, 30)
azimuth = st.slider("Azimuth Angle", 0, 360, 180)
altitude = st.number_input("Altitude (m)", value=100)
module_type = st.text_input("Module Type", "Silevo_Triex_U300_Black__2014_")
inverter_typ = st.text_input("Inverter Type", "ABB__MICRO_0_25_I_OUTD_US_208__208V_")
num_modules = st.number_input("Number of Modules", value=1, step=1)

# Function to plot a single line chart
def plot_ac_output(ac_total):
    fig, ax = plt.subplots(figsize=(12, 6))
    ax.plot(ac_total.index, ac_total.values, color='b', linestyle='-', label='AC Power Output')
    ax.set_title("AC Power Output Over Time")
    ax.set_xlabel("Date")
    ax.set_ylabel("Power Output (W)")
    ax.legend()
    ax.grid(True)
    return fig

# Function to prepare monthly production data
def get_monthly_production(ac_total):
    ac_monthly = ac_total.resample('ME').sum()
    return ac_monthly

# Run PV production calculation
if st.button("Calculate PV Production"):
    ac_total = calc_pv_production(longitude, latitude, start_date, end_date, timezone,
                                  tilt, azimuth, altitude, module_type, inverter_typ, num_modules)
    
    # Display results
    st.write("### AC Power Output")
    st.line_chart(ac_total)
    
    # Generate and display monthly bar plot
    st.write("### Monthly Production Bar Plot")
    ac_monthly = get_monthly_production(ac_total)
    st.bar_chart(ac_monthly)
