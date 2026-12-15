"""Original analytic stereo calibration fixture, not a human recording."""
import struct,wave
left=[0,32767,32767,0,-32768,-32768,-32768,0]
right=[8192,-8192]*4
with wave.open('calibration.wav','wb') as f:
    f.setparams((2,2,8000,0,'NONE','not compressed'))
    f.writeframes(b''.join(struct.pack('<hh',l,r) for l,r in zip(left,right)))
