import threading
import time
from simulators.brgb import run_brgb_simulator

class BRGB:
    def __init__(self, code, red_pin, green_pin, blue_pin, simulated_callback=None):
        self.code = code
        self.red_pin = red_pin
        self.green_pin = green_pin
        self.blue_pin = blue_pin
        self._is_on = False
        self._current_color = (0, 0, 0)
        self._simulated_callback = simulated_callback

    def turn_on(self):
        if not self._is_on:
            self._is_on = True
            if self._simulated_callback:
                self._simulated_callback("ON", self._current_color)
            self._report_state("Turned ON")

    def turn_off(self):
        if self._is_on:
            self._is_on = False
            if self._simulated_callback:
                self._simulated_callback("OFF", None)
            self._report_state("Turned OFF")

    def set_color(self, r, g, b):
        r = max(0, min(255, int(r)))
        g = max(0, min(255, int(g)))
        b = max(0, min(255, int(b)))
        
        new_color = (r, g, b)
        if self._current_color != new_color:
            self._current_color = new_color
            if self._is_on and self._simulated_callback:
                self._simulated_callback("COLOR_SET", self._current_color)
            self._report_state(f"Color set to R:{r}, G:{g}, B:{b}")
            
    def _report_state(self, action_description):
        t = time.localtime()
        print("="*20)
        print(f"Timestamp: {time.strftime('%H:%M:%S', t)}")
        print(f"Code: {self.code}")
        print(f"Bedroom RGB ({self.code}): {action_description}")
        if self._is_on:
            print(f"  Current Color: R:{self._current_color[0]}, G:{self._current_color[1]}, B:{self._current_color[2]}")

def _brgb_simulator_action(command_type, color_tuple, brgb_code):
    """Callback for the simulator to print its display actions."""
    if command_type == "ON":
        print(f"\n--- BRGB SIMULATOR ({brgb_code}) ---\nSTATE: ON, COLOR: {color_tuple}\n----------------------------------")
    elif command_type == "OFF":
        print(f"\n--- BRGB SIMULATOR ({brgb_code}) ---\nSTATE: OFF\n----------------------------------")
    elif command_type == "COLOR_SET":
        print(f"\n--- BRGB SIMULATOR ({brgb_code}) ---\nCOLOR CHANGED TO: {color_tuple}\n----------------------------------")


def run_brgb(settings, threads, stop_event):
    brgb_code = settings.get('code', settings.get('name', 'UNKNOWN_BRGB')) 
    red_pin = settings.get('red_pin')
    green_pin = settings.get('green_pin')
    blue_pin = settings.get('blue_pin')

    if red_pin is None or green_pin is None or blue_pin is None:
        print(f"WARNING: BRGB ({brgb_code}) settings missing pin information (red_pin, green_pin, blue_pin).")

    sim_callback = None
    if settings['simulated']:
        print(f"Starting BRGB simulator placeholder for {brgb_code}")
        sim_callback = lambda cmd_type, color: _brgb_simulator_action(cmd_type, color, brgb_code)

        brgb_simulator_thread = threading.Thread(target=run_brgb_simulator, args=(sim_callback, stop_event))
        brgb_simulator_thread.start()
        threads.append(brgb_simulator_thread)
        print(f"BRGB simulator placeholder for {brgb_code} started")

    brgb_component = BRGB(code=brgb_code, red_pin=red_pin, green_pin=green_pin, blue_pin=blue_pin, simulated_callback=sim_callback)

    # else:

    return brgb_component