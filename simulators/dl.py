import time
import threading
from threading import Event

def run_dlight_simulator(callback_fn, stop_event):
    while not stop_event.is_set():
        time.sleep(0.1)