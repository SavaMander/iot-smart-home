from simulators.pir import run_pir_simulator
import threading
import time
import json
from datetime import datetime
from paho.mqtt import client as mqtt_client

def pir_callback(motion_detected, name, settings, mqtt_client):
    t = datetime.now()
    
    if motion_detected:
        payload = {
            "measurement": "PIR",
            "simulated": settings.get('simulated'),
            "device": settings.get('device'),
            "name": settings.get('name'),
            "value": motion_detected,
            "timestamp": t.isoformat()
        }

        topic = f"sensor/PIR"
        try:
            mqtt_client.publish(topic, json.dumps(payload))
            #print(f"[{name}] Published motion state: {motion_detected} to topic `{topic}`")
        except Exception as e:
            print(f"[{name}] Failed to publish motion state: {e}")
    else:
        print(f"Motion Sensor ({name}): No motion.")


def run_pir(settings, threads, stop_event, mqtt_client):
    if settings['simulated']:
        
        dpir_thread = threading.Thread(target=run_pir_simulator, 
                                       args=(20, lambda motion: pir_callback(motion, settings['name'], settings, mqtt_client), stop_event))
        
        dpir_thread.daemon = True
        
        dpir_thread.start()
        threads.append(dpir_thread)
    # else: