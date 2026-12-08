"""Shared declarative controls for native render parameters."""
import json
from pathlib import Path
def fields():
    schema=json.loads((Path(__file__).parent/"schemas"/"production.schema.json").read_text())["properties"]
    fields=[]
    for path,label,definition in [
        (["fps"],"Frames per second",schema["fps"]),
        (["resolution",0],"Width",schema["resolution"]["items"]),
        (["resolution",1],"Height",schema["resolution"]["items"]),
        (["render","samples"],"Samples",schema["render"]["properties"]["samples"]),
        (["render","denoise"],"Denoise",schema["render"]["properties"]["denoise"])]:
        field={"path":path,"label":label}
        if definition["type"]=="boolean":field["type"]="boolean"
        else:field.update(min=definition["minimum"],max=definition["maximum"],step=1)
        fields.append(field)
    return fields

def module_registry(root):
    root=Path(root)
    return [json.loads((root/(p.name.removesuffix(".pipeline.json")+".json")).read_text()) for p in sorted(root.glob("*.pipeline.json")) if (root/(p.name.removesuffix(".pipeline.json")+".json")).is_file()]

def validate(spec):
    import math
    for field in fields():
        value=spec
        try:
            for key in field["path"]: value=value[key]
        except (KeyError,IndexError,TypeError):
            raise ValueError("Missing parameter: "+field["label"])
        if field.get("type")=="boolean":
            if type(value) is not bool: raise ValueError("Expected boolean")
        elif type(value) not in (int,float) or not math.isfinite(value) or not field["min"]<=value<=field["max"] or (value-field["min"])%field["step"]:
            raise ValueError("Invalid parameter: "+field["label"])
