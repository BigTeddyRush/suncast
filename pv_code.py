import openmeteo_requests
import requests_cache
import pandas as pd
from retry_requests import retry
import pandas as pd
import matplotlib.pyplot as plt
import pvlib

def catch_weather_data(longitude: float, latitude: float,
    start_date: str, end_date: str, timezone: str, tilt: int, azimuth: int) -> pd.DataFrame:
    
    # Setup the Open-Meteo API client with cache and retry on error
    cache_session = requests_cache.CachedSession('.cache', expire_after = -1)
    retry_session = retry(cache_session, retries = 5, backoff_factor = 0.2)
    openmeteo = openmeteo_requests.Client(session = retry_session)

    # Make sure all required weather variables are listed here
    # The order of variables in hourly or daily is important to assign them correctly below
    url = "https://archive-api.open-meteo.com/v1/archive"
    params = {
        "latitude": latitude,
        "longitude": longitude,
        "start_date": start_date,
        "end_date": end_date,
        "hourly": ["temperature_2m", "wind_speed_10m", "shortwave_radiation", "diffuse_radiation", "direct_normal_irradiance"],
        "timezone": timezone,
        "tilt": tilt,
        "azimuth": azimuth
    }
    responses = openmeteo.weather_api(url, params=params)

    # Process first location. Add a for-loop for multiple locations or weather models
    response = responses[0]

    # Process hourly data. The order of variables needs to be the same as requested.
    hourly = response.Hourly()
    hourly_temperature_2m = hourly.Variables(0).ValuesAsNumpy()
    hourly_wind_speed_10m = hourly.Variables(1).ValuesAsNumpy()
    hourly_shortwave_radiation = hourly.Variables(2).ValuesAsNumpy()
    hourly_diffuse_radiation = hourly.Variables(3).ValuesAsNumpy()
    hourly_direct_normal_irradiance = hourly.Variables(4).ValuesAsNumpy()

    hourly_data = {"date": pd.date_range(
        start = pd.to_datetime(hourly.Time(), unit = "s", utc = True),
        end = pd.to_datetime(hourly.TimeEnd(), unit = "s", utc = True),
        freq = pd.Timedelta(seconds = hourly.Interval()),
        inclusive = "left"
    )}

    hourly_data["temperature_2m"] = hourly_temperature_2m
    hourly_data["wind_speed_10m"] = hourly_wind_speed_10m
    hourly_data["shortwave_radiation"] = hourly_shortwave_radiation
    hourly_data["diffuse_radiation"] = hourly_diffuse_radiation
    hourly_data["direct_normal_irradiance"] = hourly_direct_normal_irradiance

    hourly_dataframe = pd.DataFrame(data = hourly_data)
    return hourly_dataframe

def calc_pv_production(longitude: float, latitude: float, start_date: str, end_date: str,
                       timezone: str, tilt: int, azimuth: int, altitude: int, 
                       module_type: str, inverter_typ: str, num_modules: int):
    """
    Calculate PV production for a given location, time period, and system configuration.

    Parameters:
    - longitude (float): Longitude of the location.
    - latitude (float): Latitude of the location.
    - start_date (str): Start date for the simulation (YYYY-MM-DD).
    - end_date (str): End date for the simulation (YYYY-MM-DD).
    - timezone (str): Timezone of the location.
    - tilt (int): Tilt angle of the modules.
    - azimuth (int): Azimuth angle of the modules.
    - altitude (int): Altitude of the location.
    - module_type (str): Name of the PV module from Sandia database.
    - num_modules (int): Number of PV modules per inverter.

    Returns:
    - ac_total (pandas.Series): Total AC power output per inverter.
    """

    # Retrieve PV module and inverter databases
    sandia_modules = pvlib.pvsystem.retrieve_sam('SandiaMod')
    sapm_inverters = pvlib.pvsystem.retrieve_sam('cecinverter')

    # Select module and inverter
    module = sandia_modules[module_type]
    inverter = sapm_inverters[inverter_typ]

    # Select temperature model parameters
    temperature_model_parameters = pvlib.temperature.TEMPERATURE_MODEL_PARAMETERS['sapm']['open_rack_glass_glass']

    # Fetch weather data
    weather = catch_weather_data(longitude, latitude, start_date, end_date, timezone, tilt, azimuth)
    weather.index = pd.to_datetime(weather["date"])  # Ensure datetime index

    # Solar position calculations
    solpos = pvlib.solarposition.get_solarposition(
        time=weather.index,
        latitude=latitude,
        longitude=longitude,
        altitude=altitude,
        temperature=weather["temperature_2m"],
        pressure=pvlib.atmosphere.alt2pres(altitude),
    )

    # Compute extra-terrestrial radiation
    dni_extra = pvlib.irradiance.get_extra_radiation(weather.index)

    # Compute airmass
    airmass = pvlib.atmosphere.get_relative_airmass(solpos['apparent_zenith'])
    pressure = pvlib.atmosphere.alt2pres(altitude)
    am_abs = pvlib.atmosphere.get_absolute_airmass(airmass, pressure)

    # Compute angle of incidence (AOI)
    aoi = pvlib.irradiance.aoi(
        tilt,
        azimuth,
        solpos["apparent_zenith"],
        solpos["azimuth"],
    )

    # Compute total irradiance on the module surface
    total_irradiance = pvlib.irradiance.get_total_irradiance(
        tilt,
        azimuth,
        solpos['apparent_zenith'],
        solpos['azimuth'],
        weather['direct_normal_irradiance'],
        weather['shortwave_radiation'],
        weather['diffuse_radiation'],
        dni_extra=dni_extra,
        model='haydavies',
    )

    # Compute cell temperature
    cell_temperature = pvlib.temperature.sapm_cell(
        total_irradiance['poa_global'],
        weather["temperature_2m"],
        weather["wind_speed_10m"],
        **temperature_model_parameters,
    )

    # Compute effective irradiance
    effective_irradiance = pvlib.pvsystem.sapm_effective_irradiance(
        total_irradiance['poa_direct'],
        total_irradiance['poa_diffuse'],
        am_abs,
        aoi,
        module,
    )

    # Compute DC power output per module
    dc_per_module = pvlib.pvsystem.sapm(effective_irradiance, cell_temperature, module)

    # Combine multiple modules in parallel to one inverter
    # - Assume all modules are connected in parallel (voltage stays the same, current adds up)
    dc_combined = {
        'v_mp': dc_per_module['v_mp'],  # Voltage remains the same in parallel
        'p_mp': dc_per_module['p_mp'] * num_modules,  # Power is summed up
    }

    # Compute AC power output per inverter
    ac_total = pvlib.inverter.sandia(dc_combined['v_mp'], dc_combined['p_mp'], inverter)

    return ac_total