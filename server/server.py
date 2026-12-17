import time
import json
import threading
from flask import Flask, jsonify, request
from paho.mqtt import client as mqtt_client
from influxdb_client import InfluxDBClient, Point, WritePrecision
from influxdb_client.client.write_api import SYNCHRONOUS
from datetime import datetime, timedelta, timezone
from flask_socketio import SocketIO
from flask_cors import CORS

# InfluxDB Configuration
INFLUXDB_URL = "http://localhost:8086"
INFLUXDB_TOKEN = "Lci10jiunoabLLS3RTGOezbTzypG2fxCHgyaqgzuWUTTtlx55nX7eEIxiQJciiMYB2d-UQyiMcYx2y6r0vzdrw=="
INFLUXDB_ORG = "IOTProjekat"
INFLUXDB_BUCKET = "iot"

# MQTT Configuration
MQTT_BROKER_HOST = "localhost"
MQTT_BROKER_PORT = 1883
CLIENT_ID = f"flask-mqtt-{threading.get_ident()}"
DHT_TOPIC = "sensor/DHT/#"
GYRO_TOPIC = "sensor/GYRO/#"
PIR_TOPIC = "sensor/PIR/#"
DUS_TOPIC = "sensor/DUS/#"
DS_TOPIC = "sensor/DS/#"
DEFAULT_TOPIC = "sensor/#"

app = Flask(__name__)

influxdb_client = None
write_api = None
socketio = SocketIO(app, cors_allowed_origins="*", async_mode='threading')
CORS(app, resources={r"/*": {"origins": "*"}})

@socketio.on('connect')
def handle_connect():
    print(f"Klijent se povezao!")
    socketio.emit('person_count_updated', {'count': DoorwayState.person_count}, room=request.sid)
    global main_alarm_on
    socketio.emit('alarm_command', {'state': 'on' if main_alarm_on else 'off'}, room=request.sid)

alarm_time = None
alarm_thread = None
alarm_active = False
security_system_active = False

def run_alarm_check():
    global alarm_time, alarm_active
    while True:
        if alarm_time and not alarm_active:
            now = datetime.now()
            if now.hour == alarm_time.hour and now.minute == alarm_time.minute:
                print("Vreme je! Aktiviranje budilnika!")
                alarm_active = True
                socketio.emit('actuate_command', {'device': 'BB', 'command': 'buzz'})
        time.sleep(5)

alarm_lock = threading.Lock()
alarm_state = {
    'Door Sensor': {'is_open': False, 'open_since': None, 'alarm_on': False},
    'Door Sensor 2': {'is_open': False, 'open_since': None, 'alarm_on': False}
}
main_alarm_on = False
main_alarm_lock = threading.Lock()


class DoorwayState:
    person_count = 0
    count_lock = threading.Lock()

    def __init__(self):
        self.last_pir_trigger = None
        self.recent_dus_readings = []

    def pir_triggered(self):
        self.last_pir_trigger = datetime.now()
        self.recent_dus_readings = []

    def add_dus_reading(self, distance):
        if self.last_pir_trigger and (datetime.now() - self.last_pir_trigger) < timedelta(seconds=5):
            self.recent_dus_readings.append(distance)
            self.determine_direction()

    def determine_direction(self):
        if len(self.recent_dus_readings) > 2:
            direction_found = False
            start_dist = self.recent_dus_readings[0]
            end_dist = self.recent_dus_readings[-1]
            threshold = 20
            if end_dist < start_dist - threshold:
                with DoorwayState.count_lock:
                    DoorwayState.person_count += 1
                    print(f"Person entered. Total count: {DoorwayState.person_count}")
                direction_found = True
            elif end_dist > start_dist + threshold:
                with DoorwayState.count_lock:
                    if DoorwayState.person_count > 0:
                        DoorwayState.person_count -= 1
                    print(f"Person exited. Total count: {DoorwayState.person_count}")
                direction_found = True
            
            if direction_found:
                socketio.emit('person_count_updated', {'count': DoorwayState.person_count})
                self.last_pir_trigger = None
                self.recent_dus_readings = []

doorway1_state = DoorwayState()
doorway2_state = DoorwayState()

try:
    influxdb_client = InfluxDBClient(url=INFLUXDB_URL, token=INFLUXDB_TOKEN, org=INFLUXDB_ORG)
    write_api = influxdb_client.write_api(write_options=SYNCHRONOUS)
    print("Connected to InfluxDB successfully.")
except Exception as e:
    print(f"Error connecting to InfluxDB: {e}")

