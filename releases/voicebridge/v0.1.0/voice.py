"""VoiceBridge: offline English ASR and TTS. Copyright 2026 Synthicsoft Labs LLC."""
import argparse
import hashlib
import io
import json
import re
import shutil
import subprocess
import sys
import tempfile
import wave
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

RATE = 16000
MAX_SECONDS = 120
MAX_AUDIO = RATE * 2 * MAX_SECONDS + 65536
MAX_TEXT = 3000
MAX_JSON = 16384
VOICES = ("slt", "rms", "kal16")


class InputError(ValueError):
    pass


class EngineError(RuntimeError):
    pass


def unpack_wav(raw, max_seconds=MAX_SECONDS):
    if not raw or len(raw) > MAX_AUDIO or raw[:4] != b"RIFF" or raw[8:12] != b"WAVE":
        raise InputError("Expected a RIFF WAV within the audio size limit.")
    if int.from_bytes(raw[4:8], "little") + 8 != len(raw):
        raise InputError("WAV length does not match its header.")
    try:
        with wave.open(io.BytesIO(raw), "rb") as f:
            if (f.getframerate(), f.getnchannels(), f.getsampwidth(), f.getcomptype()) != (RATE, 1, 2, "NONE"):
                raise InputError("WAV must be mono signed 16-bit PCM at 16000 Hz.")
            frames = f.getnframes()
            if not 0 < frames <= RATE * max_seconds:
                raise InputError(f"WAV duration must be greater than zero and at most {max_seconds} seconds.")
            samples = f.readframes(frames)
            if len(samples) != 2 * frames or f.readframes(1):
                raise InputError("WAV data is truncated or misaligned.")
    except (EOFError, wave.Error) as e:
        raise InputError("Malformed WAV data.") from e
    return samples, frames


def transcribe(raw):
    samples, frames = unpack_wav(raw)
    result = {"text": "", "language": "en-US", "duration_seconds": round(frames / RATE, 6),
              "sha256": hashlib.sha256(raw).hexdigest(), "engine": "pocketsphinx", "words": []}
    if not samples.strip(b"\0"):
        return result
    from pocketsphinx import Decoder
    decoder = Decoder(samprate=RATE, loglevel="ERROR")
    decoder.start_utt()
    decoder.process_raw(samples, False, True)
    decoder.end_utt()
    hypothesis = decoder.hyp()
    segment = []
    for word in decoder.seg() or ():
        if word.word.startswith(("<", "[")):
            continue
        start = min(frames / RATE, max(0, word.start_frame) / 100)
        end = min(frames / RATE, (word.end_frame + 1) / 100)
        segment.append({"word": re.sub(r"\(\d+\)$", "", word.word), "start_seconds": round(start, 3),
                        "end_seconds": round(max(start, end), 3)})
    result.update(text=hypothesis.hypstr if hypothesis else "", words=segment)
    return result


def synthesize(text, voice="slt"):
    if not isinstance(text, str) or not isinstance(voice, str) or voice not in VOICES:
        raise InputError("Provide text and a voice from slt, rms, or kal16.")
    if not 0 < len(text.strip()) <= MAX_TEXT or len(text) > MAX_TEXT:
        raise InputError(f"Provide 1 to {MAX_TEXT} characters of text.")
    if any(not (32 <= ord(ch) <= 126 or ch in "\n\r\t") for ch in text):
        raise InputError("Use plain ASCII English text.")
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise EngineError("Install FFmpeg with the flite filter.")
    with tempfile.TemporaryDirectory(prefix="voicebridge-") as tmp:
        d = Path(tmp)
        (d / "utterance.txt").write_bytes(text.encode("ascii"))
        try:
            result = subprocess.run([ffmpeg, "-nostdin", "-v", "error", "-f", "lavfi", "-i",
                                     f"flite=textfile=utterance.txt:voice={voice}",
                                     "-t", str(MAX_SECONDS + 1), "-ar", str(RATE), "-ac", "1",
                                     "-c:a", "pcm_s16le", "speech.wav"],
                                    cwd=d, capture_output=True, timeout=25)
        except (OSError, subprocess.TimeoutExpired) as e:
            raise EngineError("Speech synthesis could not complete.") from e
        if result.returncode:
            raise EngineError("FFmpeg synthesis failed; check that the flite filter is available.")
        raw = (d / "speech.wav").read_bytes()
        unpack_wav(raw)
        return raw


