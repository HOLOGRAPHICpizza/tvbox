import asyncio

import vlc

from .shared import *

class TVBox(object):
    event_loop: asyncio.AbstractEventLoop
    config: dict
    state: dict
    channels: list[Channel]
    current_channel_num: int
    vlc_instance: vlc.Instance

    def __init__(self, event_loop: asyncio.AbstractEventLoop, config: dict, state: dict, channels: list[Channel]):
        self.event_loop = event_loop
        self.config = config
        self.state = state
        self.channels = channels
        self.current_channel_num = 1

        self.vlc_player = None
        self.vlc_media_instance = None

    def start(self):
        #TODO: option to enable subtitles
        self.vlc_instance = vlc.Instance('--no-spu') # subtitles disabled
        self.vlc_player = self.vlc_instance.media_player_new()

        pwint(Path(self.config['media_dir']).expanduser())
        pwint(self.state['last_channel'])
        pwint(self.channels[13].episodes[1].filename)

    def next_channel(self):
        pwint('next channel woot woot')

    def prev_channel(self):
        pwint('previous channel woot woot')

