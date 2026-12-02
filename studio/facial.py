"""Reusable facial expression and eye waveforms, independent of Blender."""
import math

def clamp01(t):
    return max(0.,min(1.,t))

def smoothstep(t):
    t=clamp01(t)
    return t*t*(3-2*t)

def pulse(frame,center,half_width):
    """Smooth 0..1 window centred on a frame, zero outside the window."""
    if half_width<=0:return 0.
    return smoothstep(1-abs(frame-center)/half_width)

def blink(frame,period,duration,phase=0.):
    """Smooth eye closure with a raised-sine profile; repeats every period."""
    if period<=0 or duration<=0 or duration>=period:raise ValueError('Invalid blink timing')
    p=(frame-phase)%period
    if p>=duration:return 0.
    return math.sin(math.pi*p/duration)**2

def gaze(frame,frames,amplitude_deg):
    """Bounded horizontal and vertical gaze offsets in degrees."""
    if frames<=0 or not math.isfinite(amplitude_deg) or amplitude_deg<0:
        raise ValueError('Invalid gaze configuration')
    t=2*math.pi*(frame-1)/frames
    return amplitude_deg*math.sin(t),.35*amplitude_deg*math.sin(2*t)

def falloff(value,center,radius):
    """Gaussian influence used by local shape-key deltas."""
    if radius<=0:raise ValueError('Invalid falloff radius')
    return math.exp(-((value-center)/radius)**2)
