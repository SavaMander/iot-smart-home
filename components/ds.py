import threading
import time
import json
from datetime import datetime
from paho.mqtt import client as mqtt_client
from simulators.ds import run_ds_simulator

def ds_callback(is_pressed, code, settings, mqtt_client):
    t = datetime.now()
    payload = {
        "measurement": "DS",
        "simulated": settings.get('simulated'),
        "device": settings.get('device'),
        "name": settings.get('name'),
        "value": is_pressed,
        "timestamp": t.isoformat()
    }
    
    topic = f"sensor/DS"
    try:
        mqtt_client.publish(topic, json.dumps(payload))
        #print(f"[{code}] Published state: {is_pressed} to topic `{topic}`")
    except Exception as e:
        print(f"[{code}] Failed to publish state: {e}")

def run_ds(settings, threads, stop_event, mqtt_client):
    ds_code = settings.get('code', settings.get('name'))
    delay = settings.get('delay', 10) 

    if settings['simulated']:
        ds_thread = threading.Thread(target=run_ds_simulator, 
                                     args=(delay, lambda state: ds_callback(state, ds_code, settings, mqtt_client), stop_event))
        ds_thread.daemon=True
        ds_thread.start()
        threads.append(ds_thread)
    # else: