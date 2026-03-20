import requests
import json

BASE_URL = "http://127.0.0.1:5004"

def verify_state_flow():
    print("1. Fetching States...")
    r = requests.get(f"{BASE_URL}/filters")
    if r.status_code != 200:
        print("FAIL: Could not fetch filters")
        return

    data = r.json()
    states = data.get('states', [])
    print(f"   Found {len(states)} states.")
    
    if not states:
        print("FAIL: No states returned")
        return

    target_state = states[0]
    print(f"2. Selecting State: '{target_state}'")
    
    r = requests.get(f"{BASE_URL}/features/cities?state={target_state}")
    if r.status_code != 200:
        print(f"FAIL: Error fetching cities for {target_state}")
        return
        
    cities = r.json()
    print(f"   Found {len(cities)} cities for {target_state}: {cities[:3]}...")
    
    if len(cities) == 0:
        print("WARNING: State has 0 cities. This might explain the issue.")
    else:
        print("SUCCESS: Backend is working correctly for state selection.")

if __name__ == "__main__":
    verify_state_flow()
