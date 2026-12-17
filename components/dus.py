from simulators.dus import run_dus_simulator
import threading
import time
import json
from datetime import datetime

def dus_callback(distance, settings, mqtt_client):
    t = datetime.now()
    component_name = settings.get('name')
    payload = {
        "measurement": "DUS",
        "simulated": settings['simulated'],
        "device": settings['device'],
        "name": component_name,
        "value": distance,
        "timestamp": t.isoformat()
    }

    topic = f"sensor/DUS"
    try:
        mqtt_client.publish(topic, json.dumps(payload))
        #print(f"[{component_name}] Published distance: {distance} cm to topic `{topic}`")
    except Exception as e:
        print(f"[{component_name}] Failed to publish distance: {e}")

def run_dus(settings, threads, stop_event, mqtt_client):
    component_name = settings.get('name')
    delay = settings.get('delay', 1.0)

    if settings['simulated']:
        dus_thread = threading.Thread(target=run_dus_simulator, 
                                      args=(delay, 
                                            lambda d: dus_callback(d, settings, mqtt_client),
                                            stop_event))
        dus_thread.daemon=True
        dus_thread.start()
        threads.append(dus_thread)
    # else: