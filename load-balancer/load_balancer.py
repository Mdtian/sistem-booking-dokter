from flask import Flask, jsonify, request
import grpc
import processor_pb2
import processor_pb2_grpc
import requests
import os

app = Flask(__name__)

# List of available queue service instances
QUEUE_SERVICES = [
    {"host": "localhost", "grpc_port": 50051, "http_port": 6051},
    {"host": "localhost", "grpc_port": 50052, "http_port": 6052},
    {"host": "localhost", "grpc_port": 50053, "http_port": 6053}
]

# Simple round-robin for non-leader endpoints (though we prefer leader)
current_index = 0

def get_leader_service():
    """Check all queue services and find the leader"""
    for service in QUEUE_SERVICES:
        try:
            response = requests.get(
                f"http://{service['host']}:{service['http_port']}/status",
                timeout=2
            )
            data = response.json()
            if data.get("is_leader"):
                return service
        except Exception as e:
            print(f"Error checking {service}: {e}")
    
    return None

@app.route('/queue', methods=['GET'])
def get_queue():
    """Find leader and call GetQueueNumber"""
    try:
        # First try to get leader
        leader_service = get_leader_service()
        
        if leader_service:
            print(f"Using leader: {leader_service}")
            host = leader_service["host"]
            port = leader_service["grpc_port"]
        else:
            # Fallback: just pick one
            global current_index
            service = QUEUE_SERVICES[current_index % len(QUEUE_SERVICES)]
            current_index += 1
            host = service["host"]
            port = service["grpc_port"]
        
        # Make gRPC call
        channel = grpc.insecure_channel(f'{host}:{port}')
        stub = processor_pb2_grpc.QueueServiceStub(channel)
        response = stub.GetQueueNumber(processor_pb2.QueueRequest(patient_name="LB-Test"))
        
        return jsonify({
            "status": "success",
            "queue_number": response.queue_number,
            "service_used": f"{host}:{port}"
        })
        
    except Exception as e:
        return jsonify({
            "status": "error",
            "message": str(e)
        }), 500

@app.route('/services', methods=['GET'])
def list_services():
    """Show status of all queue services"""
    statuses = []
    for service in QUEUE_SERVICES:
        try:
            response = requests.get(
                f"http://{service['host']}:{service['http_port']}/status",
                timeout=2
            )
            statuses.append({
                "service": f"{service['host']}:{service['grpc_port']}",
                "status": "ok",
                "data": response.json()
            })
        except Exception as e:
            statuses.append({
                "service": f"{service['host']}:{service['grpc_port']}",
                "status": "down",
                "error": str(e)
            })
    return jsonify(statuses)

@app.route('/health', methods=['GET'])
def health_check():
    return jsonify({"status": "ok"})

if __name__ == '__main__':
    lb_port = int(os.getenv("LB_PORT", "5001"))
    print(f"Load Balancer running on port {lb_port}")
    app.run(host='0.0.0.0', port=lb_port, debug=False)
