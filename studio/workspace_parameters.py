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
