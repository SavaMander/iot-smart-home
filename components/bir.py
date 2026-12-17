import threading
import time
import json
from datetime import datetime
from paho.mqtt import client as mqtt_client
from simulators.bir import run_bir_simulator

commands = {
    '0': 'WHITE',
    '1': 'RED',
    '2': 'GREEN',
    '3': 'BLUE',
    '4': 'YELLOW',
    '5': 'CYAN',
    '6': 'MAGENTA',
    '7': 'ORANGE',
    '8': 'PURPLE',
    '9': 'PINK'
}

def bir_callback(command, code, settings):
    if command in commands:
        color_name = commands[command]
        print(f"BIR {code} received command '{command}', RGB: {color_name}")
        
def console_input_thread_for_bir(bir_code, callback, stop_event, settings):
    print(f"\n--- BIR Console Input for {bir_code} ---")
    print("Enter remote commands (1-9).")
    print("Type 'stop' to stop this specific input thread.")

    while not stop_event.is_set():
        try:
            user_input = input(f"BIR ({bir_code}) Input: ").strip()
            if user_input.lower() == '' or not user_input.isdigit():
                print(f"Stopping BIR console input for {bir_code}.")
                break
            if user_input:
                callback(user_input, bir_code, settings)
        except EOFError:
            print(f"\nEOF detected. Stopping BIR console input for {bir_code}.")
            break
        except Exception as e:
            print(f"Error reading BIR console input for {bir_code}: {e}")
            break
    print(f"BIR console input thread for {bir_code} terminated.")


def run_bir(settings, threads, stop_event):
    bir_code = settings.get('code', settings.get('name', 'UNKNOWN_BIR'))

    if settings['simulated']:
        console_input_thread_for_bir(bir_code,bir_callback,stop_event,settings)

    # else: