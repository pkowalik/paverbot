# Contributing

The most useful thing right now is a **built robot, and before-and-after photos of real joints**.

- **Built one:** open an issue with photos and how the bench tests went.
- **Have a patio and a camera?** Photos taken straight down from about 4 in (10 cm), in sun and shade, help test the line finder.
- **Something doesn't fit:** open an issue with the part name, your printer and a photo.
- **Good first projects:** fenders over the front tires, an edge sensor at the back, a vented brush motor, and brick patterns.
- **Code:** run the tests first.

```bash
pip install "./software[dev]"
cd software
python -m pytest
```

- **Changing when the robot stops?** Those rules are in `firmware/main.py` and `software/paverbot/job.py`, and each has a test. Keep it that way.
- **Changed a part:** include both the STEP and STL files, and check that it still prints on a 210 × 210 mm bed.
