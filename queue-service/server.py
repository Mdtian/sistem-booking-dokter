import grpc
from concurrent import futures
import processor_pb2
import processor_pb2_grpc
import psycopg2
import time
import uuid
import threading
import os

# Unique instance ID for this queue service instance
INSTANCE_ID = str(uuid.uuid4())
SERVICE_NAME = "queue-service"

queue_counter = 0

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
    global queue_counter
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        
        cur.execute("SELECT * FROM leader WHERE service_name = %s FOR UPDATE", (SERVICE_NAME,))
        leader = cur.fetchone()
        
        if leader:
            leader_id, service_name, current_instance, last_heartbeat, is_leader = leader
            
            now = time.time()
            last_heartbeat_timestamp = last_heartbeat.timestamp()
            
            if not is_leader or (now - last_heartbeat_timestamp) > 10:
                # Take over as leader, also recover queue counter from database if needed
                cur.execute(
                    "UPDATE leader SET instance_id = %s, last_heartbeat = CURRENT_TIMESTAMP, is_leader = TRUE WHERE service_name = %s",
                    (INSTANCE_ID, SERVICE_NAME)
                )
                conn.commit()
        else:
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
        
        cur.execute("SELECT * FROM leader WHERE service_name = %s AND instance_id = %s", (SERVICE_NAME, INSTANCE_ID))
        leader = cur.fetchone()
        
        if leader:
            cur.execute(
                "UPDATE leader SET last_heartbeat = CURRENT_TIMESTAMP WHERE service_name = %s AND instance_id = %s",
                (SERVICE_NAME, INSTANCE_ID)
            )
            conn.commit()
            
        cur.close()
        conn.close()
    except Exception as e:
        print(f"Error sending heartbeat: {e}")

def is_leader():
    """Check if this instance is currently the leader"""
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("SELECT is_leader FROM leader WHERE service_name = %s AND instance_id = %s", (SERVICE_NAME, INSTANCE_ID))
        result = cur.fetchone()
        cur.close()
        conn.close()
        return result[0] if result else False
    except Exception as e:
        print(f"Error checking leader status: {e}")
        return False

def leader_election_loop():
    """Loop that runs continuously to maintain leadership status"""
    while True:
        try_become_leader()
        send_heartbeat()
        time.sleep(5)

class QueueService(processor_pb2_grpc.QueueServiceServicer):

    def GetQueueNumber(self, request, context):
        global queue_counter
        
        if not is_leader():
            context.set_code(grpc.StatusCode.UNAVAILABLE)
            context.set_details(f"This instance ({INSTANCE_ID}) is not the leader. Please connect to the leader.")
            return processor_pb2.QueueResponse(queue_number=0)
        
        queue_counter += 1

        return processor_pb2.QueueResponse(
            queue_number=queue_counter
        )

# Start leader election background thread
election_thread = threading.Thread(target=leader_election_loop, daemon=True)
election_thread.start()

server = grpc.server(futures.ThreadPoolExecutor(max_workers=10))

processor_pb2_grpc.add_QueueServiceServicer_to_server(
    QueueService(),
    server
)

server.add_insecure_port('[::]:50051')

print(f"Queue Service Running (Instance: {INSTANCE_ID})...")

server.start()

server.wait_for_termination()
