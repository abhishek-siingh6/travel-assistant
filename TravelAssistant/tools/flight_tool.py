"""
Flight Search Tool - Searches for flights between cities
"""

import json
import os
from typing import Optional, Type, Any
from langchain.tools import BaseTool
from pydantic import BaseModel, Field


class FlightSearchInput(BaseModel):
    """Input schema for FlightSearchTool."""
    source: str = Field(description="Departure city")
    destination: str = Field(description="Arrival city")
    preference: Optional[str] = Field(default=None, description="Optional preference for 'cheapest' or 'fastest' flight")


class FlightSearchTool(BaseTool):
    """Tool for searching flights between cities."""
    
    name: str = "flight_search"
    description: str = """
    Search for flights between source and destination cities.
    Use this tool to find available flights for travel planning.
    
    Parameters:
    - source: Departure city
    - destination: Arrival city
    - preference: Optional preference for 'cheapest' or 'fastest' flight
    
    Returns a list of available flights with details like airline, timing, price, and duration.
    """
    args_schema: Type[BaseModel] = FlightSearchInput
    
    def __init__(self, data_path: str = None, **kwargs):
        """Initialize the flight search tool with data file path."""
        super().__init__(**kwargs)
        if data_path is None:
            data_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 
                                     "data", "flights.json")
        object.__setattr__(self, 'data_path', data_path)
        self._load_data()
    
    def _load_data(self):
        """Load flight data from JSON file."""
        try:
            with open(object.__getattribute__(self, 'data_path'), 'r', encoding='utf-8') as f:
                flights = json.load(f)
            object.__setattr__(self, 'flights', flights)
        except FileNotFoundError:
            object.__setattr__(self, 'flights', [])
            print(f"Warning: Flight data file not found")
        except json.JSONDecodeError:
            object.__setattr__(self, 'flights', [])
            print(f"Warning: Invalid JSON in flight data file")
    
    def _get_flights(self):
        """Get flights data."""
        return object.__getattribute__(self, 'flights')
    
    def _run(self, source: str, destination: str, preference: Optional[str] = None) -> str:
        """
        Execute the flight search.
        
        Args:
            source: Departure city
            destination: Arrival city
            preference: Optional preference ('cheapest' or 'fastest')
            
        Returns:
            JSON string with flight search results
        """
        flights = self._get_flights()
        
        # Normalize city names for case-insensitive search
        source_lower = source.lower().strip()
        destination_lower = destination.lower().strip()
        
        # Filter flights matching source and destination
        matching_flights = [
            flight for flight in flights
            if (flight['source'].lower() == source_lower and 
                flight['destination'].lower() == destination_lower)
        ]
        
        if not matching_flights:
            return json.dumps({
                "success": False,
                "message": f"No flights found from {source} to {destination}",
                "flights": []
            }, indent=2)
        
        # Apply preference sorting
        if preference:
            preference_lower = preference.lower().strip()
            if preference_lower == "cheapest":
                matching_flights.sort(key=lambda x: x['price'])
            elif preference_lower == "fastest":
                matching_flights.sort(key=lambda x: self._parse_duration(x['duration']))
        
        # Format the results
        formatted_flights = []
        for flight in matching_flights:
            formatted_flights.append({
                "flight_id": flight['flight_id'],
                "airline": flight['airline'],
                "flight_number": flight['flight_number'],
                "departure_time": flight['departure_time'],
                "arrival_time": flight['arrival_time'],
                "duration": flight['duration'],
                "price": flight['price'],
                "stops": flight['stops'],
                "aircraft": flight['aircraft']
            })
        
        result = {
            "success": True,
            "source": source,
            "destination": destination,
            "total_flights": len(matching_flights),
            "flights": formatted_flights
        }
        
        if preference:
            result["sorted_by"] = preference
            
        return json.dumps(result, indent=2)
    
    def _parse_duration(self, duration_str: str) -> int:
        """Parse duration string like '2h 30m' to minutes."""
        try:
            parts = duration_str.replace(' ', '').replace('m', '').split('h')
            hours = int(parts[0]) if parts[0] else 0
            minutes = int(parts[1]) if len(parts) > 1 and parts[1] else 0
            return hours * 60 + minutes
        except (ValueError, IndexError):
            return 9999
    
    async def _arun(self, source: str, destination: str, preference: Optional[str] = None) -> str:
        """Async version of the flight search."""
        return self._run(source, destination, preference)