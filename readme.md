# ☀️ PV Production Calculator  

This project provides a **Streamlit web app** for simulating photovoltaic (PV) power production at any location.  
It uses **Open-Meteo** weather data and the **pvlib** library to compute expected AC power output based on panel and inverter configurations.  

---

## 🚀 Features  

- Fetches **historical weather data** (temperature, wind, radiation, irradiance) from [Open-Meteo](https://open-meteo.com).  
- Models PV production with **pvlib** using:  
  - Solar position  
  - Irradiance and air mass  
  - Module and inverter specifications (from the Sandia & CEC databases).  
- Interactive **Streamlit dashboard** with user inputs for:  
  - Location (latitude, longitude, altitude)  
  - Date range & timezone  
  - Panel tilt & azimuth  
  - Module type & inverter type  
  - Number of modules  
- Visualization of:  
  - **Hourly AC power output** (line chart)  
  - **Monthly aggregated production** (bar chart).  

---

## 🏗 Project Structure  

├── pv_code.py # Core logic: weather fetching & PV production calculations  
├── streamlit.py # Streamlit UI for user inputs and plots  
├── requirements.txt # Python dependencies  
└── README.md  

## Create and activate a virtual environment (optional but recommended)
python -m venv .venv  
source .venv/bin/activate   # Linux/Mac  

## Local run
### Install dependencies
````
pip install -r requirements.txt
````

### Run
````
streamlit run streamlit.py
````

## Docker
````
docker build -t <image-name> .
````
`````
docker run --rm -p 8501:8501 <image-name>
