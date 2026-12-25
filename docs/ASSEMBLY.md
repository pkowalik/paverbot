# Assembly

Allow a relaxed weekend, not counting printing.

> **Status:** nobody has built one yet. These steps come from the 3D model. If something doesn't fit, please open an issue.

> **Read [Safety](../README.md#safety) first.** Have someone qualified check the wiring before you power it up.

Print settings are in the [README](../README.md#print-settings). Software steps are in [Setup](SETUP.md).

**Tools:** 3D printer, Soldering iron, Multimeter, 1.5, 2, 2.5, 3 and 4 mm L-shaped hex keys, 7 and 8 mm wrenches, Small screwdriver, Drill and a 20 mm step bit, if the brush's hole is smaller, Hacksaw and file, Scissors and a utility knife, Wire strippers and cutters, Calipers, Safety glasses, Work gloves.

## Before you start

1. **Measure the parts you bought**
   - Do this before you print.
   - Power bank: no bigger than 154 × 72 × 29 mm, with 9 V at 3 A on USB-C, and its sockets on a short side.
   - Tires: 118 to 120 mm across, no more: they pass 1 mm from the bumper's brackets, and up to 46 mm wide, on 12 mm hex wheels.
   - Check the bank's exact model and serial number for recalls, on its maker's site.
   - Brush: 98 to 101 mm across and 10 to 13 mm wide. If its hole isn't 20 mm, open it with a step bit, or change the flange's size. Never use a wire brush: broken wires fly off.

2. **Load the software**
   - Follow the setup guide for the Raspberry Pi's card and the Pico.
   - It's easier now than when they're in the robot.

## Put it together

3. **Melt eight inserts into the chassis**
   - Set the iron to about 240 °C and let each insert sink in level under its own weight.
   - Work somewhere airy.
   - M3: seven on top of the posts and blocks inside.
   - M4: one in the back, for the battery door.

4. **Melt four inserts into the deck**
   - Set the iron to about 240 °C and let each insert sink in level under its own weight.
   - Work somewhere airy.
   - All M3, in the four round bosses.

5. **Melt 12 inserts into the lid**
   - Set the iron to about 240 °C and let each insert sink in level under its own weight.
   - Work somewhere airy.
   - All M4, from outside, through the lip into the blocks behind it.
   - The four in the middle of the long sides carry the whole robot, so set them straight and level.

6. **Melt 16 inserts into the camera hood**
   - Set the iron to about 240 °C and let each insert sink in level under its own weight.
   - Work somewhere airy.
   - M4: four in the back, three in each side low down.
   - M3: two on top, two in each side near the top.

7. **Melt an insert into the brush arm**
   - Set the iron to about 240 °C and let each insert sink in level under its own weight.
   - Work somewhere airy.
   - M4, from below, in the flat nose.

8. **Melt an insert into each bumper half**
   - Set the iron to about 240 °C and let each insert sink in level under its own weight.
   - Work somewhere airy.
   - M4, in the back.

9. **Cut the arm rod**
   - Saw it to 205 mm, with safety glasses on.
   - Round both ends with a file, or they'll tear the bushings.

10. **Set the power boards**
   - Set the 9 V board to 9 V, unplugged, as its maker's guide shows. It can give up to 20 V, which would destroy the drivers.
   - Plug in the power bank and measure its output. Go on only if it reads 8.5 to 9.5 V.
   - Join each 5 V converter to it, and turn its small screw until it gives 5.0 to 5.1 V.
   - Then unplug it. The power bank stays out of the robot until the wiring is finished.

11. **Press the bushings into the brush arm**
   - Push one in from each end of the sleeve until it stops level. Use a vise with soft jaws, or a long bolt and two washers.
   - The 8 mm rod should then pass through with no force.

12. **Fit the brush motor**
   - Lead its cable out through the hole on top, with a grommet round it.
   - Use six M3 × 6 flat screws. Longer ones reach its gears. Its maker allows 3 mm of thread.
   - If a hole doesn't line up, leave that one out. Three or more, well spread, are enough.
   - Push the cap in, and seal round it with silicone. Leave the motor bare inside, since it needs to lose heat.

13. **Fit the brush**
   - Slide the hub on until it stops, and tighten both of its set screws, one on the shaft's flat side, with threadlocker.
   - Add the flange with the sleeve, the brush, then the flange with the cap.
   - Pull them together with the M4 × 10 screw and threadlocker. The brush must turn with the shaft, both ways.

14. **Add the depth screw and the lift line**
   - Turn the M4 × 8 screw up into the arm's nose until its head is about 1 mm below it.
   - Tie 150 mm of braided line through the small hole beside it.

15. **Seal the camera window**
   - Lay a thin bead of silicone in the recess on top of the hood, press the clear sheet in and leave it a day.
   - Stick a light strip inside each side, under the window, and seal its wires' hole.

16. **Bolt on the camera hood**
   - Use four M4 × 12 screws from inside the front bay, two low and two high.

17. **Screw in the four drive motors**
   - Solder a 6-pin plug to each motor's wires first.
   - Lower each motor in with its shaft tipped out through the wall.
   - Use two M3 × 6 flat screws each, with a drop of threadlocker.
   - Run a thin ring of silicone round each shaft hole, clear of the shaft.

18. **Glue on the rubber skirt**
   - Cut four 22 mm strips, and slit the front and back ones every 10 mm so that weeds can pass under.
   - Glue them inside the brush well, 2 mm above the ground.
   - The skirt keeps grit in. Don't run the robot without it.

19. **Hang the brush arm**
   - Hold the arm in the well, with the brush in the middle.
   - Push the rod in from the right, through the arm, until it stops in the left wall.
   - The arm should slide sideways and tip up with almost no drag.

20. **Fit the hubs and wheels**
   - Slide a 4 mm hex hub onto each shaft until it nearly touches the wall, and tighten its set screw on the shaft's flat side, with threadlocker.
   - Push on each wheel and add its M4 × 16 screw, with threadlocker.
   - The right rear tire now keeps the arm's rod in.

21. **Fit the camera**
   - Set the camera on its bracket, lens down through the hole, with four M2 × 6 screws.
   - Use two M3 × 16 screws for the bracket.
   - Lead the ribbon back through the slot into the body.
   - Stick foam tape round the back edge of the cap, then use its four M3 × 8 screws.

22. **Get the bumper brackets ready**
   - Solder five wires to each drop sensor: VIN, GND, SDA, SCL and XSHUT. It looks straight down.
   - Solder wires to COM and NC on each bumper switch.
   - Use two M2.5 × 6 screws for each sensor, and two M2 × 14 screws and nuts for each switch.

23. **Bolt the brackets to the hood**
   - Use three M4 × 12 screws on each side.
   - Lead the wires back along the hood and in through the cable slot, and seal the slot with silicone. Tie them clear of the tires.

24. **Join the bumper**
   - Lap the two halves, one turned over, with two M4 × 30 screws and nuts.
   - Stick the foam on the front.

25. **Hang the bumper**
   - Put a light spring on each side, between bracket and bumper.
   - Put the two M4 × 20 screws in from behind, with threadlocker. Stop when the bumper stands 6 mm off the brackets. It must slide back 4 mm and spring out by itself.
   - Press each end: you should hear its switch click before the bumper stops.

26. **Fill the electronics deck**
   - Solder 150 mm wires onto each board first. The pins are in the wiring steps.
   - Change the brush driver's current limit first: swap its 30 kΩ limit resistor for 62 kΩ, so that it limits at about 1 A. Without that, a stuck brush can overheat its motor inside the closed arm.
   - Use four M2.5 × 6 screws for each board. Boards with fewer holes sit on the posts with a dab of silicone.
   - Turn the 9 V board's USB socket toward the back, and the Pico's to where you can reach it.

27. **Fit the two servos**
   - Use their own screws. The side servo's shaft points down through the deck, and the lift servo's points to the robot's middle.
   - Turn each to the middle of its travel by hand first.

28. **Fit the side crank**
   - Put the M4 × 20 flat screw through the crank, with a nut and threadlocker.
   - Screw the crank to the servo's arm with one of the servo's small screws.
   - Press the arm on from below, so that it points forward in the middle of its travel. Add the servo's center screw.

29. **Wire the power**
   - Use 18 AWG wire.
   - 9 V board + goes to the 4 A fuse, then the main switch, then the 9 V lever connector.
   - From there: both 5 V converters, and one side of the stop button's socket.
   - The other side of that socket feeds VM on both wheel drivers and + on the brush driver. No other wire may feed those. Never bridge the button's plug.
   - Join every GND. Put a capacitor across power and GND on each driver, stripe to GND.
   - One converter feeds the Pi and the lights. The other feeds the two servos and the brush encoder.

30. **Wire the motors and drivers**
   - Right driver: front right motor on A, rear right on B. Left driver: front left on A, rear left on B.
   - On each driver, join PWMA to PWMB, AIN1 to BIN1, and AIN2 to BIN2, so that both wheels of a side get the same signal.
   - Brush driver: one output goes to the current sensor's VIN +, and its VIN − goes to the motor. The other output goes straight to the motor.
   - The sensor must sit in the motor's own wire. On the supply side it reads too low when the brush is stuck.

31. **Wire the Pico**
   - Right driver: PWM GP2, IN1 GP3, IN2 GP4. Left driver: PWM GP5, IN1 GP6, IN2 GP7. STBY on both: GP8.
   - Brush driver: IN1 GP9, IN2 GP10.
   - Servos: side GP14, lift GP15.
   - Encoders, A then B: rear right GP16 and GP17, rear left GP18 and GP19, on 3V3.
   - Brush encoder: GP20 and GP21. It needs 5 V, so put each signal through 10 kΩ, with 20 kΩ from the Pico's pin to GND.
   - Motion sensor, current sensor and both drop sensors: SDA GP0, SCL GP1, 3V3 and GND. XSHUT: right GP22, left GP27.
   - Bumper: both switches in one chain, COM to NC, from GP11 to GND.
   - Stop sense: the drivers' VM to GP26 through 20 kΩ, and GP26 to GND through 10 kΩ.

32. **Wire the Pi**
   - The Pi's 5 V pins (2 and 4) and pin 6 (GND) go to its converter. The Pico's VSYS goes to the same 5 V.
   - Pi pin 8 to Pico GP13, and Pi pin 10 to Pico GP12. They carry the messages between the two.
   - Check with a meter before you power anything: no short from 9 V, 5 V or 3V3 to GND.

33. **Put the deck in the chassis**
   - Stick foam tape along the two inner walls and the side ledges first.
   - Bring the drive motors' plugs up through the two large grommets, and the brush motor's through the smaller one. Leave that cable enough slack for the arm to move.
   - Thread the lift line up through its small hole.
   - Guide the crank's pin into the slot on the brush arm. Then use seven M3 × 10 flat screws.

34. **Fit the brush cover**
   - Stick foam tape round the slot in the deck.
   - Use four M3 × 8 screws, down the deep holes.

35. **Tie the lift line**
   - With the brush resting on its depth stop, tie the line to the lift servo's arm, 14 mm from its middle. Leave 2 mm of slack.
   - Turn the arm up by hand: the bristles should rise at least 5 mm clear of the ground. That's half a turn.

36. **Snap in the main switch**
   - It pushes in from outside, on the back.
   - Put heat-shrink on both of its tabs.

37. **Get the lid ready**
   - Bolt the handle on with two M5 × 16 screws, and nuts under the lid.
   - Tighten the stop button's nut from inside, with its rubber ring outside. Solder its normally closed pair to the 2-pin plug.
   - Stick soft pads under the lid, where it meets the power bank.

38. **Slide in the power bank**
   - Do this only now that the wiring is finished and checked.
   - Turn the main switch off. Slide the bank in from the back until it stops, sockets toward you.
   - Plug in its cable. Use only one of its sockets while the robot runs.

39. **Test it with the wheels in the air**
   - Rest it on two blocks at least 40 mm high and no more than 200 mm wide, one under the front bay and one under the back, with nothing under the brush or the tires. Hold the blocks still with clamps. Don't hold the robot. Put your safety glasses on.
   - Lay the lid beside it and join the button's plug. Then switch on and run the setup guide's bench test. Keep hands and hair away from the brush.
   - Press the red button: all wheels and the brush must stop at once. The computers stay on.
   - Press each end of the bumper, then hold a card far below each drop sensor and take it away. Everything must stop each time, and start again only when you tell it to.
   - Tip up the back by about 10°, then the front, then each side, with the brush turning and your hands well clear of it. The brush must stop each time, and stay stopped when it's level again.
   - Hold the brush still with a piece of wood, never your hand. It must stop by itself in under a second.

40. **Close the lid**
   - Switch off and unplug the bank first.
   - Stick foam tape on the rim. Join the button's plug, and tie every wire clear of both servos.
   - Use twelve M4 × 12 screws. All of them matter, since the handle lifts by the lid.

41. **Close the battery door**
   - Stick foam tape round the inside edge.
   - Push it in, slide it 3 mm to the right so that its hook catches, then turn the thumb screw. No tool needed.
   - Its two fingers hold the power bank in place.

42. **Test the heat and the stop again**
   - Set the closed robot on the same two blocks and run everything for 15 minutes, in the shade.
   - Open it. Nothing inside may be too hot to keep a finger on.
   - The brush turns freely here, so feel its motor's housing again after the first 15 minutes of real brushing. If it's too hot to touch, stop and tell us.
   - Then test the red button and the tilt stop again. Do that before every use, with the robot on the blocks and never in your hand.

43. **Get the patio ready**
   - Use it only on dry, level paving, with joints 3 to 12 mm wide. Never on a street, a slope, a deck or a roof.
   - Sweep up loose stones first, and pull out tall or rooted weeds by hand. This brush takes moss, seedlings and grit, not established roots.
   - Block every step, edge and pool with a fixed board at least 80 mm high. Block every side: it has no sensors at the back or sides, and strong sun can fool the two in front.
   - Don't use it on a hot day or leave it in the sun. The battery sits in a closed box with nothing that measures its heat.
   - Keep children, pets and bare feet at least 3 m away.

44. **Watch its first joint**
   - Never reach under it or tip it up to look while it runs, and keep fingers away from the front tires. Press the red button first.
   - Wear safety glasses and closed shoes, and stay beside the red button.
   - Let it brush one short joint, then look at it. The brush also takes out loose joint sand, so plan to sweep new sand in.
   - Stop if a paver starts to rock.

45. **Charge it outside the robot**
   - Turn the thumb screw, unplug the bank and slide it out. Charge it indoors on a hard surface, away from anything that burns, and stay nearby.
   - Never charge it inside the robot, wet, or straight after use in the sun.
   - If it swells, gets hot or gets wet, stop using it.

46. **Clean it and change the brush**
   - Take the power bank out first, every time.
   - Tip the robot on its back end, wear gloves, and pull out anything wound round the brush or wheels.
   - To change the brush, take out its M4 screw from the right, through the well.
   - Change it when it's under 90 mm across, and turn the depth screw in as it wears. Wipe the robot dry. Don't hose it.
