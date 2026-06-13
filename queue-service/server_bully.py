import grpc
from concurrent import futures
import processor_pb2
import processor_pb2_grpc
import threading
from threading import Thread
import sys
import os

# Add parent directory and bully-election folder to path
parent_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(parent_dir)
sys.path.append(os.path.join(parent_dir, 'bully-election'))
from bully_election import BullyElection

queue_counter = 0
leader_instance = None
my_port = int(os.getenv("PORT", "50051"))
peers_env = os.getenv("PEERS", "[]")
try:
    peers = eval(peers_env)
except:
    peers = []

# Initialize Bully Election
election = None

class QueueService(processor_pb2_grpc.QueueServiceServicer):
    def GetQueueNumber(self, request, context):
        global queue_counter
        
        if not election.is_leader:
            # Redirect to leader if we are not leader
            if election.leader:
                try:
                    leader_host, leader_port = election.leader.split(':')
                    # In real scenario, we'd use gRPC client to call leader
                    # For now, let's just tell the client to retry
                    pass
                except:
                    pass
            context.set_code(grpc.StatusCode.UNAVAILABLE)
            context.set_details(f"Not leader. Current leader: {election.leader}. My ID: {election.get_my_id()}")
            return processor_pb2.QueueResponse(queue_number=0)
        
        queue_counter += 1
        
        print(f"Returning queue number: {queue_counter}")
        return processor_pb2.QueueResponse(queue_number=queue_counter)

# Also create a simple HTTP server for Bully election messages
from flask import Flask, jsonify, request
app = Flask(__name__)

@app.route('/election', methods=['POST'])
def election_handler():
    data = request.json
    sender_id = data.get("from")
    if election.handle_election_message(sender_id):
        return jsonify({"status": "ok"})
    return jsonify({"status": "ok"})

@app.route('/leader', methods=['POST'])
def leader_handler():
    data = request.json
    leader_id = data.get("leader")
    election.handle_leader_message(leader_id)
    return jsonify({"status": "ok"})

@app.route('/is_alive', methods=['GET'])
def is_alive_handler():
    return jsonify({"status": "ok"})

@app.route('/status', methods=['GET'])
def status_handler():
    return jsonify({
        "instance_id": election.instance_id,
        "my_id": election.get_my_id(),
        "is_leader": election.is_leader,
        "current_leader": election.leader,
        "peers": election.peers
    })

def serve_http():
    http_port = my_port + 1000
    app.run(host='0.0.0.0', port=http_port, threaded=True, use_reloader=False)

def serve_grpc():
    server = grpc.server(futures.ThreadPoolExecutor(max_workers=10))
    processor_pb2_grpc.add_QueueServiceServicer_to_server(QueueService(), server)
    server.add_insecure_port(f'[::]:{my_port}')
    print(f"Queue Service (Bully) started on port {my_port}")
    server.start()
    server.wait_for_termination()

if __name__ == '__main__':
    election = BullyElection(
        host="localhost",
        port=str(my_port),
        peers=peers
    )
    election.run()
    
    # Start servers in threads
    Thread(target=serve_http, daemon=True).start()
    serve_grpc()
