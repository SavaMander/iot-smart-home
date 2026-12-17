import threading
import time
import json
import random
from paho.mqtt import client as mqtt_client
import socketio
import os

from components.dht import run_dht
from components.dus import run_dus
from components.pir import run_pir
from components.dms import run_dms
from components.buzzer import run_buzzer
from components.dl import run_dlight
from components.ds import run_ds
from components.gyro import run_gyro
from components.lcd import run_lcd
from components.b4sd import run_b4sd
from components.bir import run_bir
from components.brgb import run_brgb

mqtt_client = mqtt_client.Client(mqtt_client.CallbackAPIVersion.VERSION1)
socketio_client = socketio.Client()

def clear_menu():
    os.system('cls' if os.name == 'nt' else 'clear')
    print("1. Door Membrane Switch")
    print("2. Garage LCD")
    print("3. B4SD")
    print("4. BIR for Bedroom RGB")
    print("5. Exit")

def menu(settings, stop_event, actuators):
    while True:
        os.system('cls' if os.name == 'nt' else 'clear')
        print("1. Door Membrane Switch")
        print("2. Garage LCD")
        print("3. B4SD")
        print("4. BIR for Bedroom RGB")
        print("5. Exit")

        try:
            user_input = input("Enter command (1-5): ").strip()
            if not user_input:
                continue
            command = int(user_input)
            if command == 1:
                run_dms(settings, threads, stop_event) 
                print("DMS input is now active. You can enter a pin or press Enter to return to the menu.")
                clear_menu()
            elif command == 2:
                if 'GLCD' in actuators:
                    actuators['GLCD'].display_message()
                else:
                    print("GLCD component is not active.")
                clear_menu()
            elif command == 3:
                if 'B4SD' in actuators:
                    actuators['B4SD'].display_message()
                else:
                    print("B4SD component is not active.")
                clear_menu()
            elif command == 4:
                run_bir(settings, None, stop_event) 
                clear_menu()
            else:
                print("Invalid command. Please enter a number from 1 to 5.")
                time.sleep(1)
        except ValueError:
            print("Invalid input. Please enter a number.")
            time.sleep(1)
        except Exception as e:
            print(f"An unexpected error occurred: {e}")
            time.sleep(2)

@socketio_client.on('connect')
def on_ws_connect():
    print("Povezan na WebSocket server.")

@socketio_client.on('disconnect')
def on_ws_disconnect():
    print("Diskonektovan sa WebSocket servera.")

@socketio_client.on('actuate_command')
def on_actuate_command(data):
    device_code = data.get('device')
    command = data.get('command')
    
    if device_code == 'DL1' and 'Door Light' in actuators:
        if command == 'turn_on':
            actuators['Door Light'].turn_on()
            off_timer = threading.Timer(10.0, lambda: actuators['Door Light'].turn_off())
            off_timer.start()
        elif command == 'turn_off':
            actuators['Door Light'].turn_off()
    
    if device_code == 'Buzzer':
        if command == 'buzz':
            actuators['Door Buzzer'].turn_on()
            actuators['Bedroom Buzzer'].turn_on()
        elif command == 'stop':
            actuators['Door Buzzer'].turn_off()
            actuators['Bedroom Buzzer'].turn_off()

    if device_code == 'BB':
        if command == 'buzz':
            actuators['Bedroom Buzzer'].alarm = True
            actuators['Bedroom Buzzer'].turn_on()
            actuators['B4SD'].start_blinking()
        elif command == 'stop':
            actuators['Bedroom Buzzer'].alarm = False
            actuators['Bedroom Buzzer'].turn_off()
            actuators['B4SD'].stop_blinking()

def run_websocket_client(stop_event):
    while not stop_event.is_set():
        try:
            socketio_client.connect('http://localhost:5000')
            socketio_client.wait()
        except Exception as e:
            time.sleep(5)    

def on_connect(client, userdata, flags, rc):
    if rc == 0:
        print("Connected to MQTT Broker!")
    else:
        print(f"Failed to connect, return code {rc}\n")

def load_settings(file_path='settings.json'):
    """Loads settings from a JSON file."""
    try:
        with open(file_path, 'r') as f:
            return json.load(f)
    except FileNotFoundError:
        print(f"Error: settings file '{file_path}' not found.")
        return {}
    except json.JSONDecodeError:
        print(f"Error: Could not decode JSON from '{file_path}'. Check file format.")
        return {}

if __name__ == "__main__":
    all_settings = load_settings()
    if not all_settings:
        print("No settings loaded. Exiting.")
        exit()

    threads = []
    stop_event = threading.Event()
    actuators = {}

    print("Starting smart home system components...")

    mqtt_client.on_connect = on_connect

    try:
        mqtt_client.connect("localhost", 1883)
        mqtt_client.loop_start()
        websocket_thread = threading.Thread(target=run_websocket_client, args=(stop_event,))
        websocket_thread.daemon = True
        websocket_thread.start()
        threads.append(websocket_thread)

        for component_code, settings in all_settings.items():
            if component_code == 'GLCD':
                lcd_instance = run_lcd(settings, threads, stop_event)
                actuators['GLCD'] = lcd_instance
                print(f"LCD component {component_code} started.")

        for component_code, settings in all_settings.items():
            try:
                if component_code.startswith('RDHT'):
                    run_dht(settings, threads, stop_event, mqtt_client, None)
                elif component_code.startswith('GDHT'):
                    run_dht(settings, threads, stop_event, mqtt_client, actuators['GLCD'])
                elif component_code.startswith('DUS'):
                    run_dus(settings, threads, stop_event, mqtt_client)
                elif component_code.startswith('DPIR') or component_code.startswith('RPIR'):
                    run_pir(settings, threads, stop_event, mqtt_client)
                elif component_code.endswith('BB') or component_code.endswith('DB'):
                    buzzer_instance = run_buzzer(settings, threads, stop_event)
                    actuators[settings['name']] = buzzer_instance
                elif component_code == 'DL':
                    dlight_instance = run_dlight(settings, threads, stop_event)
                    actuators[settings['name']] = dlight_instance
                elif component_code.startswith('DS'):
                    run_ds(settings, threads, stop_event, mqtt_client)
                elif component_code == 'GSG':
                    run_gyro(settings, threads, stop_event, mqtt_client)
                elif component_code == 'B4SD':
                    b4sd_instance = run_b4sd(settings, threads, stop_event)
                    actuators[settings['name']] = b4sd_instance
                elif component_code == 'BRGB':
                    brgb_instance = run_brgb(settings, threads, stop_event, mqtt_client)
                    actuators[settings['name']] = brgb_instance
                else:
                    print(f"WARNING: Unknown component code '{component_code}' in settings. Skipping.")
            except Exception as e:
                print(f"ERROR: Failed to start component {component_code}: {e}")

        print("\nAll components initialized. Running main loop. Press Ctrl+C to stop.")
        menu(settings,stop_event,actuators)
        while True:
            time.sleep(1)

    except KeyboardInterrupt:
        print("\nStopping all components...")
        stop_event.set()
        
        mqtt_client.loop_stop()
        mqtt_client.disconnect()
        
        for t in threads:
            t.join()
            
        print("All components stopped. Exiting.")
    except Exception as e:
        print(f"An unexpected error occurred in the main loop: {e}")
        stop_event.set()