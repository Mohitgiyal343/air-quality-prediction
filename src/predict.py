import joblib
import pandas as pd
import os
import sys

def load_model(model_path):
    if not os.path.exists(model_path):
        raise FileNotFoundError(f"Model not found at {model_path}")
    return joblib.load(model_path)

def predict_pm25(latitude, longitude, co, nh3, no2, ozone, pm10, so2, model_path='models/rf_model.joblib'):
    model = load_model(model_path)
    
    # Feature order must match training
    # ['latitude', 'longitude', 'CO', 'NH3', 'NO2', 'OZONE', 'PM10', 'SO2']
    features = pd.DataFrame([{
        'latitude': latitude,
        'longitude': longitude,
        'CO': co,
        'NH3': nh3,
        'NO2': no2,
        'OZONE': ozone,
        'PM10': pm10,
        'SO2': so2
    }])
    
    prediction = model.predict(features)
    return prediction[0]

if __name__ == "__main__":
    if len(sys.argv) < 9:
        print("Usage: python predict.py <lat> <lon> <CO> <NH3> <NO2> <OZONE> <PM10> <SO2>")
        print("Example: python predict.py 28.6 77.2 50 10 40 20 150 10")
    else:
        try:
            lat = float(sys.argv[1])
            lon = float(sys.argv[2])
            co = float(sys.argv[3])
            nh3 = float(sys.argv[4])
            no2 = float(sys.argv[5])
            ozone = float(sys.argv[6])
            pm10 = float(sys.argv[7])
            so2 = float(sys.argv[8])
            
            result = predict_pm25(lat, lon, co, nh3, no2, ozone, pm10, so2)
            print(f"Predicted PM2.5: {result:.2f}")
        except ValueError:
            print("Error: All inputs must be numbers.")
