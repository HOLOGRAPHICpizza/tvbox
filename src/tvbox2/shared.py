import sys
import time
import os
from pathlib import Path

def pwint(_object):
    print(_object, flush=True)

def pwint_err(_object):
    print(_object, file=sys.stderr, flush=True)

# clock that continues to "run" while the program is not running, relies on accurate system time
class Clock(object):
    offset: int     # the saved up sum of clock times from each time the clock was stopped
    running: bool   # is the clock currently running
    start_time: int # unix time of when the clock was started

    def __init__(self, offset: int = 0, running: bool = False, start_time: int = 0):
        self.offset = offset
        self.running = running
        self.start_time = start_time

    def get_clocktime(self) -> int:
        if self.running:
            return self.offset + (int(time.time()) - self.start_time)
        else:
            return self.offset

    def set_clocktime(self, _clocktime: int):
        self.offset = _clocktime
        self.start_time = int(time.time())

    def start(self):
        assert self.running == False
        self.start_time = int(time.time())
        self.running = True

    def stop(self):
        assert self.running == True
        self.offset = self.get_clocktime()
        self.running = False

# do not create directly, use Channel.addEpisode
class Episode(object):
    filename: str
    start_time: int
    length: int

    def __init__(self, filename: str, start_time: int, length: int):
        self.filename = filename
        self.start_time = start_time
        self.length = length

class Channel(object):
    length: int
    episodes: list[Episode]
    current_episode_num: int
    clock: Clock

    def add_episode(self, filename: str, length: int):
        if len(self.episodes) == 0:
            start_time = 0
        else:
            start_time = self.episodes[-1].start_time + self.episodes[-1].length
        self.episodes.append(Episode(filename, start_time, length))
        self.length += length

    def current_episode(self):
        return self.episodes[self.current_episode_num]

    def __init__(self, channel_file: str, clocktime: int, running: bool, start_time: int):
        self.length = 0
        self.episodes = []
        self.current_episode_num = 0
        self.clock = Clock(clocktime, running, start_time)

        # we want shit indexed starting at 1
        self.add_episode('INVALID PLACEHOLDER EPISODE', 0)
        if channel_file == 'INVALID PLACEHOLDER CHANNEL':
            return

        pwint('reading ' + channel_file)

        # change working directory to location of channel file
        channel_file = os.path.abspath(channel_file)
        os.chdir(os.path.dirname(channel_file))

        with open(channel_file, 'r') as file:
                for line in file:
                    fields = line.split('|')
                    abs_path = os.path.abspath(fields[0])
                    self.add_episode(abs_path, int(fields[1]))