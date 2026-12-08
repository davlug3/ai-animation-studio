"""Shared declarative controls for native render parameters."""
FIELDS=[
 {"path":["fps"],"label":"Frames per second","min":1,"max":120,"step":1},
 {"path":["resolution",0],"label":"Width","min":16,"max":8192,"step":1},
 {"path":["resolution",1],"label":"Height","min":16,"max":8192,"step":1},
 {"path":["render","samples"],"label":"Samples","min":1,"max":4096,"step":1},
 {"path":["render","denoise"],"label":"Denoise","type":"boolean"},
]
def fields():
    return FIELDS

def validate(spec):
    import math
    for field in FIELDS:
        value=spec
        try:
            for key in field["path"]: value=value[key]
        except (KeyError,IndexError,TypeError):
            raise ValueError("Missing parameter: "+field["label"])
        if field.get("type")=="boolean":
            if type(value) is not bool: raise ValueError("Expected boolean")
        elif type(value) not in (int,float) or not math.isfinite(value) or not field["min"]<=value<=field["max"] or (value-field["min"])%field["step"]:
            raise ValueError("Invalid parameter: "+field["label"])
