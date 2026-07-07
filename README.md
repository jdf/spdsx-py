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

## License

MIT License

Copyright (c) 2026 Jonathan Feinberg

Permission is hereby granted, free of charge, to any person obtaining a copy of
this software and associated documentation files (the "Software"), to deal in
the Software without restriction, including without limitation the rights to
use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of
the Software, and to permit persons to whom the Software is furnished to do so,
subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS
FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR
COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER
IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN
CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.
