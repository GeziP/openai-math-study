import contextlib
import io
import json
import os
import socket
import struct
import sys
import tempfile
import threading
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build  # noqa: E402
import shots  # noqa: E402

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))


def server_frame(payload, op=0x1, fin=True):
    """服务端发来的帧：不加掩码。"""
    n = len(payload)
    b0 = (0x80 if fin else 0) | op
    if n < 126:
        return bytes([b0, n]) + payload
    if n < 1 << 16:
        return bytes([b0, 126]) + struct.pack(">H", n) + payload
    return bytes([b0, 127]) + struct.pack(">Q", n) + payload


def client_frame(frame):
    """把客户端发出的帧拆开：(fin, opcode, 是否带掩码, 内容)；顺便检查长度字段与实际长度一致。"""
    fin, op, masked, n = frame[0] >> 7, frame[0] & 0x0F, frame[1] >> 7, frame[1] & 0x7F
    i = 2
    if n == 126:
        n, i = struct.unpack(">H", frame[2:4])[0], 4
    elif n == 127:
        n, i = struct.unpack(">Q", frame[2:10])[0], 10
    mask, body = frame[i:i + 4], frame[i + 4:]
    assert len(body) == n, "长度字段 %d，实际 %d" % (n, len(body))
    return fin, op, masked, bytes(b ^ mask[k % 4] for k, b in enumerate(body))


class Reader:
    """把一段字节包成 read(n)；读过头就断言失败（帧格式解析错了会立刻暴露）。"""

    def __init__(self, data):
        self.data, self.pos = data, 0

    def __call__(self, n):
        assert self.pos + n <= len(self.data), "读过头了"
        out = self.data[self.pos:self.pos + n]
        self.pos += n
        return out


class Png(unittest.TestCase):
    HEAD = b"\x89PNG\r\n\x1a\n" + struct.pack(">I", 13) + b"IHDR"

    def test_size(self):
        self.assertEqual(shots.png_size(self.HEAD + struct.pack(">II", 1280, 800) + b"\x08\x06\x00\x00\x00"), (1280, 800))

    def test_not_a_png(self):
        with self.assertRaises(ValueError):
            shots.png_size(b"GIF89a" + b"\0" * 30)

    def test_committed_readme_images_have_the_shot_size(self):
        d = os.path.join(REPO, "docs", "img")
        for name, _, _, _ in shots.SHOTS:
            p = os.path.join(d, name)
            if not os.path.exists(p):
                self.skipTest("没有 docs/img/")
            with open(p, "rb") as f:
                self.assertEqual(shots.png_size(f.read(32)), (shots.W, shots.H), name)


class SendFrames(unittest.TestCase):
    MASK = b"\x01\x02\x03\x04"

    def test_small_text_frame(self):
        f = shots.ws_frame(b"hello", mask=self.MASK)
        self.assertEqual(f[:6], bytes([0x81, 0x85]) + self.MASK)
        self.assertEqual(client_frame(f), (1, 1, 1, b"hello"))

    def test_length_forms(self):
        for size, marker in ((0, 0), (125, 125), (126, 126), (65535, 126), (65536, 127)):
            with self.subTest(size=size):
                payload = (bytes(range(256)) * 300)[:size]
                f = shots.ws_frame(payload, mask=self.MASK)
                self.assertEqual(f[1] & 0x7F, marker)
                self.assertEqual(client_frame(f), (1, 1, 1, payload))

    def test_random_mask_round_trips(self):
        for _ in range(5):
            self.assertEqual(client_frame(shots.ws_frame(b"payload", 0xA))[1:], (0xA, 1, b"payload"))


