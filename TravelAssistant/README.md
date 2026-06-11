# ✈️ AI Travel Planning Assistant

An intelligent, agentic AI-powered travel planning system built with LangChain that autonomously creates personalized trip itineraries.

## 🎯 Project Overview

This project addresses the common challenges travelers face when planning trips: switching between multiple websites, comparing inconsistent information, and manually building itineraries. Our AI Travel Agent uses LangChain's agentic capabilities to handle real-time information, reason like a travel expert, and provide optimized itineraries tailored to user preferences.

## 🌟 Features

- **Smart Flight Search**: Find and compare flights between cities with filtering options (cheapest, fastest)
- **Hotel Recommendations**: Get personalized hotel suggestions based on budget and preferences
- **Places Discovery**: Discover top-rated tourist attractions and activities at your destination
- **Real-time Weather**: Integrated Open-Meteo API for accurate weather forecasts
- **Budget Estimation**: Automatic calculation of total trip cost with detailed breakdown
- **Day-wise Itinerary**: Structured day-by-day travel plan with suggested activities
- **Export Options**: Download your itinerary as JSON or text file

## 🛠️ Tech Stack

- **Python 3.8+**
- **LangChain** - Agentic AI framework
- **Streamlit** - Web application UI
- **Open-Meteo API** - Free weather data (no API key required)
- **OpenAI GPT-4** - LLM for intelligent reasoning (optional, for full agent mode)

## 📁 Project Structure

```
TravelAssistant/
├── data/
│   ├── flights.json      # Flight data (24 flights across routes)
│   ├── hotels.json       # Hotel data (22 hotels across destinations)
│   └── places.json       # Tourist places data (25 attractions)
├── tools/
│   ├── __init__.py
│   ├── flight_tool.py    # Flight search tool
│   ├── hotel_tool.py     # Hotel recommendation tool
│   ├── places_tool.py    # Places discovery tool
│   ├── weather_tool.py   # Weather lookup tool (Open-Meteo API)
│   └── budget_tool.py    # Budget estimation tool
├── agent/
│   ├── __init__.py
│   └── travel_agent.py   # Main LangChain agent
├── app.py                # Streamlit web application
├── requirements.txt      # Python dependencies
└── README.md            # This file
```

## 🚀 Installation

1. **Clone or download the project**
   ```bash
   cd TravelAssistant
   ```

2. **Create a virtual environment (recommended)**
   ```bash
   python -m venv venv
   
   # On Windows
   venv\Scripts\activate
   
   # On macOS/Linux
   source venv/bin/activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Set up environment variables (optional - for full LangChain agent with OpenAI)**
   
   Create a `.env` file in the project root:
   ```
   OPENAI_API_KEY=your_openai_api_key_here
   ```

## 🎮 Usage

### Running the Streamlit Application

```bash
streamlit run app.py
```

The application will open in your default web browser at `http://localhost:8501`.

### Using the Application

1. **Select Trip Details** in the sidebar:
   - Departure city
   - Destination city
   - Travel date
   - Number of days
   - Budget preference (Budget/Balanced/Luxury)
   - Number of travelers

2. **Click "Generate Itinerary"** to create your personalized trip plan

3. **View Results**:
   - Flight recommendations
   - Hotel suggestions
   - Weather forecast
   - Recommended places to visit
   - Day-wise itinerary
   - Complete budget breakdown

4. **Export** your itinerary as JSON or text file

### Programmatic Usage (Python)

```python
from TravelAssistant.agent import create_travel_agent
from TravelAssistant.tools import (
    FlightSearchTool,
    HotelRecommendationTool,
    PlacesDiscoveryTool,
    WeatherLookupTool,
    BudgetEstimationTool
)

# Initialize tools
flight_tool = FlightSearchTool()
hotel_tool = HotelRecommendationTool()
places_tool = PlacesDiscoveryTool()
weather_tool = WeatherLookupTool()
budget_tool = BudgetEstimationTool()

# Search for flights
flights = flight_tool.run(source="Delhi", destination="Goa", preference="cheapest")
print(flights)

# Find hotels
hotels = hotel_tool.run(city="Goa", preference="best_value")
print(hotels)

# Discover places
places = places_tool.run(city="Goa", preference="highest_rated")
print(places)

# Get weather
weather = weather_tool.run(city="Goa", start_date="2024-02-01", end_date="2024-02-05")
print(weather)

# Estimate budget
budget = budget_tool.run(
    flight_price=4500,
    hotel_price_per_night=3200,
    num_nights=3,
    city="Goa",
    num_travelers=2
)
print(budget)
```

### Using the Full LangChain Agent (with OpenAI)

