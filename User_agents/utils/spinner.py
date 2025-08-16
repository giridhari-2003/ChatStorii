import itertools
import sys
import threading
import time

def start_spinner(message: str):
    """
    Starts a CLI spinner in a separate thread.
    
    Returns:
        stop_event: threading.Event to stop the spinner
        spinner_thread: the spinner thread itself
    """
    stop_event = threading.Event()

    def _spinner():
        for c in itertools.cycle(['|', '/', '-', '\\']):
            if stop_event.is_set():
                break
            sys.stdout.write(f'\r{message} {c}')
            sys.stdout.flush()
            time.sleep(0.1)
        sys.stdout.write('\r' + ' ' * (len(message) + 2) + '\r')
        sys.stdout.flush()

    spinner_thread = threading.Thread(target=_spinner)
    spinner_thread.start()
    return stop_event, spinner_thread

def start_spinner_with_timer(message: str):
    """
    Starts a CLI spinner with a timer in a separate thread.

    Returns:
        stop_event: threading.Event to stop the spinner
        spinner_thread: the spinner thread itself
        start_time: time.time() value at the start
    """
    stop_event = threading.Event()
    start_time = time.time()

    def _spinner():
        while not stop_event.is_set():
            for c in itertools.cycle(['|', '/', '-', '\\']):
                if stop_event.is_set():
                    break
                elapsed = int(time.time() - start_time)
                mins, secs = divmod(elapsed, 60)
                timer_display = f"{mins:02d}:{secs:02d}"
                sys.stdout.write(f'\r{message} {c}  [Elapsed: {timer_display}]')
                sys.stdout.flush()
                time.sleep(0.1)
        # Clean up line
        sys.stdout.write('\r' + ' ' * 80 + '\r')
        sys.stdout.flush()

    spinner_thread = threading.Thread(target=_spinner)
    spinner_thread.start()
    return stop_event, spinner_thread, start_time