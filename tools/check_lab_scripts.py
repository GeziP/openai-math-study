#!/usr/bin/env python3
"""Extract inline scripts from every labs_src/lab-*.html and check them with Node.

Usage:
    py tools/check_lab_scripts.py [labs_src_dir]

Exit codes: 0 all scripts parse; 1 invalid or missing scripts; 2 Node is unavailable.
"""
import glob
import os
import re
import shutil
import subprocess
import sys
from html.parser import HTMLParser


HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_LABS = os.path.abspath(os.path.join(HERE, "..", "labs_src"))
JS_TYPES = {
    "", "module", "text/javascript", "application/javascript",
    "application/ecmascript", "text/ecmascript",
}


class ScriptExtractor(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=False)
        self.scripts = []
        self.errors = []
        self.external = 0
        self._parts = None
        self._line = 0
        self._module = False

    def handle_starttag(self, tag, attrs):
        if tag.lower() != "script":
            return
        attr = {k.lower(): (v or "") for k, v in attrs}
        if "src" in attr:
            self.external += 1
            return
        script_type = attr.get("type", "").split(";", 1)[0].strip().lower()
        if script_type not in JS_TYPES:
            return
        self._parts = []
        self._line = self.getpos()[0]
        self._module = script_type == "module"

    def handle_data(self, data):
        if self._parts is not None:
            self._parts.append(data)

    def handle_endtag(self, tag):
        if tag.lower() != "script" or self._parts is None:
            return
        self.scripts.append({
            "source": "".join(self._parts),
            "line": self._line,
            "module": self._module,
        })
        self._parts = None

    def finish(self):
        self.close()
        if self._parts is not None:
            self.errors.append((self._line, "script 标签没有闭合"))
            self._parts = None


def node_error(stderr):
    lines = stderr.splitlines()
    keep = []
    for line in lines:
        if line.startswith("Node.js v"):
            break
        keep.append(line)
    return "\n".join("    " + line for line in keep[:8]).rstrip()


def check_file(path, node):
    parser = ScriptExtractor()
    with open(path, encoding="utf-8") as f:
        parser.feed(f.read())
    parser.finish()
    errors = list(parser.errors)
    rel = os.path.relpath(path, os.path.dirname(os.path.dirname(path))).replace(os.sep, "/")

    for index, script in enumerate(parser.scripts, 1):
        command = [node, "--check"]
        if script["module"]:
            command.append("--input-type=module")
        command.append("-")
        try:
            result = subprocess.run(
                command,
                input=script["source"],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                encoding="utf-8",
                errors="replace",
                timeout=30,
                check=False,
            )
        except (OSError, subprocess.TimeoutExpired) as exc:
            errors.append((script["line"], "无法运行 node --check：%s" % exc))
            continue
        if result.returncode:
            match = re.search(r"\[stdin\]:(\d+)", result.stderr)
            line = script["line"]
            if match:
                line += int(match.group(1)) - 1
            detail = node_error(result.stderr) or "node --check 退出码 %d" % result.returncode
            errors.append((line, "第 %d 个内联脚本语法错误（退出码 %d）\n%s" % (index, result.returncode, detail)))
    return rel, len(parser.scripts), parser.external, errors


def main(argv=None):
    labs_dir = os.path.abspath(argv[0] if argv else DEFAULT_LABS)
    if not os.path.isdir(labs_dir):
        print("找不到实验目录：%s" % labs_dir, file=sys.stderr)
        return 1
    node = shutil.which("node")
    if not node:
        print("找不到 node 命令，无法检查脚本语法。", file=sys.stderr)
        return 2
    paths = sorted(glob.glob(os.path.join(labs_dir, "lab-*.html")))
    if not paths:
        print("没有发现 labs_src/lab-*.html：%s" % labs_dir, file=sys.stderr)
        return 1

    failures = []
    script_count = 0
    external_count = 0
    for path in paths:
        rel, count, external, errors = check_file(path, node)
        script_count += count
        external_count += external
        for line, message in errors:
            failures.append((rel, line, message))

    print("脚本语法检查：%d 个实验文件、%d 个内联脚本、%d 个外部脚本，失败 %d 处。" % (
        len(paths), script_count, external_count, len(failures)))
    for rel, line, message in failures:
        print("  [%s:%d] %s" % (rel, line, message))
    return 1 if failures else 0


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except AttributeError:
        pass
    sys.exit(main(sys.argv[1:]))
