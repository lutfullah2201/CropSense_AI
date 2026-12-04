import pandas as pd
import numpy as np
import random
import sys

# Define crops and their realistic environmental ranges
# Nitrogen: 0-140, Phosphorous: 5-145, Potassium: 5-205
# Temperature: 10-45, Humidity: 20-100, pH: 3.5-9.5, Rainfall: 20-300
# Soils: loamy, sandy loam, sandy, black, alluvial, clayey
# 24 crops total -> ~220 samples each for > 5000 rows

crop_profiles = {
    'rice': {
        'N': (60, 100), 'P': (35, 60), 'K': (35, 45),
        'temperature': (20, 35), 'humidity': (80, 95), 'ph': (5.0, 7.5), 'rainfall': (150, 300),
        'soil': ['clayey', 'alluvial', 'loamy'], 'season': ['Kharif'], 'region': ['West Bengal', 'Uttar Pradesh', 'Punjab', 'Andhra Pradesh']
    },
    'wheat': {
        'N': (80, 120), 'P': (40, 60), 'K': (30, 50),
        'temperature': (10, 25), 'humidity': (40, 60), 'ph': (6.0, 7.5), 'rainfall': (50, 100),
        'soil': ['loamy', 'alluvial'], 'season': ['Rabi'], 'region': ['Uttar Pradesh', 'Punjab', 'Haryana', 'Madhya Pradesh']
    },
    'cotton': {
        'N': (100, 140), 'P': (40, 60), 'K': (30, 50),
        'temperature': (22, 35), 'humidity': (60, 80), 'ph': (5.5, 7.5), 'rainfall': (60, 110),
        'soil': ['black', 'alluvial'], 'season': ['Kharif'], 'region': ['Gujarat', 'Maharashtra', 'Telangana']
    },
    'watermelon': {
        'N': (80, 110), 'P': (10, 30), 'K': (40, 55),
        'temperature': (25, 38), 'humidity': (30, 60), 'ph': (6.0, 7.0), 'rainfall': (40, 60),
        'soil': ['sandy', 'sandy loam'], 'season': ['Zaid'], 'region': ['Uttar Pradesh', 'Andhra Pradesh', 'Maharashtra']
    },
    'maize': {
        'N': (60, 100), 'P': (35, 60), 'K': (15, 25),
        'temperature': (18, 30), 'humidity': (55, 75), 'ph': (5.5, 7.5), 'rainfall': (60, 110),
        'soil': ['loamy', 'alluvial', 'black'], 'season': ['Kharif', 'Rabi'], 'region': ['Karnataka', 'Madhya Pradesh', 'Bihar']
    },
    'jute': {
        'N': (60, 90), 'P': (35, 60), 'K': (35, 45),
        'temperature': (24, 38), 'humidity': (70, 90), 'ph': (6.0, 7.5), 'rainfall': (150, 250),
        'soil': ['alluvial', 'clayey'], 'season': ['Kharif'], 'region': ['West Bengal', 'Bihar', 'Assam']
    },
    'sugarcane': {
        'N': (100, 140), 'P': (40, 60), 'K': (40, 60),
        'temperature': (20, 35), 'humidity': (60, 85), 'ph': (6.5, 7.5), 'rainfall': (100, 150),
        'soil': ['loamy', 'alluvial', 'black'], 'season': ['Kharif', 'Rabi'], 'region': ['Uttar Pradesh', 'Maharashtra', 'Karnataka']
    },
    'apple': {
        'N': (10, 40), 'P': (120, 145), 'K': (190, 205),
        'temperature': (10, 21), 'humidity': (80, 95), 'ph': (5.5, 6.5), 'rainfall': (100, 120),
        'soil': ['loamy'], 'season': ['Rabi'], 'region': ['Jammu & Kashmir', 'Himachal Pradesh', 'Uttarakhand']
    },
    'coffee': {
        'N': (80, 120), 'P': (15, 35), 'K': (25, 35),
        'temperature': (23, 28), 'humidity': (50, 70), 'ph': (6.0, 7.0), 'rainfall': (150, 200),
        'soil': ['loamy', 'alluvial'], 'season': ['Kharif'], 'region': ['Karnataka', 'Kerala', 'Tamil Nadu']
    },
    'lentil': {
        'N': (10, 40), 'P': (55, 80), 'K': (15, 25),
        'temperature': (18, 29), 'humidity': (60, 70), 'ph': (5.5, 7.0), 'rainfall': (30, 50),
        'soil': ['loamy', 'alluvial'], 'season': ['Rabi'], 'region': ['Madhya Pradesh', 'Uttar Pradesh', 'Bihar']
    },
    'blackgram': {
        'N': (20, 60), 'P': (55, 80), 'K': (15, 25),
        'temperature': (25, 35), 'humidity': (60, 70), 'ph': (6.5, 7.8), 'rainfall': (60, 75),
        'soil': ['black', 'alluvial', 'loamy'], 'season': ['Kharif', 'Zaid'], 'region': ['Madhya Pradesh', 'Maharashtra', 'Andhra Pradesh']
    },
    'mungbean': {
        'N': (10, 40), 'P': (40, 60), 'K': (15, 25),
        'temperature': (27, 35), 'humidity': (80, 95), 'ph': (6.2, 7.2), 'rainfall': (30, 60),
        'soil': ['loamy', 'sandy loam'], 'season': ['Kharif', 'Zaid'], 'region': ['Rajasthan', 'Maharashtra', 'Karnataka']
    },
    'chickpea': {
        'N': (20, 60), 'P': (55, 80), 'K': (75, 85),
        'temperature': (15, 25), 'humidity': (15, 25), 'ph': (5.5, 7.5), 'rainfall': (60, 90),
        'soil': ['black', 'sandy loam', 'loamy'], 'season': ['Rabi'], 'region': ['Madhya Pradesh', 'Maharashtra', 'Rajasthan']
    },
    'kidneybeans': {
        'N': (10, 40), 'P': (55, 80), 'K': (15, 25),
        'temperature': (15, 25), 'humidity': (15, 25), 'ph': (5.5, 6.5), 'rainfall': (60, 150),
        'soil': ['loamy', 'alluvial'], 'season': ['Rabi'], 'region': ['Maharashtra', 'Karnataka']
    },
    'pigeonpeas': {
        'N': (10, 40), 'P': (55, 80), 'K': (15, 25),
        'temperature': (18, 38), 'humidity': (40, 70), 'ph': (5.5, 7.0), 'rainfall': (90, 150),
        'soil': ['alluvial', 'black', 'loamy'], 'season': ['Kharif'], 'region': ['Maharashtra', 'Karnataka', 'Telangana']
    },
    'mothbeans': {
        'N': (10, 40), 'P': (35, 60), 'K': (15, 25),
        'temperature': (24, 32), 'humidity': (40, 65), 'ph': (3.5, 6.5), 'rainfall': (30, 75),
        'soil': ['sandy', 'sandy loam'], 'season': ['Kharif'], 'region': ['Rajasthan', 'Gujarat', 'Maharashtra']
    },
    'pomegranate': {
        'N': (10, 40), 'P': (5, 30), 'K': (35, 45),
        'temperature': (18, 28), 'humidity': (85, 95), 'ph': (5.5, 7.0), 'rainfall': (100, 110),
        'soil': ['loamy', 'alluvial'], 'season': ['Rabi'], 'region': ['Maharashtra', 'Karnataka', 'Gujarat']
    },
    'banana': {
        'N': (80, 120), 'P': (70, 90), 'K': (45, 55),
        'temperature': (25, 33), 'humidity': (75, 85), 'ph': (5.5, 6.5), 'rainfall': (90, 120),
        'soil': ['alluvial', 'loamy', 'clayey'], 'season': ['Kharif'], 'region': ['Tamil Nadu', 'Maharashtra', 'Gujarat']
    },
    'mango': {
        'N': (10, 40), 'P': (15, 35), 'K': (25, 35),
        'temperature': (27, 38), 'humidity': (45, 60), 'ph': (4.5, 7.0), 'rainfall': (80, 100),
        'soil': ['loamy', 'alluvial'], 'season': ['Kharif'], 'region': ['Uttar Pradesh', 'Andhra Pradesh', 'Telangana']
    },
    'grapes': {
        'N': (10, 40), 'P': (120, 145), 'K': (190, 205),
        'temperature': (10, 40), 'humidity': (80, 85), 'ph': (5.5, 6.5), 'rainfall': (60, 75),
        'soil': ['loamy', 'sandy loam'], 'season': ['Rabi'], 'region': ['Maharashtra', 'Karnataka', 'Tamil Nadu']
    },
    'muskmelon': {
        'N': (80, 120), 'P': (10, 30), 'K': (45, 55),
        'temperature': (27, 33), 'humidity': (90, 95), 'ph': (6.0, 6.5), 'rainfall': (20, 30),
        'soil': ['sandy', 'sandy loam'], 'season': ['Zaid'], 'region': ['Uttar Pradesh', 'Punjab', 'Madhya Pradesh']
    },
    'orange': {
        'N': (10, 40), 'P': (5, 30), 'K': (5, 15),
        'temperature': (15, 35), 'humidity': (90, 95), 'ph': (6.0, 7.5), 'rainfall': (100, 120),
        'soil': ['loamy', 'alluvial'], 'season': ['Rabi'], 'region': ['Maharashtra', 'Madhya Pradesh', 'Assam']
    },
    'papaya': {
        'N': (30, 70), 'P': (40, 60), 'K': (40, 55),
        'temperature': (23, 38), 'humidity': (90, 95), 'ph': (6.5, 7.0), 'rainfall': (40, 250),
        'soil': ['loamy', 'alluvial'], 'season': ['Kharif'], 'region': ['Andhra Pradesh', 'Gujarat', 'Maharashtra']
    },
    'coconut': {
        'N': (10, 40), 'P': (5, 30), 'K': (25, 35),
        'temperature': (25, 35), 'humidity': (90, 100), 'ph': (5.0, 6.5), 'rainfall': (130, 220),
        'soil': ['sandy', 'loamy', 'alluvial'], 'season': ['Kharif'], 'region': ['Kerala', 'Tamil Nadu', 'Karnataka']
    }
}

def generate_random_val(range_tuple, is_int=False):
    val = random.uniform(range_tuple[0], range_tuple[1])
    return int(val) if is_int else round(val, 2)

def generate_dataset(num_samples_per_crop=220):
    data = []
    
    for crop, profile in crop_profiles.items():
        for _ in range(num_samples_per_crop):
            # Generate random values within realistic ranges for each crop
            n = generate_random_val(profile['N'], is_int=True)
            p = generate_random_val(profile['P'], is_int=True)
            k = generate_random_val(profile['K'], is_int=True)
            temp = generate_random_val(profile['temperature'], is_int=False)
            humidity = generate_random_val(profile['humidity'], is_int=False)
            ph = generate_random_val(profile['ph'], is_int=False)
            rainfall = generate_random_val(profile['rainfall'], is_int=False)
            soil = random.choice(profile['soil'])
            season = random.choice(profile['season'])
            region = random.choice(profile['region'])
            
            # Add some minor noise out of normal bounds rarely (5% chance) to make it more realistic
            if random.random() < 0.05:
                n = max(0, min(140, n + random.randint(-15, 15)))
                p = max(5, min(145, p + random.randint(-10, 10)))
                k = max(5, min(205, k + random.randint(-10, 10)))
                temp = max(10, min(45, temp + random.uniform(-3, 3)))
                humidity = max(20, min(100, humidity + random.uniform(-5, 5)))
                ph = max(3.5, min(9.5, ph + random.uniform(-0.5, 0.5)))
                rainfall = max(20, min(300, rainfall + random.uniform(-20, 20)))

            data.append({
                'N': int(n),
                'P': int(p),
                'K': int(k),
                'temperature': round(temp, 2),
                'humidity': round(humidity, 2),
                'ph': round(ph, 2),
                'rainfall': round(rainfall, 2),
                'soil_type': soil,
                'season': season,
                'region': region,
                'label': crop
            })

    df = pd.DataFrame(data)
    
    # Shuffle dataset
    df = df.sample(frac=1, random_state=42).reset_index(drop=True)
    
    # Drop duplicates if any
    df = df.drop_duplicates()
    
    # Ensure dataset constraints
    # Need to check if there are 5000 rows minimum
    
    return df

if __name__ == '__main__':
    # We have 24 crops. 5000 / 24 = 208.3
    # Let's generate 230 per crop to safely hit 5000 even after dropping duplicates.
    df = generate_dataset(230)
    
    output_path = 'crop_recommendation_dataset.csv'
    df.to_csv(output_path, index=False)
    print(f"Dataset generated successfully at {output_path}")
    print(f"Total rows: {len(df)}")
    print(f"Columns: {list(df.columns)}")
    print("\nCrop value counts:")
    print(df['label'].value_counts())
