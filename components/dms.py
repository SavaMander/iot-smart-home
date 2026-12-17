import threading
import time
from simulators.dms import run_dms_simulator
import requests
import json

def console_input_thread_for_dms(settings, stop_event):
    sensor_code = settings['device']
    print(f"\n--- DMS Console Input ---")
    print("Enter 4 digits")
    while not stop_event.is_set():
        try:
            user_input = input(f"DMS ({sensor_code}) Input: ").strip()
            if user_input.lower() == '':
                print(f"Stopping DMS console input for {sensor_code}.")
                break
            if user_input:
                if len(user_input) == 4 and user_input.isdigit():
                    payload = {
                        'pin': user_input
                    }
                    try:
                        response = requests.post(url = 'http://127.0.0.1:5000/alarm/control', json=payload)                     
                        response.raise_for_status() 
                        server_response = response.json()
                    except requests.exceptions.RequestException as e:
                        print(f"An error occurred: {e}")
                else:
                    break
        except EOFError:
            print(f"\nEOF detected. Stopping DMS console input for {sensor_code}.")
            break
        except Exception as e:
            print(f"Error reading DMS console input for {sensor_code}: {e}")
            break
    print(f"DMS console input thread for {sensor_code} terminated.")


def run_dms(settings, threads, stop_event):
    if settings['simulated']:
        console_input_thread_for_dms(settings, stop_event)
    # else: