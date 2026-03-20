import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
import joblib
import os

def train_model(data_path):
    print(f"Loading data from {data_path}...")
    df = pd.read_csv(data_path)
    
    # Define features and target
    target = 'PM2.5'
    
    # Select numerical features
    # we exclude 'country', 'state', 'city', 'station', 'last_update' for now
    # We include 'latitude', 'longitude' and other pollutants
    feature_cols = [c for c in df.columns if c not in ['country', 'state', 'city', 'station', 'last_update', target]]
    
    print(f"Features: {feature_cols}")
    print(f"Target: {target}")
    
    X = df[feature_cols]
    y = df[target]
    
    # Split data
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
    print(f"Training shape: {X_train.shape}, Test shape: {X_test.shape}")
    
    # Train model
    print("Training Random Forest Regressor...")
    model = RandomForestRegressor(n_estimators=100, random_state=42)
    model.fit(X_train, y_train)
    
    # Evaluate
    print("Evaluating model...")
    y_pred = model.predict(X_test)
    
    mae = mean_absolute_error(y_test, y_pred)
    rmse = np.sqrt(mean_squared_error(y_test, y_pred))
    r2 = r2_score(y_test, y_pred)
    
    print(f"MAE: {mae:.2f}")
    print(f"RMSE: {rmse:.2f}")
    print(f"R2 Score: {r2:.2f}")
    
    # Save model
    model_dir = os.path.join(os.path.dirname(data_path), '..', 'models')
    os.makedirs(model_dir, exist_ok=True)
    model_path = os.path.join(model_dir, 'rf_model.joblib')
    joblib.dump(model, model_path)
    print(f"Model saved to {model_path}")
    
    # Save a sample prediction to a file for verification
    verification_path = os.path.join(model_dir, '..', 'verification_results.txt')
    with open(verification_path, 'w') as f:
        f.write(f"Model Evaluation Metrics:\n")
        f.write(f"MAE: {mae:.2f}\n")
        f.write(f"RMSE: {rmse:.2f}\n")
        f.write(f"R2 Score: {r2:.2f}\n")
        f.write("\nSample Predictions (First 10 of Test Set):\n")
        results = pd.DataFrame({'Actual': y_test[:10], 'Predicted': y_pred[:10]})
        f.write(results.to_string())

if __name__ == "__main__":
    input_file = "d:/air quality prediction/data/processed_data.csv"
    train_model(input_file)
