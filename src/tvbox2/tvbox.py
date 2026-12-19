import asyncio
import threading
import re
import json
import random
import subprocess

import vlc
import importlib.resources

from .shared import *
from . import load_config
from . import load_channels

CLOSE_TO_START_TIME = 8

def is_clock_synchronized():
    result = subprocess.run(
        ["timedatectl", "show", "--property=NTPSynchronized", "--value"],
        capture_output=True,
        text=True,
        check=True
    )
    return result.stdout.strip() == "yes"

class TVBox(object):
    event_loop: asyncio.AbstractEventLoop
    config: dict
    state: dict
    running: bool
    channels: list[Channel]
    current_channel_num: int
    vlc_instance: vlc.Instance

    def __init__(self, event_loop: asyncio.AbstractEventLoop, config: dict, state: dict, args):
        self.event_loop = event_loop
        self.config = config
        self.state = state
        self.args = args
        self.channels = []
        self.current_channel_num = 1

        self.vlc_player = None
        self.vlc_media_instance = None

    def start(self):
        #TODO: option to enable subtitles
        self.vlc_instance = vlc.Instance('--no-spu') # subtitles disabled
        self.vlc_player = self.vlc_instance.media_player_new()

        # splash screen
        if not self.args.no_splash:
            self.splash_screen()

        # load channels
        self.channels = load_channels.load_channels(Path(self.config['media_dir']).expanduser(), self.state)

        # start playback
        self.play_channel(self.state['last_channel'])

        # media end handler
        event_manager = self.vlc_player.event_manager()
        event_manager.event_attach(vlc.EventType.MediaPlayerEndReached, self.media_end_handler)

        self.running = True

    def stop(self):
        self.running = False
        # Stop playback and release resources
        if self.vlc_player is not None:
            pwint('Attempting to exit fullscreen...')
            self.vlc_player.set_fullscreen(False)
            time.sleep(self.config['pause_delay'])
            pwint('Stopping vlc player...')
            self.vlc_player.stop()
            time.sleep(self.config['pause_delay'])
            if self.vlc_media_instance is not None:
                pwint('Releasing vlc media instance...')
                self.vlc_media_instance.release()
            pwint('Releasing vlc player...')
            self.vlc_player.release()

    def current_channel(self):
        return self.channels[self.current_channel_num]

    def set_fullscreen_maybe(self):
        if self.config['fullscreen']:
            _delay = 0.2
            while _delay <= 4.0:
                self.event_loop.call_later(_delay, self.event_loop.call_soon_threadsafe, self.vlc_player.set_fullscreen, True)
                _delay = _delay + 0.2

    def set_vlc_media(self, filename: str):
        vlc_media_instance = self.vlc_instance.media_new(filename)
        if self.config['vaapi_enabled']:  # need this to work on skylake
            vlc_media_instance.add_option(':avcodec-hw=vaapi')
        self.vlc_player.set_media(vlc_media_instance)

    def splash_screen(self):
        assert threading.current_thread() == threading.main_thread()

        pwint('Displaying splash screen...')

        splash = importlib.resources.files("tvbox2.resources").joinpath("tvbox-splash.png")
        with importlib.resources.as_file(splash) as path:
            vlc_media_instance = self.vlc_instance.media_new(path)
            vlc_media_instance.add_option(":image-duration=3600")
            self.vlc_player.set_media(vlc_media_instance)
            self.vlc_player.play()

            if self.config['fullscreen']:
                time.sleep(self.config['pause_delay'])
                self.vlc_player.set_fullscreen(True)
            
            time.sleep(self.config['splash_min'])
            
            # block for up to splash_max time to wait for time to sync
            for _ in range(self.config['splash_max']):
                if is_clock_synchronized():
                    break
                else:
                    time.sleep(1)
            
            self.vlc_player.set_fullscreen(False)
            time.sleep(self.config['pause_delay'])
            self.vlc_player.stop()

    def play_file(self, filename: str):
        assert threading.current_thread() == threading.main_thread()

        pwint("\nplaying channel " + str(self.current_channel_num)
              + ' episode ' + str(self.current_channel().current_episode_num)
              + ' ' + filename)

        self.vlc_player.stop()
        if self.vlc_media_instance is not None:
            self.vlc_media_instance.release()

        self.set_vlc_media(filename)

        self.vlc_player.play()

        # TODO: options to configure OSD
        title = os.path.splitext(os.path.basename(self.current_channel().current_episode().filename))[0]
        title = re.sub(r'\.', ' ', title)
        title = re.sub(r'[0-9]+p', '', title)
        title = re.sub(r'(?i)\w*rip\b', '', title)
        title = re.sub(r'x[0-9][0-9][0-9]', '', title)
        title = re.sub(r'\[[^\[\]]*\]', '', title)
        title = re.sub(r'-', '', title)
        title = re.sub(r'HULU', '', title)
        title = re.sub(r'(?i)webdl', '', title)
        title = re.sub(r'HETeam', '', title)
        title = re.sub(r'\(\s*DVD.*\)', '', title)
        title = re.sub(r'\byoutubevideo\w+', '', title)
        title = re.sub(r'\(\s*Joy\)', '', title)
        title = re.sub(r'AAC2.*Oosh', '', title)
        title = re.sub(r'\bcakes\b', '', title)
        title = re.sub(r'AC3\s*LESS', '', title)
        title = re.sub(r'AMZN.*', '', title)
        title = re.sub(r'NF\s+.*', '', title)
        title = re.sub(r'sujaidr', '', title)
        title = re.sub(r'(?i)\(\s*bluray.*', '', title)
        title = re.sub(r'(?i)bluray.*', '', title)
        title = re.sub(r'\([^\(\)]*\)', '', title)

        title = re.sub(r'\s+', ' ', title)
        marq_string = str(self.current_channel_num) + '   ' + title

        self.vlc_player.video_set_marquee_int(vlc.VideoMarqueeOption.Enable, 1)
        self.vlc_player.video_set_marquee_int(vlc.VideoMarqueeOption.X, 10)
        self.vlc_player.video_set_marquee_int(vlc.VideoMarqueeOption.Y, 10)
        self.vlc_player.video_set_marquee_string(vlc.VideoMarqueeOption.Text, marq_string)
        self.vlc_player.video_set_marquee_int(vlc.VideoMarqueeOption.Timeout, CLOSE_TO_START_TIME * 1000)

        # pause after a delay to make sure it takes effect, then again after 1 sec for good measure
        self.event_loop.call_later(self.config['pause_delay'], self.event_loop.call_soon_threadsafe, self.pause_vlc_maybe)
        self.event_loop.call_later(self.config['pause_delay'] + 1.0, self.event_loop.call_soon_threadsafe, self.pause_vlc_maybe)

        self.set_fullscreen_maybe()

    def play_channel(self, channel_num: int):
        assert threading.current_thread() == threading.main_thread()

        # set current channel number
        self.current_channel_num = channel_num

        # save state
        self.save_state()

        # print('play channel ' + str(channel_num))

        # find time in playlist as a whole
        time_in_playlist: int = int(self.current_channel().clock.get_clocktime() % self.current_channel().length)
        # print('playlist length ' + str(self.current_channel().length))
        # print('time in playlist ' + str(time_in_playlist), flush=True)

        # determine episode
        episode_num = 1
        for i in range(len(self.current_channel().episodes)):
            e = self.current_channel().episodes[i]
            if e.start_time <= time_in_playlist < (e.start_time + e.length):
                episode_num = i
                break
        self.current_channel().current_episode_num = episode_num
        # print('episode num ' + str(episode_num))
        # print('filename ' + self.current_channel().episodes[episode_num].filename)

        self.play_file(self.current_channel().episodes[episode_num].filename)

        # find time in episode
        time_in_episode: int = time_in_playlist - self.current_channel().episodes[episode_num].start_time
        pwint('seeking to ' + str(time_in_episode) + 'sec - pos in episode '
              + format(time_in_episode / self.current_channel().episodes[episode_num].length, ".0%")
              + ' - pos in channel ' + format(time_in_playlist / self.current_channel().length, ".0%"))
        self.vlc_player.set_time(time_in_episode * 1000)
        # print('episode length ' + str(self.current_channel().episodes[episode_num].length))
        # print('time in episode ' + str(time_in_episode))

    # save state to variable and to file
    # the only time the state should need saving is after pausing or unpausing, and after changing channels
    def save_state(self):
        self.state['last_channel'] = self.current_channel_num

        for i in range(1, len(self.channels)):
            self.state['channel_clocks'][str(i)] = (self.channels[i].clock.offset,
                                                    self.channels[i].clock.running,
                                                    self.channels[i].clock.start_time)

        # write the state to disk
        try:
            with open(load_config.STATE_FILE, 'w') as file:
                json.dump(self.state, file, indent=2)
        except OSError:
            pwint(f"Could not write {load_config.STATE_FILE}")

    def next_channel(self):
        pwint('next channel')
        channel_num = self.current_channel_num + 1
        # channels has a dummy channel, i.e. indexed from 1
        if channel_num == len(self.channels):
            # loop around
            channel_num = 1
        self.event_loop.call_soon_threadsafe(self.play_channel, channel_num)

    def prev_channel(self):
        pwint('previous channel')
        channel_num = self.current_channel_num - 1
        # channels has a dummy channel, i.e. indexed from 1
        if channel_num == 0:
            # loop around
            channel_num = len(self.channels) - 1
        self.event_loop.call_soon_threadsafe(self.play_channel, channel_num)

    def next_episode(self):
        assert threading.current_thread() == threading.main_thread()
        pwint('next episode')

        next_episode_num = self.current_channel().current_episode_num + 1
        # check for overflow
        if next_episode_num == len(self.current_channel().episodes):
            next_episode_num = 1

        new_time = self.current_channel().episodes[next_episode_num].start_time

        # set clock time
        self.current_channel().clock.set_clocktime(new_time)

        self.play_channel(self.current_channel_num)

    def prev_episode(self):
        assert threading.current_thread() == threading.main_thread()
        pwint('previous episode')

        time_in_playlist: int = int(self.current_channel().clock.get_clocktime() % self.current_channel().length)
        ep_start_time = self.current_channel().current_episode().start_time
        # if not close to start of episode, seek to start of current episode
        if time_in_playlist - ep_start_time >= CLOSE_TO_START_TIME:
            new_time = ep_start_time
        else:
            prev_episode_num = self.current_channel().current_episode_num - 1
            # check for overflow
            if prev_episode_num == 0:
                prev_episode_num = len(self.current_channel().episodes) - 1

            new_time = self.current_channel().episodes[prev_episode_num].start_time

        # set clock time
        self.current_channel().clock.set_clocktime(new_time)

        self.play_channel(self.current_channel_num)

    def random_seek(self):
        assert threading.current_thread() == threading.main_thread()
        pwint('seeking to random time in playlist')

        new_time = random.randint(1, self.current_channel().length - 1)
        self.current_channel().clock.set_clocktime(new_time)
        self.play_channel(self.current_channel_num)

    def pause_toggle(self):
        assert threading.current_thread() == threading.main_thread()

        if self.current_channel().clock.running:
            pwint('pause toggle: clock is running, time to pause')
            # pause
            self.current_channel().clock.stop()
            if not 'Paused' in str(self.vlc_player.get_state()):
                pwint('pause toggle: vlc pause toggle')
                self.vlc_player.pause()

        else:
            pwint('pause toggle: clock is not running, time to unpause')
            # unpause
            self.current_channel().clock.start()
            if 'Paused' in str(self.vlc_player.get_state()):
                pwint('pause toggle: vlc pause toggle')
                self.vlc_player.pause()

        self.save_state()

    # pause vlc if the channel is supposed to be paused and vlc is not paused
    def pause_vlc_maybe(self):
        assert threading.current_thread() == threading.main_thread()

        # if supposed to be paused and is not paused
        if (not self.current_channel().clock.running) and not 'Paused' in str(self.vlc_player.get_state()):
            pwint('pause maybe? yes')
            self.vlc_player.pause()

    # next episode
    def media_end_handler(self, event: vlc.Event):
        # print('media_end_handler thread: ' + str(threading.get_ident()))

        # python-vlc is not reentrant, we must control vlc from the main thread
        self.event_loop.call_soon_threadsafe(self.play_channel, self.current_channel_num)
