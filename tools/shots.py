#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""重拍 README 用的 4 张截图（docs/img/*.png），并记下拍摄时的数字（docs/img/shots.json）。

用法
    python tools/shots.py                  # 构建离线版 → 用本机的 Chrome / Edge / Chromium 拍 4 张图
    python tools/shots.py --browser PATH   # 指定浏览器（也可以设环境变量 SG_BROWSER）

为什么要有它
    首页截图上印着“380 个问题 · 17 个学科 · 284 条词汇”和上游提交号，学科截图上印着每个学科的问题数；
    上游一更新这些数字就变了，手工截图又慢又容易忘。build.py 构建时会拿 docs/img/shots.json 对照：
    上游提交、问题总数、学科数对不上就警告（CI 的 --strict 会因此失败），提醒你重拍。

怎么拍的
    只用标准库：启动无界面的 Chromium 系浏览器，通过 DevTools 协议（下面自带一个最小的 WebSocket 客户端）控制它：
    视口固定 1280×800、缩放 1，模拟“深色模式”和“减少动效”——后者会让首页的混沌游戏一次画完第一幅，
    所以截图拍到的是确定的终态，不靠“等几秒”碰运气。
"""
import argparse
import base64
import contextlib
import datetime
import io
import json
import os
import shutil
import socket
import struct
import subprocess
import sys
import tempfile
import time
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
REPO_DIR = os.path.abspath(os.path.join(HERE, ".."))
IMG_DIR = os.path.join(REPO_DIR, "docs", "img")
W, H = 1280, 800

# (输出文件, 站内页面, 滚到哪个元素的顶部（None = 页首）, 加载完后再多等几秒)
SHOTS = [
    ("home.png", "index.html", None, 0.5),
    ("subjects.png", "index.html", "subjects", 0.5),
    ("problem.png", "p/158.html", None, 0.5),
    ("lab.png", "labs/chaos.html", None, 2.0),
]

# 等字体、图片都就绪，再等两帧让版面稳定；每一项都有超时，哪个卡住也不会一直等
SETTLE_JS = """(async () => {
  const wait = (p, ms) => Promise.race([p, new Promise(r => setTimeout(r, ms))]);
  await wait(document.fonts.ready, 5000);
  await wait(Promise.all([...document.images].map(i => i.complete ? 0 : new Promise(r => { i.onload = i.onerror = r; }))), 5000);
  await wait(new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r))), 1500);
  return true;
})()"""


# ----------------------------------------------------------------------------
# 小工具：PNG 尺寸、WebSocket 帧
# ----------------------------------------------------------------------------
def png_size(data):
    """从 PNG 文件头读出 (宽, 高)。"""
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("不是 PNG 数据")
    return struct.unpack(">II", data[16:24])


def ws_frame(payload, opcode=0x1, mask=None):
    """客户端发出的 WebSocket 帧（协议要求客户端必须加掩码）。mask 只在测试里指定。"""
    n = len(payload)
    head = bytes([0x80 | opcode])
    if n < 126:
        head += bytes([0x80 | n])
    elif n < 1 << 16:
        head += bytes([0x80 | 126]) + struct.pack(">H", n)
    else:
        head += bytes([0x80 | 127]) + struct.pack(">Q", n)
    mask = mask or os.urandom(4)
    return head + mask + bytes(b ^ mask[i & 3] for i, b in enumerate(payload))


def ws_read_message(read, send):
    """读一条完整的消息。read(n) 精确读 n 个字节；服务端的帧不加掩码，可能分片，中间可能夹着 ping（要回 pong）。"""
    data = b""
    while True:
        b0, b1 = read(2)
        fin, op, n = b0 & 0x80, b0 & 0x0F, b1 & 0x7F
        if n == 126:
            n = struct.unpack(">H", read(2))[0]
        elif n == 127:
            n = struct.unpack(">Q", read(8))[0]
        payload = read(n)
        if op == 0x8:
            raise ConnectionError("DevTools 连接被关闭")
        if op == 0x9:
            send(ws_frame(payload, 0xA))
            continue
        if op == 0xA:
            continue
        data += payload
        if fin:
            return data


class CDP:
    """极简的 Chrome DevTools 协议客户端：一条 WebSocket，发命令、等结果，事件一律忽略。"""

    def __init__(self, ws_url, timeout=60):
        u = urllib.parse.urlparse(ws_url)
        self.sock = socket.create_connection((u.hostname, u.port), timeout=timeout)
        self.buf = b""
        self.n = 0
        key = base64.b64encode(os.urandom(16)).decode()
        try:
            self.sock.sendall(("GET %s HTTP/1.1\r\nHost: %s:%d\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n"
                               "Sec-WebSocket-Key: %s\r\nSec-WebSocket-Version: 13\r\n\r\n"
                               % (u.path, u.hostname, u.port, key)).encode())
            while b"\r\n\r\n" not in self.buf:
                self._fill()
            head, _, self.buf = self.buf.partition(b"\r\n\r\n")
            if b" 101 " not in head.split(b"\r\n", 1)[0]:
                raise ConnectionError("WebSocket 握手失败：%r" % head[:80])
        except BaseException:
            self.close()
            raise

    def _fill(self):
        chunk = self.sock.recv(65536)
        if not chunk:
            raise ConnectionError("DevTools 连接被关闭")
        self.buf += chunk

    def _read(self, n):
        while len(self.buf) < n:
            self._fill()
        out, self.buf = self.buf[:n], self.buf[n:]
        return out

    def call(self, method, **params):
        self.n += 1
        mid = self.n
        self.sock.sendall(ws_frame(json.dumps({"id": mid, "method": method, "params": params}).encode()))
        while True:
            msg = json.loads(ws_read_message(self._read, self.sock.sendall).decode("utf-8"))
            if msg.get("id") == mid:
                if "error" in msg:
                    raise RuntimeError("%s 失败：%s" % (method, msg["error"]))
                return msg.get("result", {})

    def evaluate(self, expression, await_promise=False):
        r = self.call("Runtime.evaluate", expression=expression, returnByValue=True, awaitPromise=await_promise)
        if "exceptionDetails" in r:
            raise RuntimeError("页面脚本出错：%s" % (r["exceptionDetails"].get("exception", {}).get("description") or r["exceptionDetails"].get("text")))
        return r["result"].get("value")

    def close(self):
        with contextlib.suppress(OSError):
            self.sock.close()


# ----------------------------------------------------------------------------
# 浏览器
# ----------------------------------------------------------------------------
def candidates(explicit=None):
    """本机可能有的 Chromium 系浏览器，按优先级排。装坏了的（启动不了）会在 main() 里被跳过。"""
    if explicit:
        return [explicit]
    out = [os.environ["SG_BROWSER"]] if os.environ.get("SG_BROWSER") else []
    for var in ("PROGRAMFILES(X86)", "PROGRAMFILES", "LOCALAPPDATA"):
        base = os.environ.get(var)
        if base:
            out += [os.path.join(base, "Microsoft", "Edge", "Application", "msedge.exe"),
                    os.path.join(base, "Google", "Chrome", "Application", "chrome.exe")]
    out += ["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
            "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
            "/Applications/Chromium.app/Contents/MacOS/Chromium"]
    for name in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser",
                 "microsoft-edge", "microsoft-edge-stable", "chrome", "msedge"):
        p = shutil.which(name)
        if p:
            out.append(p)
    seen = []
    for p in out:
        if p not in seen and (os.path.isfile(p) or shutil.which(p)):
            seen.append(p)
    return seen


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class Browser:
    """起一个无界面的浏览器（独立的临时用户目录，不碰你平时的浏览器），连上它的第一个页面。"""

    def __init__(self, exe):
        self.profile = tempfile.mkdtemp(prefix="sg-shots-profile-")
        self.proc = None
        self.cdp = None
        try:
            port = free_port()
            self.proc = subprocess.Popen(
                [exe, "--headless=new", "--remote-debugging-port=%d" % port, "--user-data-dir=" + self.profile,
                 "--no-first-run", "--no-default-browser-check", "--disable-gpu", "--hide-scrollbars", "--mute-audio",
                 "--disable-extensions", "--disable-background-networking", "--window-size=%d,%d" % (W, H), "about:blank"],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            self.cdp = CDP(self._wait_page(port))
        except BaseException:
            self.close()
            raise

    def _wait_page(self, port):
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))   # 本机回环地址不走系统代理
        deadline = time.time() + 25
        while time.time() < deadline:
            if self.proc.poll() is not None:
                raise RuntimeError("浏览器启动后马上退出了（退出码 %s）" % self.proc.returncode)
            try:
                with opener.open("http://127.0.0.1:%d/json/list" % port, timeout=2) as r:
                    for t in json.loads(r.read().decode("utf-8")):
                        if t.get("type") == "page" and t.get("webSocketDebuggerUrl"):
                            return t["webSocketDebuggerUrl"]
            except (OSError, ValueError):
                pass
            time.sleep(0.3)
        raise RuntimeError("等了 25 秒，浏览器的 DevTools 端口还没起来")

    def close(self):
        if self.cdp:
            self.cdp.close()
        if self.proc and self.proc.poll() is None:
            self.proc.terminate()
            try:
                self.proc.wait(10)
            except subprocess.TimeoutExpired:
                self.proc.kill()
                self.proc.wait()
        for _ in range(8):   # Windows 上浏览器刚退出时文件可能还被占着
            shutil.rmtree(self.profile, ignore_errors=True)
            if not os.path.exists(self.profile):
                break
            time.sleep(0.5)


# ----------------------------------------------------------------------------
# 拍照
# ----------------------------------------------------------------------------
def build_site(out_dir):
    """构建纯相对路径的离线版（可以直接用 file:// 打开），返回截图上会出现的那些数字。"""
    sys.path.insert(0, HERE)
    import build
    build.CHECK_SHOTS = False   # 这份记录正是我们要去更新的，别为它报警
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        build.main(["--out", out_dir])
    for line in buf.getvalue().splitlines():
        if "[WARN]" in line:
            print(line)
    return dict(build.LAST_NUMBERS)


