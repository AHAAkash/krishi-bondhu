import json
import os
import requests
from typing import Dict, Any
from fastmcp import FastMCP

# Initialize FastMCP server
mcp = FastMCP("Advisory MCP Server")

# Load districts data
DISTRICTS_FILE = os.path.join(os.path.dirname(__file__), '..', 'data', 'bd_districts.json')
try:
    with open(DISTRICTS_FILE, 'r', encoding='utf-8') as f:
        BD_DISTRICTS = json.load(f)
except FileNotFoundError:
    BD_DISTRICTS = {}

# Load prices data
PRICES_FILE = os.path.join(os.path.dirname(__file__), '..', 'data', 'market_prices.json')
try:
    with open(PRICES_FILE, 'r', encoding='utf-8') as f:
        MARKET_PRICES = json.load(f)
except FileNotFoundError:
    MARKET_PRICES = {}

# Load pesticides data
PESTICIDES_FILE = os.path.join(os.path.dirname(__file__), '..', 'data', 'banned_pesticides_bd.json')
try:
    with open(PESTICIDES_FILE, 'r', encoding='utf-8') as f:
        BANNED_PESTICIDES = json.load(f)
except FileNotFoundError:
    BANNED_PESTICIDES = {}

@mcp.tool()
def get_weather(district: str) -> dict:
    """
    Get current weather and short forecast for a Bangladeshi district.
    """
    district_key = district.strip().title()
    if district_key not in BD_DISTRICTS:
        return {"error": f"District '{district}' not found. Please provide a major Bangladeshi district."}
    
    coords = BD_DISTRICTS[district_key]
    url = "https://api.open-meteo.com/v1/forecast"
    params = {
        "latitude": coords["lat"],
        "longitude": coords["lon"],
        "current": ["temperature_2m", "relative_humidity_2m", "precipitation"],
        "daily": ["temperature_2m_max", "temperature_2m_min", "precipitation_sum"],
        "timezone": "Asia/Dhaka",
        "forecast_days": 3
    }
    
    try:
        response = requests.get(url, params=params)
        response.raise_for_status()
        data = response.json()
        
        current = data.get("current", {})
        daily = data.get("daily", {})
        
        forecast = []
        for i in range(len(daily.get("time", []))):
            forecast.append({
                "date": daily["time"][i],
                "temp_max": daily["temperature_2m_max"][i],
                "temp_min": daily["temperature_2m_min"][i],
                "precip_sum": daily["precipitation_sum"][i]
            })
            
        result = {
            "district": district_key,
            "current_conditions": {
                "temperature_celsius": current.get("temperature_2m"),
                "relative_humidity_percent": current.get("relative_humidity_2m"),
                "precipitation_mm": current.get("precipitation")
            },
            "forecast": forecast
        }
        return result
    except Exception as e:
        return {"error": f"Failed to fetch weather data: {str(e)}"}

@mcp.tool()
def get_market_price(crop: str) -> dict:
    """
    Get the indicative market price (in BDT/kg) for a common crop in Bangladesh.
    Note: These are sample/indicative prices only, not live-scraped.
    """
    crop_key = crop.strip().title()
    if crop_key not in MARKET_PRICES:
        return {"error": f"Price data not available for '{crop}'.", "note": "sample/indicative data"}
    
    return {
        "crop": crop_key,
        "price_bdt_per_kg": MARKET_PRICES[crop_key],
        "note": "sample/indicative data"
    }

@mcp.tool()
def check_pesticide_safety(chemical_name: str) -> dict:
    """
    Check if a pesticide or agro-chemical is banned or restricted in Bangladesh.
    """
    chemical_key = chemical_name.strip().title()
    # Basic case-insensitive lookup
    for key, data in BANNED_PESTICIDES.items():
        if key.lower() == chemical_name.strip().lower():
            return {
                "chemical": key,
                "status": data["status"],
                "reason": data["reason"]
            }
            
    return {
        "chemical": chemical_key,
        "status": "not_listed_as_banned",
        "reason": "This chemical is not present in our curated list of banned or restricted pesticides in Bangladesh. However, always verify with local authorities."
    }

if __name__ == "__main__":
    print("Testing get_weather for Rangpur:")
    print(json.dumps(get_weather("Rangpur"), indent=2))
    print("-" * 40)
    print("Testing get_market_price for Rice:")
    print(json.dumps(get_market_price("Rice"), indent=2))
    print("-" * 40)
    print("Testing check_pesticide_safety for DDT:")
    print(json.dumps(check_pesticide_safety("DDT"), indent=2))
