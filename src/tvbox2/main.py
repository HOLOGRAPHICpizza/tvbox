from .tvbox import TVBox
from . import load_config
from .shared import *

import signal
import asyncio
import argparse

class TermException(Exception):
    pass

def custom_exception_handler(loop: asyncio.AbstractEventLoop, context: dict):
    # first, handle with default handler
    loop.default_exception_handler(context)

    #exception = context.get('exception')
    pwint_err(context)
    loop.stop()
    sys.exit(1)

def sigterm_handler(_signo, _stack_frame):
    raise TermException

def main():
    pwint('Starting tvbox...')

    # Parse arguments
    parser = argparse.ArgumentParser(description='tvbox by Peak 15 Labs')
    parser.add_argument('--no_splash', action='store_true', help='Skip splash screen.')
    args = parser.parse_args()

    # register SIGTERM
    signal.signal(signal.SIGTERM, sigterm_handler)

    # load config
    config = load_config.load_config()

    # load state
    state = load_config.load_state()

    # create event loop
    event_loop = asyncio.get_event_loop()
    event_loop.set_debug(False)
    event_loop.set_exception_handler(custom_exception_handler)

    # create main tvbox object
    _tvbox = TVBox(event_loop, config, state, args)

    try:
        _tvbox.start()

        # register signals
        def sigusr1_handler(_signo, _stack_frame):
            _tvbox.next_channel()

        def sigusr2_handler(_signo, _stack_frame):
            _tvbox.prev_channel()

        signal.signal(signal.SIGUSR1, sigusr1_handler)
        signal.signal(signal.SIGUSR2, sigusr2_handler)

        # IR remote
        if config['lirc_enabled']:
            from . import lirc_subsystem
            lirc_subsystem.start(_tvbox)

        # Raspberry PI GPIO
        if config['gpiozero_enabled']:
            from . import gpiozero_subsystem
            gpiozero_subsystem.start(_tvbox)

        event_loop.run_forever()

    except KeyboardInterrupt:
        pwint('Caught SIGINT, tvbox exiting...')

    except TermException:
        pwint('Caught SIGTERM, tvbox exiting...')

    finally:
        #TODO: move some of this code into a tvbox.stop() method
        _tvbox.running = False
        # Stop playback and release resources
        if _tvbox.vlc_player is not None:
            pwint('Attempting to exit fullscreen...')
            _tvbox.vlc_player.set_fullscreen(False)
            time.sleep(config['pause_delay'])
            pwint('Stopping vlc player...')
            _tvbox.vlc_player.stop()
            time.sleep(config['pause_delay'])
            if _tvbox.vlc_media_instance is not None:
                pwint('Releasing vlc media instance...')
                _tvbox.vlc_media_instance.release()
            pwint('Releasing vlc player...')
            _tvbox.vlc_player.release()
        pwint('Closing event loop...')
        event_loop.close()
