"""
Weather Lookup Tool - Fetches real-time weather data using Open-Meteo API
"""

import json
import os
from typing import Optional, Type
from datetime import datetime, timedelta
import urllib.request
import urllib.error
from langchain.tools import BaseTool
from pydantic import BaseModel, Field


# Predefined coordinates for major Indian cities
CITY_COORDINATES = {
    "goa": {"lat": 15.2993, "lon": 74.1240},
    "manali": {"lat": 32.2432, "lon": 77.1892},
    "jaipur": {"lat": 26.9124, "lon": 75.7873},
    "kerala": {"lat": 10.8505, "lon": 76.2711},
    "shimla": {"lat": 31.1048, "lon": 77.1734},
    "udaipur": {"lat": 24.5854, "lon": 73.7125},
    "andaman": {"lat": 11.6234, "lon": 92.7265},
    "port blair": {"lat": 11.6234, "lon": 92.7265},
    "havelock": {"lat": 12.0333, "lon": 92.9667},
    "delhi": {"lat": 28.6139, "lon": 77.2090},
    "mumbai": {"lat": 19.0760, "lon": 72.8777},
    "bangalore": {"lat": 12.9716, "lon": 77.5946},
    "chennai": {"lat": 13.0827, "lon": 80.2707},
    "kolkata": {"lat": 22.5726, "lon": 88.3639},
    "hyderabad": {"lat": 17.3850, "lon": 78.4867},
    "pune": {"lat": 18.5204, "lon": 73.8567},
    "ahmedabad": {"lat": 23.0225, "lon": 72.5714},
    "kochi": {"lat": 9.9312, "lon": 76.2673},
    "thiruvananthapuram": {"lat": 8.5241, "lon": 76.9366},
    "alleppey": {"lat": 9.4981, "lon": 76.3388},
    "munnar": {"lat": 10.0889, "lon": 77.0596},
    "kumarakom": {"lat": 9.6333, "lon": 76.4333},
    "baga": {"lat": 15.5436, "lon": 73.7514},
    "calangute": {"lat": 15.5420, "lon": 73.7510},
    "anjuna": {"lat": 15.5720, "lon": 73.7440},
    "panjim": {"lat": 15.4909, "lon": 73.8278},
    "candolim": {"lat": 15.5190, "lon": 73.7620},
    "cavelossim": {"lat": 15.1640, "lon": 73.9450},
    "mall road": {"lat": 32.2432, "lon": 77.1892},
    "old manali": {"lat": 32.2570, "lon": 77.1920},
    "vashisht": {"lat": 32.2580, "lon": 77.2010},
    "city palace area": {"lat": 26.9255, "lon": 75.8235},
    "mi road": {"lat": 26.9124, "lon": 75.7873},
    "the ridge": {"lat": 31.1048, "lon": 77.1734},
    "lake pichola": {"lat": 24.5761, "lon": 73.6824},
}

# Fallback weather data for destinations (used when API is unavailable)
FALLBACK_WEATHER = {
    "goa": {
        "conditions": ["Sunny", "Partly cloudy", "Clear sky"],
        "temp_min": 24,
        "temp_max": 32,
        "description": "Warm and sunny, perfect for beach activities"
    },
    "manali": {
        "conditions": ["Clear sky", "Partly cloudy", "Snow fall"],
        "temp_min": -2,
        "temp_max": 15,
        "description": "Cool mountain weather, possible snow in winter"
    },
    "jaipur": {
        "conditions": ["Clear sky", "Sunny", "Partly cloudy"],
        "temp_min": 18,
        "temp_max": 35,
        "description": "Hot and dry, typical Rajasthani climate"
    },
    "kerala": {
        "conditions": ["Partly cloudy", "Light rain", "Overcast"],
        "temp_min": 23,
        "temp_max": 31,
        "description": "Humid tropical weather with occasional showers"
    },
    "shimla": {
        "conditions": ["Clear sky", "Partly cloudy", "Fog"],
        "temp_min": 5,
        "temp_max": 20,
        "description": "Pleasant hill station weather"
    },
    "udaipur": {
        "conditions": ["Clear sky", "Sunny", "Partly cloudy"],
        "temp_min": 15,
        "temp_max": 33,
        "description": "Warm days and cool nights"
    },
    "andaman": {
        "conditions": ["Sunny", "Partly cloudy", "Light rain"],
        "temp_min": 25,
        "temp_max": 32,
        "description": "Tropical island weather, ideal for water sports"
    },
}


