"""Provider-neutral planning boundary. Model output is data, never executable code."""
import argparse
import json
import subprocess
import tempfile
from pathlib import Path

from .capabilities import describe, require_capabilities
from .spec import load_v2


def response_schema(request):
    """Native authoring envelope with the engine's canonical v2 schemas."""
    registry=request["registry"]
    supported=[name for name,value in registry["capabilities"].items() if value["status"]=="supported"]
    brief={"type":"object","properties":{
        "prompt":{"type":"string","enum":[request["prompt"]]},
        "required_capabilities":{"type":"array","items":{"type":"string","enum":supported}},
        "limitations":{"type":"array","items":{"type":"string"}}},
        "required":["prompt","required_capabilities","limitations"],"additionalProperties":False}
    return {"type":"object","properties":{"brief":brief,
        **{key:{k:v for k,v in registry["schemas"][key].items() if k!="$schema"} for key in ("production","assets")}},
        "required":["brief","production","assets"],"additionalProperties":False}

def planning_request(prompt):
    if not isinstance(prompt,str) or not prompt.strip():
        raise ValueError("A nonempty production prompt is required")
    return {
        "contract_version":1,
        "task":"author_production",
        "prompt":prompt,
        "instructions":[
            "Return one JSON object containing brief, production and assets.",
            "The native brief is NOT the director brief. It must contain prompt (verbatim), required_capabilities (array of supported registry capability names), and limitations (array of strings).",
            "Use only supported capabilities and the supplied v2 schemas.",
            "Use stable IDs, metres, Z-up and degrees.",
            "Report approximations and unsupported requirements in brief.limitations.",
            "Every assets.assets entry must have kind exactly procedural, and no source property. Do not reference external files.",
            "Set production.asset_catalog to assets.json.",
            "Do not emit executable code or Markdown."
        ],
        "registry":describe(),
        "response_fields":["brief","production","assets"]
    }


class CommandProvider:
    """Invoke an explicitly configured trusted adapter via JSON stdin/stdout."""
    def __init__(self, argv, timeout=300):
        if not argv:
            raise ValueError("Provider command is required")
        self.argv=list(argv)
        self.timeout=timeout

    def generate(self, request):
        result=subprocess.run(self.argv,input=json.dumps(request),text=True,
                              capture_output=True,check=True,timeout=self.timeout)
        return json.loads(result.stdout)


def validate_response(request, response, root):
    if not isinstance(response,dict) or set(response)!={"brief","production","assets"}:
        raise ValueError("Provider must return brief, production and assets")
    brief=response["brief"]
    if not isinstance(brief,dict) or brief.get("prompt")!=request["prompt"]:
        raise ValueError("Brief must preserve the user prompt")
    names=brief.get("required_capabilities")
    if not isinstance(names,list) or not all(isinstance(x,str) for x in names):
        raise ValueError("Invalid capability list")
    require_capabilities(names)
    limitations=brief.get("limitations")
    if not isinstance(limitations,list) or not all(isinstance(x,str) for x in limitations):
        raise ValueError("Limitations must be a list of strings")
    if response["production"].get("asset_catalog")!="assets.json":
        raise ValueError("Planner must use assets.json")
    for asset in response["assets"]["assets"]:
        if asset.get("kind")!="procedural" or "source" in asset:
            raise ValueError("Planner v1 accepts procedural assets only")
    for material in response["assets"]["materials"]:
        if material.get("maps"):
            raise ValueError("Planner v1 does not accept external texture maps")
    root=Path(root)
    for key in ("brief","production","assets"):
        (root/(key+".json")).write_text(json.dumps(response[key],indent=2,allow_nan=False)+"\n")
    load_v2(root/"production.json")


class ExternalAgentProvider:
    """Accept a response authored by a chat agent, without invoking another model."""
    def __init__(self, response):
        self.response=response

    def generate(self, request):
        return self.response


def compile_project(prompt, provider, destination):
    destination=Path(destination).resolve()
    if destination.exists():
        raise FileExistsError(str(destination))
    request=planning_request(prompt)
    response=provider.generate(request)
    destination.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=destination.parent) as tmp:
        staging=Path(tmp)/"project"
        staging.mkdir()
        validate_response(request,response,staging)
        destination.mkdir()
        try:
            for path in staging.iterdir():
                (destination/path.name).write_bytes(path.read_bytes())
        except Exception:
            import shutil
            shutil.rmtree(destination)
            raise
    return destination


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest="action",required=True)
    p=sub.add_parser("request")
    p.add_argument("prompt")
    p=sub.add_parser("compile")
    p.add_argument("prompt")
    p.add_argument("--destination",type=Path,required=True)
    p.add_argument("--backend",choices=["command","ollama","openai-compatible"],default="command")
    p.add_argument("--model")
    p.add_argument("--base-url")
    p.add_argument("--timeout",type=float,default=300)
    p.add_argument("--provider",nargs=argparse.REMAINDER)
    p=sub.add_parser("import",help="Validate and import an external chat agent's JSON response")
    p.add_argument("prompt")
    p.add_argument("response",type=Path,help="Response JSON file; use - for stdin")
    p.add_argument("--destination",type=Path,required=True)
    args=parser.parse_args()
    if args.action=="request":
        print(json.dumps(planning_request(args.prompt),indent=2))
    elif args.action=="import":
        import sys
        try:
            response=json.load(sys.stdin) if str(args.response)=="-" else json.loads(args.response.read_text())
            print(compile_project(args.prompt,ExternalAgentProvider(response),args.destination))
        except (ValueError, OSError, TypeError, KeyError) as exc:
            parser.exit(2,f"Import failed: {exc}\n")
    else:
        from .providers import create_provider, ProviderError
        try:
            if args.backend=="command":
                provider=CommandProvider(args.provider,args.timeout)
            else:
                if not args.model:
                    parser.error("--model is required for HTTP providers")
                provider=create_provider(args.backend,args.model,args.base_url,args.timeout)
            print(compile_project(args.prompt,provider,args.destination))
        except (ProviderError, ValueError, OSError, subprocess.SubprocessError) as exc:
            parser.exit(2,f"Planning failed: {exc}\n")


if __name__=="__main__":
    main()