def unique_keys(pairs):
    data = {}
    for key, value in pairs:
        if key in data:
            raise InputError(f"Duplicate JSON key: {key!r}")
        data[key] = value
    return data


def parse_request(raw):
    try:
        data = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_keys)
    except (UnicodeDecodeError, json.JSONDecodeError, RecursionError) as e:
        raise InputError("Expected a UTF-8 JSON object.") from e
    if not isinstance(data, dict) or set(data) - {"text", "voice"} or "text" not in data:
        raise InputError("Provide a JSON object with text and optional voice.")
    return data


class Handler(BaseHTTPRequestHandler):
    def setup(self):
        self.request.settimeout(8)
        super().setup()

    def log_message(self, *_):
        pass

    def send_data(self, code, ctype, body, digest=None):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Connection", "close")
        if digest:
            self.send_header("X-Content-SHA256", digest)
        self.end_headers()
        self.wfile.write(body)

    def send_json(self, code, data):
        self.send_data(code, "application/json", json.dumps(data, ensure_ascii=True).encode())

    def trusted(self):
        port = self.server.server_port
        if self.headers.get_all("Host") not in ([f"127.0.0.1:{port}"], [f"localhost:{port}"]) or self.headers.get("Origin") is not None:
            self.send_json(403, {"error": "Only direct localhost API clients are accepted."})
            return False
        return True

    def do_GET(self):
        if not self.trusted():
            return
        if self.path != "/health":
            self.send_json(404, {"error": "Route not found."})
            return
        self.send_json(200, {"service": "VoiceBridge", "version": "0.1.0", "voices": VOICES, "language": "en-US"})

    def do_POST(self):
        if not self.trusted():
            return
        asr = self.path == "/v1/transcriptions"
        if not asr and self.path != "/v1/speech":
            self.send_json(404, {"error": "Route not found."})
            return
        expected = "audio/wav" if asr else "application/json"
        if self.headers.get_all("Content-Type") != [expected]:
            self.send_json(415, {"error": f"Expected Content-Type: {expected}"})
            return
        lengths = self.headers.get_all("Content-Length")
        if self.headers.get("Transfer-Encoding") or not lengths or len(lengths) != 1 or not re.fullmatch(r"[0-9]{1,10}", lengths[0]):
            self.send_json(400, {"error": "Exactly one valid Content-Length is required."})
            return
        size = int(lengths[0])
        if size > (MAX_AUDIO if asr else MAX_JSON):
            self.send_json(413, {"error": "Request exceeds the endpoint size limit."})
            return
        try:
            raw = self.rfile.read(size)
            if len(raw) != size:
                raise InputError("Incomplete request.")
            if asr:
                self.send_json(200, transcribe(raw))
            else:
                wav = synthesize(**parse_request(raw))
                self.send_data(200, "audio/wav", wav, hashlib.sha256(wav).hexdigest())
        except InputError as e:
            self.send_json(422, {"error": str(e)})
        except (EngineError, ImportError, RuntimeError):
            self.send_json(503, {"error": "Speech engine unavailable. Check the documented dependencies."})
        except TimeoutError:
            self.send_json(408, {"error": "Request timed out."})


def capped_file(filename, limit):
    with Path(filename).open("rb") as f:
        raw = f.read(limit + 1)
    if len(raw) > limit:
        raise InputError("Input exceeds size limit.")
    return raw


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="cmd", required=True)
    api = subs.add_parser("serve")
    api.add_argument("--port", type=int, default=8769)
    read = subs.add_parser("transcribe")
    read.add_argument("wav")
    write = subs.add_parser("speak")
    write.add_argument("text_file")
    write.add_argument("wav")
    write.add_argument("--voice", choices=VOICES, default="slt")
    args = parser.parse_args()
    try:
        if args.cmd == "serve":
            with HTTPServer(("127.0.0.1", args.port), Handler) as server:
                print(f"VoiceBridge listening on http://127.0.0.1:{server.server_port}", flush=True)
                server.serve_forever()
        elif args.cmd == "transcribe":
            print(json.dumps(transcribe(capped_file(args.wav, MAX_AUDIO)), indent=2))
        else:
            text = capped_file(args.text_file, MAX_JSON).decode("utf-8")
            wav = synthesize(text, args.voice)
            with Path(args.wav).open("xb") as f:
                f.write(wav)
    except KeyboardInterrupt:
        return
    except (OSError, UnicodeError, InputError, EngineError, ImportError, RuntimeError) as e:
        print(f"VoiceBridge: {e}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
