import requests
import threading
import time
import sys
import os

# Ensure we can import app
sys.path.append(os.getcwd())
from app import app

def run_server():
    app.run(port=5006, use_reloader=False)

def verify():
    # Start server in background thread
    thread = threading.Thread(target=run_server)
    thread.daemon = True
    thread.start()
    
    # Wait for server to start
    time.sleep(2)
    
    base_url = "http://127.0.0.1:5006"
    errors = []
    
    print("Verifying Dashboard 2.0 Enhancements...")
    
    # 1. Check Index
    try:
        res = requests.get(f"{base_url}/")
        if res.status_code == 200:
            print("[PASS] Index page loaded")
        else:
            errors.append(f"Index page failed with status {res.status_code}")
    except Exception as e:
        errors.append(f"Index page exception: {e}")

    # 2. Check Enhanced Overview API
    try:
        res = requests.get(f"{base_url}/api/overview")
        data = res.json()
        if res.status_code == 200 and 'aqi_distribution' in data and 'top_5_cities' in data:
            print("[PASS] Enhanced Overview API loaded (Distribution, Top 5 present)")
        else:
            errors.append(f"Enhanced Overview API failed: Missing keys or error. Keys: {list(data.keys()) if isinstance(data, dict) else data}")
    except Exception as e:
        errors.append(f"Enhanced Overview API exception: {e}")

    # 3. Check Comparison API
    try:
        # Get cities first to pick valid ones
        cities_res = requests.get(f"{base_url}/api/cities")
        cities = cities_res.json()
        if len(cities) >= 2:
            c1, c2 = cities[0], cities[1]
            res = requests.get(f"{base_url}/api/compare?city1={c1}&city2={c2}&pollutant=PM2.5")
            data = res.json()
            if res.status_code == 200 and 'better_city' in data:
                print(f"[PASS] Comparison API loaded for {c1} vs {c2}")
            else:
                errors.append(f"Comparison API failed: {res.text}")
        else:
             print("[SKIP] Not enough cities to test Comparison API")
    except Exception as e:
        errors.append(f"Comparison API exception: {e}")

    # 4. Check Map Data (Regression Test)
    try:
        res = requests.get(f"{base_url}/api/map")
        if res.status_code == 200 and isinstance(res.json(), list):
            print("[PASS] API Map loaded")
        else:
            errors.append("API Map failed")
    except Exception as e:
         errors.append(f"API Map exception: {e}")
        
    if not errors:
        print("\nAll tests passed successfully! Dashboard 2.0 is ready.")
    else:
        print("\nSome tests failed:")
        for err in errors:
            print(f"- {err}")

if __name__ == "__main__":
    verify()
