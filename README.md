![tvbox](images/readme/tvbox-banner.png)  
**by Peak 15 Labs**

Creates a classic TV-like experience from a collection of your own media.  
Originally designed to run on a Raspberry Pi stuffed inside an actual retro cable TV box, but should run on any linux machine.

## Hardware:

![photo of finished tvbox on showing channel 15](images/readme/tvbox-finished.jpg)  
The tvbox software can be installed on any linux computer, but I want to show off the device I originally made it for.

![photo of inside](images/readme/inside1.jpg)  
A Raspberry Pi 4 crammed inside the case of an old Scientific Atlanta cable box I bought off of eBay! The original PCB has been retained but heavily modified. Most components are chopped off.

![photo of inside showing 7-seg](images/readme/inside2.jpg)  
The main chip was replaced with female pin headers, and jumpers put in place throughout the board to make direct connections to the front panel 7-segment display. The front panel buttons are connected with flying leads soldered to the original PCB.

![photo of 7-seg driver board](images/readme/inside3.jpg)  
A custom stripboard circuit (I should make a schematic...) consisting of a bunch of ZVN4206A N-channel MOSFETs and a few ZVP2106A P-channel MOSFETs and a few pull-up/down resistors is plugged into the socket where the main chip once was to drive the 7-segment display. 

![side by side logo comparison](images/readme/logos.jpg)  
I removed the Scientific Atlanta logo by scrubbing with a paste of granulated sugar and Goo-Gone. I ordered a custom replacement logo decal from [smalllettering.com](https://smalllettering.com/).

![IR receiver](images/readme/ir.jpg)  
The infrared receiver is a [TSOP98438](https://www.vishay.com/docs/82831/tsop982.pdf) wired directly to the Raspberry Pi, as shown in [this](https://www.digikey.com/en/maker/tutorials/2021/how-to-send-and-receive-ir-signals-with-a-raspberry-pi) guide. The software used to receive the signals is [LIRC](https://www.lirc.org/). Other similar IR receivers can work plugged directly into a USB FTDI cable such as TSOP2338 or TSOP2438, I forget which one, but I am using one of those on a different, non-raspberry-pi machine.

Software timers are used to create the illusion of channels continuing to play in the background or even with the machine switched off. This requires the machine to have accurate time. Since the Raspberry Pi lacks an internal real time clock, I installed a DS3231 I2C RTC module. It had to be installed on an alternate set of pins acting as a GPIO I2C bus since the hardware I2C SCL pin is being used as a power button, and this function can not be reassigned to an alternate pin. Here are my entries in `/boot/firmware/config.txt`:
```
# RTC
dtoverlay=i2c-rtc-gpio,ds3231,i2c_gpio_sda=10,i2c_gpio_scl=9

# power button
dtoverlay=gpio-shutdown,gpio_pin=3

# IR
dtoverlay=gpio-ir,gpio_pin=24
```

## Software Instructions:

[LIRC](https://www.lirc.org/) and gpiozero are optional dependencies. Some potentially useful files for getting LIRC working are in `external_config_files/lirc`. See [my lirc readme file](external_config_files/lirc/README.txt).

- Example install on Debian 13 arm64 (Raspberry Pi) with lirc and gpiozero enabled using pipx:
```
# Install dependencies
sudo apt install pipx ffmpeg lirc

# Get LIRC working first. (see above note)

# Symlink to fix packaging bug and make lirc python package available (pay attention to architecture, this is for arm64)
sudo ln -s /usr/lib/aarch64-linux-gnu/python3.12/dist-packages/lirc /usr/lib/python3/dist-packages/lirc

# Download tvbox
git clone https://github.com/HOLOGRAPHICpizza/tvbox.git

# Install with pipx, -e is optional to allow editing in place for development, --system-site-packages is required for lirc.
# This will automatically install dependencies python-vlc and gpiozero. (Omit [gpiozero] to not install gpiozero support.)
pipx install -e --system-site-packages ./tvbox[gpiozero]

# Run tvbox for the first time to generate default config file (assumes pipx bin is on your PATH, pipx will have printed a warning if it is not, may need to log out and back in)
tvbox

# Edit config file to your taste
nano ~/.config/tvbox.toml

# Now generate channel files, see instructions below. (Future versions will auto-generate.)

```

- Create a directory for your channel files, such as `~/tvbox_media/channels`. Channel files can also be stored throughout your media collection, they do not need to be stored all in the same directory. tvbox will walk the entire directory tree specified by `$TVBOX_CHANNELS_DIR`.


- Generate your channel files using `makechannel`. Run `makechannel` with no arguments to see usage instructions. `makechannel` will output to stdout, pipe its output to a channel file, like:
```
# Running this command from inside ~/tvbox_media/channels/ to create relative paths.
~/tvbox/makechannel ../example_video_dir > example.channel
```


- Run `tvbox`. You can also run `irtvboxlaunch` instead, which first kills all tvbox related processes before running `tvbox`.


- To change to the next channel: Connect `GPIO017` to ground, press LIRC key `KEY_CHANNELUP`, or send `SIGUSR1`.  
To change to the previous channel: Connect `GPIO027` to ground, press LIRC key `KEY_CHANNELDOWN`, or send `SIGUSR2`.


- To exit, send `SIGTERM`. This can be done through LIRC with `irexec`.


- (optional) Put `external_config_files/tvbox.desktop` in `$XDG_CONFIG_HOME/autostart/` or `~/.config/autostart` to autostart tvbox.
