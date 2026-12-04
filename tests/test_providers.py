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
