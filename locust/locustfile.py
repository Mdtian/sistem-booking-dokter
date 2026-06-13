from locust import HttpUser, task, between
import random

class BookingUser(HttpUser):
    wait_time = between(1, 3)

    doctors = []

    def on_start(self):
        response = self.client.get("/doctors")
        self.doctors = response.json()

    @task(3)
    def get_doctors(self):
        self.client.get("/doctors")

    @task(1)
    def get_bookings(self):
        self.client.get("/bookings")

    @task(5)
    def create_booking(self):
        if not self.doctors:
            return
        
        patient_names = [
            "Budi Santoso", 
            "Siti Nurhaliza", 
            "Agus Salim", 
            "Rina Putri", 
            "Hasan Basri",
            "Maria Magdalena",
            "Joko putra",
            "Aisyah Putra",
            "Dedi Supriatna",
            "Yulianti Siregar"
        ]
        
        doctor = random.choice(self.doctors)
        
        self.client.post("/booking", json={
            "patient_name": random.choice(patient_names),
            "doctor_id": doctor["id"]
        })
