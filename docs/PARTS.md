# Parts to buy

Prices and stock were seen in search results on December 24, 2026. They move often, so check before you order. No link here is an affiliate link. Rows marked *est.* are estimates.

**Expect about $470 in all, plus filament.** That includes about $40 for small hardware and wire.

## Electronics

| Part | What it does | Qty | Price each | Buy | Can I swap it? |
|---|---|---|---|---|---|
| Raspberry Pi Zero 2 W, with header | Follows the joints, shows the phone page | 1 | $20.75 | [PiShop](https://www.pishop.us/product/raspberry-pi-zero-2w-with-headers/) or [SparkFun](https://www.sparkfun.com/raspberry-pi-zero-2-w-with-headers.html) | No |
| Raspberry Pi Pico 2 W, with headers | Runs the motors and the stops | 1 | $8.80 | [SparkFun](https://www.sparkfun.com/raspberry-pi-pico-2-w-with-headers.html) | A Pico 2 with headers also works |
| Camera Module 3 **Wide** | Sees the joint | 1 | $38.50 | [Adafruit 5658](https://www.adafruit.com/product/5658) or [PiShop](https://www.pishop.us/product/raspberry-pi-camera-module-3-wide/) | Only the Wide one |
| Pi Zero camera cable | Joins camera and Pi | 1 | $5.95 | [Adafruit 3157](https://www.adafruit.com/product/3157) | Any 22-pin to 15-pin cable |
| 25 mm gearmotor with encoder, 12 V, 82 rpm (25SG-370CA-103-EN) | Drives a wheel | 4 | $9.75 | [RobotShop](https://robotshop.com/products/e-s-motor-25dx54l-12v-gear-motor-w-magnetic-encoder-82-rpm) | Same size and 4 mm D shaft. Set `counts_per_turn` to match |
| 37 mm gearmotor with encoder, 12 V, 30:1 | Turns the brush | 1 | $52 *est.* | [Pololu 4752](https://www.pololu.com/product/4752) | No |
| TB6612 motor driver | One for each side's wheels | 2 | $6.95 | [Adafruit 2448](https://www.adafruit.com/products/2448) | Other TB6612 boards have a different pin order |
| DRV8871 motor driver | Powers the brush | 1 | $7.50 | [Adafruit 3190](https://www.adafruit.com/products/3190) | No. **Its limit resistor must be changed**: see Assembly |
| INA219 current sensor | Feels a jammed brush | 1 | $9.95 | [Adafruit 904](https://www.adafruit.com/products/904) | Must have a 0.1 Ω resistor |
| LSM6DSOX motion sensor | Heading, tilt and lifting | 1 | $11.95 | [Adafruit 4438](https://www.adafruit.com/products/4438) | No |
| VL53L0X distance sensor | Feels for an edge in front | 2 | $14.95 *est.* | [Adafruit 3317](https://www.adafruit.com/product/3317) | Must have its XSHUT pin |
| USB-C PD trigger, set to 9 V | Asks the power bank for 9 V | 1 | $9.95 | [Adafruit 5991](https://www.adafruit.com/product/5991) | Set it to 9 V, then measure it |
| MP1584 step-down module | Makes 5 V: one for the Pi, one for the servos | 2 | $4 *est.* | [ProtoSupplies](https://protosupplies.com/product/mp1584-mini-adjustable-dc-dc-step-down-module/) | Set each to 5.0 V first |
| 30 W power bank, 20,000 mAh, 9 V at 3 A (Anker A1384) | Runs everything | 1 | $45 *est.* | [Amazon search](https://www.amazon.com/s?k=Anker+A1384+power+bank) | Up to 154 × 72 × 29 mm, sockets on a short side. **Measure it, and check its serial number for recalls** |
| MG90S metal-gear servo | One lifts the brush, one slides it | 2 | $5.49 | [ProtoSupplies](https://protosupplies.com/product/servo-motor-micro-mg90s/) | Metal gears only |
| 16 mm latching red stop button, normally closed, 5 A | Cuts motor power | 1 | $7.95 | [eBay](https://www.ebay.com/itm/296179041246) | Must latch, have a normally closed pair, and be 30 mm deep or less |
| KW12-3 micro switch with roller | Bumper | 2 | $1 *est.* | [Amazon search](https://www.amazon.com/s?k=KW12-3+micro+switch+roller) | 20 × 10 × 6.4 mm |
| KCD1 rocker switch, 6 A | Main switch | 1 | $1 *est.* | Any electronics store | 19 × 13 mm hole |
| White COB LED strip, 5 V, 8 mm wide, silicone-coated (IP65) | Lights the shade under the hood | 1 | $8 *est.* | [Amazon search](https://www.amazon.com/s?k=5v+cob+led+strip+8mm+ip65+white) | Two pieces of about 25 mm |

The Pi Zero 2 W was [sold out at many US shops](https://atomiccreations.co/blogs/news/raspberry-pi-price-increase) in December 2026. Check stock on it first, and don't pay scalper prices.

## Mechanical

| Part | What it does | Qty | Price each | Buy | Can I swap it? |
|---|---|---|---|---|---|
| Nylon wheel brush, 100 mm across, 12 mm wide, 0.5 mm bristles, 20 mm hole | Brushes the joint | 1 | $20 *est.* | [Hoffmann 570335 100X12](https://hoffmann-group.com/US/en/hus/p/570335-100X12) or [McMaster nylon wheel brushes](https://www.mcmaster.com/nylon-wheel-brushes) | 98 to 101 mm across, 10 to 13 mm wide. A smaller hole must be opened to 20 mm. **Nylon only, never wire: broken wires fly off** |
| 1.9 in rock crawler wheels and tires, 12 mm hex, set of 4 | Wheels | 1 | $40 to $70 | [Walmart, 118 mm](https://www.walmart.com/ip/16597003121) or [Toytooth, 120 mm](https://toytooth.com/products/12mm-hex-1-9-beadlock-wheels-and-tires-height-120mm-4-72inch-with-foam-inserts-for-1-10-rc-crawler-axial-scx10-90047-scx10-ii) | **118 to 120 mm across, no more**, and up to 46 mm wide |
| 12 mm hex adapter for a 4 mm shaft, pair | Wheels to motors | 2 | $6.95 *est.* | [Pololu 2684](https://www.pololu.com/product/2684) | 18 mm long |
| 12 mm hex adapter for a 6 mm shaft, pair | Brush to motor. You use one | 1 | $6.95 | [Pololu 2686](https://www.pololu.com/product/2686) | 20 mm long |
| igus RJ4JP-01-08 bushing | Slides and tips the brush arm | 2 | $2.95 | [Ultimate 3D Printing Store](https://ultimate3dprintingstore.com/products/igus-drylin-rj4jp-01-08-bearing-1-piece?variant=11497751493) | Plastic only |
| 8 mm **stainless** rod, 300 mm | The arm hangs on it | 1 | $6 *est.* | [Amazon search](https://www.amazon.com/s?k=8mm+304+stainless+rod) | You cut it to length |
| Clear acrylic, 2 mm, 50 × 34 mm | Camera window | 1 | $4 *est.* | Any plastics or hobby shop | |
| EPDM or neoprene rubber sheet, 2 mm | Skirt that keeps grit in | 1 | $10 *est.* | [Amazon search](https://www.amazon.com/s?k=EPDM+rubber+sheet+2mm) | Four strips 22 mm tall |
| Soft EVA or neoprene foam, 10 mm, self-adhesive, 312 × 36 mm | Bumper pad | 1 | $6 *est.* | Any craft store | |
| Light spring, 7 mm outside, 0.5 mm wire, 10 mm long | Bumper | 2 | $1 *est.* | Any hardware store | |

## From any hardware or electronics shop

Stainless screws, please: it lives outdoors.

| Part | Qty |
|---|---|
| M4 cap screws: 8 mm × 1, 10 mm × 1, 12 mm × 22, 16 mm × 4, 20 mm × 2, 30 mm × 2 | 32 |
| M4 × 20 flat-head screw | 1 |
| M4 × 12 thumb screw | 1 |
| M4 nut | 3 |
| M5 × 16 cap screw and nut | 2 |
| M3 cap screws: 8 mm × 8, 16 mm × 2 | 10 |
| M3 flat-head screws: 6 mm × 14, 10 mm × 7 | 21 |
| M2 × 14 cap screw and nut | 4 |
| M2 × 6 self-tapping screw | 4 |
| M2.5 × 6 self-tapping screw | 44 |
| M3 heat-set insert, 4 to 5 mm long, for a 4 mm hole | 22 |
| M4 heat-set insert, 6 to 8 mm long, for a 5.6 mm hole | 30 |
| 62 kΩ resistor, 0805 size, or the nearest value | 1 |
| Inline mini blade fuse holder with 4 A fuses | 1 |
| 5-way lever connector, such as Wago 221-415 | 4 |
| Right-angle USB-C to USB-C cable, 200 to 300 mm, 60 W | 1 |
| microSD card, 16 GB or more | 1 |
| 20 kΩ and 10 kΩ resistor | 3 each |
| 470 µF, 25 V capacitor | 3 |
| 2-pin power plug and socket, 5 A | 1 |
| 6-pin and 5-pin plugs and sockets, such as JST | 5 and 2 |
| Rubber grommets for a 10 mm, an 8 mm and a 7 mm hole | 2, 1, 1 |
| Braided fishing line, 20 kg | 150 mm |
| Stranded wire: 18 AWG, 20 AWG and 26 AWG | 2 m, 4 m, 8 m |
| Closed-cell foam tape, 5 mm wide, 2 mm thick | 2 m |
| Rubber contact adhesive, neutral-cure silicone, medium threadlocker, heat-shrink, cable ties | a little |

A few more of each small screw is wise: these counts come from the 3D model.

## Filament

**PETG or ASA**, about 1.4 kg in three colors. PLA softens in the sun.
