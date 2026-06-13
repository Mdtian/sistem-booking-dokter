import time
import uuid
import requests
from threading import Thread
import os
import json

class BullyElection:
    def __init__(self, host, port, peers):
        self.instance_id = str(uuid.uuid4())
        self.host = host
        self.port = port
        self.peers = peers  # list of {"host": "...", "port": int}
        self.is_leader = False
        self.leader = None
        self.election_in_progress = False
        self.last_heartbeat = time.time()
        self.start_time = time.time()

    def get_peer_id(self, peer):
        return f"{peer['host']}:{peer['port']}"

    def get_my_id(self):
        return f"{self.host}:{self.port}"

    def send_election_message(self, peer):
        try:
            response = requests.post(
                f"http://{peer['host']}:{peer['port']}/election",
                json={"from": self.get_my_id()},
                timeout=2
            )
            if response.status_code == 200:
                return True
        except Exception as e:
            print(f"Peer {self.get_peer_id(peer)} is down: {e}")
        return False

    def send_leader_message(self, peer):
        try:
            requests.post(
                f"http://{peer['host']}:{peer['port']}/leader",
                json={"leader": self.get_my_id()},
                timeout=2
            )
        except Exception as e:
            print(f"Failed to send leader message to {self.get_peer_id(peer)}: {e}")

    def start_election(self):
        if self.election_in_progress:
            return
        
        self.election_in_progress = True
        print(f"Starting election from {self.get_my_id()}")
        
        higher_peers = [p for p in self.peers 
                      if int(p["port"]) > int(self.port)]
        
        responses = []
        for peer in higher_peers:
            if self.send_election_message(peer):
                responses.append(peer)
        
        if not responses:
            print(f"{self.get_my_id()} becomes leader!")
            self.is_leader = True
            self.leader = self.get_my_id()
            for peer in self.peers:
                self.send_leader_message(peer)
        
        self.election_in_progress = False

    def handle_election_message(self, sender_id):
        sender_port = int(sender_id.split(':')[1])
        my_port = int(self.port)
        
        if sender_port < my_port:
            print(f"I'm higher than {sender_id}, will start my own election")
            Thread(target=self.start_election).start()
            return True
        
        return False

    def handle_leader_message(self, leader_id):
        print(f"New leader is {leader_id}")
        self.is_leader = (leader_id == self.get_my_id())
        self.leader = leader_id
        self.last_heartbeat = time.time()

    def heartbeat_loop(self):
        while True:
            time.sleep(3)
            if self.leader and self.leader != self.get_my_id():
                try:
                    leader_host, leader_port = self.leader.split(':')
                    response = requests.get(
                        f"http://{leader_host}:{leader_port}/is_alive",
                        timeout=2
                    )
                    if response.status_code == 200:
                        self.last_heartbeat = time.time()
                        continue
                except:
                    pass
                
                print(f"Leader {self.leader} is down!")
                self.leader = None
                self.start_election()

    def run(self):
        Thread(target=self.heartbeat_loop, daemon=True).start()
        # Start election on startup
        time.sleep(1)
        self.start_election()
