
import requests
import json
import time
from datetime import datetime

BASE_URL = "http://localhost:5000"

def print_response(title, response):
    print(f"\n{'='*60}")
    print(f"{title}")
    print(f"{'='*60}")
    print(f"Status Code: {response.status_code}")
    print(f"Response:")
    print(json.dumps(response.json(), indent=2))

def main():
    print("Geofence Event Processing Service - Demo")
    print("=" * 60)
    
    print("\n1. Checking service health...")
    response = requests.get(f"{BASE_URL}/health")
    print_response("Health Check", response)
    
    print("\n2. Getting all defined zones...")
    response = requests.get(f"{BASE_URL}/zones")
    print_response("Available Zones", response)
    
    print("\n3. Simulating vehicle movement...")
    
    vehicle_id = "taxi_demo_001"
    
    print("\n   Location 1: Outside all zones")
    location1 = {
        "vehicle_id": vehicle_id,
        "latitude": 40.6000,
        "longitude": -74.0000,
        "timestamp": datetime.utcnow().isoformat() + "Z"
    }
    response = requests.post(f"{BASE_URL}/location", json=location1)
    print_response("Location Update 1", response)
    time.sleep(1)
    
    print("\n   Location 2: Entering Downtown zone")
    location2 = {
        "vehicle_id": vehicle_id,
        "latitude": 40.7200,
        "longitude": -74.0000,
        "timestamp": datetime.utcnow().isoformat() + "Z"
    }
    response = requests.post(f"{BASE_URL}/location", json=location2)
    print_response("Location Update 2 (Zone Entry)", response)
    time.sleep(1)
    
    print("\n   Location 3: Moving within Downtown zone")
    location3 = {
        "vehicle_id": vehicle_id,
        "latitude": 40.7250,
        "longitude": -73.9900,
        "timestamp": datetime.utcnow().isoformat() + "Z"
    }
    response = requests.post(f"{BASE_URL}/location", json=location3)
    print_response("Location Update 3 (No Event)", response)
    time.sleep(1)
    
    print("\n   Location 4: Exiting Downtown zone")
    location4 = {
        "vehicle_id": vehicle_id,
        "latitude": 40.6000,
        "longitude": -74.0000,
        "timestamp": datetime.utcnow().isoformat() + "Z"
    }
    response = requests.post(f"{BASE_URL}/location", json=location4)
    print_response("Location Update 4 (Zone Exit)", response)
    time.sleep(1)
    
    print("\n   Location 5: Entering Airport zone")
    location5 = {
        "vehicle_id": vehicle_id,
        "latitude": 40.6500,
        "longitude": -73.7800,
        "timestamp": datetime.utcnow().isoformat() + "Z"
    }
    response = requests.post(f"{BASE_URL}/location", json=location5)
    print_response("Location Update 5 (Zone Entry)", response)
    
    print("\n4. Querying vehicle current status...")
    response = requests.get(f"{BASE_URL}/vehicle/{vehicle_id}/status")
    print_response("Vehicle Status", response)
    
    print("\n5. Getting vehicle event history...")
    response = requests.get(f"{BASE_URL}/vehicle/{vehicle_id}/history")
    print_response("Vehicle History", response)
    
    print("\n6. Getting all events...")
    response = requests.get(f"{BASE_URL}/events?limit=10")
    print_response("All Events", response)
    
    print("\n7. Testing error handling (invalid coordinates)...")
    invalid_location = {
        "vehicle_id": "taxi_error",
        "latitude": 91.0,
        "longitude": -74.0000
    }
    response = requests.post(f"{BASE_URL}/location", json=invalid_location)
    print_response("Error Handling Test", response)
    
    print("\n8. Testing error handling (missing fields)...")
    incomplete_location = {
        "vehicle_id": "taxi_error"
    }
    response = requests.post(f"{BASE_URL}/location", json=incomplete_location)
    print_response("Error Handling Test 2", response)
    
    print("\n9. Testing unknown vehicle query...")
    response = requests.get(f"{BASE_URL}/vehicle/unknown_vehicle/status")
    print_response("Unknown Vehicle Test", response)
    
    print("\n" + "="*60)
    print("Demo completed!")
    print("="*60)
    print("\nCheck geofence_service.log for detailed logs.")

if __name__ == "__main__":
    try:
        main()
    except requests.exceptions.ConnectionError:
        print("\n❌ Error: Could not connect to the service.")
        print("Make sure the service is running with: python app.py")
    except KeyboardInterrupt:
        print("\n\nDemo interrupted by user.")
    except Exception as e:
        print(f"\n❌ Error: {str(e)}")