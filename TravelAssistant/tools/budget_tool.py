"""
Budget Estimation Tool - Calculates total trip budget
"""

import json
from typing import Optional, Type
from langchain.tools import BaseTool
from pydantic import BaseModel, Field


class BudgetInput(BaseModel):
    """Input schema for BudgetEstimationTool."""
    flight_price: float = Field(description="Price of the flight ticket in INR")
    hotel_price_per_night: float = Field(description="Hotel price per night in INR")
    num_nights: int = Field(description="Number of nights staying at the hotel")
    city: Optional[str] = Field(default=None, description="Destination city (for estimating daily expenses)")
    num_travelers: int = Field(default=1, description="Number of people traveling")
    daily_expense: Optional[float] = Field(default=None, description="Estimated daily expense per person for food, transport, activities")
    include_entry_fees: bool = Field(default=True, description="Whether to include estimated entry fees for attractions")


class BudgetEstimationTool(BaseTool):
    """Tool for estimating travel budget."""
    
    name: str = "budget_estimator"
    description: str = """
    Estimate the total budget for a trip based on flight, hotel, and daily expenses.
    Use this tool to calculate the total cost of travel.
    
    Parameters:
    - flight_price: Price of the flight ticket in INR
    - hotel_price_per_night: Hotel price per night in INR
    - num_nights: Number of nights staying at the hotel
    - num_travelers: Number of people traveling (default: 1)
    - daily_expense: Estimated daily expense per person for food, transport, activities (default: 1000 INR)
    - include_entry_fees: Whether to include estimated entry fees for attractions (default: True)
    
    Returns a detailed budget breakdown with total cost.
    """
    args_schema: Type[BaseModel] = BudgetInput
    
    def __init__(self, **kwargs):
        """Initialize the budget estimation tool."""
        super().__init__(**kwargs)
        
        # Default daily expense estimates for different cities (per person)
        object.__setattr__(self, 'city_daily_expenses', {
            "goa": 1200,
            "manali": 1000,
            "jaipur": 800,
            "kerala": 1000,
            "shimla": 900,
            "udaipur": 800,
            "andaman": 1500,
        })
        
        # Average entry fees per attraction by city
        object.__setattr__(self, 'city_entry_fees', {
            "goa": 100,
            "manali": 200,
            "jaipur": 150,
            "kerala": 100,
            "shimla": 100,
            "udaipur": 200,
            "andaman": 150,
        })
    
    def _get_city_daily_expenses(self):
        """Get city daily expenses."""
        return object.__getattribute__(self, 'city_daily_expenses')
    
    def _get_city_entry_fees(self):
        """Get city entry fees."""
        return object.__getattribute__(self, 'city_entry_fees')
    
    def _run(self, flight_price: float, hotel_price_per_night: float, 
             num_nights: int, city: Optional[str] = None,
             num_travelers: int = 1, daily_expense: Optional[float] = None,
             include_entry_fees: bool = True) -> str:
        """
        Execute the budget estimation.
        
        Args:
            flight_price: Price of flight ticket in INR
            hotel_price_per_night: Hotel price per night in INR
            num_nights: Number of nights staying
            city: Destination city (for estimating daily expenses)
            num_travelers: Number of people traveling
            daily_expense: Daily expense per person (overrides city default)
            include_entry_fees: Whether to include entry fees
            
        Returns:
            JSON string with budget breakdown
        """
        city_daily_expenses = self._get_city_daily_expenses()
        city_entry_fees = self._get_city_entry_fees()
        
        # Calculate flight cost (for all travelers)
        total_flight_cost = flight_price * num_travelers
        
        # Calculate hotel cost (per room, assuming one room per booking)
        total_hotel_cost = hotel_price_per_night * num_nights
        
        # Determine daily expense based on city or provided value
        if daily_expense is None:
            city_lower = city.lower().strip() if city else ""
            daily_expense = city_daily_expenses.get(city_lower, 1000)
        
        # Calculate daily expenses (for all travelers)
        total_daily_expenses = daily_expense * num_travelers * num_nights
        
        # Calculate entry fees
        entry_fees = 0
        if include_entry_fees:
            # Estimate 2 attractions per day
            city_lower = city.lower().strip() if city else ""
            avg_entry_fee = city_entry_fees.get(city_lower, 100)
            num_attractions = min(num_nights * 2, 10)  # Cap at 10 attractions
            entry_fees = avg_entry_fee * num_attractions * num_travelers
        
        # Calculate total
        total_cost = total_flight_cost + total_hotel_cost + total_daily_expenses + entry_fees
        
        # Build budget breakdown
        budget_breakdown = {
            "success": True,
            "destination": city,
            "num_travelers": num_travelers,
            "num_nights": num_nights,
            "breakdown": {
                "flight": {
                    "price_per_person": flight_price,
                    "total": total_flight_cost,
                    "description": f"Flight tickets for {num_travelers} traveler(s)"
                },
                "hotel": {
                    "price_per_night": hotel_price_per_night,
                    "nights": num_nights,
                    "total": total_hotel_cost,
                    "description": f"Hotel stay for {num_nights} night(s)"
                },
                "daily_expenses": {
                    "per_person_per_day": daily_expense,
                    "days": num_nights,
                    "travelers": num_travelers,
                    "total": total_daily_expenses,
                    "description": f"Food, local transport, and miscellaneous for {num_nights} days"
                }
            },
            "entry_fees": {
                "included": include_entry_fees,
                "total": entry_fees,
                "description": f"Estimated entry fees for attractions" if include_entry_fees else "Not included"
            },
            "total_cost": total_cost,
            "cost_per_person": total_cost / num_travelers if num_travelers > 0 else 0
        }
        
        return json.dumps(budget_breakdown, indent=2)
    
    async def _arun(self, flight_price: float, hotel_price_per_night: float,
                    num_nights: int, city: Optional[str] = None,
                    num_travelers: int = 1, daily_expense: Optional[float] = None,
                    include_entry_fees: bool = True) -> str:
        """Async version of the budget estimation."""
        return self._run(flight_price, hotel_price_per_night, num_nights, city,
                        num_travelers, daily_expense, include_entry_fees)