```python
from TravelAssistant.agent import create_travel_agent

# Initialize agent with OpenAI API key
agent = create_travel_agent(openai_api_key="your-api-key")

# Plan a trip using natural language
result = agent.plan_trip(
    "I want to plan a 3-day trip from Delhi to Goa in February with a budget of 20000 INR for 2 people"
)

print(result['response'])

# Or generate structured itinerary
itinerary = agent.generate_structured_itinerary(
    destination="Goa",
    source="Delhi",
    num_days=3,
    travel_date="2024-02-15",
    budget_preference="balanced",
    num_travelers=2
)

# Format and print
formatted = agent.format_itinerary(itinerary)
print(formatted)
```

## 📊 Data Sources

### Flights Data (`flights.json`)
- 24 flights covering major Indian routes
- Includes: Delhi, Mumbai → Goa, Manali, Jaipur, Kerala, Shimla, Udaipur, Andaman
- Fields: flight_id, airline, flight_number, source, destination, departure/arrival times, duration, price, stops, aircraft

### Hotels Data (`hotels.json`)
- 22 hotels across all destinations
- Star ratings: 2-5 stars
- Price range: ₹600 - ₹15,000 per night
- Includes amenities, guest ratings, room types, contact info

### Places Data (`places.json`)
- 25 tourist attractions
- Categories: Beach, Historical, Nature, Adventure, Religious, Shopping, Landmark
- Includes ratings, entry fees, suggested duration, activities

### Weather Data
- Real-time from Open-Meteo API (free, no API key required)
- Provides: temperature, weather conditions, precipitation
- 7-day forecast available

## 🏗️ Architecture

### Tool-Based Architecture
The system uses LangChain's tool abstraction to create modular, reusable components:

1. **FlightSearchTool**: Queries flights.json, filters by route, sorts by preference
2. **HotelRecommendationTool**: Queries hotels.json, filters by city/rating/price
3. **PlacesDiscoveryTool**: Queries places.json, filters by city/type/rating
4. **WeatherLookupTool**: Calls Open-Meteo API for real-time forecasts
5. **BudgetEstimationTool**: Calculates total trip cost with city-specific daily expenses

### Agentic Workflow
The LangChain agent uses ReAct (Reasoning + Acting) pattern:
1. **Understand** user query and extract requirements
2. **Decide** which tools to call
3. **Execute** tools and gather information
4. **Analyze** results and make recommendations
5. **Synthesize** final itinerary with justification

## 💡 Business Use Cases

- **Travel Agencies**: Automate itinerary creation for customers
- **Hotel Platforms**: Provide personalized accommodation recommendations
- **Airline Aggregators**: Integrate flight search with complete trip planning
- **Tourism Companies**: Offer self-service travel planning tools
- **Corporate Travel**: Manage business trip planning efficiently

## 🎯 Key Highlights

✅ **No API Key Required** for basic functionality (weather uses free Open-Meteo)
✅ **Modular Design** - Easy to add new destinations or tools
✅ **Real-time Data** - Weather forecasts are live from API
✅ **Budget Conscious** - Options for budget, balanced, and luxury travel
✅ **Exportable** - Download itineraries in multiple formats
✅ **User-Friendly** - Clean Streamlit interface

## 🔧 Customization

### Adding New Destinations

1. Add flights to `data/flights.json`
2. Add hotels to `data/hotels.json`
3. Add places to `data/places.json`
4. Add city coordinates to `tools/weather_tool.py` (CITY_COORDINATES dict)

### Adding New Tools

Create a new tool class inheriting from `langchain.tools.BaseTool`:

```python
from langchain.tools import BaseTool

class MyCustomTool(BaseTool):
    name = "my_tool"
    description = "What this tool does"
    
    def _run(self, param1: str) -> str:
        # Your logic here
        return result
    
    async def _arun(self, param1: str) -> str:
        return self._run(param1)
```

## 📝 Evaluation Metrics

This project demonstrates:
- ✅ Correct use of JSON datasets
- ✅ Integration of free weather API
- ✅ Agentic workflow with LangChain
- ✅ Clean, modular code structure
- ✅ Complete trip itinerary generation
- ✅ Professional UI with Streamlit

## 🤝 Contributing

Feel free to fork this project and add:
- More destinations
- Additional tools (restaurant recommendations, local transport, etc.)
- Multi-city trip planning
- User authentication and saved itineraries
- Integration with booking APIs

## 📄 License

This project is created for educational purposes as part of a capstone project.

## 🙏 Acknowledgments

- **LangChain** for the excellent agentic AI framework
- **Open-Meteo** for free weather API
- **Streamlit** for the amazing data app framework
- All data sources for the sample datasets

---

**Happy Traveling! ✈️🌍**