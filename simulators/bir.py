import time
from threading import Event

def run_bir_simulator(stop_event):
    while not stop_event.is_set():
        time.sleep(0.1)