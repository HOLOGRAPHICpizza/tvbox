import lirc
import threading

from .tvbox import TVBox

def ir_loop(tvbox: TVBox):
    # get IR command
    # keypress format = (hexcode, repeat_num, command_key, remote_id)
    with lirc.RawConnection() as conn:
        while tvbox.running:
            keypress = conn.readline()  # blocking read
            sequence = keypress.split()[1]
            command = keypress.split()[2]

            # ignore command repeats
            if sequence == "00":
                if command == 'KEY_CHANNELUP':
                    tvbox.next_channel()
                elif command == 'KEY_CHANNELDOWN':
                    tvbox.prev_channel()
                elif command == 'KEY_PAUSE':
                    tvbox.event_loop.call_soon_threadsafe(tvbox.pause_toggle)
                elif command == 'KEY_FASTFORWARD':
                    tvbox.event_loop.call_soon_threadsafe(tvbox.next_episode)
                elif command == 'KEY_REWIND':
                    tvbox.event_loop.call_soon_threadsafe(tvbox.prev_episode)
                elif command == 'KEY_5':
                    tvbox.event_loop.call_soon_threadsafe(tvbox.random_seek)

def start(tvbox: TVBox):
    ir_thread = threading.Thread(group=None, target=ir_loop, name='ir_thread', args=[tvbox])
    ir_thread.daemon = True  # Kills the thread when the program exits
    ir_thread.start()