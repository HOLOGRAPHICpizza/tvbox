import gpiozero
import time
import threading

from .tvbox import TVBox

SEGMENT_PINS = (
    gpiozero.LED('GPIO26'),  # A
    gpiozero.LED('GPIO19'),  # B
    gpiozero.LED('GPIO13'),  # C
    gpiozero.LED('GPIO6'),  # D
    gpiozero.LED('GPIO5'),  # E
    gpiozero.LED('GPIO7'),  # F
    gpiozero.LED('GPIO8')  # G
)

DIGIT_PINS = (
    gpiozero.LED('GPIO20'),  # DIGIT 1
    gpiozero.LED('GPIO21')  # DIGIT 2
)

DIGIT_SEGMENTS = {
    ' ': (False, False, False, False, False, False, False),
    '0': (True, True, True, True, True, True, False),
    '1': (False, True, True, False, False, False, False),
    '2': (True, True, False, True, True, False, True),
    '3': (True, True, True, True, False, False, True),
    '4': (False, True, True, False, False, True, True),
    '5': (True, False, True, True, False, True, True),
    '6': (True, False, True, True, True, True, True),
    '7': (True, True, True, False, False, False, False),
    '8': (True, True, True, True, True, True, True),
    '9': (True, True, True, True, False, True, True)
}

def set_segments(numeral: str):
    for segment in range(7):
        if DIGIT_SEGMENTS[numeral][segment]:
            SEGMENT_PINS[segment].on()
        else:
            SEGMENT_PINS[segment].off()

def seven_seg_loop(tvbox: TVBox):
    first_digit = True
    while tvbox.running:
        num_str = str(tvbox.current_channel_num).rjust(2, ' ')

        if first_digit:
            DIGIT_PINS[1].off()
            set_segments(num_str[-2])
            DIGIT_PINS[0].on()
        else:
            DIGIT_PINS[0].off()
            set_segments(num_str[-1])
            DIGIT_PINS[1].on()

        first_digit = not first_digit
        time.sleep(0.005)

def start(tvbox: TVBox):
    # buttons
    next_button = gpiozero.Button('GPIO17', pull_up=True, bounce_time=0.05)
    next_button.when_pressed = tvbox.next_channel

    prev_button = gpiozero.Button('GPIO27', pull_up=True, bounce_time=0.05)
    prev_button.when_pressed = tvbox.prev_channel

    # 7-segment display
    seven_seg_thread = threading.Thread(group=None, target=seven_seg_loop, name='seven_seg_thread', args=[tvbox])
    seven_seg_thread.daemon = True
    seven_seg_thread.start()
