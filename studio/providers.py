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
    def generate_messages(self, system, user, max_tokens=4096):
        result=self.post("/api/chat",{"model":self.model,"messages":[{"role":"system","content":system},{"role":"user","content":user}],"stream":False,"format":"json"})
        if result.get("done") is not True or result.get("done_reason")=="length":
            raise ProviderError("Ollama response incomplete")
        return self.decode(result.get("message",{}).get("content"))

    def generate(self, request):
        messages=self.messages(request)
        return self.generate_messages(messages[0]["content"],messages[1]["content"])


class OpenAICompatibleProvider(HTTPProvider):
    def generate_messages(self, system, user, max_tokens=4096):
        result=self.post("/chat/completions",{"model":self.model,"messages":[{"role":"system","content":system},{"role":"user","content":user}],"stream":False,"response_format":{"type":"json_object"}})
        choices=result.get("choices",[])
        if not choices or choices[0].get("finish_reason")!="stop":
            raise ProviderError("Chat completion incomplete or refused")
        return self.decode(choices[0].get("message",{}).get("content"))

    def generate(self, request):
        messages=self.messages(request)
        return self.generate_messages(messages[0]["content"],messages[1]["content"])


class ClaudeProvider:
    """Anthropic Claude messages API adapter (optional, key from environment)."""
    def __init__(self, model, base_url=None, api_key=None, timeout=300):
        self.model=model
        self.base_url=(base_url or os.getenv("ANTHROPIC_BASE_URL") or "https://api.anthropic.com/v1").rstrip("/")
        self.api_key=api_key or os.getenv("ANTHROPIC_API_KEY")
        self.timeout=timeout

    def generate_messages(self, system, user, max_tokens=4096):
        payload={"model":self.model,"max_tokens":max_tokens,"system":system,"messages":[{"role":"user","content":user}]}
        headers={"Content-Type":"application/json","Accept":"application/json","anthropic-version":"2023-06-01"}
        if self.api_key: headers["x-api-key"]=self.api_key
        req=Request(self.base_url+"/messages",data=json.dumps(payload).encode(),headers=headers,method="POST")
        try:
            with urlopen(req,timeout=self.timeout) as response: result=json.load(response)
        except HTTPError as exc: raise ProviderError(f"Provider returned HTTP {exc.code}") from None
        except (URLError,TimeoutError,ValueError): raise ProviderError("Provider unavailable or returned invalid JSON") from None
        if result.get("stop_reason") not in ("end_turn","stop_sequence"): raise ProviderError("Claude response incomplete or refused")
        content="".join(part.get("text","") for part in result.get("content",[]) if part.get("type")=="text")
        return HTTPProvider.decode(content)

    def generate(self, request):
        messages=HTTPProvider.messages(request)
        return self.generate_messages(messages[0]["content"],json.dumps(request,separators=(",",":")))


class ChatGPTProvider(OpenAICompatibleProvider):
    """ChatGPT/OpenAI alias for an explicitly configured OpenAI-compatible endpoint."""
    def __init__(self, model, base_url=None, api_key=None, timeout=300):
        super().__init__(model,(base_url or os.getenv("OPENAI_BASE_URL") or "https://api.openai.com/v1").rstrip("/"),api_key or os.getenv("OPENAI_API_KEY"),timeout)


