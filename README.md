# SPD-SX PRO serial protocol

## What

A library ([spdsx.py](./spdsx.py)) to speak to your SPD-SX Pro device from
Python, and an application of that library
([link_all_kits.py](link_all_kits.py)) that puts triggers and pads into a single
pad link group across all kits. 

Claude and I spent a few hours reverse-engineering the serial protocol spoken by
the SPD-SX Pro device and writing the code you see here.

https://claude.ai/share/badeec81-5140-4cb1-bea4-ce4766d04a68

## Why

If you buy, say, a KT-10 kick pedal trigger and plug it into one of the trigger
jacks, you then have to manually associate that trigger with whatever pad (pad 7
by convention) you want triggered by the pedal _for every kit, one by one_. I
didn't have time for that, so I spent 5 times as long and many dollars more in
Claude credits to do this instead.