def take(cdp, site, rel, anchor, extra, out_path):
    cdp.call("Emulation.setDeviceMetricsOverride", width=W, height=H, deviceScaleFactor=1, mobile=False)
    cdp.call("Emulation.setEmulatedMedia", features=[{"name": "prefers-color-scheme", "value": "dark"},
                                                     {"name": "prefers-reduced-motion", "value": "reduce"}])
    cdp.evaluate("window.__sgOld = true")   # 给旧文档做个记号：新文档没有它，就知道真的换页了（连续两张都是首页时尤其需要）
    nav = cdp.call("Page.navigate", url="file:///" + os.path.join(site, rel).replace("\\", "/").lstrip("/"))
    if nav.get("errorText"):
        raise RuntimeError("打不开 %s：%s" % (rel, nav["errorText"]))
    deadline = time.time() + 30
    while True:
        state = cdp.evaluate("[location.pathname, document.readyState, window.__sgOld ? 'old' : 'new'].join('|')")
        path, ready, doc = state.split("|")
        if doc == "new" and ready == "complete" and path.endswith("/" + rel):
            break
        if time.time() > deadline:
            raise RuntimeError("%s 没有在 30 秒内加载完（%s）" % (rel, state))
        time.sleep(0.2)
    cdp.evaluate(SETTLE_JS, await_promise=True)
    if anchor:
        cdp.evaluate("document.getElementById(%s).scrollIntoView({behavior: 'instant', block: 'start'})" % json.dumps(anchor))
        cdp.evaluate(SETTLE_JS, await_promise=True)
    time.sleep(extra)
    data = base64.b64decode(cdp.call("Page.captureScreenshot", format="png")["data"])
    size = png_size(data)
    if size != (W, H):
        raise RuntimeError("%s 截出来是 %dx%d，不是 %dx%d" % (rel, size[0], size[1], W, H))
    with open(out_path, "wb") as f:
        f.write(data)


