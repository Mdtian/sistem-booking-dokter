from flask import Flask, jsonify, request
from flask_cors import CORS
import psycopg2
import time
import uuid
import threading
import os

app = Flask(__name__)
CORS(app)

# Unique instance ID for this service instance
INSTANCE_ID = str(uuid.uuid4())
SERVICE_NAME = "queue-service"

def get_db_connection():
    db_host = os.getenv('DB_HOST', 'localhost')
    conn = psycopg2.connect(
        host=db_host,
        database='appointment_db',
        user='postgres',
        password='postgres'
    )
    return conn

def try_become_leader():
    """Try to become leader by updating the database with row-level locking"""
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        
        # First, check and update existing leader entry
        cur.execute("SELECT * FROM leader WHERE service_name = %s FOR UPDATE", (SERVICE_NAME,))
        leader = cur.fetchone()
        
        if leader:
            leader_id, service_name, current_instance, last_heartbeat, is_leader = leader
            
            # Check if current leader has expired (no heartbeat for 10 seconds)
            now = time.time()
            last_heartbeat_timestamp = last_heartbeat.timestamp()
            
            if not is_leader or (now - last_heartbeat_timestamp) > 10:
                # Take over as leader
                cur.execute(
                    "UPDATE leader SET instance_id = %s, last_heartbeat = CURRENT_TIMESTAMP, is_leader = TRUE WHERE service_name = %s",
                    (INSTANCE_ID, SERVICE_NAME)
                )
                conn.commit()
        else:
            # Create new leader entry
            cur.execute(
                "INSERT INTO leader (service_name, instance_id, is_leader) VALUES (%s, %s, TRUE)",
                (SERVICE_NAME, INSTANCE_ID)
            )
            conn.commit()
            
        cur.close()
        conn.close()
    except Exception as e:
        print(f"Error trying to become leader: {e}")

def send_heartbeat():
    """Send periodic heartbeat if we are leader"""
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        
        # Check if we are leader
        cur.execute("SELECT * FROM leader WHERE service_name = %s AND instance_id = %s", (SERVICE_NAME, INSTANCE_ID))
        leader = cur.fetchone()
        
        if leader:
            # Update our heartbeat
            cur.execute(
                "UPDATE leader SET last_heartbeat = CURRENT_TIMESTAMP WHERE service_name = %s AND instance_id = %s",
                (SERVICE_NAME, INSTANCE_ID)
            )
            conn.commit()
            
        cur.close()
        conn.close()
    except Exception as e:
        print(f"Error sending heartbeat: {e}")

def leader_election_loop():
    """Loop that runs continuously to maintain leadership status"""
    while True:
        try_become_leader()
        send_heartbeat()
        time.sleep(5)  # Check and send heartbeat every 5 seconds

@app.route('/leader', methods=['GET'])
def get_leader():
    """Get current leader info"""
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("SELECT instance_id, last_heartbeat, is_leader FROM leader WHERE service_name = %s", (SERVICE_NAME,))
        leader = cur.fetchone()
        cur.close()
        conn.close()
        
        if leader:
            instance_id, last_heartbeat, is_leader = leader
            return jsonify({
                'leader_instance_id': instance_id,
                'last_heartbeat': str(last_heartbeat),
                'is_leader': is_leader,
                'my_instance_id': INSTANCE_ID
            })
        return jsonify({'error': 'No leader found'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/is-leader', methods=['GET'])
def is_leader():
    """Check if this instance is currently the leader"""
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("SELECT is_leader FROM leader WHERE service_name = %s AND instance_id = %s", (SERVICE_NAME, INSTANCE_ID))
        result = cur.fetchone()
        cur.close()
        conn.close()
        
        return jsonify({'is_leader': result[0] if result else False, 'instance_id': INSTANCE_ID})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/heartbeat', methods=['POST'])
def heartbeat():
    """Manual heartbeat endpoint"""
    send_heartbeat()
    return jsonify({'status': 'heartbeat sent', 'instance_id': INSTANCE_ID})

if __name__ == '__main__':
    # Start leader election background thread
    election_thread = threading.Thread(target=leader_election_loop, daemon=True)
    election_thread.start()
    
    # Start Flask server
    app.run(host='0.0.0.0', port=5002)
