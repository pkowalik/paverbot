# Software setup

You need the Raspberry Pi Zero 2 W, the Pico 2 W, and a computer on the same Wi-Fi.

## 1. Load the Pico

1. Put [MicroPython for the Pico 2 W](https://micropython.org/download/RPI_PICO2_W/) on it: hold BOOTSEL, plug it in, and drop the `.uf2` file onto the drive that appears.
2. Open [Thonny](https://thonny.org) and save **both** files from `firmware` to the Pico: `main.py` and `vl53l0x_nb.py`.

The program needs its sensors, so it stops with an error until they're wired. **Never plug the Pico into a computer while the robot's own power is on.**

## 2. Load the Raspberry Pi

1. Use Raspberry Pi Imager to write **Raspberry Pi OS Lite (64-bit)**. In its settings, set the name to `paverbot`, add your Wi-Fi and turn on SSH.
2. From your computer, run `ssh YOURNAME@paverbot.local`, using the user name you chose.
3. Turn on the serial pins, which the Pi uses to talk to the Pico, then restart:

```bash
sudo raspi-config nonint do_serial_hw 0
sudo raspi-config nonint do_serial_cons 1
sudo reboot
```

4. Install the software:

```bash
sudo apt update
sudo apt install -y git python3-venv python3-picamera2 python3-opencv python3-serial
git clone https://github.com/pkowalik/paverbot.git
cd paverbot
python3 -m venv --system-site-packages .venv
. .venv/bin/activate
pip install --no-deps ./software
paverbot --version
```

Your Wi-Fi has to reach the patio.

## 3. Bench test, on two blocks

Rest it on two blocks at least 40 mm high, one under each end, with **nothing under the brush or the tires**. Clamp the blocks. Wear glasses and tie back long hair.

```bash
paverbot bench
```

It tests one thing after another and says what it noticed:

- Both sides turn forward. If one goes backward, change `invert_left` or `invert_right` in `robot.json`.
- The brush slides right, then left. If it goes the other way, set `slide_flip` to `true`.
- The brush comes down and turns. Its underside should sweep **toward the back**. Press the red button: everything must stop, and stay stopped.
- **Each end of the bumper, each drop sensor, and tipping it up on all four sides** must be noticed. Then start the brush again and check that each one really stops it.

If a servo ends up in the wrong place, or the brush turns the wrong way, save a `settings.json` on the Pico with only what you change:

```json
{"side_centre_us": 1500, "lift_up_us": 2350, "lift_down_us": 650, "flip_brush": false}
```

**Don't use it until every stop works.** Test the red button and the tilt stop again before every use.

## 4. Set up the camera

Put it on flat paving with a ruler lying across under the camera.

```bash
paverbot calibrate
paverbot look
```

`look` saves a photo and says how far the joint is to the right. Move the robot 5 mm by hand and check that the number follows. If it says left when it's right, set `camera_flip` to `true`.

## 5. Get the patio ready

1. It works on **dry, level paving in a straight grid**, with joints 3 to 12 mm wide. For brick patterns, do one long joint at a time with `--across 0`.
2. **Block every edge, step and pool on all sides** with a fixed board at least 80 mm high. It has no sensors at its back or sides.
3. Sweep up loose stones and leaves, and pull out tall or rooted weeds by hand.
4. Keep children, pets and bare feet at least 10 ft (3 m) away.
5. Pick a cool or cloudy time. Strong sun can blind its drop sensors, which stops it, and heats the battery.

## 6. Brush

Measure from the middle of one joint to the middle of the next. Then put the robot at one corner with a **crossing under its middle** and the joint running straight ahead.

```bash
paverbot brush --paver-length 12in --along 4 --across 2
```

Open the printed link on your phone and press **Start**. That brushes three joints, each four pavers long, twice over. Add `--both` to do the joints that cross them, and `--side left` if the other joints are to the left.

- Stay beside it, near the red button. **Never tip it up or reach under it while it runs.**
- Look at the first joint before you go on. It brushes out loose joint sand too.
- After the first 15 minutes, press the red button and feel the brush motor's housing. If it's too hot to touch, stop, and please tell us.
- Sweep new joint sand in when you're done.

## 7. After use

Take the power bank out and charge it indoors, while you're there. Then clean the brush, and wipe the robot dry.

## Try it without a robot

```bash
paverbot simulate --look stone
paverbot demo
```
