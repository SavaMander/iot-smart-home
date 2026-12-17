import threading
import time
import json
from datetime import datetime
from paho.mqtt import client as mqtt_client
from simulators.gyro import run_gyro_simulator

def gyro_callback(gx, gy, gz, code, settings, mqtt_client):
    t = datetime.now()
    movement_threshold = settings.get('movement_threshold', 1.0)
    total_movement = abs(gx) + abs(gy) + abs(gz)

    if total_movement > movement_threshold:
        payload = {
            "measurement": "GYRO",
            "simulated": settings.get('simulated', False),
            "device": settings.get('device', 'UNKNOWN_DEVICE'),
            "name": settings.get('name', 'UNKNOWN_NAME'),
            "value": f"{gx},{gy},{gz}",
            "timestamp": t.isoformat()
        }
        
        topic = f"sensor/GYRO"
        try:
            mqtt_client.publish(topic, json.dumps(payload))
            #print(f"[{code}] Published movement data to topic `{topic}`")
        except Exception as e:
            print(f"[{code}] Failed to publish gyro data: {e}")


def run_gyro(settings, threads, stop_event, mqtt_client):
    gyro_code = settings.get('code', settings.get('name'))
    delay = settings.get('delay', 10) 

    if settings['simulated']:
        gyro_thread = threading.Thread(target=run_gyro_simulator, args=(delay, lambda gx, gy, gz: gyro_callback(gx, gy, gz, gyro_code, settings, mqtt_client), stop_event))
        gyro_thread.daemon=True
        gyro_thread.start()
        threads.append(gyro_thread)
    # else: