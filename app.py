from flask import Flask, render_template, request, jsonify, send_file
import pandas as pd
import numpy as np
import math
import os
import joblib
from sklearn.cluster import KMeans
from sklearn.ensemble import IsolationForest
import json
from datetime import datetime, timedelta

app = Flask(__name__)

# --- Load Data ---
DATA_PATH = r'd:/air quality prediction/data/3b01bcb8-0b14-4abf-b6f2-c1bfd384ba69 (1).csv'
df = pd.DataFrame()

try:
    df = pd.read_csv(DATA_PATH)
    # Ensure numeric types
    for col in ['pollutant_avg', 'pollutant_min', 'pollutant_max', 'latitude', 'longitude']:
        df[col] = pd.to_numeric(df[col], errors='coerce').fillna(0)
    print("Data loaded successfully!")
except Exception as e:
    print(f"Error loading data: {e}")

# --- ML Helpers ---

def get_clusters(n_clusters=3):
    """
    Perform K-Means clustering on the dataset based on pollutant levels.
    """
    if df.empty: return []
    
    # Pivot to get city-level vectors
    pivot_df = df.pivot_table(index='city', columns='pollutant_id', values='pollutant_avg', aggfunc='mean').fillna(0)
    
    # Simple K-Means
    kmeans = KMeans(n_clusters=n_clusters, random_state=42)
    pivot_df['cluster'] = kmeans.fit_predict(pivot_df)
    
    results = []
    for city, row in pivot_df.iterrows():
        results.append({
            'city': city,
            'cluster': int(row['cluster']),
            'features': row.drop('cluster').to_dict()
        })
    return results

def get_anomalies():
    """
    Detect anomalies using Isolation Forest on aggregated city data.
    """
    if df.empty: return []

    pivot_df = df.pivot_table(index='city', columns='pollutant_id', values='pollutant_avg', aggfunc='mean').fillna(0)
    
    iso = IsolationForest(contamination=0.05, random_state=42)
    pivot_df['anomaly'] = iso.fit_predict(pivot_df)
    
    # -1 is anomaly, 1 is normal
    anomalies = pivot_df[pivot_df['anomaly'] == -1]
    
    results = []
    for city, row in anomalies.iterrows():
        # Identify main contributor to anomaly (simple heuristic: max pollutant value)
        max_pol = row.drop('anomaly').idxmax()
        max_val = row[max_pol]
        
        results.append({
            'city': city,
            'reason': f"Unusually high {max_pol} ({max_val:.2f})",
            'severity': 'High'
        })
    return results

# --- Helpers ---
def calculate_aqi(pollutant, avg_val):
    # Simplified AQI calc
    avg_val = float(avg_val)
    if pollutant == 'PM2.5': return (avg_val / 60) * 100 if avg_val <= 60 else (avg_val / 90) * 200
    elif pollutant == 'PM10': return (avg_val / 100) * 100
    elif pollutant == 'NO2': return (avg_val / 80) * 100
    elif pollutant == 'SO2': return (avg_val / 80) * 100
    elif pollutant == 'CO': return (avg_val / 2) * 100
    elif pollutant == 'OZONE': return (avg_val / 100) * 100
    elif pollutant == 'NH3': return (avg_val / 400) * 100
    return avg_val 