class ReadMessage(unittest.TestCase):
    def read(self, *frames):
        sent = []
        return shots.ws_read_message(Reader(b"".join(frames)), sent.append), sent

    def test_single_frame(self):
        self.assertEqual(self.read(server_frame(b'{"id":1}'))[0], b'{"id":1}')

    def test_long_length_forms(self):
        for size in (125, 126, 65535, 65536, 70000):
            with self.subTest(size=size):
                self.assertEqual(self.read(server_frame(b"a" * size))[0], b"a" * size)

    def test_fragmented_message(self):
        msg, _ = self.read(server_frame(b"ab", 0x1, fin=False), server_frame(b"cd", 0x0, fin=False), server_frame(b"ef", 0x0))
        self.assertEqual(msg, b"abcdef")

    def test_ping_between_fragments_is_answered(self):
        msg, sent = self.read(server_frame(b"ab", 0x1, fin=False), server_frame(b"hi", 0x9), server_frame(b"cd", 0x0))
        self.assertEqual(msg, b"abcd")
        self.assertEqual(len(sent), 1)
        self.assertEqual(client_frame(sent[0]), (1, 0xA, 1, b"hi"))   # 带掩码的 pong，内容原样带回

    def test_pong_is_ignored(self):
        self.assertEqual(self.read(server_frame(b"", 0xA), server_frame(b"ok"))[0], b"ok")

    def test_close_frame_raises(self):
        with self.assertRaises(ConnectionError):
            self.read(server_frame(b"", 0x8))


class FakeDevTools(threading.Thread):
    """一个假的 DevTools 服务：握手后，每收到一条命令，先发一个无关的事件，再发结果——
    而且一个字节一个字节地发，考验客户端的缓冲。handler(请求) 返回要回复的消息（字典）。"""

    def __init__(self, handler):
        super().__init__(daemon=True)
        self.handler = handler
        self.srv = socket.socket()
        self.srv.bind(("127.0.0.1", 0))
        self.srv.listen(1)
        self.port = self.srv.getsockname()[1]
        self.start()

    def run(self):
        try:
            conn, _ = self.srv.accept()
        except OSError:
            return
        with conn:
            conn.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)   # 一个字节一个字节发，不能让 Nagle 算法把它们攒起来

            def rd(n):
                out = b""
                while len(out) < n:
                    chunk = conn.recv(n - len(out))
                    if not chunk:
                        raise EOFError
                    out += chunk
                return out

            def drip(data):
                for i in range(len(data)):
                    conn.sendall(data[i:i + 1])

            try:
                head = b""
                while b"\r\n\r\n" not in head:
                    head += rd(1)
                drip(b"HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n\r\n")
                while True:
                    b0, b1 = rd(2)
                    n = b1 & 0x7F
                    if n == 126:
                        n = struct.unpack(">H", rd(2))[0]
                    elif n == 127:
                        n = struct.unpack(">Q", rd(8))[0]
                    mask, body = rd(4), rd(n)
                    req = json.loads(bytes(b ^ mask[k % 4] for k, b in enumerate(body)))
                    drip(server_frame(json.dumps({"method": "Page.frameNavigated", "params": {}}).encode()))
                    drip(server_frame(json.dumps(self.handler(req)).encode()))
            except (EOFError, OSError):
                return

    def stop(self):
        self.srv.close()


class Client(unittest.TestCase):
    def connect(self, handler):
        srv = FakeDevTools(handler)
        self.addCleanup(srv.stop)
        cdp = shots.CDP("ws://127.0.0.1:%d/devtools/page/1" % srv.port, timeout=10)
        self.addCleanup(cdp.close)
        return cdp

    def test_call_returns_result_and_skips_events(self):
        cdp = self.connect(lambda req: {"id": req["id"], "result": {"echo": req["params"], "method": req["method"]}})
        self.assertEqual(cdp.call("Test.echo", a=1), {"echo": {"a": 1}, "method": "Test.echo"})
        self.assertEqual(cdp.call("Test.again")["method"], "Test.again")   # 第二条命令的编号不同，也能对上

    def test_error_response_raises(self):
        cdp = self.connect(lambda req: {"id": req["id"], "error": {"code": -32601, "message": "nope"}})
        with self.assertRaisesRegex(RuntimeError, "Test.echo.*nope"):
            cdp.call("Test.echo")

    def test_evaluate_value_and_exception(self):
        def handler(req):
            if "boom" in req["params"]["expression"]:
                return {"id": req["id"], "result": {"exceptionDetails": {"text": "Uncaught", "exception": {"description": "ReferenceError: boom"}}}}
            return {"id": req["id"], "result": {"result": {"type": "number", "value": 42}}}

        cdp = self.connect(handler)
        self.assertEqual(cdp.evaluate("1+41"), 42)
        with self.assertRaisesRegex(RuntimeError, "ReferenceError: boom"):
            cdp.evaluate("boom")

    def test_handshake_failure(self):
        srv = socket.socket()
        srv.bind(("127.0.0.1", 0))
        srv.listen(1)
        self.addCleanup(srv.close)

        def serve():
            conn, _ = srv.accept()
            with conn:
                conn.recv(4096)
                conn.sendall(b"HTTP/1.1 403 Forbidden\r\n\r\n")

        threading.Thread(target=serve, daemon=True).start()
        with self.assertRaisesRegex(ConnectionError, "握手"):
            shots.CDP("ws://127.0.0.1:%d/x" % srv.getsockname()[1], timeout=5)


