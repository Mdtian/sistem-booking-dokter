import grpc
import processor_pb2
import processor_pb2_grpc
import requests
import os

def get_queue_number(patient_name):
    # First try Load Balancer
    lb_url = os.getenv("LB_URL", "http://localhost:5001/queue")
    try:
        response = requests.get(lb_url, timeout=3)
        if response.status_code == 200:
            data = response.json()
            return data["queue_number"]
    except Exception as e:
        print(f"Load balancer failed: {e}")
    
    # Fallback to direct gRPC call to first queue service
    channel = grpc.insecure_channel('localhost:50051')
    stub = processor_pb2_grpc.QueueServiceStub(channel)
    response = stub.GetQueueNumber(
        processor_pb2.QueueRequest(
            patient_name=patient_name
        )
    )
    return response.queue_number
