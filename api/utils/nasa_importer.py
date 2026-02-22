import os
import requests
from datetime import datetime, timedelta
from dotenv import load_dotenv

load_dotenv()

NASA_API_KEY = os.getenv("NASA_API_KEY")
if not NASA_API_KEY:
    raise ValueError("NASA_API_KEY is not set in environment variables")

NASA_API_BASE_URL = "https://kauai.ccmc.gsfc.nasa.gov/DONKI/WS/get"


def fetch_flr_events(start_date: str, end_date: str):
    url = f"{NASA_API_BASE_URL}/FLR?startDate={start_date}&endDate={end_date}&api_key={NASA_API_KEY}"
    response = requests.get(url, timeout=15)
    response.raise_for_status()
    return response.json()


def fetch_gst_events(start_date: str, end_date: str):
    url = f"{NASA_API_BASE_URL}/GST?startDate={start_date}&endDate={end_date}&api_key={NASA_API_KEY}"
    response = requests.get(url, timeout=15)
    response.raise_for_status()
    return response.json()


def fetch_recent_donki_events():
    end_date = datetime.utcnow().date()
    start_date = end_date - timedelta(days=30)
    flr = fetch_flr_events(str(start_date), str(end_date))
    gst = fetch_gst_events(str(start_date), str(end_date))
    return {"flr": flr, "gst": gst}