class KiloProvider(OpenAICompatibleProvider):
    """Kilo AI Gateway provider. OpenAI-compatible chat completions at
    ai-gateway.kilo.ai/api/v1 with Bearer token auth. Supports BYOK routing
    through the gateway to hundreds of models."""

    def __init__(self, model, base_url=None, api_key=None, timeout=300):
        super().__init__(
            model,
            (base_url or os.getenv("KILO_BASE_URL") or "https://ai-gateway.kilo.ai/api/v1").rstrip("/"),
            api_key or os.getenv("KILO_API_KEY") or os.getenv("KILOCODE_API_KEY"),
            timeout,
        )


    def generate(self, request):
        if request.get("contract") == "reeler.director.plan.v1":
            from .director_planning import response_schema
            schema=response_schema(request["brief"]["mode"])
            name="director_plan"
        elif request.get("task") == "author_production":
            from .planner import response_schema
            schema=response_schema(request)
            name="native_production"
        else:
            return super().generate(request)
        messages=self.messages(request)
        payload={"model":self.model,"messages":messages,"stream":False,
            "max_tokens":8192 if name=="native_production" else 4096,"response_format":{"type":"json_schema","json_schema":{"name":name,"strict":True,"schema":schema}}}
        try:
            result=self.post("/chat/completions",payload)
        except ProviderError as exc:
            if name!="native_production" or str(exc)!="Provider returned HTTP 400":
                raise
            # Some gateways reject the complete engine schema. Keep the
            # strict native envelope and validate the full engine schemas locally.
            import logging
            logging.getLogger(__name__).warning("Gateway rejected full native schema; trying bounded envelope")
            envelope={"type":"object","properties":{"brief":schema["properties"]["brief"],"production":{"type":"object"},"assets":{"type":"object"}},"required":["brief","production","assets"],"additionalProperties":False}
            payload["response_format"]["json_schema"]["schema"]=envelope
            result=self.post("/chat/completions",payload)
        choices=result.get("choices",[])
        if not choices or choices[0].get("finish_reason")!="stop":
            raise ProviderError("Chat completion incomplete or refused")
        return self.decode(choices[0].get("message",{}).get("content"))


def generate_json(kind, model, system, user, base_url=None, api_key=None, timeout=60, max_tokens=2048):
    """Generate one JSON object from a provider using custom system/user text.

    This is a narrow helper for optional UI conveniences. It does not change the
    production planning contract used by ``create_provider``. Callers must never
    return or log the raw ``api_key``.
    """
    if kind=="ollama":
        provider=OllamaProvider(model,base_url or os.getenv("OLLAMA_HOST") or "http://127.0.0.1:11434",timeout=timeout)
        return provider.generate_messages(system,user,max_tokens=max_tokens)
    if kind in ("openai","openai-compatible","chatgpt"):
        provider=OpenAICompatibleProvider(model,base_url or os.getenv("OPENAI_BASE_URL") or "https://api.openai.com/v1",api_key,timeout)
        return provider.generate_messages(system,user,max_tokens=max_tokens)
    if kind=="claude":
        provider=ClaudeProvider(model,base_url,api_key,timeout)
        return provider.generate_messages(system,user,max_tokens=max_tokens)
    if kind in ("kilo","kilo-gateway","kilocode"):
        provider=KiloProvider(model,base_url,api_key,timeout)
        return provider.generate_messages(system,user,max_tokens=max_tokens)
    raise ValueError("Unsupported suggestion provider: "+kind)


def create_provider(kind, model, base_url=None, timeout=300):
    if kind=="ollama":
        return OllamaProvider(model,base_url or os.getenv("OLLAMA_HOST") or "http://127.0.0.1:11434",timeout=timeout)
    if kind in ("openai-compatible","chatgpt"):
        if kind=="chatgpt":
            return ChatGPTProvider(model,base_url,os.getenv("OPENAI_API_KEY"),timeout)
        return OpenAICompatibleProvider(model,base_url or os.getenv("OPENAI_BASE_URL") or "https://api.openai.com/v1",os.getenv("OPENAI_API_KEY"),timeout)
    if kind=="claude":
        return ClaudeProvider(model,base_url,os.getenv("ANTHROPIC_API_KEY"),timeout)
    if kind in ("kilo","kilo-gateway","kilocode"):
        return KiloProvider(model,base_url,os.getenv("KILO_API_KEY") or os.getenv("KILOCODE_API_KEY"),timeout)
    raise ValueError("Unsupported provider: "+kind)
