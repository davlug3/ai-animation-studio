"""JSON planning adapters for explicitly configured HTTP model endpoints."""
import json
import os
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError


class ProviderError(RuntimeError):
    pass


class HTTPProvider:
    def __init__(self, model, base_url, api_key=None, timeout=300):
        if not model.strip():
            raise ValueError("Model name is required")
        self.model=model
        self.base_url=base_url.rstrip("/")
        self.api_key=api_key
        self.timeout=timeout

    def post(self, path, payload):
        headers={"Content-Type":"application/json","Accept":"application/json"}
        if self.api_key:
            headers["Authorization"]="Bearer "+self.api_key
        req=Request(self.base_url+path,data=json.dumps(payload).encode(),headers=headers,method="POST")
        try:
            with urlopen(req,timeout=self.timeout) as response:
                return json.load(response)
        except HTTPError as exc:
            raise ProviderError(f"Provider returned HTTP {exc.code}") from None
        except (URLError, TimeoutError, ValueError) as exc:
            raise ProviderError("Provider unavailable or returned invalid JSON") from None

    @staticmethod
    def messages(request):
        return [{"role":"system","content":"You are a Blender production planner. Follow the supplied capability contract. Return a single JSON object, not Markdown or executable code."},
                {"role":"user","content":json.dumps(request,separators=(",",":"))}]

    @staticmethod
    def decode(content):
        try:
            result=json.loads(content)
            if not isinstance(result,dict):
                raise ValueError()
            return result
        except (TypeError,ValueError):
            raise ProviderError("Model did not return a JSON object") from None


class OllamaProvider(HTTPProvider):
    def generate(self, request):
        result=self.post("/api/chat",{"model":self.model,"messages":self.messages(request),"stream":False,"format":"json"})
        if result.get("done") is not True or result.get("done_reason")=="length":
            raise ProviderError("Ollama response incomplete")
        return self.decode(result.get("message",{}).get("content"))


class OpenAICompatibleProvider(HTTPProvider):
    def generate(self, request):
        result=self.post("/chat/completions",{"model":self.model,"messages":self.messages(request),"stream":False,"response_format":{"type":"json_object"}})
        choices=result.get("choices",[])
        if not choices or choices[0].get("finish_reason")!="stop":
            raise ProviderError("Chat completion incomplete or refused")
        return self.decode(choices[0].get("message",{}).get("content"))


def create_provider(kind, model, base_url=None, timeout=300):
    if kind=="ollama":
        return OllamaProvider(model,base_url or os.getenv("OLLAMA_HOST") or "http://127.0.0.1:11434",timeout=timeout)
    if kind=="openai-compatible":
        return OpenAICompatibleProvider(model,base_url or os.getenv("OPENAI_BASE_URL") or "https://api.openai.com/v1",os.getenv("OPENAI_API_KEY"),timeout)
    raise ValueError("Unsupported provider: "+kind)
