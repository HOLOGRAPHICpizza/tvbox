from .shared import *

#TODO: overhaul channel loading, eliminate .channel files and instead generate channeldb automatically
def load_channels(media_dir: Path, state: dict) -> list[Channel]:
    # we want the first channel to be index 1
    channels = [Channel('INVALID PLACEHOLDER CHANNEL', 0, False, 0)]

    for dirpath, dirnames, files in os.walk(media_dir):
        dirnames.sort()
        files.sort()
        for name in files:
            if name.endswith('.channel'):
                # read channel clock from state
                _offset = 0
                _running = True
                _start_time = int(time.time())
                if str(len(channels)) in state['channel_clocks']:
                    _offset, _running, _start_time = state['channel_clocks'][str(len(channels))]

                channels.append(Channel(os.path.join(dirpath, name), _offset, _running, _start_time))

    if len(channels) < 2:
        pwint_err('No .channel files found.')
        sys.exit(1)

    return channels