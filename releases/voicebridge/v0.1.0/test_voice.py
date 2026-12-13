import hashlib
import http.client
import io
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import threading
import unittest
import wave

from voice import Handler, HTTPServer, InputError, MAX_AUDIO, parse_request, synthesize, transcribe, unpack_wav


def make_wav(*, rate=16000, channels=1, size=2, frames=160):
    out = io.BytesIO()
    with wave.open(out, "wb") as f:
        f.setparams((channels, size, rate, 0, "NONE", ""))
        f.writeframes(b"\0" * channels * size * frames)
    return out.getvalue()


class VoiceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = HTTPServer(("127.0.0.1", 0), Handler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join()

    def req(self, method, path, payload=None, headers=None):
        con = http.client.HTTPConnection("127.0.0.1", self.server.server_port, timeout=10)
        try:
            con.request(method, path, payload, headers or {})
            res = con.getresponse()
            return res.status, dict(res.getheaders()), res.read()
        finally:
            con.close()

    def test_pcm(self):
        self.assertEqual(unpack_wav(make_wav()), (b"\0" * 320, 160))

    def test_audio_geometry(self):
        for kwargs in (dict(rate=8000), dict(channels=2), dict(size=1), dict(frames=0)):
            with self.subTest(kwargs=kwargs), self.assertRaises(InputError):
                unpack_wav(make_wav(**kwargs))

    def test_bad_riff(self):
        wav = make_wav()
        for data in (b"", b"not a sound file", wav[:-2], wav+b"\0", wav[:40]+struct.pack("<I",500)+wav[44:]):
            with self.subTest(data=data[:12]), self.assertRaises(InputError):
                unpack_wav(data)

    def test_duration_ceiling(self):
        with self.assertRaises(InputError):
            unpack_wav(make_wav(frames=32000), max_seconds=1)

    def test_json(self):
        self.assertEqual(parse_request(b'{"text":"hello"}'), {"text": "hello"})
        for raw in (b'{"text":"a","text":"b"}', b'{"foo":1}', b'[]', b'{"text":',
                    b'{"text":"a","url":"https://example.org"}', b'\xff'):
            with self.subTest(raw=raw), self.assertRaises(InputError):
                parse_request(raw)

    def test_silence(self):
        result = transcribe(make_wav(frames=16000))
        self.assertEqual((result["text"], result["words"]), ("", []))

    def test_three_voices(self):
        for voice in ("slt", "rms", "kal16"):
            with self.subTest(voice=voice):
                pcm, frames = unpack_wav(synthesize("Hello from Synthicsoft Labs.", voice))
                self.assertGreater(frames, 8000)
                self.assertNotEqual(pcm, b"\0" * len(pcm))

    def test_text_limits_and_types(self):
        for phrase, voice in ((" ", "slt"), ("a"*3001, "slt"), ("café", "rms"),
                              ("hello", "other"), ("hello", []), (None, "slt")):
            with self.subTest(phrase=str(phrase)[:10]), self.assertRaises(InputError):
                synthesize(phrase, voice)

    def test_health_and_routes(self):
        self.assertEqual(self.req("GET", "/health")[0], 200)
        self.assertEqual(self.req("GET", "/")[0], 404)
        self.assertEqual(self.req("POST", "/other")[0], 404)

    def test_local_host_and_origin(self):
        self.assertEqual(self.req("GET", "/health", headers={"Host":"unrelated.example"})[0], 403)
        self.assertEqual(self.req("GET", "/health", headers={"Origin":"https://unrelated.example"})[0], 403)

    def test_protocol_validation(self):
        endpoint = "/v1/transcriptions"
        self.assertEqual(self.req("POST", endpoint, b"x")[0], 415)
        self.assertEqual(self.req("POST", endpoint, b"x", {"Content-Type":"audio/wav"})[0], 422)
        self.assertEqual(self.req("POST", endpoint, b"", {"Content-Type":"audio/wav","Content-Length":str(MAX_AUDIO+1)})[0], 413)
        self.assertEqual(self.req("POST", endpoint, b"", {"Content-Type":"audio/wav","Transfer-Encoding":"chunked"})[0], 400)

    def test_http_real_audio(self):
        status, headers, raw = self.req("POST", "/v1/speech", b'{"text":"go forward ten meters"}', {"Content-Type":"application/json"})
        self.assertEqual(status, 200)
        self.assertEqual(headers["Content-Type"], "audio/wav")
        self.assertEqual(headers["X-Content-SHA256"], hashlib.sha256(raw).hexdigest())
        status, headers, body = self.req("POST", "/v1/transcriptions", raw, {"Content-Type":"audio/wav"})
        self.assertEqual(status, 200)
        result = json.loads(body)
        self.assertEqual(result["sha256"], hashlib.sha256(raw).hexdigest())
        self.assertIn("go forward", result["text"])
        for a,b in zip(result["words"], result["words"][1:]):
            self.assertLessEqual(a["end_seconds"], b["start_seconds"])

    def test_cli_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            txt, wav = Path(tmp)/"input.txt", Path(tmp)/"output.wav"
            txt.write_text("go forward ten meters")
            command = [sys.executable, "voice.py", "speak", str(txt), str(wav)]
            subprocess.run(command, check=True, capture_output=True, timeout=15)
            data = wav.read_bytes()
            rerun = subprocess.run(command, capture_output=True, timeout=15)
            self.assertEqual(rerun.returncode, 2)
            self.assertEqual(wav.read_bytes(), data)
            res = subprocess.check_output([sys.executable, "voice.py", "transcribe", str(wav)], timeout=15)
            self.assertEqual(json.loads(res)["sha256"], hashlib.sha256(data).hexdigest())

    @unittest.skipUnless(os.environ.get("VOICEBRIDGE_HUMAN_WAV"), "optional upstream speech fixture")
    def test_upstream_human_recording(self):
        raw = Path(os.environ["VOICEBRIDGE_HUMAN_WAV"]).read_bytes()
        code, _, response = self.req("POST", "/v1/transcriptions", raw, {"Content-Type":"audio/wav"})
        self.assertEqual(code, 200)
        self.assertEqual(json.loads(response)["text"], "go forward ten meters")
