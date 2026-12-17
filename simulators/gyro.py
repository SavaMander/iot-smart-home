import time
import random
from threading import Event

def run_gyro_simulator(delay, callback, stop_event):
    while not stop_event.is_set():
        gx = round(random.uniform(-0.5, 0.5), 2)
        gy = round(random.uniform(-0.5, 0.5), 2)
        gz = round(random.uniform(-0.5, 0.5), 2)
        
        callback(gx, gy, gz)
        time.sleep(delay)
