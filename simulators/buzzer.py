import time
import threading
from threading import Event

def run_buzzer_simulator(callback, stop_event):
    current_state = False
    
    def set_buzzer_state(state):
        nonlocal current_state
        current_state = state
        if current_state:
            print("BUZZER SIMULATOR: ON")
        else:
            print("BUZZER SIMULATOR: OFF")
    while not stop_event.is_set():
        time.sleep(0.1)