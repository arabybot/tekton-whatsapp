"""The task's own script, taken out of the YAML, against a stand-in for ArabyBot's API."""
import http.server
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import threading
import unittest

TASK = pathlib.Path(__file__).resolve().parent.parent / "task" / "whatsapp-notify" / "1.0.0" / "whatsapp-notify.yaml"
SCRIPT = "\n".join(line[8:] for line in TASK.read_text(encoding="utf-8").split("      script: |\n")[1].split("\n"))
RUN = {
    "ARABYBOT_KEY": "abk_test\n", "STATUS": "Failed", "ONLY_FAILURES": "false", "PIPELINE": "shop", "DETAILS": 'main: add "Meeza"\n cards', "LINK": "",
    "TEMPLATE": "", "LANGUAGE_CODE": "en", "FROM_NUMBER": "", "RUN": "uid1",
}


class ArabyBot(http.server.BaseHTTPRequestHandler):
    answers, got = [], []

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        self.got.append((self.path, self.headers["Authorization"], body))
        status, answer = self.answers.pop(0) if self.answers else (200, {"success": True})
        self.send_response(status)
        if status == 302:
            self.send_header("Location", "/elsewhere")
        self.end_headers()
        self.wfile.write(json.dumps(answer).encode())

    def log_message(self, *_):
        pass


class Script(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), ArabyBot)
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.folder = tempfile.TemporaryDirectory()
        cls.script = pathlib.Path(cls.folder.name) / "send.py"
        cls.script.write_text(SCRIPT, encoding="utf-8")

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.folder.cleanup()

    def setUp(self):
        ArabyBot.answers, ArabyBot.got = [], []

    def run_it(self, *phones, code=0, **settings):
        env = {**RUN, "API": "http://127.0.0.1:%d/v1/" % self.server.server_address[1], "PATH": os.environ["PATH"], "PYTHONUTF8": "1", **settings}
        done = subprocess.run([sys.executable, str(self.script), *phones], env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=60)
        said = done.stdout.decode()
        self.assertEqual(done.returncode, code, said)
        self.assertNotIn("abk_test", said)
        return said

    def test_a_text(self):
        self.assertEqual(self.run_it("+20 100-123-4567"), "sent to 2010...567\n")
        path, key, body = ArabyBot.got[0]
        self.assertEqual((path, key), ("/v1/messages/text", "Bearer abk_test"))
        self.assertEqual(body, {"to": "201001234567", "reference": "tekton-uid1-201001234567", "text": '[FAILED] shop\n\nmain: add "Meeza" cards'})

    def test_a_template_to_two_people(self):
        self.run_it("201001234567", "00966501234567, 201001234567", TEMPLATE="build", LANGUAGE_CODE="ar", STATUS="Succeeded", LINK="https://ci.example.com/1", FROM_NUMBER="+20 111")
        self.assertEqual([body["to"] for _, _, body in ArabyBot.got], ["201001234567", "966501234567"])
        path, _, body = ArabyBot.got[0]
        self.assertEqual(path, "/v1/messages/template")
        self.assertEqual(body["variables"], ["[PASSED] shop", 'main: add "Meeza" cards https://ci.example.com/1'])
        self.assertEqual((body["template"], body["language"], body["from"]), ("build", "ar", "20111"))

    def test_only_failures(self):
        for status in ("Succeeded", "Completed"):
            self.assertIn("nothing was sent", self.run_it("201001234567", ONLY_FAILURES="true", STATUS=status))
        self.assertEqual(ArabyBot.got, [])
        self.run_it("201001234567", ONLY_FAILURES="true")
        self.assertEqual(len(ArabyBot.got), 1)

    def test_nothing_to_say_and_no_status(self):
        self.run_it("201001234567", TEMPLATE="build", STATUS="", DETAILS="")
        self.assertEqual(ArabyBot.got[0][2]["variables"], ["shop", "-"])

    def test_long_details_keep_the_link(self):
        self.run_it("201001234567", TEMPLATE="build", DETAILS="x" * 2000, LINK="https://ci.example.com/1")
        details = ArabyBot.got[0][2]["variables"][1]
        self.assertLessEqual(len(details), 600)
        self.assertTrue(details.endswith("… https://ci.example.com/1"))

    def test_a_busy_server_gets_the_same_reference_again(self):
        ArabyBot.answers = [(503, {}), (200, {"success": True})]
        self.assertIn("sent to", self.run_it("201001234567"))
        self.assertEqual(len({body["reference"] for _, _, body in ArabyBot.got}), 1)
        self.assertEqual(len(ArabyBot.got), 2)

    def test_refusals_fail_the_task(self):
        ArabyBot.answers = [(401, {"message_en": "The API key is not valid."})]
        self.assertIn("(401) The API key is not valid.", self.run_it("201001234567", code=1))
        self.assertIn("country code", self.run_it("12345", code=1))
        self.run_it("", code=1)

    def test_the_key_is_never_sent_on(self):
        ArabyBot.answers = [(302, {})]
        self.run_it("201001234567", code=1)
        self.assertEqual(len(ArabyBot.got), 1)


if __name__ == "__main__":
    unittest.main()
