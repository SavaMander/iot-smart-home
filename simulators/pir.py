import time
import random
from threading import Event

def run_pir_simulator(delay, callback, stop_event):
    while not stop_event.is_set():
        if random.random() < 0.3:
            callback(True)
        else:
            pass

        time.sleep(delay)