import pytest
import json
from app import app, vehicle_states, zone_events, ZONES

@pytest.fixture
def client():
    app.config['TESTING'] = True
    with app.test_client() as client:
        yield client
    vehicle_states.clear()
    zone_events.clear()

def test_health_check(client):
    """Test health check endpoint."""
    response = client.get('/health')
    assert response.status_code == 200
    data = json.loads(response.data)
    assert data['status'] == 'healthy'
    assert 'timestamp' in data

def test_get_zones(client):
    """Test getting all zones."""
    response = client.get('/zones')
    assert response.status_code == 200
    data = json.loads(response.data)
    assert 'zones' in data
    assert len(data['zones']) == len(ZONES)

def test_location_event_valid(client):
    """Test receiving a valid location event."""
    payload = {
        "vehicle_id": "taxi_001",
        "latitude": 40.7200,
        "longitude": -74.0000
    }
    response = client.post('/location', 
                          data=json.dumps(payload),
                          content_type='application/json')
    assert response.status_code == 200
    data = json.loads(response.data)
    assert data['vehicle_id'] == 'taxi_001'
    assert 'current_zone_id' in data

def test_location_event_missing_fields(client):
    """Test receiving location event with missing fields."""
    payload = {
        "vehicle_id": "taxi_001"
    }
    response = client.post('/location',
                          data=json.dumps(payload),
                          content_type='application/json')
    assert response.status_code == 400
    data = json.loads(response.data)
    assert 'error' in data

def test_location_event_invalid_coordinates(client):
    """Test receiving location event with invalid coordinates."""
    payload = {
        "vehicle_id": "taxi_001",
        "latitude": 91.0,
        "longitude": -74.0000
    }
    response = client.post('/location',
                          data=json.dumps(payload),
                          content_type='application/json')
    assert response.status_code == 400
    data = json.loads(response.data)
    assert 'error' in data

def test_zone_entry_detection(client):
    """Test detection of zone entry event."""
    payload1 = {
        "vehicle_id": "taxi_002",
        "latitude": 40.6000,
        "longitude": -74.0000
    }
    response1 = client.post('/location',
                           data=json.dumps(payload1),
                           content_type='application/json')
    assert response1.status_code == 200
    data1 = json.loads(response1.data)
    assert data1['current_zone_id'] is None
    
    payload2 = {
        "vehicle_id": "taxi_002",
        "latitude": 40.7200,
        "longitude": -74.0000
    }
    response2 = client.post('/location',
                           data=json.dumps(payload2),
                           content_type='application/json')
    assert response2.status_code == 200
    data2 = json.loads(response2.data)
    assert data2['current_zone_id'] == 'zone_1'
    assert 'event' in data2
    assert data2['event']['event_type'] == 'entry'

def test_zone_exit_detection(client):
    """Test detection of zone exit event."""
    payload1 = {
        "vehicle_id": "taxi_003",
        "latitude": 40.7200,
        "longitude": -74.0000
    }
    response1 = client.post('/location',
                           data=json.dumps(payload1),
                           content_type='application/json')
    assert response1.status_code == 200
    
    payload2 = {
        "vehicle_id": "taxi_003",
        "latitude": 40.6000,
        "longitude": -74.0000
    }
    response2 = client.post('/location',
                           data=json.dumps(payload2),
                           content_type='application/json')
    assert response2.status_code == 200
    data2 = json.loads(response2.data)
    assert data2['current_zone_id'] is None
    assert 'event' in data2
    assert data2['event']['event_type'] == 'exit'

def test_vehicle_status_query(client):
    """Test querying vehicle status."""
    payload = {
        "vehicle_id": "taxi_004",
        "latitude": 40.7200,
        "longitude": -74.0000
    }
    client.post('/location',
                data=json.dumps(payload),
                content_type='application/json')
    
    response = client.get('/vehicle/taxi_004/status')
    assert response.status_code == 200
    data = json.loads(response.data)
    assert data['vehicle_id'] == 'taxi_004'
    assert data['current_zone_id'] == 'zone_1'

def test_vehicle_status_not_found(client):
    """Test querying status for unknown vehicle."""
    response = client.get('/vehicle/unknown_vehicle/status')
    assert response.status_code == 404
    data = json.loads(response.data)
    assert 'error' in data

def test_vehicle_history(client):
    """Test getting vehicle event history."""
    vehicle_id = "taxi_005"
    
    locations = [
        {"latitude": 40.6000, "longitude": -74.0000},
        {"latitude": 40.7200, "longitude": -74.0000},
        {"latitude": 40.6000, "longitude": -74.0000},
    ]
    
    for loc in locations:
        payload = {
            "vehicle_id": vehicle_id,
            **loc
        }
        client.post('/location',
                   data=json.dumps(payload),
                   content_type='application/json')
    
    response = client.get(f'/vehicle/{vehicle_id}/history')
    assert response.status_code == 200
    data = json.loads(response.data)
    assert data['vehicle_id'] == vehicle_id
    assert data['event_count'] == 2

def test_get_all_events(client):
    """Test getting all events across vehicles."""
    vehicles = ["taxi_006", "taxi_007"]
    
    for vehicle_id in vehicles:
        payload = {
            "vehicle_id": vehicle_id,
            "latitude": 40.7200,
            "longitude": -74.0000
        }
        client.post('/location',
                   data=json.dumps(payload),
                   content_type='application/json')
    
    response = client.get('/events')
    assert response.status_code == 200
    data = json.loads(response.data)
    assert 'events' in data
    assert data['total_events'] >= 2

def test_events_pagination(client):
    """Test event pagination."""
    for i in range(5):
        payload = {
            "vehicle_id": f"taxi_{i}",
            "latitude": 40.7200,
            "longitude": -74.0000
        }
        client.post('/location',
                   data=json.dumps(payload),
                   content_type='application/json')
    
    response = client.get('/events?limit=2&offset=0')
    assert response.status_code == 200
    data = json.loads(response.data)
    assert len(data['events']) <= 2
    assert data['limit'] == 2
    assert data['offset'] == 0

if __name__ == '__main__':
    pytest.main([__file__, '-v'])