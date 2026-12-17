# simulators/b4sd.py
import threading
import time
import os
import datetime

class B4SD_Simulator:
    def __init__(self, name):
        self.name = name
        self.message = "Time"
        self.blinking = False
        self.stop_event = threading.Event()
        self.lock = threading.Lock()
        
    def set_message(self, message):
        with self.lock:
            self.message = message
    
    def display_message(self):
        now = datetime.datetime.now()
        formatted_time = now.strftime("%H:%M:%S")
        print(f"{self.message}: {formatted_time}")
        input()
        return now.minute

    def start_blinking(self):
        if not self.blinking:
            self.message = "WAKE UP!!!"
            
    def stop_blinking(self):
        self.blinking = False
        self.message = "Time"

def run_b4sd(settings, threads, stop_event):
    b4sd = B4SD_Simulator(settings.get('name', 'B4SD'))
    return b4sd