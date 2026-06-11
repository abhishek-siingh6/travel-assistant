"""
AI Travel Planning Assistant - Streamlit Application
"""

import streamlit as st
import json
import os
import sys
from datetime import datetime, timedelta
from typing import Dict, Any

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from TravelAssistant.tools.flight_tool import FlightSearchTool
from TravelAssistant.tools.hotel_tool import HotelRecommendationTool
from TravelAssistant.tools.places_tool import PlacesDiscoveryTool
from TravelAssistant.tools.weather_tool import WeatherLookupTool
from TravelAssistant.tools.budget_tool import BudgetEstimationTool


# Page configuration
st.set_page_config(
    page_title="AI Travel Planning Assistant",
    page_icon="✈️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for better styling
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #1E88E5;
        text-align: center;
        margin-bottom: 1rem;
    }
    .sub-header {
        font-size: 1.2rem;
        color: #666;
        text-align: center;
        margin-bottom: 2rem;
    }
    .result-card {
        background-color: #f8f9fa;
        border-radius: 10px;
        padding: 20px;
        margin-bottom: 20px;
        border-left: 5px solid #1E88E5;
    }
    .flight-card {
        border-left-color: #4CAF50;
    }
    .hotel-card {
        border-left-color: #FF9800;
    }
    .weather-card {
        border-left-color: #2196F3;
    }
    .place-card {
        border-left-color: #9C27B0;
    }
    .budget-card {
        border-left-color: #F44336;
    }
    .stButton>button {
        background-color: #1E88E5;
        color: white;
        font-weight: bold;
        padding: 10px 30px;
        border-radius: 5px;
    }
    .stButton>button:hover {
        background-color: #1565C0;
    }
    .metric-value {
        font-size: 1.5rem;
        font-weight: bold;
        color: #1E88E5;
    }
    .day-plan {
        background-color: white;
        border-radius: 8px;
        padding: 15px;
        margin-bottom: 10px;
        box-shadow: 0 2px 4px rgba(0,0,0,0.1);
    }
</style>
""", unsafe_allow_html=True)


# Initialize session state
if 'itinerary' not in st.session_state:
    st.session_state.itinerary = None
if 'generated' not in st.session_state:
    st.session_state.generated = False
if 'chat_messages' not in st.session_state:
    st.session_state.chat_messages = []


def initialize_tools():
    """Initialize all travel tools."""
    return {
        'flight': FlightSearchTool(),
        'hotel': HotelRecommendationTool(),
        'places': PlacesDiscoveryTool(),
        'weather': WeatherLookupTool(),
        'budget': BudgetEstimationTool()
    }


def generate_itinerary(source, destination, travel_date, num_days, budget_pref, num_travelers):
    """Generate a complete travel itinerary."""
    tools = initialize_tools()
    
    itinerary = {
        'destination': destination,
        'source': source,
        'num_days': num_days,
        'travel_date': travel_date,
        'num_travelers': num_travelers,
        'budget_preference': budget_pref,
        'flight': None,
        'hotel': None,
        'weather': None,
        'places': [],
        'day_wise_plan': [],
        'budget': None
    }
    
    # 1. Search for flights
    try:
        if budget_pref == "Budget":
            flight_result = json.loads(tools['flight']._run(
                source=source, destination=destination, preference="cheapest"
            ))
        elif budget_pref == "Luxury":
            flight_result = json.loads(tools['flight']._run(
                source=source, destination=destination, preference="fastest"
            ))
        else:
            flight_result = json.loads(tools['flight']._run(
                source=source, destination=destination
            ))
        
        if flight_result.get('success') and flight_result.get('flights'):
            itinerary['flight'] = flight_result['flights'][0]
    except Exception as e:
        st.error(f"Error fetching flights: {e}")
    
    # 2. Search for hotels
    try:
        if budget_pref == "Budget":
            hotel_result = json.loads(tools['hotel']._run(
                city=destination, preference="cheapest"
            ))
        elif budget_pref == "Luxury":
            hotel_result = json.loads(tools['hotel']._run(
                city=destination, preference="highest_rated"
            ))
        else:
            hotel_result = json.loads(tools['hotel']._run(
                city=destination, preference="best_value"
            ))
        
        if hotel_result.get('success') and hotel_result.get('hotels'):
            itinerary['hotel'] = hotel_result['hotels'][0]
    except Exception as e:
        st.error(f"Error fetching hotels: {e}")
    
    # 3. Get weather forecast
    try:
        end_date = (datetime.strptime(travel_date, "%Y-%m-%d") + 
                   timedelta(days=num_days)).strftime("%Y-%m-%d")
        weather_result = json.loads(tools['weather']._run(
            city=destination,
            start_date=travel_date,
            end_date=end_date
        ))
        
        if weather_result.get('success'):
            itinerary['weather'] = weather_result.get('forecast', [])
    except Exception as e:
        st.warning(f"Could not fetch weather data: {e}")
    
    # 4. Search for places to visit
    try:
        places_result = json.loads(tools['places']._run(
            city=destination, preference="highest_rated"
        ))
        
        if places_result.get('success'):
            itinerary['places'] = places_result.get('places', [])[:num_days * 2]
    except Exception as e:
        st.error(f"Error fetching places: {e}")
    
    # 5. Create day-wise plan
    places_list = itinerary['places']
    for day in range(1, num_days + 1):
        day_plan = {
            'day': day,
            'places': []
        }
        
        start_idx = (day - 1) * 2
        end_idx = min(day * 2, len(places_list))
        
        for i in range(start_idx, end_idx):
            if i < len(places_list):
                place = places_list[i]
                day_plan['places'].append({
                    'name': place['name'],
                    'type': place['type'],
                    'description': place['description'],
                    'suggested_duration': place['suggested_duration'],
                    'activities': place.get('activities', [])
                })
        
        itinerary['day_wise_plan'].append(day_plan)
    
    # 6. Calculate budget
    try:
        flight_price = itinerary['flight']['price'] if itinerary['flight'] else 5000
        hotel_price = itinerary['hotel']['price_per_night'] if itinerary['hotel'] else 3000
        
        budget_result = json.loads(tools['budget']._run(
            flight_price=flight_price,
            hotel_price_per_night=hotel_price,
            num_nights=num_days,
            city=destination,
            num_travelers=num_travelers
        ))
        
        if budget_result.get('success'):
            itinerary['budget'] = budget_result
    except Exception as e:
        st.error(f"Error calculating budget: {e}")
    
    return itinerary


def display_flight_card(flight, source, destination):
    """Display flight information in a card."""
    st.markdown('<div class="result-card flight-card">', unsafe_allow_html=True)
    st.subheader("✈️ Flight Selected")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.markdown(f"**Airline:** {flight['airline']}")
        st.markdown(f"**Flight:** {flight['flight_number']}")
    
    with col2:
        st.markdown(f"**Route:** {source} → {destination}")
        st.markdown(f"**Time:** {flight['departure_time']} - {flight['arrival_time']}")
    
    with col3:
        st.markdown(f"**Duration:** {flight['duration']}")
        st.markdown(f"**Price:** ₹{flight['price']:,}")
    
    st.markdown('</div>', unsafe_allow_html=True)


def display_hotel_card(hotel):
    """Display hotel information in a card."""
    st.markdown('<div class="result-card hotel-card">', unsafe_allow_html=True)
    st.subheader("🏨 Hotel Recommendation")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.markdown(f"**{hotel['name']}**")
        st.markdown(f"⭐ {hotel['star_rating']}-Star Hotel")
    
    with col2:
        st.markdown(f"**Area:** {hotel['area']}")
        st.markdown(f"**Room:** {hotel['room_type']}")
    
    with col3:
        st.markdown(f"**Rating:** {hotel['guest_rating']}/5.0 ⭐")
        st.markdown(f"**Price:** ₹{hotel['price_per_night']:,}/night")
    
    st.markdown(f"**Amenities:** {', '.join(hotel['amenities'])}")
    st.markdown('</div>', unsafe_allow_html=True)


def display_weather_card(weather_data):
    """Display weather forecast in a card."""
    st.markdown('<div class="result-card weather-card">', unsafe_allow_html=True)
    st.subheader("🌤️ Weather Forecast")
    
    if weather_data:
        cols = st.columns(min(len(weather_data), 4))
        for i, day_weather in enumerate(weather_data):
            with cols[i % len(cols)]:
                date = day_weather.get('date', 'N/A')
                # Extract just the date part
                if '-' in date:
                    date_parts = date.split('-')
                    display_date = f"{date_parts[2]}/{date_parts[1]}"
                else:
                    display_date = date
                
                temp_max = day_weather.get('temperature_max')
                temp_min = day_weather.get('temperature_min')
                desc = day_weather.get('weather_description', 'N/A')
                
                # Weather icon based on description
                icon = "☀️"
                if 'rain' in desc.lower() or 'shower' in desc.lower():
                    icon = "🌧️"
                elif 'cloud' in desc.lower() or 'overcast' in desc.lower():
                    icon = "☁️"
                elif 'snow' in desc.lower():
                    icon = "❄️"
                elif 'thunder' in desc.lower():
                    icon = "⛈️"
                
                st.markdown(f"**{display_date}**")
                st.markdown(f"{icon} {desc}")
                if temp_max is not None and temp_min is not None:
                    st.markdown(f"{temp_min}°C / {temp_max}°C")
    else:
        st.info("Weather data not available for this destination.")
    
    st.markdown('</div>', unsafe_allow_html=True)


def display_places(places):
    """Display recommended places to visit."""
    st.markdown('<div class="result-card place-card">', unsafe_allow_html=True)
    st.subheader("📍 Recommended Places to Visit")
    
    if places:
        for place in places:
            with st.expander(f"{place['name']} - {place['type']} (⭐{place['rating']})"):
                st.write(place['description'])
                st.write(f"**Suggested Duration:** {place['suggested_duration']}")
                st.write(f"**Best Time:** {place['best_time']}")
                if place.get('activities'):
                    st.write(f"**Activities:** {', '.join(place['activities'])}")
                if place.get('entry_fee', 0) > 0:
                    st.write(f"**Entry Fee:** ₹{place['entry_fee']}")
    else:
        st.info("No places found for this destination.")
    
    st.markdown('</div>', unsafe_allow_html=True)


def display_day_wise_plan(day_wise_plan):
    """Display day-wise itinerary."""
    st.subheader("📅 Day-wise Itinerary")
    
    for day_plan in day_wise_plan:
        st.markdown(f'<div class="day-plan">', unsafe_allow_html=True)
        st.markdown(f"### Day {day_plan['day']}")
        
        if day_plan['places']:
            for i, place in enumerate(day_plan['places'], 1):
                col1, col2 = st.columns([3, 2])
                with col1:
                    st.markdown(f"**{i}. {place['name']}**")
                    st.markdown(f"   Type: {place['type']}")
                    st.markdown(f"   {place['description'][:100]}...")
                with col2:
                    st.markdown(f"**Duration:** {place['suggested_duration']}")
                    if place.get('activities'):
                        st.markdown(f"**Activities:** {', '.join(place['activities'][:3])}")
        else:
            st.write("Free day - explore at your own pace!")
        
        st.markdown('</div>', unsafe_allow_html=True)


def display_budget(budget_data):
    """Display budget breakdown."""
    st.markdown('<div class="result-card budget-card">', unsafe_allow_html=True)
    st.subheader("💰 Budget Breakdown")
    
    if budget_data:
        breakdown = budget_data.get('breakdown', {})
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            if 'flight' in breakdown:
                st.metric("Flight Cost", f"₹{breakdown['flight']['total']:,}")
            if 'hotel' in breakdown:
                st.metric("Hotel Cost", f"₹{breakdown['hotel']['total']:,}")
        
        with col2:
            if 'daily_expenses' in breakdown:
                st.metric("Daily Expenses", f"₹{breakdown['daily_expenses']['total']:,}")
            if 'entry_fees' in budget_data and budget_data['entry_fees']['included']:
                st.metric("Entry Fees", f"₹{budget_data['entry_fees']['total']:,}")
        
        with col3:
            st.metric("Total Cost", f"₹{budget_data.get('total_cost', 0):,}")
            st.metric("Per Person", f"₹{budget_data.get('cost_per_person', 0):,}")
    else:
        st.info("Budget calculation not available.")
    
    st.markdown('</div>', unsafe_allow_html=True)


def main():
    """Main application function."""
    # Header
    st.markdown('<h1 class="main-header">✈️ AI Travel Planning Assistant</h1>', unsafe_allow_html=True)
    st.markdown('<p class="sub-header">Plan your perfect trip with AI-powered recommendations</p>', unsafe_allow_html=True)
    
    # Sidebar for input
    with st.sidebar:
        st.header("🗺️ Trip Details")
        
        # Input fields
        source = st.selectbox(
            "Departure City",
            ["Delhi", "Mumbai", "Bangalore", "Chennai", "Kolkata", "Hyderabad", "Pune", "Ahmedabad"],
            index=0
        )
        
        destination = st.selectbox(
            "Destination",
            ["Goa", "Manali", "Jaipur", "Kerala", "Shimla", "Udaipur", "Andaman"],
            index=0
        )
        
        travel_date = st.date_input(
            "Travel Date",
            value=datetime.now() + timedelta(days=30),
            min_value=datetime.now()
        )
        
        num_days = st.slider("Number of Days", min_value=2, max_value=10, value=3)
        
        budget_pref = st.selectbox(
            "Budget Preference",
            ["Budget", "Balanced", "Luxury"],
            index=1
        )
        
        num_travelers = st.number_input("Number of Travelers", min_value=1, max_value=10, value=2)
        
        # Generate button
        generate_btn = st.button("🚀 Generate Itinerary", type="primary", use_container_width=True)
        
        # Reset button
        if st.button("🔄 Reset", use_container_width=True):
            st.session_state.itinerary = None
            st.session_state.generated = False
            st.rerun()
    
    # Main content area
    if generate_btn or st.session_state.generated:
        if generate_btn:
            with st.spinner("🤖 AI is planning your perfect trip..."):
                # Format date
                travel_date_str = travel_date.strftime("%Y-%m-%d")
                
                # Generate itinerary
                itinerary = generate_itinerary(
                    source=source,
                    destination=destination,
                    travel_date=travel_date_str,
                    num_days=num_days,
                    budget_pref=budget_pref,
                    num_travelers=num_travelers
                )
                
                st.session_state.itinerary = itinerary
                st.session_state.generated = True
        
        itinerary = st.session_state.itinerary
        
        if itinerary:
            # Display results
            st.divider()
            
            # Trip summary
            col1, col2, col3, col4 = st.columns(4)
            with col1:
                st.metric("Destination", destination)
            with col2:
                st.metric("Duration", f"{num_days} Days")
            with col3:
                st.metric("Travelers", num_travelers)
            with col4:
                st.metric("Budget", budget_pref)
            
            st.divider()
            
            # Display flight
            if itinerary['flight']:
                display_flight_card(itinerary['flight'], source, destination)
            
            # Display hotel
            if itinerary['hotel']:
                display_hotel_card(itinerary['hotel'])
            
            # Display weather
            display_weather_card(itinerary['weather'])
            
            # Two column layout for places and day-wise plan
            col1, col2 = st.columns(2)
            
            with col1:
                display_places(itinerary['places'])
            
            with col2:
                display_day_wise_plan(itinerary['day_wise_plan'])
            
            # Display budget
            display_budget(itinerary['budget'])
            
            # Export options
            st.divider()
            st.subheader("📥 Export Itinerary")
            
            col1, col2 = st.columns(2)
            with col1:
                # Create JSON export
                json_data = json.dumps(itinerary, indent=2, default=str)
                st.download_button(
                    label="📄 Download as JSON",
                    data=json_data,
                    file_name=f"itinerary_{destination}_{travel_date_str}.json",
                    mime="application/json",
                    use_container_width=True
                )
            
            with col2:
                # Create text export
                text_content = f"""
Your {num_days}-Day Trip to {destination}
========================================

TRAVEL DATE: {travel_date_str}
DEPARTURE: {source}
TRAVELERS: {num_travelers}
BUDGET: {budget_pref}

FLIGHT DETAILS:
---------------
"""
                if itinerary['flight']:
                    f = itinerary['flight']
                    text_content += f"Airline: {f['airline']} ({f['flight_number']})\n"
                    text_content += f"Route: {source} → {destination}\n"
                    text_content += f"Time: {f['departure_time']} - {f['arrival_time']}\n"
                    text_content += f"Price: ₹{f['price']:,}\n"
                
                text_content += """
HOTEL DETAILS:
--------------
"""
                if itinerary['hotel']:
                    h = itinerary['hotel']
                    text_content += f"{h['name']} (⭐{h['star_rating']})\n"
                    text_content += f"Area: {h['area']}\n"
                    text_content += f"Price: ₹{h['price_per_night']:,}/night\n"
                
                text_content += """
DAY-WISE ITINERARY:
-------------------
"""
                for day_plan in itinerary['day_wise_plan']:
                    text_content += f"\nDay {day_plan['day']}:\n"
                    for place in day_plan['places']:
                        text_content += f"  • {place['name']} ({place['type']})\n"
                
                text_content += """
BUDGET BREAKDOWN:
-----------------
"""
                if itinerary['budget']:
                    b = itinerary['budget']
                    text_content += f"Total: ₹{b.get('total_cost', 0):,}\n"
                    text_content += f"Per Person: ₹{b.get('cost_per_person', 0):,}\n"
                
                st.download_button(
                    label="📝 Download as Text",
                    data=text_content,
                    file_name=f"itinerary_{destination}_{travel_date_str}.txt",
                    mime="text/plain",
                    use_container_width=True
                )
    else:
        # Welcome message when no itinerary is generated
        st.divider()
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.markdown("""
            ### 🎯 Smart Planning
            Our AI analyzes flights, 
            hotels, and attractions to 
            create optimized itineraries.
            """)
        
        with col2:
            st.markdown("""
            ### 💰 Budget Friendly
            Get recommendations based on 
            your budget preference - 
            Budget, Balanced, or Luxury.
            """)
        
        with col3:
            st.markdown("""
            ### 🌤️ Weather Aware
            Real-time weather forecasts 
            help you plan activities 
            for each day of your trip.
            """)
        
        st.divider()
        
        # Sample destinations showcase
        st.subheader("🌟 Popular Destinations")
        
        dest_cols = st.columns(4)
        destinations = [
            ("Goa", "🏖️ Beach Paradise", "Sun, Sand & Nightlife"),
            ("Manali", "🏔️ Mountain Retreat", "Snow & Adventure"),
            ("Jaipur", "🏰 Royal City", "Palaces & Culture"),
            ("Kerala", "🌴 God's Own Country", "Backwaters & Nature")
        ]
        
        for i, (name, emoji, desc) in enumerate(destinations):
            with dest_cols[i]:
                st.markdown(f"### {emoji} {name}")
                st.write(desc)
        
        st.markdown("""
        <div style="text-align: center; margin-top: 3rem; color: #666;">
            <p>Start planning your trip by selecting your travel details in the sidebar →</p>
        </div>
        """, unsafe_allow_html=True)


if __name__ == "__main__":
    main()