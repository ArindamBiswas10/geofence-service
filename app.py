from flask import Flask, request, jsonify
from datetime import datetime
import logging
from typing import Dict, List, Tuple, Optional
import sys

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('geofence_service.log'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

app = Flask(__name__)

vehicle_states = {}
zone_events = []

ZONES = {
    "zone_1": {
        "name": "Downtown",
        "bounds": (40.7000, 40.7500, -74.0200, -73.9700)
    },
    "zone_2": {
        "name": "Airport",
        "bounds": (40.6400, 40.6600, -73.7900, -73.7700)
    },
    "zone_3": {
        "name": "Financial District",
        "bounds": (40.7000, 40.7100, -74.0150, -74.0050)
    }
}

def point_in_rectangle(lat: float, lon: float, bounds: Tuple[float, float, float, float]) -> bool:
    """Check if a point is within rectangular bounds."""
    min_lat, max_lat, min_lon, max_lon = bounds
    return min_lat <= lat <= max_lat and min_lon <= lon <= max_lon

def detect_zone(lat: float, lon: float) -> Optional[str]:
    """Detect which zone (if any) contains the given coordinates."""
    for zone_id, zone_data in ZONES.items():
        if point_in_rectangle(lat, lon, zone_data["bounds"]):
            return zone_id
    return None

def validate_coordinates(lat: float, lon: float) -> Tuple[bool, Optional[str]]:
    """Validate latitude and longitude values."""
    if not (-90 <= lat <= 90):
        return False, "Latitude must be between -90 and 90"
    if not (-180 <= lon <= 180):
        return False, "Longitude must be between -180 and 180"
    return True, None

@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint for monitoring."""
    return jsonify({
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "vehicles_tracked": len(vehicle_states),
        "total_events": len(zone_events)
    }), 200

@app.route('/zones', methods=['GET'])
def get_zones():
    """Get all defined geographic zones."""
    zones_info = []
    for zone_id, zone_data in ZONES.items():
        zones_info.append({
            "zone_id": zone_id,
            "name": zone_data["name"],
            "bounds": {
                "min_lat": zone_data["bounds"][0],
                "max_lat": zone_data["bounds"][1],
                "min_lon": zone_data["bounds"][2],
                "max_lon": zone_data["bounds"][3]
            }
        })
    return jsonify({"zones": zones_info}), 200

@app.route('/location', methods=['POST'])
def receive_location():
    """
    Receive GPS location events from vehicles.
    """
    try:
        data = request.get_json()
        
        if not data:
            logger.warning("Received empty request body")
            return jsonify({"error": "Request body is required"}), 400
        
        required_fields = ['vehicle_id', 'latitude', 'longitude']
        missing_fields = [field for field in required_fields if field not in data]
        
        if missing_fields:
            logger.warning(f"Missing required fields: {missing_fields}")
            return jsonify({
                "error": "Missing required fields",
                "missing": missing_fields
            }), 400
        
        vehicle_id = str(data['vehicle_id'])
        
        try:
            lat = float(data['latitude'])
            lon = float(data['longitude'])
        except (ValueError, TypeError) as e:
            logger.error(f"Invalid coordinate format for vehicle {vehicle_id}: {e}")
            return jsonify({"error": "Latitude and longitude must be valid numbers"}), 400
        
        valid, error_msg = validate_coordinates(lat, lon)
        if not valid:
            logger.warning(f"Invalid coordinates for vehicle {vehicle_id}: {error_msg}")
            return jsonify({"error": error_msg}), 400
        
        timestamp = data.get('timestamp', datetime.utcnow().isoformat())
        current_zone = detect_zone(lat, lon)
        previous_state = vehicle_states.get(vehicle_id, {})
        previous_zone = previous_state.get('zone_id')
        
        event = None
        if previous_zone != current_zone:
            if previous_zone is None and current_zone is not None:
                event = {
                    "event_type": "entry",
                    "vehicle_id": vehicle_id,
                    "zone_id": current_zone,
                    "zone_name": ZONES[current_zone]["name"],
                    "timestamp": timestamp,
                    "coordinates": {"latitude": lat, "longitude": lon}
                }
                logger.info(f"Vehicle {vehicle_id} entered {ZONES[current_zone]['name']}")
                
            elif previous_zone is not None and current_zone is None:
                event = {
                    "event_type": "exit",
                    "vehicle_id": vehicle_id,
                    "zone_id": previous_zone,
                    "zone_name": ZONES[previous_zone]["name"],
                    "timestamp": timestamp,
                    "coordinates": {"latitude": lat, "longitude": lon}
                }
                logger.info(f"Vehicle {vehicle_id} exited {ZONES[previous_zone]['name']}")
                
            elif previous_zone is not None and current_zone is not None:
                event = {
                    "event_type": "transition",
                    "vehicle_id": vehicle_id,
                    "from_zone_id": previous_zone,
                    "from_zone_name": ZONES[previous_zone]["name"],
                    "to_zone_id": current_zone,
                    "to_zone_name": ZONES[current_zone]["name"],
                    "timestamp": timestamp,
                    "coordinates": {"latitude": lat, "longitude": lon}
                }
                logger.info(f"Vehicle {vehicle_id} transitioned from {ZONES[previous_zone]['name']} to {ZONES[current_zone]['name']}")
        
        if event:
            zone_events.append(event)
        
        vehicle_states[vehicle_id] = {
            "zone_id": current_zone,
            "zone_name": ZONES[current_zone]["name"] if current_zone else None,
            "last_update": timestamp,
            "last_coordinates": {"latitude": lat, "longitude": lon}
        }
        
        response = {
            "vehicle_id": vehicle_id,
            "current_zone_id": current_zone,
            "current_zone_name": ZONES[current_zone]["name"] if current_zone else None,
            "timestamp": timestamp
        }
        
        if event:
            response["event"] = event
        
        return jsonify(response), 200
        
    except Exception as e:
        logger.error(f"Unexpected error processing location event: {str(e)}", exc_info=True)
        return jsonify({"error": "Internal server error"}), 500

@app.route('/vehicle/<vehicle_id>/status', methods=['GET'])
def get_vehicle_status(vehicle_id):
    """
    Query the current zone status for a specific vehicle.
    """
    try:
        if vehicle_id not in vehicle_states:
            logger.info(f"Status requested for unknown vehicle: {vehicle_id}")
            return jsonify({
                "error": "Vehicle not found",
                "vehicle_id": vehicle_id,
                "message": "No location data received for this vehicle"
            }), 404
        
        state = vehicle_states[vehicle_id]
        
        return jsonify({
            "vehicle_id": vehicle_id,
            "current_zone_id": state["zone_id"],
            "current_zone_name": state["zone_name"],
            "last_update": state["last_update"],
            "last_coordinates": state["last_coordinates"]
        }), 200
        
    except Exception as e:
        logger.error(f"Error retrieving vehicle status: {str(e)}", exc_info=True)
        return jsonify({"error": "Internal server error"}), 500

@app.route('/vehicle/<vehicle_id>/history', methods=['GET'])
def get_vehicle_history(vehicle_id):
    """Get zone entry/exit history for a specific vehicle."""
    try:
        vehicle_events = [e for e in zone_events if e["vehicle_id"] == vehicle_id]
        
        if not vehicle_events and vehicle_id not in vehicle_states:
            return jsonify({
                "error": "Vehicle not found",
                "vehicle_id": vehicle_id
            }), 404
        
        return jsonify({
            "vehicle_id": vehicle_id,
            "event_count": len(vehicle_events),
            "events": vehicle_events
        }), 200
        
    except Exception as e:
        logger.error(f"Error retrieving vehicle history: {str(e)}", exc_info=True)
        return jsonify({"error": "Internal server error"}), 500

@app.route('/events', methods=['GET'])
def get_all_events():
    """Get all zone entry/exit events across all vehicles."""
    try:
        limit = request.args.get('limit', default=100, type=int)
        offset = request.args.get('offset', default=0, type=int)
        
        if limit < 1 or limit > 1000:
            return jsonify({"error": "Limit must be between 1 and 1000"}), 400
        if offset < 0:
            return jsonify({"error": "Offset must be non-negative"}), 400
        
        vehicle_id = request.args.get('vehicle_id')
        filtered_events = zone_events
        
        if vehicle_id:
            filtered_events = [e for e in zone_events if e["vehicle_id"] == vehicle_id]
        
        paginated_events = filtered_events[offset:offset + limit]
        
        return jsonify({
            "total_events": len(filtered_events),
            "limit": limit,
            "offset": offset,
            "events": paginated_events
        }), 200
        
    except Exception as e:
        logger.error(f"Error retrieving events: {str(e)}", exc_info=True)
        return jsonify({"error": "Internal server error"}), 500

@app.errorhandler(404)
def not_found(error):
    """Handle 404 errors."""
    return jsonify({"error": "Endpoint not found"}), 404

@app.errorhandler(405)
def method_not_allowed(error):
    """Handle 405 errors."""
    return jsonify({"error": "Method not allowed"}), 405

@app.errorhandler(500)
def internal_error(error):
    """Handle 500 errors."""
    logger.error(f"Internal server error: {str(error)}", exc_info=True)
    return jsonify({"error": "Internal server error"}), 500

if __name__ == '__main__':
    logger.info("Starting Geofence Event Processing Service")
    logger.info(f"Configured zones: {list(ZONES.keys())}")
    app.run(host='0.0.0.0', port=5000, debug=True)