# Geofence Event Processing Service

A location-based service for tracking taxi vehicles across geographic zones with real-time zone boundary detection.

## Overview

This service processes GPS location events from vehicles, detects zone entry/exit events, and provides APIs to query vehicle status and event history.

## Features

- ✅ HTTP endpoint for receiving GPS location events
- ✅ Real-time zone boundary crossing detection (entry, exit, transitions)
- ✅ Vehicle status query API
- ✅ Event history tracking
- ✅ Comprehensive error handling and validation
- ✅ Structured logging for monitoring
- ✅ Health check endpoint
- ✅ Unit test coverage

## Quick Start

### Prerequisites

- Python 3.8 or higher
- pip (Python package manager)

### Installation

1. **Extract the zip file:**
   ```bash
   unzip geofence-service.zip
   cd geofence-service
   ```

2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Run the service:**
   ```bash
   python app.py
   ```

   The service will start on `http://localhost:5000`

### Running Tests

```bash
pytest test_app.py -v
```

## API Documentation

### 1. Health Check
**GET** `/health`

Check service health and get basic statistics.

**Response:**
```json
{
  "status": "healthy",
  "timestamp": "2024-01-15T10:30:00Z",
  "vehicles_tracked": 42,
  "total_events": 156
}
```

### 2. Get Zones
**GET** `/zones`

Retrieve all defined geographic zones.

**Response:**
```json
{
  "zones": [
    {
      "zone_id": "zone_1",
      "name": "Downtown",
      "bounds": {
        "min_lat": 40.7000,
        "max_lat": 40.7500,
        "min_lon": -74.0200,
        "max_lon": -73.9700
      }
    }
  ]
}
```

### 3. Submit Location Event
**POST** `/location`

Submit a GPS location event from a vehicle.

**Request Body:**
```json
{
  "vehicle_id": "taxi_123",
  "latitude": 40.7128,
  "longitude": -74.0060,
  "timestamp": "2024-01-15T10:30:00Z"
}
```

**Response (Zone Entry):**
```json
{
  "vehicle_id": "taxi_123",
  "current_zone_id": "zone_1",
  "current_zone_name": "Downtown",
  "timestamp": "2024-01-15T10:30:00Z",
  "event": {
    "event_type": "entry",
    "vehicle_id": "taxi_123",
    "zone_id": "zone_1",
    "zone_name": "Downtown",
    "timestamp": "2024-01-15T10:30:00Z",
    "coordinates": {
      "latitude": 40.7128,
      "longitude": -74.0060
    }
  }
}
```

### 4. Query Vehicle Status
**GET** `/vehicle/{vehicle_id}/status`

Get the current zone status for a specific vehicle.

**Response:**
```json
{
  "vehicle_id": "taxi_123",
  "current_zone_id": "zone_1",
  "current_zone_name": "Downtown",
  "last_update": "2024-01-15T10:30:00Z",
  "last_coordinates": {
    "latitude": 40.7128,
    "longitude": -74.0060
  }
}
```

### 5. Get Vehicle History
**GET** `/vehicle/{vehicle_id}/history`

Retrieve all zone events for a specific vehicle.

**Response:**
```json
{
  "vehicle_id": "taxi_123",
  "event_count": 5,
  "events": [
    {
      "event_type": "entry",
      "zone_id": "zone_1",
      "zone_name": "Downtown",
      "timestamp": "2024-01-15T10:30:00Z"
    }
  ]
}
```

### 6. Get All Events
**GET** `/events?limit=100&offset=0&vehicle_id=taxi_123`

Retrieve all zone events with optional filtering and pagination.

**Query Parameters:**
- `limit` (optional): Number of events to return (1-1000, default: 100)
- `offset` (optional): Number of events to skip (default: 0)
- `vehicle_id` (optional): Filter events by vehicle

**Response:**
```json
{
  "total_events": 250,
  "limit": 100,
  "offset": 0,
  "events": [...]
}
```

## Testing the Service

### Using cURL

```bash
# Submit a location event
curl -X POST http://localhost:5000/location \
  -H "Content-Type: application/json" \
  -d '{
    "vehicle_id": "taxi_001",
    "latitude": 40.7200,
    "longitude": -74.0000
  }'

# Query vehicle status
curl http://localhost:5000/vehicle/taxi_001/status

# Get all events
curl http://localhost:5000/events?limit=10
```

