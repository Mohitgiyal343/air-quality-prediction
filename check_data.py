import pandas as pd

file_path = "d:/air quality prediction/data/3b01bcb8-0b14-4abf-b6f2-c1bfd384ba69 (1).csv"
try:
    df = pd.read_csv(file_path)
    with open("data_analysis.txt", "w") as f:
        f.write(f"Columns: {df.columns.tolist()}\n")
        f.write(f"Shape: {df.shape}\n")
        f.write(f"Unique last_update values: {df['last_update'].unique()}\n")
        f.write(f"Number of unique stations: {df['station'].nunique()}\n")
        f.write(f"Pollutants: {df['pollutant_id'].unique()}\n")
        f.write(f"First 5 rows:\n{df.head()}\n")
    
    # Check if there is enough data for prediction
    # If only one timestamp, we can't do time series.
    # We might do regression: Predict Avg Pollutant based on other factors?
except Exception as e:
    print(f"Error reading file: {e}")
