import psycopg2
import os

def test():
    try:
        print("Connecting to DB...")
        db_host = os.getenv('DB_HOST', 'localhost')
        conn = psycopg2.connect(
            host=db_host,
            database='appointment_db',
            user='postgres',
            password='postgres'
        )
        print("Connected!")
        cur = conn.cursor()
        print("Executing query...")
        cur.execute("SELECT id, name, specialist FROM doctors")
        doctors = cur.fetchall()
        print(f"Doctors found: {doctors}")
        cur.close()
        conn.close()
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test()
