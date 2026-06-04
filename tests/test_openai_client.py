import json
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from llm_trpg.client import OpenAICompatibleClient


class FakeOpenAIHandler(BaseHTTPRequestHandler):
    requests = []
    models_payload = {"data": [{"id": "first-model"}, {"id": "second-model"}]}

    def do_GET(self):
        if self.path == "/v1/models":
            self._send_json(self.models_payload)
        else:
            self.send_error(404)

    def do_POST(self):
        length = int(self.headers.get("Content-Length", "0"))
        body = json.loads(self.rfile.read(length).decode("utf-8"))
        self.requests.append({"path": self.path, "body": body})
        if self.path == "/v1/chat/completions":
            self._send_json(
                {
                    "choices": [
                        {
                            "message": {
                                "role": "assistant",
                                "content": "The old school creaks in reply.",
                            }
                        }
                    ]
                }
            )
        else:
            self.send_error(404)

    def log_message(self, format, *args):
        return

    def _send_json(self, payload):
        raw = json.dumps(payload).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)


class OpenAIClientTests(unittest.TestCase):
    def setUp(self):
        FakeOpenAIHandler.requests = []
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), FakeOpenAIHandler)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        host, port = self.server.server_address
        self.base_url = f"http://{host}:{port}/v1"

    def tearDown(self):
        self.server.shutdown()
        self.thread.join(timeout=2)
        self.server.server_close()

    def test_discovers_first_available_model(self):
        client = OpenAICompatibleClient(self.base_url)

        self.assertEqual(client.discover_model(), "first-model")

    def test_chat_completion_uses_openai_compatible_shape(self):
        client = OpenAICompatibleClient(self.base_url)

        content = client.chat(
            model="first-model",
            messages=[
                {"role": "system", "content": "You are a GM."},
                {"role": "user", "content": "I open the door."},
            ],
            temperature=0.2,
        )

        self.assertEqual(content, "The old school creaks in reply.")
        self.assertEqual(FakeOpenAIHandler.requests[0]["path"], "/v1/chat/completions")
        self.assertEqual(FakeOpenAIHandler.requests[0]["body"]["model"], "first-model")
        self.assertEqual(FakeOpenAIHandler.requests[0]["body"]["messages"][1]["role"], "user")

    def test_empty_model_list_is_clear_failure(self):
        FakeOpenAIHandler.models_payload = {"data": []}
        client = OpenAICompatibleClient(self.base_url)

        with self.assertRaisesRegex(RuntimeError, "No models"):
            client.discover_model()

        FakeOpenAIHandler.models_payload = {"data": [{"id": "first-model"}]}


if __name__ == "__main__":
    unittest.main()
