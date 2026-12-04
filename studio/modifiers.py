"""Ordered, editable mesh modifier stacks; targets are local asset parts."""

FIELDS = {
    "solidify": ({"thickness"}, {"offset"}),
    "subdivision": ({"levels"}, {"mode"}),
    "boolean": ({"target","operation"}, set()),
}


def validate_modifiers(parts, require):
    graph={key:[] for key in parts}
    for key, part in parts.items():
        for mod in part.get("modifiers",[]):
            kind=mod["kind"]
            required, optional=FIELDS[kind]
            fields=set(mod)-{"kind"}
            require(required<=fields<=required|optional,key,"invalid "+kind+" modifier fields")
            if kind=="boolean":
                target=mod["target"]
                require(target in parts and target!=key,key,"invalid boolean target")
                graph[key].append(target)
    done=set()
    def visit(key,active):
        require(key not in active,key,"cyclic boolean dependency")
        if key in done:return
        for target in graph[key]:visit(target,active|{key})
        done.add(key)
    for key in parts:visit(key,set())


def configure_modifiers(obj, specs, meshes):
    for i,s in enumerate(specs):
        kind=s["kind"]
        mod=obj.modifiers.new(f"{i+1:02d} {kind}",{"solidify":"SOLIDIFY","subdivision":"SUBSURF","boolean":"BOOLEAN"}[kind])
        if kind=="solidify":
            mod.thickness=s["thickness"]
            mod.offset=s.get("offset",0)
            mod.use_even_offset=True
        elif kind=="subdivision":
            mod.levels=mod.render_levels=s["levels"]
            mod.subdivision_type=s.get("mode","CATMULL_CLARK")
        else:
            mod.operation=s["operation"]
            mod.solver="EXACT"
            mod.object=meshes[s["target"]]
