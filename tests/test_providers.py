import unittest
from unittest.mock import patch
from studio.providers import OllamaProvider, OpenAICompatibleProvider, ProviderError

class ProviderTests(unittest.TestCase):
    def test_ollama_request(self):
        p=OllamaProvider("test","http://localhost:11434")
        with patch.object(p,"post",return_value={"done":True,"message":{"content":"{\"result\":1}"}}) as post:
            self.assertEqual(p.generate({"task":"plan"}),{"result":1})
            path,payload=post.call_args.args
            self.assertEqual(path,"/api/chat")
            self.assertEqual(payload["format"],"json")
            self.assertFalse(payload["stream"])

    def test_compatible_request(self):
        p=OpenAICompatibleProvider("test","http://localhost:1234/v1")
        with patch.object(p,"post",return_value={"choices":[{"finish_reason":"stop","message":{"content":"{}"}}]}) as post:
            self.assertEqual(p.generate({}),{})
            self.assertEqual(post.call_args.args[0],"/chat/completions")

    def test_truncated_response(self):
        p=OpenAICompatibleProvider("test","http://localhost:1234/v1")
        with patch.object(p,"post",return_value={"choices":[{"finish_reason":"length"}]}):
            with self.assertRaises(ProviderError):
                p.generate({})

    def test_invalid_json(self):
        p=OllamaProvider("test","http://localhost:11434")
        with patch.object(p,"post",return_value={"done":True,"message":{"content":"not JSON"}}):
            with self.assertRaises(ProviderError):
                p.generate({})


class KiloStructuredTests(unittest.TestCase):
    def test_native_contract_schema(self):
        from studio.providers import KiloProvider
        from studio.planner import planning_request
        p=KiloProvider("test",api_key="test")
        req=planning_request("A cube")
        with patch.object(p,"post",return_value={"choices":[{"finish_reason":"stop","message":{"content":"{}"}}]}) as post:
            p.generate(req)
        schema=post.call_args.args[1]["response_format"]["json_schema"]["schema"]
        b=schema["properties"]["brief"]
        self.assertIn("required_capabilities",b["required"])
        self.assertEqual(b["properties"]["prompt"]["enum"],["A cube"])
        self.assertNotIn("director.prompt_compiler",b["properties"]["required_capabilities"]["items"]["enum"])
        self.assertEqual(schema["properties"]["production"]["required"],req["registry"]["schemas"]["production"]["required"])

    def test_native_schema_rejection_uses_envelope(self):
        from studio.providers import KiloProvider
        from studio.planner import planning_request
        p=KiloProvider("test",api_key="test")
        req=planning_request("A cube")
        with patch.object(p,"post",side_effect=[ProviderError("Provider returned HTTP 400"),{"choices":[{"finish_reason":"stop","message":{"content":"{}"}}]}]) as post:
            p.generate(req)
        self.assertEqual(post.call_count,2)
        schema=post.call_args.args[1]["response_format"]["json_schema"]["schema"]
        self.assertEqual(schema["properties"]["production"],{"type":"object"})
        self.assertIn("required_capabilities",schema["properties"]["brief"]["required"])
