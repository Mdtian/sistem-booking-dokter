# Cara Menjalankan Semua Service

## Arsitektur
1. **PostgreSQL**: Database (docker)
2. **RabbitMQ**: Message Broker (docker)
3. **Queue Service (3 Instances)**: Bully Leader Election + gRPC
4. **Load Balancer**: Mendistribusikan request ke leader instance
5. **Booking Service**: REST API
6. **Notification Service**: Consumer RabbitMQ
7. **Locust**: Load Testing

---

## Langkah 1: Jalankan Database & RabbitMQ
```powershell
docker-compose up -d
```

---

## Langkah 2: Jalankan Queue Service (3 Instances)

Buka 3 terminal berbeda dan jalankan masing-masing:

### Terminal 1: Queue Service 1
```powershell
cd "PROJECT SISTER/queue-service"
$env:PORT="50051"
$env:PEERS="[{""host"":""localhost"",""port"":""50052""},{""host"":""localhost"",""port"":""50053""}]"
python server_bully.py
```

### Terminal 2: Queue Service 2
```powershell
cd "PROJECT SISTER/queue-service"
$env:PORT="50052"
$env:PEERS="[{""host"":""localhost"",""port"":""50051""},{""host"":""localhost"",""port"":""50053""}]"
python server_bully.py
```

### Terminal 3: Queue Service 3
```powershell
cd "PROJECT SISTER/queue-service"
$env:PORT="50053"
$env:PEERS="[{""host"":""localhost"",""port"":""50051""},{""host"":""localhost"",""port"":""50052""}]"
python server_bully.py
```

---

## Langkah 3: Jalankan Load Balancer
```powershell
cd "PROJECT SISTER"
$env:LB_PORT="5001"
python load_balancer.py
```

---

## Langkah 4: Jalankan Booking Service
```powershell
cd "PROJECT SISTER/booking-service"
$env:LB_URL="http://localhost:5001/queue"
python app.py
```

---

## Langkah 5: Jalankan Notification Service
```powershell
cd "PROJECT SISTER/notification-service"
python consumer.py
```

---

## Langkah 6: Jalankan Locust (Opsional)
```powershell
cd "PROJECT SISTER"
locust -H http://127.0.0.1:5000
```
Buka http://localhost:8089 untuk Locust UI

---

## Frontend
Buka `PROJECT SISTER/frontend/index.html` di browser!

---

## Cek Status
- Cek leader queue service: http://localhost:6051/status
- Cek Load Balancer status: http://localhost:5001/services
- Cek Booking Service: http://localhost:5000