def shoot_all(exe, site, out_dir):
    browser = Browser(exe)
    try:
        for name, rel, anchor, extra in SHOTS:
            take(browser.cdp, site, rel, anchor, extra, os.path.join(out_dir, name))
            print("  拍好 %s（%s%s）" % (name, rel, "#" + anchor if anchor else ""))
    finally:
        browser.close()


def main(argv=None):
    for st in (sys.stdout, sys.stderr):
        with contextlib.suppress(Exception):
            st.reconfigure(errors="replace")
    ap = argparse.ArgumentParser(description="重拍 README 截图（docs/img/）", formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--browser", help="Chrome / Edge / Chromium 的可执行文件路径（默认自动找）")
    args = ap.parse_args(argv)

    exes = candidates(args.browser)
    if not exes:
        print("没有找到 Chrome / Edge / Chromium。请安装其中一个，或用 --browser PATH（环境变量 SG_BROWSER）指定。")
        return 2
    work = tempfile.mkdtemp(prefix="sg-shots-")
    try:
        site, tmp_img = os.path.join(work, "site"), os.path.join(work, "img")
        os.makedirs(tmp_img)
        print("构建离线版 …")
        numbers = build_site(site)
        for exe in exes:
            print("用 %s 拍照 …" % exe)
            try:
                shoot_all(exe, site, tmp_img)
                break
            except (OSError, RuntimeError, ValueError) as e:   # ConnectionError、超时都是 OSError
                print("  这个浏览器不行：%s" % e)
        else:
            print("所有候选浏览器都失败了，没有改动 docs/img/。")
            return 1
        os.makedirs(IMG_DIR, exist_ok=True)
        for name, _, _, _ in SHOTS:
            shutil.copyfile(os.path.join(tmp_img, name), os.path.join(IMG_DIR, name))
        rec = dict(numbers, shot_at=datetime.datetime.now().astimezone().strftime("%Y-%m-%d"))   # 取自系统时钟
        with open(os.path.join(IMG_DIR, "shots.json"), "w", encoding="utf-8", newline="\n") as f:
            json.dump(rec, f, ensure_ascii=False, indent=1)
            f.write("\n")
        print("已更新 docs/img/ 下的 %d 张截图和 shots.json（%d 个问题 · %d 个学科 · 上游 %s）。检查一下图，再提交。"
              % (len(SHOTS), numbers["n"], numbers["ns"], numbers["commit"]))
        return 0
    finally:
        shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
