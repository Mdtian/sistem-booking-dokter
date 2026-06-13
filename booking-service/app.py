from flask import Flask, jsonify, request
from flask_cors import CORS
import psycopg2
import time
import os

app = Flask(__name__)
CORS(app)

queue = []

def get_db_connection():
    db_host = os.getenv('DB_HOST', 'localhost')
    conn = psycopg2.connect(
        host=db_host,
        database='appointment_db',
        user='postgres',
        password='postgres'
    )
    return conn

@app.route('/')
def home():
    return "Doctor Appointment Booking Service Running"


@app.route('/doctors')
def get_doctors():
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("SELECT id, name, specialist FROM doctors")
        doctors = cur.fetchall()
        result = []
        for doctor in doctors:
            result.append({
                "id": doctor[0],
                "name": doctor[1],
                "specialist": doctor[2]
            })
        cur.close()
        conn.close()
        return jsonify(result)
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/booking', methods=['POST'])
def booking():
    try:
        from client import get_queue_number
        from producer import send_notification

        data = request.get_json()
        patient_name = data["patient_name"]
        doctor_id = data["doctor_id"]

        queue_number = get_queue_number(patient_name)

        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO bookings (patient_name, doctor_id, queue_number) VALUES (%s, %s, %s)",
            (patient_name, doctor_id, queue_number)
        )
        conn.commit()
        cur.close()
        conn.close()

        send_notification(
            f"Booking successful - {patient_name} mendapatkan antrean nomor {queue_number}"
        )

        return jsonify({
            "message": "Booking Successful",
            "queue_number": queue_number
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/queue')
def get_queue():
    return jsonify(queue)


@app.route('/bookings')
def get_bookings():
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute(
            "SELECT id, patient_name, doctor_id, queue_number, booking_date FROM bookings ORDER BY booking_date DESC"
        )
        bookings = cur.fetchall()
        result = []
        for booking in bookings:
            result.append({
                "id": booking[0],
                "patient_name": booking[1],
                "doctor_id": booking[2],
                "queue_number": booking[3],
                "booking_date": booking[4].isoformat() if booking[4] else None
            })
        cur.close()
        conn.close()
        return jsonify(result)
    except Exception as e:
        return jsonify({"error": str(e)}), 500


if __name__ == '__main__':
    # Wait for DB to be ready
    time.sleep(3)
    app.run(host='0.0.0.0', port=5000)
