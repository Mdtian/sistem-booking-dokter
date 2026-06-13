CREATE TABLE doctors (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100),
    specialist VARCHAR(100)
);

INSERT INTO doctors(name,specialist)
VALUES
('dr. Budi','Umum'),
('dr. Ani','Anak'),
('dr. Citra','Penyakit Dalam');

CREATE TABLE bookings (
    id SERIAL PRIMARY KEY,
    patient_name VARCHAR(100),
    doctor_id INTEGER,
    queue_number INTEGER,
    booking_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE leader (
    id SERIAL PRIMARY KEY,
    service_name VARCHAR(100) NOT NULL,
    instance_id VARCHAR(100) NOT NULL,
    last_heartbeat TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    is_leader BOOLEAN DEFAULT FALSE
);

-- Insert initial dummy leader entry
INSERT INTO leader (service_name, instance_id, is_leader)
VALUES ('queue-service', 'instance-1', FALSE);
