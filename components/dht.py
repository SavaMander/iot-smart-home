# components/dht.py
from simulators.dht import run_dht_simulator
import threading
import json
from datetime import datetime

class DHTBatchHandler:
    def __init__(self, mqtt_client, settings, stop_event, lcd_instance):
        self.mqtt_client = mqtt_client
        self.settings = settings
        self.stop_event = stop_event
        self.name = settings.get('name', 'UnknownDHT')
        self.lcd = lcd_instance
        self.data_queue = []
        self.batch_lock = threading.Lock()
        self.publish_event = threading.Event()
        self.data_counter = 0
        self.publish_data_limit = 5

    def _callback(self, humidity, temperature):
        message = f"Humidity: {humidity:.1f}%\nTemp: {temperature:.1f}C"
        if self.lcd:
            self.lcd.set_message(message)

        payload = {
            "measurement": "DHT",
            "simulated": self.settings.get('simulated'),
            "device": self.settings.get('device'),
            "name": self.name,
            "value": f"{humidity},{temperature}",
            "timestamp": datetime.now().isoformat()
        }

        with self.batch_lock:
            self.data_queue.append(payload)
            self.data_counter += 1
        
        if self.data_counter >= self.publish_data_limit:
            #print(f"[{self.name}] Triggering MQTT publish event!")
            self.publish_event.set()

    def _publisher_loop(self):
        """
        Nit koja čeka signal i šalje prikupljene podatke.
        """
        topic = "sensor/DHT"
        
        while not self.stop_event.is_set():
            self.publish_event.wait()
            if self.stop_event.is_set(): break

            batch_to_publish = []
            with self.batch_lock:
                batch_to_publish = self.data_queue.copy()
                self.data_queue.clear()
                self.data_counter = 0
            
            if batch_to_publish:
                try:
                    message_json = json.dumps(batch_to_publish)
                    result = self.mqtt_client.publish(topic, message_json)
                except Exception as e:
                    print(f"[{self.name}] An error occurred while publishing: {e}")

            self.publish_event.clear()

    def start(self, threads):
        publisher_thread = threading.Thread(target=self._publisher_loop)
        publisher_thread.daemon = True
        publisher_thread.start()
        threads.append(publisher_thread)
        
        dht_thread = threading.Thread(target=run_dht_simulator, 
                                      args=(self.settings.get('delay', 2), 
                                            self._callback,
                                            self.stop_event))
        dht_thread.daemon = True
        dht_thread.start()
        threads.append(dht_thread)


def run_dht(settings, threads, stop_event, mqtt_client, lcd_instance):
    if settings.get('simulated'):
        handler = DHTBatchHandler(mqtt_client, settings, stop_event, lcd_instance)
        handler.start(threads)