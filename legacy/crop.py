import streamlit as st
import pickle
import sys
import numpy as np
from pathlib import Path
from streamlit.runtime.scriptrunner import get_script_run_ctx

import traceback

BASE_DIR = Path(__file__).resolve().parent
MODEL_PATH = BASE_DIR / 'RandomForest.pkl'

# Load model safely with detailed error tracking
try:
    if not MODEL_PATH.exists():
        raise FileNotFoundError(f"Model file not found at absolute path: {MODEL_PATH}")
    with open(MODEL_PATH, 'rb') as model_file:
        crop_recommendation_model = pickle.load(model_file)
    model_load_error = None
except Exception as e:
    crop_recommendation_model = None
    model_load_error = f"{type(e).__name__}: {str(e)}\n{traceback.format_exc()}"


def derive_season(temperature: float, humidity: float, rainfall: float) -> int:
    """
    Derive season from environmental parameters.
    0: Winter, 1: Spring, 2: Summer, 3: Autumn
    """
    if temperature < 15:
        return 0  # Winter
    elif temperature < 20 and rainfall < 150:
        return 1  # Spring
    elif temperature >= 25 and humidity > 75:
        return 2  # Summer
    else:
        return 3  # Autumn


def derive_region(temperature: float, rainfall: float, humidity: float) -> int:
    """
    Derive region from environmental parameters.
    0: Tropical, 1: Subtropical, 2: Temperate, 3: Semi-arid
    """
    if temperature > 25 and rainfall > 200:
        return 0  # Tropical
    elif temperature > 20 and rainfall > 100:
        return 1  # Subtropical
    elif temperature < 20 and rainfall < 100:
        return 2  # Temperate
    else:
        return 3  # Semi-arid

if get_script_run_ctx() is not None:
    st.title("Crop Recommendation System")
    if model_load_error is not None:
        st.error("Model failed to load. The app cannot make predictions until this is fixed.")
        with st.expander("Show detailed error message"):
            st.code(model_load_error, language="text")
        st.stop() # Explicitly stop execution
    else:
        st.success(f"Model Loaded Successfully from {MODEL_PATH}")
else:
    print("This script must be run with Streamlit. Use: streamlit run crop.py")
    sys.exit(0)

def analyze_soil_health(N, P, K, pH, soil_type):
    """Analyze soil health based on nutrient levels and pH"""
    analysis = []
    
    # NPK Analysis
    if N < 20:
        analysis.append("⚠️ Low Nitrogen: Consider adding nitrogen-rich fertilizers like urea or compost.")
    elif N > 80:
        analysis.append("⚠️ High Nitrogen: Monitor for potential leaching or plant burn.")
    else:
        analysis.append("✅ Nitrogen levels are adequate.")
    
    if P < 20:
        analysis.append("⚠️ Low Phosphorus: Apply phosphorus fertilizers like superphosphate.")
    elif P > 80:
        analysis.append("⚠️ High Phosphorus: Phosphorus levels are sufficient.")
    else:
        analysis.append("✅ Phosphorus levels are adequate.")
    
    if K < 20:
        analysis.append("⚠️ Low Potassium: Use potassium-rich fertilizers like potash.")
    elif K > 80:
        analysis.append("⚠️ High Potassium: Potassium levels are sufficient.")
    else:
        analysis.append("✅ Potassium levels are adequate.")
    
    # pH Analysis
    if pH < 5.5:
        analysis.append("⚠️ Acidic soil (pH < 5.5): Add lime to raise pH for better nutrient availability.")
    elif pH > 8.5:
        analysis.append("⚠️ Alkaline soil (pH > 8.5): Consider adding sulfur or organic matter to lower pH.")
    else:
        analysis.append("✅ Soil pH is in optimal range (5.5-8.5).")
    
    # Soil Type Analysis
    soil_recommendations = {
        "Loamy soil": "✅ Loamy soil is ideal for most crops - good drainage and nutrient retention.",
        "Sandy loam soil": "ℹ️ Sandy loam drains well but may need more frequent fertilization.",
        "Sandy soil": "⚠️ Sandy soil drains quickly - increase organic matter and irrigation frequency.",
        "Black soil": "✅ Black soil is fertile but may need good drainage in heavy rainfall.",
        "Alluvial soil": "✅ Alluvial soil is nutrient-rich and suitable for most crops.",
        "Clayey soil": "⚠️ Clayey soil retains water but may need better drainage and aeration."
    }
    
    analysis.append(soil_recommendations.get(soil_type, "Soil type information not available."))
    
    return analysis

def get_seasonal_info(month):
    """Get seasonal information based on month"""
    seasons = {
        'winter': [12, 1, 2],
        'spring': [3, 4, 5], 
        'summer': [6, 7, 8],
        'autumn': [9, 10, 11]
    }
    
    month_names = {
        1: 'January', 2: 'February', 3: 'March', 4: 'April', 5: 'May', 6: 'June',
        7: 'July', 8: 'August', 9: 'September', 10: 'October', 11: 'November', 12: 'December'
    }
    
    current_season = None
    for season, months in seasons.items():
        if month in months:
            current_season = season
            break
    
    season_info = {
        'winter': {
            'description': 'Cold temperatures, low humidity, suitable for cool-season crops',
            'recommended_crops': ['wheat', 'barley', 'peas', 'lentil', 'chickpea', 'mustard'],
            'challenges': 'Frost protection, soil moisture management'
        },
        'spring': {
            'description': 'Moderate temperatures, increasing humidity, good for planting',
            'recommended_crops': ['rice', 'maize', 'cotton', 'soybean', 'groundnut', 'vegetables'],
            'challenges': 'Pest management, weed control'
        },
        'summer': {
            'description': 'High temperatures, variable rainfall, suitable for warm-season crops',
            'recommended_crops': ['rice', 'maize', 'cotton', 'sugarcane', 'mango', 'watermelon'],
            'challenges': 'Heat stress, irrigation management, pest control'
        },
        'autumn': {
            'description': 'Moderate temperatures, decreasing humidity, harvest season',
            'recommended_crops': ['rice', 'maize', 'wheat', 'potato', 'onion', 'fruits'],
            'challenges': 'Post-harvest management, storage preparation'
        }
    }
    
    return {
        'month_name': month_names.get(month, 'Unknown'),
        'season': current_season,
        'info': season_info.get(current_season, {})
    }

# Inputs
N = st.number_input("Nitrogen (N) (kg/ha)", 1.0, 100.0, 1.0)
P = st.number_input("Phosphorous (P) (kg/ha)", 1.0, 100.0, 1.0)
K = st.number_input("Potassium (K) (kg/ha)", 1.0, 100.0, 1.0)
temp = st.number_input("Temperature (°C)", 1.0, 50.0, 25.0)
humidity = st.number_input("Humidity (%)", 1.0, 100.0, 50.0)
pH = st.number_input("pH", 0.0, 14.0, 7.0)
rainfall = st.number_input("Rainfall (mm)", 1.0, 250.0, 50.0)

# Soil dropdown
soil_type = st.selectbox("Select Soil Type", [
    "Loamy soil","Sandy loam soil",
    "Sandy soil","Black soil","Alluvial soil","Clayey soil"
])

soil_map = {
    "Loamy soil":0,
    "Sandy loam soil":1,
    "Sandy soil":2,
    "Black soil":3,
    "Alluvial soil":4,
    "Clayey soil":5
}

soil_type_encoded = soil_map[soil_type]

# Soil Health Analysis
st.markdown("### Soil Health Analysis")
if st.button("Analyze Soil Health"):
    health_analysis = analyze_soil_health(N, P, K, pH, soil_type)
    for item in health_analysis:
        st.write(item)

# Season and Month Information
st.markdown("### Season and Month Information")
selected_month = st.selectbox("Select Current Month", 
    [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12], 
    format_func=lambda x: ['January', 'February', 'March', 'April', 'May', 'June', 
                          'July', 'August', 'September', 'October', 'November', 'December'][x-1])

if st.button("Get Seasonal Information"):
    seasonal_data = get_seasonal_info(selected_month)
    st.success(f"Information for {seasonal_data['month_name']} ({seasonal_data['season'].capitalize()} Season)")
    
    st.markdown("#### Season Description")
    st.write(seasonal_data['info'].get('description', 'No description available'))
    
    st.markdown("#### Recommended Crops")
    crops = seasonal_data['info'].get('recommended_crops', [])
    if crops:
        for crop in crops:
            st.write(f"• {crop.capitalize()}")
    else:
        st.write("No specific crop recommendations available")
    
    st.markdown("#### Seasonal Challenges")
    st.write(seasonal_data['info'].get('challenges', 'No challenges information available'))

crop_info = {
    'apple': {
        'fertilizer': 'Use a balanced fertilizer with higher potassium during fruiting, and add compost or well-rotted manure.',
        'irrigation': 'Give regular deep watering and keep soil moist without waterlogging.',
        'season': 'Best grown in spring and autumn in temperate climates.'
    },
    'banana': {
        'fertilizer': 'Apply a potassium-rich NPK fertilizer and organic manure for healthy growth.',
        'irrigation': 'Keep soil consistently moist with frequent watering.',
        'season': 'Suitable for tropical climates year-round; best in warm wet months.'
    },
    'blackgram': {
        'fertilizer': 'Use low nitrogen, moderate phosphorus and potassium; inoculate seeds with Rhizobium.',
        'irrigation': 'Provide light irrigation and maintain moisture during flowering.',
        'season': 'Best grown in the Kharif season.'
    },
    'chickpea': {
        'fertilizer': 'Apply phosphorus and potash with low nitrogen; use organic compost.',
        'irrigation': 'Water sparingly; irrigate at flowering and pod formation.',
        'season': 'Best suited for the Rabi season.'
    },
    'coconut': {
        'fertilizer': 'Use a balanced fertilizer high in potassium and apply organic manure.',
        'irrigation': 'Maintain regular moisture with frequent watering.',
        'season': 'Grows year-round in tropical climates.'
    },
    'coffee': {
        'fertilizer': 'Use organic manure and balanced NPK, especially during vegetative growth.',
        'irrigation': 'Water moderately and avoid waterlogging.',
        'season': 'Best planted before or during the rainy season.'
    },
    'cotton': {
        'fertilizer': 'Apply a balanced fertilizer early and more potash near flowering.',
        'irrigation': 'Water at sowing, rooting, flowering and boll formation stages.',
        'season': 'Best grown in the Kharif season.'
    },
    'grapes': {
        'fertilizer': 'Use balanced fertilizer and extra potassium before fruiting.',
        'irrigation': 'Use drip irrigation and avoid overwatering.',
        'season': 'Best grown in winter and spring.'
    },
    'jute': {
        'fertilizer': 'Apply NPK with a higher nitrogen dose and add organic matter.',
        'irrigation': 'Maintain adequate moisture until harvest; avoid drought stress.',
        'season': 'Best grown in the Kharif season.'
    },
    'kidneybeans': {
        'fertilizer': 'Use balanced NPK with low nitrogen and moderate phosphorus.',
        'irrigation': 'Provide moderate watering, especially during flowering.',
        'season': 'Suitable for Kharif or Rabi season.'
    },
    'lentil': {
        'fertilizer': 'Apply phosphorus and potash with little nitrogen; use organic mulch.',
        'irrigation': 'Water lightly, especially during flowering and pod set.',
        'season': 'Best grown in the Rabi season.'
    },
    'maize': {
        'fertilizer': 'Start with NPK 10-26-26 then top-dress with urea during active growth.',
        'irrigation': 'Keep soil moist with regular irrigation, critical at tasseling.',
        'season': 'Best grown in the Kharif season.'
    },
    'mango': {
        'fertilizer': 'Use complete fertilizer with extra potassium and apply organic matter.',
        'irrigation': 'Water deeply once a week during dry periods.',
        'season': 'Best grown in summer.'
    },
    'mothbeans': {
        'fertilizer': 'Use low nitrogen and moderate phosphorus and potassium.',
        'irrigation': 'Use light irrigation and maintain moisture during seed filling.',
        'season': 'Best grown in the Kharif season.'
    },
    'mungbean': {
        'fertilizer': 'Apply low nitrogen fertilizer with moderate P and K; use organic compost.',
        'irrigation': 'Irrigate lightly and frequently during flowering.',
        'season': 'Best grown in the Kharif season.'
    },
    'muskmelon': {
        'fertilizer': 'Apply balanced NPK with good organic matter before planting.',
        'irrigation': 'Use drip irrigation and keep the soil evenly moist.',
        'season': 'Best grown in summer.'
    },
    'orange': {
        'fertilizer': 'Use balanced fertilizer and micronutrients, especially zinc and magnesium.',
        'irrigation': 'Water deeply and regularly during dry spells.',
        'season': 'Best grown in winter months.'
    },
    'papaya': {
        'fertilizer': 'Apply nitrogen-rich fertilizer and potassium for fruiting.',
        'irrigation': 'Keep soil moist with frequent watering.',
        'season': 'Suitable for tropical climates year-round.'
    },
    'pigeonpeas': {
        'fertilizer': 'Use low nitrogen, moderate phosphorus and potassium.',
        'irrigation': 'Irrigate lightly and avoid waterlogging.',
        'season': 'Best grown in the Kharif season.'
    },
    'pomegranate': {
        'fertilizer': 'Apply potassium-rich fertilizer and balanced NPK.',
        'irrigation': 'Water moderately and deeply.',
        'season': 'Best grown in late winter to early spring.'
    },
    'rice': {
        'fertilizer': 'Use NPK and organic manure; top dress with urea at tillering.',
        'irrigation': 'Keep paddy fields flooded or continuously moist.',
        'season': 'Best grown in the Kharif season.'
    },
    'watermelon': {
        'fertilizer': 'Apply balanced fertilizer and add compost before planting.',
        'irrigation': 'Keep soil moist; reduce watering before harvest.',
        'season': 'Best grown in summer.'
    }
}

default_info = {
    'fertilizer': 'Apply a balanced NPK fertilizer and use organic compost when possible.',
    'irrigation': 'Maintain steady soil moisture and avoid waterlogging.',
    'season': 'Consult local growing season guides for this crop.'
}

def build_prediction_input(N, P, K, temp, humidity, pH, rainfall, soil_type_encoded):
    """Build a feature vector that matches the currently loaded model."""
    season = derive_season(temp, humidity, rainfall)
    region = derive_region(temp, rainfall, humidity)

    expected_features = getattr(crop_recommendation_model, 'n_features_in_', 10)

    if expected_features == 7:
        return np.array([[N, P, K, temp, humidity, pH, rainfall]])
    if expected_features == 8:
        return np.array([[N, P, K, temp, humidity, pH, rainfall, soil_type_encoded]])

    return np.array([[N, P, K, temp, humidity, pH, rainfall, soil_type_encoded, season, region]])

# Prediction
if crop_recommendation_model is None:
    st.error("Prediction unavailable because the model failed to load.")
else:
    if st.button("Predict"):
        # Automatically derive season and region from environmental inputs
        season = derive_season(temp, humidity, rainfall)
        region = derive_region(temp, rainfall, humidity)

        season_names = {0: "Winter", 1: "Spring", 2: "Summer", 3: "Autumn"}
        region_names = {0: "Tropical", 1: "Subtropical", 2: "Temperate", 3: "Semi-arid"}

        st.info(f"Detected Season: {season_names[season]} | Detected Region: {region_names[region]}")

        # Prepare input data array to match the saved model version
        data = build_prediction_input(N, P, K, temp, humidity, pH, rainfall, soil_type_encoded)

        # Validate input shape against model expectations to prevent crashes
        expected_features = getattr(crop_recommendation_model, 'n_features_in_', 10)

        if data.shape[1] != expected_features:
            st.error(f"Prediction Error: The model expects {expected_features} features, but the app provided {data.shape[1]} features. Please check your model version.")
        else:
            try:
                prediction = crop_recommendation_model.predict(data)
                crop_name = str(prediction[0])
                advice = crop_info.get(crop_name, default_info)

                st.success("You Should Grow " + crop_name.capitalize())
                st.markdown("### Fertilizer Suggestion")
                st.write(advice['fertilizer'])
                st.markdown("### Irrigation Advice")
                st.write(advice['irrigation'])
                st.markdown("### Best Season to Grow")
                st.write(advice['season'])
            except Exception:
                st.error("An error occurred during prediction.")
                with st.expander("Show prediction error details"):
                    st.code(traceback.format_exc(), language="text")