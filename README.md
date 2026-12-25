# PaverBot

**A 3D-printed robot that follows the joints in your patio and brushes out the moss.**

Moss and seedlings between pavers mean hours on your knees, or weedkiller. PaverBot looks for the joint with a camera, keeps a spinning nylon brush on it, turns at the crossings and does the next one.

![PaverBot robot](docs/images/robot.png)

> **Status: first design, not yet built.** The parts, code and instructions are complete, but nobody has printed or run one, and **nobody knows yet how much real moss it gets out**. It won't pull established weeds. It has a spinning brush, so read [Safety](#safety) first. Want to be first? [Tell us how it goes](CONTRIBUTING.md).

## What it does

- **Finds the joint** with a camera, on concrete, stone, clay and dark pavers
- **Slides its brush sideways** to stay on the joint, up to 9 mm each way
- **Counts the crossings**, so it knows where it is and when to turn
- **Stops** if it touches something, feels an edge in front, is tipped up, or its brush or wheels get stuck
- Works from **your phone's browser**, with no account or cloud

[![PaverBot in simulation](docs/images/simulation.gif)](docs/simulation.mp4)

*A simulated patio, sped up. The clean joints show where the brush went, not how well real moss comes out. [Watch the full video](docs/simulation.mp4).*

## Try it without a robot

You need Python 3.9 or newer.

```bash
git clone https://github.com/pkowalik/paverbot.git
cd paverbot
pip install ./software
paverbot simulate
```

`paverbot demo` shows the phone page with a simulated robot.

## Build one

| Step | Guide |
|---|---|
| 1. Buy the parts, about $470 | [Parts list with store links](docs/PARTS.md) |
| 2. Print the parts, about 1.4 kg of PETG or ASA | [Print settings](#print-settings) |
| 3. Put it together | [Assembly](docs/ASSEMBLY.md) |
| 4. Load the software and test the stops | [Setup](docs/SETUP.md) |

**Main components:** Raspberry Pi Zero 2 W, Raspberry Pi Pico 2 W, Camera Module 3 Wide, four 25 mm gearmotors and a 37 mm brush motor with encoders, TB6612 and DRV8871 motor drivers, an INA219 current sensor, an LSM6DSOX motion sensor, two VL53L0X distance sensors, two MG90S servos, a 100 mm nylon wheel brush, RC crawler wheels and a USB-C power bank. Store links for each are in the [parts list](docs/PARTS.md).

## Print settings

Use **PETG or ASA** with 0.2 mm layers. STL files are already turned the right way up. Ready-made plates are in [`hardware/3mf`](hardware/3mf). `chassis.stl` and `lid.stl` are 208 mm wide, so you need a bed of at least 210 × 210 mm, with no brim.

| File | Copies | Walls | Infill |
|---|---|---|---|
| `chassis.stl`, `hood.stl` | 1 each | 4 | 25 % |
| `deck.stl`, `cap.stl` | 1 each | 3 | 25 % |
| `cover.stl` | 1 | 3 | 20 % |
| `lid.stl`, `handle.stl`, `arm.stl` | 1 each | 5 | 40 % |
| `door.stl` | 1 | 4 | 30 % |
| `camera_bracket.stl` | 1 | 3 | 30 % |
| `wing_right.stl`, `wing_left.stl` | 1 each | 6 | 50 % |
| `bumper_half.stl` | 2 | 5 | 35 % |
| `pod_cap.stl` | 1 | 4 | 40 % |
| `flange_a.stl`, `flange_b.stl`, `crank.stl` | 1 each | 5 | 60 % |

STEP files for changing a part are in [`hardware/step`](hardware/step).

![PaverBot from below](docs/images/under.png)

## Safety

**Known problems with this design:**

- **The brush is open underneath**, and turns at about 250 rpm. The software is meant to stop it when the robot is tipped by about 9° or lifted. Don't rely on that: press the red button before you touch it.
- **The front tires pass 1 mm from the bumper's brackets**, close enough to pinch a finger. Keep hands away from them.
- **The brush motor sits in a closed plastic housing**, and nobody has measured how hot it gets. Change the driver's limit resistor as the guide says, and feel it after 15 minutes of real work.
- **It can only feel an edge in front.** It can still back or turn off a step, so block every side.
- **The battery sits in a closed box** with no heat sensor. Not on hot days, and never leave it in the sun.

**Always:**

- Wear safety glasses and closed shoes, and stay beside the red button.
- Keep children, pets, bare feet, loose hair and laces at least 10 ft (3 m) away.
- Use only nylon brushes. Broken wire bristles fly.
- Test the red button and the tilt stop before each use.
- Charge the battery outside the robot, while you're there.
- Have someone qualified check the design and the wiring before you power it up.

## Limits

- **Moss, seedlings and grit only.** It presses with about 4 N (1 lb), so hard moss may lift the brush, and rooted weeds will win. Expect several passes.
- **It takes loose joint sand out too.** Plan to sweep new sand in.
- Dry, level paving with 3 to 12 mm joints, in a straight grid. Brick patterns work one joint at a time. In a 3 mm joint only some of the bristles go in.
- Hard shadows, wet patches and patterned pavers may confuse it. It has only been tried on drawn pictures.
- 14 mm of ground clearance won't pass tall weeds or a raised paver.

## How it works

1. **You put it over a crossing** and give it the paver size.
2. **The camera looks 139 mm ahead of the brush.** The software evens out the light, paints out leaves, and finds the long straight stripe that fits best.
3. **The brush sits exactly between the wheels**, so turning on the spot doesn't drag it sideways.
4. **At each crossing it corrects its distance**, so wheel slip doesn't add up.
5. **The Pico watches the button, bumper, edges, tilt and brush.** It stops the motors itself, and needs a new Start afterwards.

In 16 simulated patios, with four kinds of paver, 4 to 12 mm joints and a hard shadow on half of them, it finished every one.

## License

[Apache 2.0](LICENSE) for the code, the design files and the guides, except `firmware/vl53l0x_nb.py`, which is [MIT](firmware/THIRD_PARTY.txt). You can build, change and sell it.