# --- Routes ---

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/overview')
def get_overview():
    if df.empty: return jsonify({})
    
    total_cities = df['city'].nunique()
    total_states = df['state'].nunique()
    
    # Calculate global averages
    pm25_avg = df[df['pollutant_id'] == 'PM2.5']['pollutant_avg'].mean()
    pm10_avg = df[df['pollutant_id'] == 'PM10']['pollutant_avg'].mean()
    
    # Find most polluted city (max single pollutant avg)
    max_row = df.loc[df['pollutant_avg'].idxmax()]
    most_polluted = {
        'city': max_row['city'],
        'value': float(max_row['pollutant_avg']),
        'pollutant': max_row['pollutant_id']
    }
    
    # Anomaly stats
    anomalies = get_anomalies()
    anomaly_rate = (len(anomalies) / total_cities) * 100 if total_cities > 0 else 0
    
    # High Pollution Stats (Cities with AQI > 100 or PM2.5 > 60 roughly)
    # Using simple threshold for PM2.5 > 60 as "High"
    high_pollution_count = df[(df['pollutant_id'] == 'PM2.5') & (df['pollutant_avg'] > 60)]['city'].nunique()
    high_pollution_pct = (high_pollution_count / total_cities) * 100 if total_cities > 0 else 0

    # --- New: AQI Distribution ---
    # Heuristic: Calculate AQI for each city based on max pollutant
    city_aqis = []
    for city in df['city'].unique():
        city_df = df[df['city'] == city]
        if not city_df.empty:
            max_row = city_df.loc[city_df['pollutant_avg'].idxmax()]
            aqi = calculate_aqi(max_row['pollutant_id'], max_row['pollutant_avg'])
            city_aqis.append(aqi)
    
    aqi_cats = {'Good': 0, 'Satisfactory': 0, 'Moderate': 0, 'Poor': 0, 'Very Poor': 0, 'Severe': 0}
    for aqi in city_aqis:
        if aqi <= 50: aqi_cats['Good'] += 1
        elif aqi <= 100: aqi_cats['Satisfactory'] += 1
        elif aqi <= 200: aqi_cats['Moderate'] += 1
        elif aqi <= 300: aqi_cats['Poor'] += 1
        elif aqi <= 400: aqi_cats['Very Poor'] += 1
        else: aqi_cats['Severe'] += 1

    # --- New: Top 5 Polluted Cities ---
    # Based on max pollutant
    top_cities = []
    for city in df['city'].unique():
        city_data = df[df['city'] == city]
        max_val = city_data['pollutant_avg'].max()
        top_cities.append({'city': city, 'aqi': float(max_val)}) # Simplified AQI proxy
    top_5_raw = sorted(top_cities, key=lambda x: x['aqi'], reverse=True)[:5]
    top_5 = [{'city': x['city'], 'aqi': round(x['aqi'])} for x in top_5_raw]

    # --- New: State-wise Average ---
    state_avg = df.groupby('state')['pollutant_avg'].mean().sort_values(ascending=False).head(10).to_dict()
    
    # --- New: National Trend (Mock) ---
    trend_data = []
    import datetime
    today = datetime.date.today()
    for i in range(30):
        date = (today - datetime.timedelta(days=29-i)).strftime("%Y-%m-%d")
        val = 100 + np.sin(i/2) * 20 + np.random.randint(-10, 10)
        trend_data.append({'date': date, 'aqi': int(val)})

    # --- New: Health Advisory ---
    avg_aqi = sum(city_aqis) / len(city_aqis) if city_aqis else 0
    advisory = "Air quality is good. Enjoy outdoor activities!"
    if avg_aqi > 100: advisory = "Air quality is moderate. Sensitive groups should reduce outdoor exertion."
    if avg_aqi > 200: advisory = "Air quality is poor. Wear a mask and avoid prolonged outdoor exposure."
    if avg_aqi > 300: advisory = "CRITICAL: Air quality is severe. Stay indoors and use air purifiers."

    return jsonify({
        'total_cities': total_cities,
        'total_states': total_states,
        'pm25_avg': round(pm25_avg, 2),
        'pm10_avg': round(pm10_avg, 2),
        'most_polluted': most_polluted,
        'anomalous_cities': len(anomalies),
        'anomaly_rate': round(anomaly_rate, 1),
        'high_pollution_pct': round(high_pollution_pct, 1),
        'aqi_distribution': aqi_cats,
        'top_5_cities': top_5,
        'state_wise_avg': state_avg,
        'national_trend': trend_data,
        'health_advisory': advisory
    })

@app.route('/api/compare')
def compare_cities():
    city1 = request.args.get('city1')
    city2 = request.args.get('city2')
    pollutant = request.args.get('pollutant', 'PM2.5')
    
    if not city1 or not city2:
        return jsonify({'error': 'Missing city parameters'}), 400
        
    c1_data = df[(df['city'] == city1) & (df['pollutant_id'] == pollutant)]
    c2_data = df[(df['city'] == city2) & (df['pollutant_id'] == pollutant)]
    
    val1 = float(c1_data['pollutant_avg'].mean()) if not c1_data.empty else 0
    val2 = float(c2_data['pollutant_avg'].mean()) if not c2_data.empty else 0
    
    diff = abs(val1 - val2)
    pct_diff = (diff / max(val1, val2)) * 100 if max(val1, val2) > 0 else 0
    
    better = city1 if val1 < val2 else city2
    worse = city2 if val1 < val2 else city1
    
    insight = f"{better} has {round(pct_diff, 1)}% cleaner air than {worse} regarding {pollutant}."
    if val1 == val2:
        insight = "Both cities have identical pollution levels."

    return jsonify({
        'city1': {'name': city1, 'value': round(val1, 2)},
        'city2': {'name': city2, 'value': round(val2, 2)},
        'pollutant': pollutant,
        'difference': round(diff, 2),
        'better_city': better,
        'insight': insight
    })

@app.route('/api/export')
def export_data():
    if df.empty: return "No data available", 404
    
    # Export the current dataframe as CSV
    csv_path = 'exported_data.csv'
    df.to_csv(csv_path, index=False)
    return send_file(csv_path, as_attachment=True, download_name='air_quality_data.csv')

