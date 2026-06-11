"""
Travel Planning Agent - Main agent that orchestrates trip planning
"""

import json
import re
from typing import Optional, Dict, Any, List
from datetime import datetime, timedelta

from langchain.agents import AgentExecutor, create_tool_calling_agent
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.language_models import BaseLanguageModel
from langchain_community.chat_models import ChatOpenAI
from langchain.schema import HumanMessage, AIMessage, SystemMessage

from TravelAssistant.tools.flight_tool import FlightSearchTool
from TravelAssistant.tools.hotel_tool import HotelRecommendationTool
from TravelAssistant.tools.places_tool import PlacesDiscoveryTool
from TravelAssistant.tools.weather_tool import WeatherLookupTool
from TravelAssistant.tools.budget_tool import BudgetEstimationTool


class TravelPlanningAgent:
    """
    Main travel planning agent that uses LangChain to orchestrate
    trip planning with multiple tools.
    """
    
    def __init__(self, llm: Optional[BaseLanguageModel] = None, 
                 openai_api_key: Optional[str] = None):
        """
        Initialize the travel planning agent.
        
        Args:
            llm: Optional language model to use. If not provided, will use ChatOpenAI
            openai_api_key: API key for OpenAI (required if llm not provided)
        """
        self.llm = llm
        self.openai_api_key = openai_api_key
        
        # Initialize tools
        self.tools = self._initialize_tools()
        
        # Initialize agent
        self.agent = None
        self.agent_executor = None
        
        # Store results from tool calls
        self.selected_flight = None
        self.selected_hotel = None
        self.selected_places = []
        self.weather_data = None
        self.budget_data = None
    
    def _initialize_tools(self) -> list:
        """Initialize all travel planning tools."""
        return [
            FlightSearchTool(),
            HotelRecommendationTool(),
            PlacesDiscoveryTool(),
            WeatherLookupTool(),
            BudgetEstimationTool()
        ]
    
    def _create_agent(self):
        """Create the LangChain agent with tools."""
        if self.llm is None:
            if self.openai_api_key is None:
                raise ValueError("OpenAI API key is required. Set OPENAI_API_KEY environment variable or pass openai_api_key parameter.")
            self.llm = ChatOpenAI(
                model="gpt-4",
                temperature=0.3,
                api_key=self.openai_api_key
            )
        
        # Create the prompt template
        system_prompt = """You are an expert travel planning assistant. Your job is to help users plan their trips by:

1. Finding the best flight options from their departure city to their destination
2. Recommending suitable hotels based on their preferences and budget
3. Suggesting interesting places to visit at their destination
4. Providing weather forecasts for their travel dates
5. Estimating the total trip budget

You have access to the following tools:
- flight_search: Search for flights between cities
- hotel_search: Find hotels in a destination city
- places_search: Discover tourist attractions and places to visit
- weather_lookup: Get weather forecasts for destinations
- budget_estimator: Calculate total trip budget

When a user asks you to plan a trip, you should:
1. Extract key information: departure city, destination, travel dates, number of travelers, budget preferences
2. Use your tools to gather information about flights, hotels, places, and weather
3. Make recommendations based on the user's preferences (e.g., cheapest, highest rated, best value)
4. Create a day-by-day itinerary with suggested activities
5. Provide a complete budget breakdown

Always be helpful, friendly, and provide detailed recommendations. When presenting results, format them in a clear, readable way with proper sections.

If the user doesn't provide all necessary information, ask clarifying questions before proceeding.

IMPORTANT: Always use your tools to get accurate information. Do not make up flight numbers, hotel names, or prices.
"""
        
        prompt = ChatPromptTemplate.from_messages([
            ("system", system_prompt),
            MessagesPlaceholder(variable_name="chat_history", optional=True),
            ("human", "{input}"),
            MessagesPlaceholder(variable_name="agent_scratchpad")
        ])
        
        # Create the agent
        agent = create_tool_calling_agent(
            llm=self.llm,
            tools=self.tools,
            prompt=prompt
        )
        
        # Create the agent executor
        agent_executor = AgentExecutor(
            agent=agent,
            tools=self.tools,
            verbose=True,
            handle_parsing_errors=True,
            max_iterations=10,
            max_execution_time=60
        )
        
        self.agent = agent
        self.agent_executor = agent_executor
        
        return agent_executor
    
    def plan_trip(self, user_query: str, chat_history: Optional[list] = None) -> Dict[str, Any]:
        """
        Process a travel planning request and return the itinerary.
        
        Args:
            user_query: The user's travel planning query
            chat_history: Optional chat history for context
            
        Returns:
            Dictionary containing the trip plan and results
        """
        if self.agent_executor is None:
            self._create_agent()
        
        # Prepare input
        input_data = {
            "input": user_query,
            "chat_history": chat_history or []
        }
        
        # Execute the agent
        result = self.agent_executor.invoke(input_data)
        
        return {
            "query": user_query,
            "response": result.get("output", ""),
            "intermediate_steps": result.get("intermediate_steps", [])
        }
    
    def generate_structured_itinerary(self, destination: str, source: str,
                                      num_days: int = 3,
                                      travel_date: Optional[str] = None,
                                      budget_preference: str = "balanced",
                                      num_travelers: int = 1) -> Dict[str, Any]:
        """
        Generate a structured itinerary using the tools directly.
        This method provides more control over the output format.
        
        Args:
            destination: Destination city
            source: Departure city
            num_days: Number of days for the trip
            travel_date: Start date in YYYY-MM-DD format
            budget_preference: 'budget', 'balanced', or 'luxury'
            num_travelers: Number of people traveling
            
        Returns:
            Dictionary containing structured itinerary
        """
        itinerary = {
            "destination": destination,
            "source": source,
            "num_days": num_days,
            "travel_date": travel_date or datetime.now().strftime("%Y-%m-%d"),
            "num_travelers": num_travelers,
            "budget_preference": budget_preference,
            "flight": None,
            "hotel": None,
            "weather": None,
            "places": [],
            "day_wise_plan": [],
            "budget": None
        }
        
        # 1. Search for flights
        flight_tool = self.tools[0]
        if budget_preference == "budget":
            flight_result = json.loads(flight_tool._run(source=source, destination=destination, preference="cheapest"))
        elif budget_preference == "luxury":
            flight_result = json.loads(flight_tool._run(source=source, destination=destination, preference="fastest"))
        else:
            flight_result = json.loads(flight_tool._run(source=source, destination=destination))
        
        if flight_result.get("success") and flight_result.get("flights"):
            itinerary["flight"] = flight_result["flights"][0]
        
        # 2. Search for hotels
        hotel_tool = self.tools[1]
        if budget_preference == "budget":
            hotel_result = json.loads(hotel_tool._run(city=destination, preference="cheapest"))
        elif budget_preference == "luxury":
            hotel_result = json.loads(hotel_tool._run(city=destination, preference="highest_rated"))
        else:
            hotel_result = json.loads(hotel_tool._run(city=destination, preference="best_value"))
        
        if hotel_result.get("success") and hotel_result.get("hotels"):
            itinerary["hotel"] = hotel_result["hotels"][0]
        
        # 3. Get weather forecast
        weather_tool = self.tools[3]
        end_date = (datetime.strptime(itinerary["travel_date"], "%Y-%m-%d") + 
                   timedelta(days=num_days)).strftime("%Y-%m-%d")
        weather_result = json.loads(weather_tool._run(city=destination, 
                                                     start_date=itinerary["travel_date"],
                                                     end_date=end_date))
        if weather_result.get("success"):
            itinerary["weather"] = weather_result.get("forecast", [])
        
        # 4. Search for places to visit
        places_tool = self.tools[2]
        places_result = json.loads(places_tool._run(city=destination, preference="highest_rated"))
        if places_result.get("success"):
            itinerary["places"] = places_result.get("places", [])[:num_days * 2]  # 2 places per day max
        
        # 5. Create day-wise plan
        places_list = itinerary["places"]
        for day in range(1, num_days + 1):
            day_plan = {
                "day": day,
                "activities": [],
                "places": []
            }
            
            # Add 1-2 places per day
            start_idx = (day - 1) * 2
            end_idx = min(day * 2, len(places_list))
            
            for i in range(start_idx, end_idx):
                if i < len(places_list):
                    place = places_list[i]
                    day_plan["places"].append({
                        "name": place["name"],
                        "type": place["type"],
                        "description": place["description"],
                        "suggested_duration": place["suggested_duration"]
                    })
            
            itinerary["day_wise_plan"].append(day_plan)
        
        # 6. Calculate budget
        budget_tool = self.tools[4]
        flight_price = itinerary["flight"]["price"] if itinerary["flight"] else 5000
        hotel_price = itinerary["hotel"]["price_per_night"] if itinerary["hotel"] else 3000
        
        budget_result = json.loads(budget_tool._run(
            flight_price=flight_price,
            hotel_price_per_night=hotel_price,
            num_nights=num_days,
            city=destination,
            num_travelers=num_travelers
        ))
        
        if budget_result.get("success"):
            itinerary["budget"] = budget_result
        
        return itinerary
    
    def format_itinerary(self, itinerary: Dict[str, Any]) -> str:
        """
        Format the itinerary into a human-readable string.
        
        Args:
            itinerary: The structured itinerary dictionary
            
        Returns:
            Formatted string representation of the itinerary
        """
        lines = []
        lines.append("=" * 60)
        lines.append(f"  YOUR {itinerary['num_days']}-DAY TRIP TO {itinerary['destination'].upper()}")
        lines.append(f"  {itinerary['travel_date']} | {itinerary['num_travelers']} Traveler(s)")
        lines.append("=" * 60)
        lines.append("")
        
        # Flight Details
        lines.append("✈️  FLIGHT SELECTED:")
        lines.append("-" * 40)
        if itinerary["flight"]:
            flight = itinerary["flight"]
            lines.append(f"  Airline: {flight['airline']} ({flight['flight_number']})")
            lines.append(f"  Route: {itinerary['source']} → {itinerary['destination']}")
            lines.append(f"  Departure: {flight['departure_time']} | Arrival: {flight['arrival_time']}")
            lines.append(f"  Duration: {flight['duration']}")
            lines.append(f"  Price: ₹{flight['price']:,}")
        else:
            lines.append("  No flight information available")
        lines.append("")
        
        # Hotel Details
        lines.append("🏨  HOTEL RECOMMENDATION:")
        lines.append("-" * 40)
        if itinerary["hotel"]:
            hotel = itinerary["hotel"]
            lines.append(f"  {hotel['name']} ⭐{hotel['star_rating']}")
            lines.append(f"  Area: {hotel['area']}")
            lines.append(f"  Room: {hotel['room_type']}")
            lines.append(f"  Rating: {hotel['guest_rating']}/5.0")
            lines.append(f"  Price: ₹{hotel['price_per_night']:,}/night")
            lines.append(f"  Amenities: {', '.join(hotel['amenities'][:4])}")
        else:
            lines.append("  No hotel information available")
        lines.append("")
        
        # Weather Forecast
        lines.append("🌤️  WEATHER FORECAST:")
        lines.append("-" * 40)
        if itinerary["weather"]:
            for day_weather in itinerary["weather"]:
                date = day_weather.get("date", "N/A")
                temp_max = day_weather.get("temperature_max")
                temp_min = day_weather.get("temperature_min")
                desc = day_weather.get("weather_description", "N/A")
                if temp_max is not None and temp_min is not None:
                    lines.append(f"  {date}: {desc} ({temp_min}°C - {temp_max}°C)")
                else:
                    lines.append(f"  {date}: {desc}")
        else:
            lines.append("  No weather data available")
        lines.append("")
        
        # Day-wise Itinerary
        lines.append("📅  DAY-WISE ITINERARY:")
        lines.append("-" * 40)
        for day_plan in itinerary["day_wise_plan"]:
            lines.append(f"  Day {day_plan['day']}:")
            if day_plan["places"]:
                for place in day_plan["places"]:
                    lines.append(f"    • {place['name']} ({place['type']})")
                    lines.append(f"      {place['description'][:80]}...")
                    lines.append(f"      Suggested time: {place['suggested_duration']}")
            else:
                lines.append("    No specific places planned")
            lines.append("")
        
        # Budget Breakdown
        lines.append("💰  BUDGET BREAKDOWN:")
        lines.append("-" * 40)
        if itinerary["budget"]:
            budget = itinerary["budget"]
            breakdown = budget.get("breakdown", {})
            
            if "flight" in breakdown:
                lines.append(f"  Flight: ₹{breakdown['flight']['total']:,}")
            if "hotel" in breakdown:
                lines.append(f"  Hotel ({breakdown['hotel']['nights']} nights): ₹{breakdown['hotel']['total']:,}")
            if "daily_expenses" in breakdown:
                lines.append(f"  Daily Expenses: ₹{breakdown['daily_expenses']['total']:,}")
            if "entry_fees" in budget and budget["entry_fees"]["included"]:
                lines.append(f"  Entry Fees: ₹{budget['entry_fees']['total']:,}")
            
            lines.append("-" * 40)
            lines.append(f"  TOTAL: ₹{budget.get('total_cost', 0):,}")
            lines.append(f"  Per Person: ₹{budget.get('cost_per_person', 0):,}")
        else:
            lines.append("  No budget information available")
        
        lines.append("")
        lines.append("=" * 60)
        lines.append("  Have a wonderful trip! 🎉")
        lines.append("=" * 60)
        
        return "\n".join(lines)


def create_travel_agent(openai_api_key: Optional[str] = None, 
                        llm: Optional[BaseLanguageModel] = None) -> TravelPlanningAgent:
    """
    Factory function to create a TravelPlanningAgent.
    
    Args:
        openai_api_key: OpenAI API key
        llm: Optional custom language model
        
    Returns:
        Configured TravelPlanningAgent instance
    """
    return TravelPlanningAgent(llm=llm, openai_api_key=openai_api_key)