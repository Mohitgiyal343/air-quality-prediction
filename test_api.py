import requests
import json

BASE_URL = "http://127.0.0.1:5004"

def test_filters():
    print("Testing /filters...")
    try:
        r = requests.get(f"{BASE_URL}/filters")
        if r.status_code == 200:
            print("  OK. Stats:", len(r.json()['cities']), "cities")
            return r.json()
        else:
            print("  FAIL:", r.status_code)
    except Exception as e:
        print("  FAIL:", e)
    return None

def test_compare_cities(cities, pollutant):
    print(f"\nTesting /compare_cities with {cities} and {pollutant}...")
    params = [('cities[]', c) for c in cities]
    params.append(('pollutant', pollutant))
    
    try:
        r = requests.get(f"{BASE_URL}/compare_cities", params=params)
        if r.status_code == 200:
            data = r.json()
            print("  OK. Response:", json.dumps(data, indent=2))
        else:
            print("  FAIL:", r.status_code, r.text)
    except Exception as e:
        print("  FAIL:", e)

def test_compare_pollutants(city, pollutants):
    print(f"\nTesting /compare_pollutants with {city} and {pollutants}...")
    params = [('pollutants[]', p) for p in pollutants]
    params.append(('city', city))
    
    try:
        r = requests.get(f"{BASE_URL}/compare_pollutants", params=params)
        if r.status_code == 200:
            data = r.json()
            print("  OK. Response:", json.dumps(data, indent=2))
        else:
            print("  FAIL:", r.status_code, r.text)
    except Exception as e:
        print("  FAIL:", e)

if __name__ == "__main__":
    filters = test_filters()
    if filters:
        state = filters['states'][0]
        pollutant = filters['pollutants'][0]
        
        # Get cities for state
        r = requests.get(f"{BASE_URL}/features/cities?state={state}")
        cities = r.json()
        if cities:
            target_cities = cities[:2]
            test_compare_cities(target_cities, pollutant)
            
            target_city = cities[0]
            target_pollutants = filters['pollutants'][:3]
            test_compare_pollutants(target_city, target_pollutants)
        else:
            print("No cities found for state", state)