@app.route('/api/map')
def get_map_data():
    if df.empty: return jsonify([])
    
    # Get one entry per city with lat/lon and primary pollutant
    # We'll take the max pollutant as the "main" one for the map color
    results = []
    cities = df['city'].unique()
    
    for city in cities:
        city_df = df[df['city'] == city]
        if city_df.empty: continue
        
        # Max pollutant
        max_row = city_df.loc[city_df['pollutant_avg'].idxmax()]
        
        results.append({
            'city': city,
            'lat': float(max_row['latitude']),
            'lon': float(max_row['longitude']),
            'aqi': int(calculate_aqi(max_row['pollutant_id'], max_row['pollutant_avg'])),
            'main_pollutant': max_row['pollutant_id'],
            'value': float(max_row['pollutant_avg'])
        })
    return jsonify(results)

@app.route('/api/predictions')
def get_predictions():
    city = request.args.get('city')
    if not city: return jsonify([])
    
    # Mock prediction logic (Linear trend + random noise) for demo
    # In real app, load 'models/rf_model.joblib' and predict
    
    horizon = int(request.args.get('horizon', 14))
    
    # Generate future data
    predictions = []
    start_date = datetime.now()
    
    # Mock current averages for base
    base_values = {
        'PM2.5': 50, 'PM10': 110, 'NO2': 40, 'CO': 1.5
    }
    
    # Adjust base based on city (Mock)
    if city in ['Delhi', 'Mumbai', 'Patna']:
        base_values = {k: v*1.5 for k,v in base_values.items()}

    aqi_values = []
    
    for i in range(horizon):
        future_date = (start_date + timedelta(days=i)).strftime('%Y-%m-%d')
        
        # Trend: Weekly cycle (sin wave) + Random noise
        trend = np.sin(i * 0.5) * 10
        noise = np.random.randint(-10, 10)
        
        # Calculate pollutants
        pm25 = max(10, base_values['PM2.5'] + trend + noise)
        pm10 = max(20, base_values['PM10'] + trend + noise * 1.5)
        no2 = max(5, base_values['NO2'] + (trend/2) + np.random.randint(-5, 5))
        co = max(0.1, base_values['CO'] + (trend/20) + np.random.uniform(-0.5, 0.5))
        
        # Simple AQI approx (Max of sub-indices)
        # Real formula is complex, using simplified proxy here
        aqi = max(pm25 * 2, pm10) 
        aqi_values.append(aqi)
        
        predictions.append({
            'date': future_date,
            'aqi': int(aqi),
            'pm25': int(pm25),
            'pm10': int(pm10),
            'no2': int(no2),
            'co': round(co, 2)
        })
        
    # KPIs
    avg_aqi = int(np.mean(aqi_values))
    max_aqi = int(np.max(aqi_values))
    min_aqi = int(np.min(aqi_values))
    
    category = "Good"
    if avg_aqi > 50: category = "Moderate"
    if avg_aqi > 100: category = "Poor"
    if avg_aqi > 200: category = "Unhealthy"
    if avg_aqi > 300: category = "Severe"
    
    # Insights
    insights = []
    if max_aqi > 300: insights.append("Severe pollution spike expected!")
    elif max_aqi > 200: insights.append("Air quality will be unhealthy on some days.")
    else: insights.append("Air quality remains relatively stable.")
    
    if predictions[-1]['aqi'] > predictions[0]['aqi']:
        insights.append("Trend indicates worsening air quality towards end of period.")
    else:
        insights.append("Air quality expected to improve over time.")
        
    # Health Advisory
    advisory = {
        'mask': "Required" if avg_aqi > 150 else "Optional",
        'outdoor': "Avoid" if avg_aqi > 200 else "Limit" if avg_aqi > 100 else "Safe",
        'sensitive': "Stay Indoors" if avg_aqi > 100 else "Precautions"
    }

    return jsonify({
        'forecast': predictions,
        'kpi': {
            'avg_aqi': avg_aqi,
            'max_aqi': max_aqi,
            'min_aqi': min_aqi,
            'category': category
        },
        'insights': insights,
        'health_advisory': advisory
    })

@app.route('/api/clustering')
def get_clustering_data():
    return jsonify(get_clusters())

@app.route('/api/anomalies')
def get_anomalies_data():
    return jsonify(get_anomalies())

@app.route('/api/stats')
def get_stats():
    if df.empty: return jsonify({})
    
    # Top 10 cities for PM2.5
    pm25 = df[df['pollutant_id'] == 'PM2.5'].groupby('city')['pollutant_avg'].mean().sort_values(ascending=False).head(10)
    
    # Top 10 cities for PM10
    pm10 = df[df['pollutant_id'] == 'PM10'].groupby('city')['pollutant_avg'].mean().sort_values(ascending=False).head(10)
    
    return jsonify({
        'pm25_ranking': [{'city': c, 'value': round(v, 2)} for c, v in pm25.items()],
        'pm10_ranking': [{'city': c, 'value': round(v, 2)} for c, v in pm10.items()]
    })

@app.route('/api/cities')
def get_cities():
    return jsonify(sorted(df['city'].unique().tolist()))

if __name__ == '__main__':
    app.run(debug=True, port=5002)
