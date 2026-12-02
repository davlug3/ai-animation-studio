"""Pure-Python contact transition and two-bone geometry helpers."""
import math

def smoothstep(t):
    t=max(0.,min(1.,t))
    return t*t*(3-2*t)

def transition_weight(distance, radius):
    return smoothstep(1-distance/radius) if radius>0 else 0.

def knee_geometry(distance, upper, lower):
    """Distance along hip-ankle axis and perpendicular bend height."""
    if not abs(upper-lower)<distance<upper+lower:
        raise ValueError("ankle outside leg reach")
    along=(upper**2-lower**2+distance**2)/(2*distance)
    return along,math.sqrt(max(0.,upper**2-along**2))