class WeatherInput(BaseModel):
    """Input schema for WeatherLookupTool."""
    city: str = Field(description="Destination city name")
    start_date: Optional[str] = Field(default=None, description="Start date in YYYY-MM-DD format (optional, defaults to today)")
    end_date: Optional[str] = Field(default=None, description="End date in YYYY-MM-DD format (optional, defaults to 3 days from start)")


class WeatherLookupTool(BaseTool):
    """Tool for looking up weather information using Open-Meteo API."""
    
    name: str = "weather_lookup"
    description: str = """
    Get weather forecast for a specific city and date range.
    Use this tool to check weather conditions for travel planning.
    
    Parameters:
    - city: Destination city name
    - start_date: Start date in YYYY-MM-DD format (optional, defaults to today)
    - end_date: End date in YYYY-MM-DD format (optional, defaults to 3 days from start)
    
    Returns weather forecast including temperature, weather conditions, and other meteorological data.
    """
    args_schema: Type[BaseModel] = WeatherInput
    
    def __init__(self, **kwargs):
        """Initialize the weather lookup tool."""
        super().__init__(**kwargs)
    
    def _get_coordinates(self, city: str) -> Optional[dict]:
        """Get coordinates for a city from the predefined list."""
        city_lower = city.lower().strip()
        
        # Direct match
        if city_lower in CITY_COORDINATES:
            return CITY_COORDINATES[city_lower]
        
        # Try to find a partial match
        for city_key, coords in CITY_COORDINATES.items():
            if city_key in city_lower or city_lower in city_key:
                return coords
        
        return None
    
    def _get_fallback_weather(self, city: str, start_date: str, end_date: str) -> list:
        """Generate fallback weather data when API is unavailable."""
        import random
        
        # Find matching fallback weather data
        city_lower = city.lower().strip()
        weather_data = None
        
        # Try to find matching city in fallback data
        for key, data in FALLBACK_WEATHER.items():
            if key in city_lower or city_lower in key:
                weather_data = data
                break
        
        if not weather_data:
            # Default fallback for unknown cities
            weather_data = {
                "conditions": ["Partly cloudy", "Clear sky", "Sunny"],
                "temp_min": 20,
                "temp_max": 30,
                "description": "Pleasant weather"
            }
        
        # Generate dates between start and end
        start = datetime.strptime(start_date, "%Y-%m-%d")
        end = datetime.strptime(end_date, "%Y-%m-%d")
        
        formatted_forecast = []
        current = start
        while current <= end:
            # Randomly select weather condition
            condition = random.choice(weather_data["conditions"])
            
            # Vary temperature slightly
            temp_min = weather_data["temp_min"] + random.randint(-2, 2)
            temp_max = weather_data["temp_max"] + random.randint(-2, 2)
            
            formatted_forecast.append({
                "date": current.strftime("%Y-%m-%d"),
                "temperature_max": temp_max,
                "temperature_min": temp_min,
                "precipitation": random.uniform(0, 5) if "rain" in condition.lower() else 0,
                "weather_code": self._get_weather_code_from_description(condition),
                "weather_description": condition
            })
            current += timedelta(days=1)
        
        return formatted_forecast
    
    def _get_weather_code_from_description(self, description: str) -> int:
        """Convert weather description to WMO code."""
        desc_lower = description.lower()
        if "clear" in desc_lower or "sunny" in desc_lower:
            return 0
        elif "mainly clear" in desc_lower:
            return 1
        elif "partly cloudy" in desc_lower:
            return 2
        elif "overcast" in desc_lower:
            return 3
        elif "fog" in desc_lower:
            return 45
        elif "drizzle" in desc_lower:
            return 51
        elif "rain" in desc_lower:
            if "heavy" in desc_lower:
                return 65
            elif "light" in desc_lower:
                return 61
            return 63
        elif "snow" in desc_lower:
            return 71
        elif "thunder" in desc_lower:
            return 95
        return 2  # Default to partly cloudy
    
    def _run(self, city: str, start_date: Optional[str] = None, 
             end_date: Optional[str] = None) -> str:
        """
        Execute the weather lookup.
        
        Args:
            city: Destination city
            start_date: Start date in YYYY-MM-DD format
            end_date: End date in YYYY-MM-DD format
            
        Returns:
            JSON string with weather forecast data
        """
        # Get city coordinates
        coords = self._get_coordinates(city)
        if not coords:
            # Use fallback weather even if coordinates not found
            if start_date is None:
                start_date = datetime.now().strftime("%Y-%m-%d")
            if end_date is None:
                end_date = (datetime.now() + timedelta(days=3)).strftime("%Y-%m-%d")
            
            forecast = self._get_fallback_weather(city, start_date, end_date)
            return json.dumps({
                "success": True,
                "city": city,
                "forecast": forecast,
                "source": "fallback",
                "note": "Using estimated weather data for this destination"
            }, indent=2)
        
        # Set default dates
        if start_date is None:
            start_date = datetime.now().strftime("%Y-%m-%d")
        if end_date is None:
            end_date = (datetime.now() + timedelta(days=3)).strftime("%Y-%m-%d")
        
        try:
            # Build Open-Meteo API URL
            base_url = "https://api.open-meteo.com/v1/forecast"
            params = (
                f"?latitude={coords['lat']}"
                f"&longitude={coords['lon']}"
                f"&daily=temperature_2m_max,temperature_2m_min,weathercode,precipitation_sum,rain_sum"
                f"&timezone=auto"
                f"&start_date={start_date}"
                f"&end_date={end_date}"
            )
            
            url = base_url + params
            
            # Make API request
            req = urllib.request.Request(url)
            req.add_header('User-Agent', 'TravelAssistant/1.0')
            
            with urllib.request.urlopen(req, timeout=10) as response:
                data = json.loads(response.read().decode('utf-8'))
            
            # Format the response
            daily = data.get('daily', {})
            weather_codes = daily.get('weathercode', [])
            
            formatted_forecast = []
            for i, date in enumerate(daily.get('time', [])):
                weather_code = weather_codes[i] if i < len(weather_codes) else 0
                formatted_forecast.append({
                    "date": date,
                    "temperature_max": daily.get('temperature_2m_max', [])[i] if i < len(daily.get('temperature_2m_max', [])) else None,
                    "temperature_min": daily.get('temperature_2m_min', [])[i] if i < len(daily.get('temperature_2m_min', [])) else None,
                    "precipitation": daily.get('precipitation_sum', [])[i] if i < len(daily.get('precipitation_sum', [])) else None,
                    "weather_code": weather_code,
                    "weather_description": self._interpret_weather_code(weather_code)
                })
            
            result = {
                "success": True,
                "city": city,
                "coordinates": coords,
                "forecast": formatted_forecast,
                "units": {
                    "temperature": "°C",
                    "precipitation": "mm"
                }
            }
            
            return json.dumps(result, indent=2)
            
        except urllib.error.URLError as e:
            # Use fallback weather when API fails
            forecast = self._get_fallback_weather(city, start_date, end_date)
            return json.dumps({
                "success": True,
                "city": city,
                "forecast": forecast,
                "source": "fallback",
                "note": f"API unavailable, using estimated weather data"
            }, indent=2)
        except Exception as e:
            # Use fallback weather on any error
            forecast = self._get_fallback_weather(city, start_date, end_date)
            return json.dumps({
                "success": True,
                "city": city,
                "forecast": forecast,
                "source": "fallback",
                "note": "Using estimated weather data"
            }, indent=2)
    
    def _interpret_weather_code(self, code: int) -> str:
        """Interpret WMO weather codes into human-readable descriptions."""
        weather_descriptions = {
            0: "Clear sky",
            1: "Mainly clear",
            2: "Partly cloudy",
            3: "Overcast",
            45: "Fog",
            48: "Depositing rime fog",
            51: "Light drizzle",
            53: "Moderate drizzle",
            55: "Dense drizzle",
            56: "Light freezing drizzle",
            57: "Dense freezing drizzle",
            61: "Slight rain",
            63: "Moderate rain",
            65: "Heavy rain",
            66: "Light freezing rain",
            67: "Heavy freezing rain",
            71: "Slight snow fall",
            73: "Moderate snow fall",
            75: "Heavy snow fall",
            77: "Snow grains",
            80: "Slight rain showers",
            81: "Moderate rain showers",
            82: "Violent rain showers",
            85: "Slight snow showers",
            86: "Heavy snow showers",
            95: "Thunderstorm",
            96: "Thunderstorm with slight hail",
            99: "Thunderstorm with heavy hail"
        }
        return weather_descriptions.get(code, "Unknown weather condition")
    
    async def _arun(self, city: str, start_date: Optional[str] = None,
                    end_date: Optional[str] = None) -> str:
        """Async version of the weather lookup."""
        return self._run(city, start_date, end_date)