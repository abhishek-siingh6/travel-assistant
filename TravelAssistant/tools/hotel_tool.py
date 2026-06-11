"""
Hotel Recommendation Tool - Searches for hotels in a city
"""

import json
import os
from typing import Optional, Type
from langchain.tools import BaseTool
from pydantic import BaseModel, Field


class HotelSearchInput(BaseModel):
    """Input schema for HotelRecommendationTool."""
    city: str = Field(description="Destination city to search for hotels")
    min_rating: Optional[float] = Field(default=None, description="Optional minimum guest rating (1-5 scale)")
    max_price: Optional[int] = Field(default=None, description="Optional maximum price per night in INR")
    preference: Optional[str] = Field(default=None, description="Optional preference for 'cheapest', 'highest_rated', or 'best_value'")


class HotelRecommendationTool(BaseTool):
    """Tool for recommending hotels in a city."""
    
    name: str = "hotel_search"
    description: str = """
    Search for hotels in a specific city based on preferences.
    Use this tool to find accommodation options for travel planning.
    
    Parameters:
    - city: Destination city to search for hotels
    - min_rating: Optional minimum guest rating (1-5 scale)
    - max_price: Optional maximum price per night in INR
    - preference: Optional preference for 'cheapest', 'highest_rated', or 'best_value'
    
    Returns a list of available hotels with details like name, rating, price, amenities, and contact.
    """
    args_schema: Type[BaseModel] = HotelSearchInput
    
    def __init__(self, data_path: str = None, **kwargs):
        """Initialize the hotel recommendation tool with data file path."""
        super().__init__(**kwargs)
        if data_path is None:
            data_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 
                                     "data", "hotels.json")
        object.__setattr__(self, 'data_path', data_path)
        self._load_data()
    
    def _load_data(self):
        """Load hotel data from JSON file."""
        try:
            with open(object.__getattribute__(self, 'data_path'), 'r', encoding='utf-8') as f:
                hotels = json.load(f)
            object.__setattr__(self, 'hotels', hotels)
        except FileNotFoundError:
            object.__setattr__(self, 'hotels', [])
            print(f"Warning: Hotel data file not found")
        except json.JSONDecodeError:
            object.__setattr__(self, 'hotels', [])
            print(f"Warning: Invalid JSON in hotel data file")
    
    def _get_hotels(self):
        """Get hotels data."""
        return object.__getattribute__(self, 'hotels')
    
    def _run(self, city: str, min_rating: Optional[float] = None, 
             max_price: Optional[int] = None, preference: Optional[str] = None) -> str:
        """
        Execute the hotel search.
        
        Args:
            city: Destination city
            min_rating: Minimum guest rating filter
            max_price: Maximum price per night filter
            preference: Sorting preference ('cheapest', 'highest_rated', 'best_value')
            
        Returns:
            JSON string with hotel search results
        """
        hotels = self._get_hotels()
        
        # Normalize city name for case-insensitive search
        city_lower = city.lower().strip()
        
        # Filter hotels matching city
        matching_hotels = [
            hotel for hotel in hotels
            if hotel['city'].lower() == city_lower
        ]
        
        # Apply rating filter
        if min_rating is not None:
            matching_hotels = [
                hotel for hotel in matching_hotels
                if hotel['guest_rating'] >= min_rating
            ]
        
        # Apply price filter
        if max_price is not None:
            matching_hotels = [
                hotel for hotel in matching_hotels
                if hotel['price_per_night'] <= max_price
            ]
        
        if not matching_hotels:
            return json.dumps({
                "success": False,
                "message": f"No hotels found in {city} matching the criteria",
                "hotels": []
            }, indent=2)
        
        # Apply preference sorting
        if preference:
            preference_lower = preference.lower().strip()
            if preference_lower == "cheapest":
                matching_hotels.sort(key=lambda x: x['price_per_night'])
            elif preference_lower == "highest_rated":
                matching_hotels.sort(key=lambda x: x['guest_rating'], reverse=True)
            elif preference_lower == "best_value":
                matching_hotels.sort(
                    key=lambda x: x['guest_rating'] / x['price_per_night'], 
                    reverse=True
                )
        
        # Format the results
        formatted_hotels = []
        for hotel in matching_hotels:
            formatted_hotels.append({
                "hotel_id": hotel['hotel_id'],
                "name": hotel['name'],
                "area": hotel['area'],
                "star_rating": hotel['star_rating'],
                "guest_rating": hotel['guest_rating'],
                "price_per_night": hotel['price_per_night'],
                "room_type": hotel['room_type'],
                "amenities": hotel['amenities'],
                "contact": hotel['contact']
            })
        
        result = {
            "success": True,
            "city": city,
            "total_hotels": len(matching_hotels),
            "hotels": formatted_hotels
        }
        
        if min_rating is not None:
            result["filters"] = {"min_rating": min_rating}
        if max_price is not None:
            if "filters" not in result:
                result["filters"] = {}
            result["filters"]["max_price"] = max_price
        if preference:
            result["sorted_by"] = preference
            
        return json.dumps(result, indent=2)
    
    async def _arun(self, city: str, min_rating: Optional[float] = None,
                    max_price: Optional[int] = None, preference: Optional[str] = None) -> str:
        """Async version of the hotel search."""
        return self._run(city, min_rating, max_price, preference)