def write_to_influxdb(data):
    if not write_api:
        return
    measurement = data.get('measurement')
    device_name = data.get('name')
    device_id = data.get('device')
    timestamp_str = data.get('timestamp')
    simulated = data.get('simulated')
    value = data.get('value')
    if not all([measurement, device_name, timestamp_str]):
        return
    if isinstance(value, bool):
        value = 1 if value else 0
    try:
        point = Point(measurement) \
        .tag("device", device_id) \
        .tag("name", device_name) \
        .tag("simulated",simulated) \
        .field("value", value) \
        .time(datetime.fromisoformat(timestamp_str+'+02:00'), WritePrecision.MS)
        try:
            write_api.write(bucket=INFLUXDB_BUCKET, record=point)
        except Exception as write_error:
            print(f"[{datetime.now()}] Error writing data to InfluxDB: {write_error}")
    except Exception as e:
        print(f"[{datetime.now()}] Error creating InfluxDB point: {e}")

def alarm_to_influxdb(alarm_state):
    if not write_api:
        return
    
    value = 1 if alarm_state else 0
    try:
        point = Point("ALARM") \
            .field("value", value) \
            .time(datetime.now(timezone.utc), WritePrecision.MS)
        write_api.write(bucket=INFLUXDB_BUCKET, record=point)
    except Exception as e:
        print(f"Greška prilikom upisa stanja alarma u InfluxDB: {e}")

def on_dht_message(client, userdata, msg):
    try:
        payload = json.loads(msg.payload.decode('utf-8'))
        if isinstance(payload, list) and payload: payload = payload[0]
        elif not isinstance(payload, dict): return
        combined_value = payload.get('value')
        if not combined_value: return
        temp_str, hum_str = combined_value.split(',')
        temperature = float(temp_str.strip())
        humidity = float(hum_str.strip())
        timestamp = datetime.fromisoformat(payload.get('timestamp')+"+02:00")
        point = Point("DHT") \
            .tag("device", payload.get('device')) \
            .tag("name", payload.get('name')) \
            .tag("simulated",payload.get('simulated')) \
            .field("temperature", temperature) \
            .field("humidity", humidity) \
            .time(timestamp, WritePrecision.MS)
        write_api.write(bucket=INFLUXDB_BUCKET, record=point)
    except Exception as e: print(f"Error processing DHT message: {e}")

def on_gyro_message(client, userdata, msg):
    global main_alarm_on, main_alarm_lock, alarm_source, security_system_active
    try:
        payload = json.loads(msg.payload.decode('utf-8'))
        if isinstance(payload, list) and payload: payload = payload[0]
        elif not isinstance(payload, dict): return
        combined_value = payload.get('value')
        if not combined_value: return
        timestamp = datetime.fromisoformat(payload.get('timestamp')+"+02:00")
        x_str, y_str, z_str = combined_value.split(',')
        x, y, z = float(x_str.strip()), float(y_str.strip()), float(z_str.strip())
        
        GYRO_THRESHOLD = 0.5 
        
        if abs(x) > GYRO_THRESHOLD or abs(y) > GYRO_THRESHOLD or abs(z) > GYRO_THRESHOLD and security_system_active:
            with main_alarm_lock:
                if not main_alarm_on:
                    main_alarm_on = True
                    print(f"!!! ALARM !!! Pomeranje detektovano na GYRO senzoru.")
                    socketio.emit('alarm_command', {'state': 'on'})
                    command_payload = {'device': 'Buzzer', 'command': 'buzz'}
                    socketio.emit('actuate_command', command_payload)
                    alarm_to_influxdb(True)
        
        point = Point("GYRO") \
            .tag("device", payload.get('device')) \
            .tag("name", payload.get('name')) \
            .tag("simulated",payload.get('simulated')) \
            .field("x", x) \
            .field("y", y) \
            .field("z",z) \
            .time(timestamp, WritePrecision.MS)
        write_api.write(bucket=INFLUXDB_BUCKET, record=point)
    except Exception as e: print(f"Error processing GYRO message: {e}")

def on_pir_message(client, userdata, msg):
    global main_alarm_on, main_alarm_lock, alarm_source, security_system_active
    try:
        payload = json.loads(msg.payload.decode('utf-8'))
        if isinstance(payload, list) and payload:
            for item in payload: write_to_influxdb(item)
        else: write_to_influxdb(payload)
        
        data_for_logic = payload[0] if isinstance(payload, list) else payload
        sensor_name = data_for_logic.get('name')
        motion_detected = data_for_logic.get('value')

        room_pirs = ['Room PIR 1', 'Room PIR 2', 'Room PIR 3', 'Room PIR 4']

        if sensor_name in room_pirs and motion_detected and DoorwayState.person_count == 0 and security_system_active:
            with main_alarm_lock:
                if not main_alarm_on:
                    main_alarm_on = True
                    alarm_source = "PIR"
                    print(f"Globalni alarm aktiviran od strane RPIR senzora.")
                    socketio.emit('alarm_command', {'state': 'on'})
                    command_payload = {'device': 'Buzzer', 'command': 'buzz'}
                    socketio.emit('actuate_command', command_payload)
                    alarm_to_influxdb(True)

        if sensor_name == 'Door Motion Sensor' and motion_detected:
            doorway1_state.pir_triggered()
            command_payload = {'device': 'DL1', 'command': 'turn_on'}
            socketio.emit('actuate_command', command_payload)
        elif sensor_name == 'Door Motion Sensor 2':
            doorway2_state.pir_triggered()

    except Exception as e: print(f"Greška u on_pir_message: {e}")

