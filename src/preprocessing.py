import pandas as pd
import numpy as np
import os

def load_and_preprocess_data(file_path):
    print(f"Loading data from {file_path}...")
    df = pd.read_csv(file_path)
    
    # Pivot the data
    # We want one row per station/location, with columns for each pollutant
    pivot_index = ['country', 'state', 'city', 'station', 'last_update', 'latitude', 'longitude']
    
    # Check if there are duplicates for same station and pollutant
    # Aggregating by mean just in case there are duplicates
    df_pivot = df.pivot_table(index=pivot_index, 
                              columns='pollutant_id', 
                              values='pollutant_avg', 
                              aggfunc='mean').reset_index()
    
    print(f"Pivoted data shape: {df_pivot.shape}")
    print("Columns after pivoting:", df_pivot.columns.tolist())
    
    # Target variable is PM2.5. We should drop rows where PM2.5 is missing because that's what we want to predict.
    # Alternatively, we could try to impute it, but predicting on imputed ground truth is risky.
    # Let's drop rows where PM2.5 is NaN for the training set.
    
    if 'PM2.5' not in df_pivot.columns:
        print("Error: PM2.5 column missing after pivot!")
        return None

    initial_count = len(df_pivot)
    df_clean = df_pivot.dropna(subset=['PM2.5'])
    print(f"Dropped {initial_count - len(df_clean)} rows with missing PM2.5")
    
    # Fill missing values for other pollutants with 0 or column mean?
    # Air quality data often has missing values. 0 might be misleading (clean air vs no sensor).
    # Let's fill with column mean for now.
    pollutants = [c for c in df_pivot.columns if c not in pivot_index]
    for col in pollutants:
        if col != 'PM2.5':
             # Use the mean of that columns
            mean_val = df_clean[col].mean()
            df_clean[col] = df_clean[col].fillna(mean_val)
            
    # Save processed data
    output_dir = os.path.dirname(file_path)
    output_path = os.path.join(output_dir, 'processed_data.csv')
    df_clean.to_csv(output_path, index=False)
    print(f"Saved processed data to {output_path}")
    return df_clean

if __name__ == "__main__":
    # We know the specific file name from previous steps
    input_file = "d:/air quality prediction/data/3b01bcb8-0b14-4abf-b6f2-c1bfd384ba69 (1).csv"
    load_and_preprocess_data(input_file)
