import pandas as pd
from pathlib import Path
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split, GridSearchCV
from sklearn import metrics
import pickle
import numpy as np

DATA_PATH = Path(__file__).resolve().parent / 'crop_recommendation_dataset.csv'
MODEL_PATH = Path(__file__).resolve().parent / 'RandomForest.pkl'

soil_map = {
    'loamy': 0,
    'loamy soil': 0,
    'loamy soil ': 0,
    'loamy soil\n': 0,
    'sandy loam': 1,
    'sandy loam soil': 1,
    'sandy': 2,
    'sandy soil': 2,
    'black': 3,
    'black soil': 3,
    'alluvial': 4,
    'alluvial soil': 4,
    'clayey': 5,
    'clayey soil': 5,
    'Loamy soil': 0,
    'Sandy loam soil': 1,
    'Sandy soil': 2,
    'Black soil': 3,
    'Alluvial soil': 4,
    'Clayey soil': 5,
}

# Region mapping based on climate characteristics
region_map = {
    'Tropical': 0,
    'Subtropical': 1,
    'Temperate': 2,
    'Semi-arid': 3,
}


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


def load_data(path: Path) -> pd.DataFrame:
    df = pd.read_csv(path)
    if 'soil_type' not in df.columns:
        raise ValueError('Dataset missing soil_type column')
    df['soil_type'] = df['soil_type'].astype(str).str.strip().str.lower().map(soil_map)
    if df['soil_type'].isna().any():
        missing = df[df['soil_type'].isna()]['soil_type'].unique()
        raise ValueError(f'Found unknown soil_type values: {missing}')
    
    # Add season and region features
    df['season'] = df.apply(
        lambda row: derive_season(row['temperature'], row['humidity'], row['rainfall']),
        axis=1
    )
    df['region'] = df.apply(
        lambda row: derive_region(row['temperature'], row['rainfall'], row['humidity']),
        axis=1
    )
    
    return df


def main() -> None:
    df = load_data(DATA_PATH)

    # 10 features now including season and region
    features = df[['N', 'P', 'K', 'temperature', 'humidity', 'ph', 'rainfall', 'soil_type', 'season', 'region']]
    target = df['label']

    X_train, X_test, y_train, y_test = train_test_split(
        features, target, test_size=0.2, random_state=2, stratify=target
    )

    # Train the model
    best_model = RandomForestClassifier(n_estimators=100, random_state=0, n_jobs=-1)
    print("Training RandomForest model...")
    best_model.fit(X_train, y_train)
    y_pred = best_model.predict(X_test)
    acc = metrics.accuracy_score(y_test, y_pred)
    print(f'\nRandomForest accuracy on test set: {acc:.4f}')
    print(metrics.classification_report(y_test, y_pred))

    # Feature importance
    feature_names = ['N', 'P', 'K', 'temperature', 'humidity', 'ph', 'rainfall', 'soil_type', 'season', 'region']
    feature_importance = pd.DataFrame({
        'feature': feature_names,
        'importance': best_model.feature_importances_
    }).sort_values('importance', ascending=False)
    
    print("\nFeature Importance:")
    print(feature_importance)

    with open(MODEL_PATH, 'wb') as f:
        pickle.dump(best_model, f)
    print(f'\nTuned model saved to {MODEL_PATH}')


if __name__ == '__main__':
    main()