def on_dus_message(client, userdata, msg):
    payload = json.loads(msg.payload.decode('utf-8'))
    if isinstance(payload, list): payload = payload[0]
    sensor_name = payload.get('name')
    distance = payload.get('value')
    if sensor_name == 'Door Ultrasonic Sensor':
        doorway1_state.add_dus_reading(distance)
    elif sensor_name == 'Door Ultrasonic Sensor 2':
        doorway2_state.add_dus_reading(distance)
    write_to_influxdb(payload)

def on_ds_message(client, userdata, msg):
    global alarm_state, main_alarm_on, main_alarm_lock, security_system_active
    try:
        payload = json.loads(msg.payload.decode('utf-8'))
        if isinstance(payload, list): payload = payload[0]
        
        sensor_name = payload.get('name')
        is_open = payload.get('value')
        
        if not isinstance(is_open, bool):
            write_to_influxdb(payload)
            return

        with alarm_lock:
            if sensor_name in alarm_state:
                state = alarm_state[sensor_name]

                if is_open:
                    if not state['is_open']:
                        state['is_open'] = True
                        state['open_since'] = datetime.now()
                    
                    time_since_open = (datetime.now() - state['open_since']).total_seconds()
                    
                    if time_since_open >= 5 and security_system_active:
                        with main_alarm_lock:
                            if not main_alarm_on:
                                main_alarm_on = True
                                print(f"!!! ALARM !!! Vrata {sensor_name} su otvorena duže od 5 sekundi.")
                                socketio.emit('alarm_command', {'state': 'on'})
                                command_payload = {'device': 'Buzzer', 'command': 'buzz'}
                                socketio.emit('actuate_command', command_payload)
                                alarm_to_influxdb(True)
                else:
                    state['is_open'] = False
                    state['open_since'] = None
        
        write_to_influxdb(payload)

    except Exception as e:
        print(f"Greška prilikom obrade DS poruke: {e}")

    except Exception as e:
        print(f"Greška prilikom obrade DS poruke: {e}")

def on_message(client, userdata, msg):
    try:
        payload = json.loads(msg.payload.decode('utf-8'))
        if isinstance(payload, list) and payload:
            for item in payload: write_to_influxdb(item)
        else: write_to_influxdb(payload)
    except json.JSONDecodeError:
        print(f"Invalid JSON received on unhandled topic {msg.topic}")
    except Exception as e:
        print(f"Error processing unhandled message: {e}")

ALARM_PIN = "1234"

@app.route("/alarm/off", methods=['POST'])
def turn_off_alarm():
    global main_alarm_on, main_alarm_lock, security_system_active
    try:
        data = request.get_json()
        pin = data.get('pin')

        if not pin or pin != ALARM_PIN:
            return jsonify({"status": "error", "message": "Netačan PIN kod."}), 401

    except Exception as e:
        print(f"Greška prilikom obrade PIN koda: {e}")
        return jsonify({"status": "error", "message": "Neispravan format zahteva."}), 400

    with main_alarm_lock:
        if main_alarm_on or security_system_active:
            main_alarm_on = False
            security_system_active = False
            print("Globalni alarm i sigurnosni sistem su isključeni putem API poziva.")
            socketio.emit('alarm_command', {'state': 'off'})
            command_payload = {'device': 'Buzzer', 'command': 'stop'}
            socketio.emit('actuate_command', command_payload)
            alarm_to_influxdb(False)
            return jsonify({"status": "success", "message": "Alarm i sistem deaktivirani."}), 200
        else:
            return jsonify({"status": "no_change", "message": "Alarm je već isključen i sistem je neaktivan."}), 200

security_system_active = False

ALARM_PIN = "1234"

def activate_system_after_delay():
    global security_system_active
    print("Sistem ce se aktivirati za 10 sekundi...")
    time.sleep(10)
    with main_alarm_lock:
        security_system_active = True
        print("Sistem je AKTIVAN.")
    socketio.emit('alarm_system_state', {'state': 'armed'})

security_system_active = False

def activate_system_after_delay():
    global security_system_active
    print("Sistem će se aktivirati za 10 sekundi...")
    time.sleep(10)
    with main_alarm_lock:
        security_system_active = True
        print("Sistem je AKTIVAN.")
    socketio.emit('alarm_system_state', {'state': 'armed'})

@app.route("/alarm/control", methods=['POST'])
def control_alarm_system():
    global main_alarm_on, main_alarm_lock, security_system_active

    try:
        data = request.get_json()
        pin = data.get('pin')
    except Exception as e:
        print(f"Greška prilikom obrade zahteva: {e}")
        return jsonify({"status": "error", "message": "Neispravan format zahteva."}), 400

    if not pin or pin != ALARM_PIN:
        return jsonify({"status": "error", "message": "Netačan PIN kod."}), 401

    with main_alarm_lock:
        if main_alarm_on:
            main_alarm_on = False
            security_system_active = False
            print("Globalni alarm i sigurnosni sistem su deaktivirani.")
            socketio.emit('alarm_command', {'state': 'off'})
            command_payload = {'device': 'Buzzer', 'command': 'stop'}
            socketio.emit('actuate_command', command_payload)
            alarm_to_influxdb(False)
            return jsonify({"status": "success", "message": "Alarm and system are deactivated."}), 200
        
        elif not security_system_active:
            arm_thread = threading.Thread(target=activate_system_after_delay)
            arm_thread.daemon = True
            arm_thread.start()
            return jsonify({"status": "success", "message": "Alarm will be activated after 10 sec."}), 202
        
        elif security_system_active:
            security_system_active = False
            print("Sigurnosni sistem je deaktiviran.")
            socketio.emit('alarm_system_state', {'state': 'disarmed'})
            return jsonify({"status": "success", "message": "System is deactivated."}), 200

def on_connect(client, userdata, flags, rc):
    if rc == 0:
        print("Connected to MQTT Broker!")
        client.message_callback_add(DHT_TOPIC, on_dht_message)
        client.message_callback_add(GYRO_TOPIC, on_gyro_message)
        client.message_callback_add(PIR_TOPIC, on_pir_message)
        client.message_callback_add(DUS_TOPIC, on_dus_message)
        client.message_callback_add(DS_TOPIC, on_ds_message)
        client.subscribe(DEFAULT_TOPIC)
        print("Subscribed to all sensor topics.")
    else:
        print(f"Failed to connect, return code {rc}")

mqtt_client_instance = mqtt_client.Client(client_id=CLIENT_ID, clean_session=False)
mqtt_client_instance.on_connect = on_connect
mqtt_client_instance.on_message = on_message

def start_mqtt_loop():
    try:
        mqtt_client_instance.connect(MQTT_BROKER_HOST, MQTT_BROKER_PORT)
        mqtt_client_instance.loop_forever()
    except Exception as e:
        print(f"MQTT connection loop failed: {e}")

@app.route("/")
def hello_world():
    return jsonify({"message": "Hello from the Flask MQTT/InfluxDB Server!"})

@app.route('/set_alarm', methods=['POST'])
def set_alarm():
    global alarm_time, alarm_thread, alarm_active
    data = request.json
    received_time_str = data.get('time')

    if received_time_str:
        try:
            parsed_time = datetime.strptime(received_time_str, '%H:%M').time()
            alarm_time = datetime.now().replace(hour=parsed_time.hour, minute=parsed_time.minute, second=0, microsecond=0)
            
            if alarm_time < datetime.now():
                alarm_time += timedelta(days=1)
            
            print(f"Budilnik podešen za: {alarm_time}")
            alarm_active = False

            if alarm_thread is None or not alarm_thread.is_alive():
                alarm_thread = threading.Thread(target=run_alarm_check)
                alarm_thread.daemon = True
                alarm_thread.start()

            return jsonify({"status": "success", "message": "Alarm set", "time": alarm_time.isoformat()}), 200
        except ValueError:
            return jsonify({"status": "error", "message": "Invalid time format"}), 400

    return jsonify({"status": "error", "message": "No time provided"}), 400

def activate_system_after_delay():
    global security_system_active
    print("Sistem ce se aktivirati za 10 sekundi...")
    time.sleep(10)
    with main_alarm_lock:
        security_system_active = True
        print("Sistem je AKTIVAN.")
    socketio.emit('alarm_system_state', {'state': 'armed'})

@app.route('/stop_bb_alarm', methods=['POST'])
def stop_bb_alarm():
    global alarm_active, alarm_time
    if alarm_active:
        print("Budilnik je isključen!")
        alarm_active = False
        alarm_time = None
        socketio.emit('actuate_command', {'device': 'BB', 'command': 'stop'})
        return jsonify({"status": "success", "message": "Budilnik isključen."}), 200
    else:
        return jsonify({"status": "no_change", "message": "Budilnik nije aktivan."}), 200

if __name__ == "__main__":
    mqtt_thread = threading.Thread(target=start_mqtt_loop, daemon=True)
    mqtt_thread.start()
    socketio.run(app, debug=True, use_reloader=False, host="0.0.0.0", port=5000)
