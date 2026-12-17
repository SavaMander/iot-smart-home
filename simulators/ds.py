import time
import random
from threading import Event

def run_ds_simulator(delay, callback, stop_event):
    unlocked_state = True
    locked_state = False
    normal_duration_min = 10
    normal_duration_max = 4
    alarm_duration_min = 6
    
    while not stop_event.is_set():
        current_state = locked_state
        callback(current_state)        
        duration = random.uniform(normal_duration_min, 25)
        time.sleep(duration)
        if stop_event.is_set():
            break

        if random.random() < 0.2:
            duration = random.uniform(alarm_duration_min, 15)
            end_time = time.time() + duration
            while time.time() < end_time and not stop_event.is_set():
                callback(unlocked_state)
                time.sleep(1)
            
            callback(locked_state)

        else:
            duration = random.uniform(1, normal_duration_max)
            callback(unlocked_state)
            time.sleep(duration)
            callback(locked_state)
        