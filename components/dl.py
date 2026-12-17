import threading
import time
from simulators.dl import run_dlight_simulator

class DoorLight:
    def __init__(self, code, simulated_callback=None):
        self.code = code
        self._is_on = False
        self._simulated_callback = simulated_callback

    def turn_on(self):
        if not self._is_on:
            self._is_on = True
            if self._simulated_callback:
                self._simulated_callback(True)
            self._report_state()

    def turn_off(self):
        if self._is_on:
            self._is_on = False
            if self._simulated_callback:
                self._simulated_callback(False)
            self._report_state()

    def _report_state(self):
        t = time.localtime()

def _dlight_simulator_action(state, dlight_code):
    """Callback for the simulator to print its state."""
    if state:
        print(f"DOOR LIGHT SIMULATOR ({dlight_code}): ON")
    else:
        print(f"DOOR LIGHT SIMULATOR ({dlight_code}): OFF")


def run_dlight(settings, threads, stop_event):
    dlight_code = settings.get('name')

    sim_callback = None
    if settings['simulated']:
        sim_callback = lambda state: _dlight_simulator_action(state, dlight_code)

        dlight_simulator_thread = threading.Thread(target=run_dlight_simulator, args=(sim_callback, stop_event))
        dlight_simulator_thread.start()
        threads.append(dlight_simulator_thread)

    dlight_component = DoorLight(code=dlight_code, simulated_callback=sim_callback)

    # else:
    return dlight_component