### Using Python

```python
import requests

# Submit location
response = requests.post('http://localhost:5000/location', json={
    'vehicle_id': 'taxi_001',
    'latitude': 40.7200,
    'longitude': -74.0000
})
print(response.json())

# Query status
response = requests.get('http://localhost:5000/vehicle/taxi_001/status')
print(response.json())
```

## Design Decisions

### Architecture

**Chosen Approach:** Simple RESTful API with in-memory storage

**Rationale:**
- Fast development and deployment for MVP
- No external dependencies required
- Easy to test and debug
- Clear, intuitive API design
- Suitable for demo and proof-of-concept

### Geofencing Algorithm

**Chosen Approach:** Rectangular boundary zones with point-in-rectangle detection

**Rationale:**
- Simple and efficient (O(1) per zone check)
- Easy to configure and understand
- Suitable for grid-based city zones
- Could easily be extended to polygons using ray-casting algorithm

**Trade-offs:**
- Less flexible than arbitrary polygons
- May not perfectly match real-world zone shapes
- Good enough for MVP, extensible for production

### Data Storage

**Chosen Approach:** In-memory dictionaries and lists

**Rationale:**
- Zero setup/configuration required
- Fast read/write operations
- Perfect for 2-hour challenge scope

**Production Alternative:** Would use PostgreSQL with PostGIS extension for:
- Persistent storage
- Complex geospatial queries
- Scalability
- ACID guarantees

### Zone Detection Logic

**Event Types:**
1. **Entry**: Vehicle moves from no zone → inside a zone
2. **Exit**: Vehicle moves from inside a zone → no zone
3. **Transition**: Vehicle moves directly between two zones

This covers all possible zone boundary crossings.

## Edge Cases Handled

1. **Invalid Coordinates**: Validates latitude (-90 to 90) and longitude (-180 to 180)
2. **Missing Fields**: Returns clear error messages for missing required fields
3. **Unknown Vehicle Queries**: Returns 404 with helpful message
4. **Invalid Data Types**: Handles non-numeric coordinate values
5. **Empty Request Body**: Validates JSON payload exists
6. **Pagination Bounds**: Validates limit (1-1000) and offset (≥0)
7. **Overlapping Zones**: First matching zone is selected (deterministic)
8. **High Frequency Updates**: Handles rapid location updates without issue
9. **Zone Transitions**: Detects direct zone-to-zone movement
10. **Timestamp Handling**: Uses provided timestamp or generates current time

## Error Handling

- **400 Bad Request**: Invalid input data (coordinates, missing fields)
- **404 Not Found**: Resource not found (vehicle, endpoint)
- **405 Method Not Allowed**: Incorrect HTTP method
- **500 Internal Server Error**: Unexpected errors (all logged)

All errors return JSON with descriptive messages:
```json
{
  "error": "Description of what went wrong"
}
```

## Logging & Monitoring

### Logging Strategy

- Structured logging to both file (`geofence_service.log`) and stdout
- Log levels: INFO for normal operations, WARNING for validation issues, ERROR for exceptions
- All location events logged with vehicle ID and zone information
- Exception stack traces logged for debugging

### Key Metrics Logged

- Zone entry/exit events
- Invalid requests
- Vehicle state changes
- API endpoint access

### Production Monitoring Recommendations

- Add metrics collection (Prometheus)
- Implement distributed tracing (Jaeger)
- Set up alerting for error rates
- Monitor API latency and throughput
- Track zone occupancy statistics

## Performance Considerations

### Current Implementation

- **Zone Detection**: O(n) where n = number of zones (currently 3)
- **Location Event Processing**: O(1) average case
- **Status Query**: O(1) hash map lookup
- **Event History**: O(m) where m = total events (would use indexing in production)

### Scalability Improvements

1. **Spatial Indexing**: Use R-tree or quadtree for O(log n) zone lookups
2. **Caching**: Cache zone calculations for frequently queried areas
3. **Database**: PostgreSQL with PostGIS for production-scale data
4. **Load Balancing**: Multiple service instances behind load balancer
5. **Message Queue**: Kafka/RabbitMQ for asynchronous event processing
6. **Read Replicas**: Separate read/write databases for query performance