class Candidates(unittest.TestCase):
    def test_explicit_path_wins(self):
        self.assertEqual(shots.candidates("whatever"), ["whatever"])

    def test_env_var_comes_first_and_missing_files_are_dropped(self):
        with tempfile.NamedTemporaryFile(suffix=".exe") as f:
            with mock.patch.dict(os.environ, {"SG_BROWSER": f.name}):
                found = shots.candidates()
            self.assertEqual(found[0], f.name)
        with mock.patch.dict(os.environ, {"SG_BROWSER": os.path.join(tempfile.gettempdir(), "no-such-browser.exe")}):
            self.assertNotIn(os.path.join(tempfile.gettempdir(), "no-such-browser.exe"), shots.candidates())


class ShotNumbers(unittest.TestCase):
    def test_numbers(self):
        stats = {"n": 380, "ns": 17, "nl": 39, "ng": 284, "np": 752}
        with mock.patch.object(build, "UP", {"commit": "d8a83e95f2784780115951f4e26343f0de305676"}):
            got = build.shot_numbers(stats)
        self.assertEqual(got, {"commit": "d8a83e9", "n": 380, "ns": 17, "nl": 39, "ng": 284})

    def test_no_upstream_commit(self):
        with mock.patch.object(build, "UP", {}):
            self.assertEqual(build.shot_numbers({"n": 1, "ns": 1, "nl": 0, "ng": 0})["commit"], "")


class CheckShots(unittest.TestCase):
    NOW = {"commit": "d8a83e9", "n": 380, "ns": 17, "nl": 39, "ng": 284}

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.img = os.path.join(tmp.name, "docs", "img")
        os.makedirs(self.img)
        self.stamp = os.path.join(self.img, "shots.json")
        for p in (mock.patch.object(build, "SHOTS_JSON", self.stamp), mock.patch.object(build, "WARN", [])):
            p.start()
            self.addCleanup(p.stop)

    def run_check(self, record=None):
        if record is not None:
            with open(self.stamp, "w", encoding="utf-8") as f:
                json.dump(record, f)
        with contextlib.redirect_stdout(io.StringIO()):
            build.check_shots(self.NOW)
        return list(build.WARN)

    def test_same_numbers_is_quiet(self):
        self.assertEqual(self.run_check(dict(self.NOW)), [])

    def test_lab_and_term_counts_do_not_count(self):
        self.assertEqual(self.run_check(dict(self.NOW, nl=1, ng=2, shot_at="2020-01-01")), [])

    def test_stale_numbers_warn_once_with_both_values(self):
        got = self.run_check(dict(self.NOW, n=372, ns=16, commit="a1b2c3d"))
        self.assertEqual(len(got), 1)
        for text in ("问题总数（截图 372，现在 380）", "学科数（截图 16，现在 17）", "上游提交（截图 a1b2c3d，现在 d8a83e9）", "tools/shots.py"):
            self.assertIn(text, got[0])

    def test_missing_record_warns(self):
        got = self.run_check()
        self.assertEqual(len(got), 1)
        self.assertIn("shots.json", got[0])

    def test_no_screenshot_folder_is_quiet(self):
        os.rmdir(self.img)
        self.assertEqual(self.run_check(), [])


if __name__ == "__main__":
    unittest.main()