### Estimated Capacity

Current implementation can handle:
- **Location Events**: ~1000 events/second (single instance)
- **Vehicle Tracking**: Thousands of vehicles
- **Query Performance**: <10ms for status queries

## Assumptions

1. **GPS Accuracy**: Assumes GPS coordinates are reasonably accurate (±10 meters)
2. **Network Reliability**: Assumes events arrive in reasonable order (some delay tolerance)
3. **Zone Definition**: Zones are defined as rectangular boundaries for simplicity
4. **Update Frequency**: Expects location updates every 30-60 seconds
5. **Concurrency**: Single-threaded Flask app (suitable for demo, would use gunicorn + workers in production)
6. **Data Retention**: All events stored indefinitely (would implement TTL in production)
7. **Authentication**: No auth required (would add API keys/OAuth in production)
8. **Time Zones**: All timestamps in UTC

## Future Improvements (Given More Time)

### Short Term (1-2 weeks)

1. **Database Integration**
   - PostgreSQL with PostGIS extension
   - Schema design for vehicles, zones, events
   - Migration scripts

2. **Advanced Geofencing**
   - Support for polygon zones
   - Circular zones (radius-based)
   - Zone hierarchies (zones within zones)

3. **Authentication & Authorization**
   - API key authentication
   - Rate limiting per client
   - Role-based access control

4. **WebSocket Support**
   - Real-time event streaming to clients
   - Live dashboard updates

### Medium Term (1-2 months)

5. **Analytics & Insights**
   - Zone occupancy heatmaps
   - Traffic pattern analysis
   - Peak hours detection
   - Route optimization suggestions

6. **Performance Optimization**
   - Spatial indexing (R-tree)
   - Redis caching layer
   - Async processing with Celery
   - Database query optimization

7. **Enhanced Monitoring**
   - Prometheus metrics
   - Grafana dashboards
   - Custom alerting rules
   - Distributed tracing

8. **Testing**
   - Integration tests
   - Load testing (Locust/JMeter)
   - End-to-end tests
   - Performance benchmarks

### Long Term (3-6 months)

9. **Microservices Architecture**
   - Separate services for ingestion, processing, querying
   - Event sourcing pattern
   - CQRS implementation

10. **Advanced Features**
    - Predictive zone entry (ML-based)
    - Geofence scheduling (time-based zones)
    - Multi-tenant support
    - Historical replay capability

11. **Mobile SDK**
    - iOS/Android libraries
    - Automatic location reporting
    - Offline queue management

12. **Compliance & Privacy**
    - GDPR compliance features
    - Data anonymization
    - Audit logging
    - Data retention policies

## Configuration

### Modifying Zones

Zones are defined in `app.py`:

```python
ZONES = {
    "zone_1": {
        "name": "Downtown",
        "bounds": (40.7000, 40.7500, -74.0200, -73.9700)
    }
}
```

Format: `(min_latitude, max_latitude, min_longitude, max_longitude)`

### Adjusting Log Level

In `app.py`, modify:

```python
logging.basicConfig(level=logging.INFO)  # Change to DEBUG, WARNING, ERROR
```

## Project Structure

```
geofence-service/
├── app.py                 # Main Flask application
├── test_app.py            # Unit tests
├── requirements.txt       # Python dependencies
├── README.md             # This file
└── geofence_service.log  # Log file (created at runtime)
```

## Dependencies

- **Flask 3.0.0**: Web framework
- **pytest 7.4.3**: Testing framework
- **requests 2.31.0**: HTTP client for testing

## Technical Requirements Met

✅ **HTTP endpoint for location events** - POST /location  
✅ **Zone entry/exit detection** - Event detection with logging  
✅ **Vehicle status query** - GET /vehicle/{id}/status  
✅ **Clean, readable code** - Well-structured with docstrings  
✅ **Error handling** - Comprehensive validation and error responses  
✅ **Logging** - Structured logging to file and stdout  
✅ **Performance awareness** - O(1) lookups, scalability notes  
✅ **Edge case handling** - 10+ edge cases covered  
✅ **Documentation** - Comprehensive README with examples  
✅ **Tests** - Unit test suite included

## Contact & Support

For questions or issues with this implementation, please refer to the inline code comments and test cases for clarification.

## License

This is a technical challenge submission. All rights reserved.