#!/usr/bin/env python3
"""与上游 openai/math 同步：取最新快照 → 重新解析 → 写 data/ → 打印"变更报告"。

用法
    python tools/sync_upstream.py                    # 拉取上游 main 的最新快照，更新 data/，打印变更报告
    python tools/sync_upstream.py --src DIR          # 使用已有的上游检出目录（需是 git 仓库，含 overview.tex / history.md）
    python tools/sync_upstream.py --check            # 只检查，不写文件；上游有变化就以退出码 1 结束
    python tools/sync_upstream.py --report out.md    # 同时把报告写成 Markdown 文件（upstream-watch 工作流用它开 Issue）

做了什么
    1. 只取 overview.tex / history.md / README.md 三个小文件，以及 preprints/、lean/docs/ 的"文件清单"
       （用 blobless + sparse 克隆，不下载 780 MB 的论文）。
    2. 用 parse_overview.parse() 解析 overview.tex，按文件清单补上每篇论文是否存在（exists）、
       每个家族是否有 Lean 说明（lean）；再做一致性检查，包括把论文/家族总数与上游 README 的声明对账
       （论文栏里列出的 lean/docs/NNN.md 是 Lean 说明，不算论文）。
    3. 写 data/families.json 和 data/upstream.json（对应的上游提交、同步日期等，页脚会显示）。
    4. 与旧数据比对，输出报告：家族/论文/Lean 的增减、标题与摘要变化、论文目录改名（修订版），
       最后按 src/*.txt 文件列出需要人工处理的导览（新增的要新写、变了的要重新核对、删掉的要处理）。
       收到报告后，要人工判断哪些指导需要改写（例如被撤回的结果），再在对应的 src/*.txt 里加 warn: 字段。
"""
import argparse
import datetime
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO_DIR = os.path.abspath(os.path.join(HERE, ".."))
sys.path.insert(0, HERE)
import parse_overview  # noqa: E402

UPSTREAM_REPO = "openai/math"
UPSTREAM_URL = "https://github.com/%s.git" % UPSTREAM_REPO
UPSTREAM_REF = "main"
CACHE_DIR = os.path.join(REPO_DIR, ".cache", "upstream")
FAMILIES = os.path.join(REPO_DIR, "data", "families.json")
UPSTREAM_JSON = os.path.join(REPO_DIR, "data", "upstream.json")


def git(*args, cwd=None, check=True):
    r = subprocess.run(["git", "-c", "core.quotepath=false", *args], cwd=cwd, capture_output=True, encoding="utf-8")
    if check and r.returncode != 0:
        raise RuntimeError("git %s 失败：%s" % (" ".join(args), (r.stderr or r.stdout).strip()[:400]))
    return r.stdout


def remote_head():
    out = git("ls-remote", UPSTREAM_URL, "refs/heads/" + UPSTREAM_REF)
    return out.split()[0] if out.strip() else ""


def ensure_snapshot(src_dir):
    """返回一个含 overview.tex / history.md 的 git 检出目录。"""
    if src_dir:
        return os.path.abspath(src_dir)
    if not os.path.isdir(os.path.join(CACHE_DIR, ".git")):
        os.makedirs(os.path.dirname(CACHE_DIR), exist_ok=True)
        print("首次同步：克隆上游的目录结构（不含论文，约几十 MB）……", flush=True)
        git("clone", "--depth", "1", "--filter=blob:none", "--no-checkout", UPSTREAM_URL, CACHE_DIR)
        git("sparse-checkout", "init", "--no-cone", cwd=CACHE_DIR)
        git("sparse-checkout", "set", "/overview.tex", "/history.md", "/README.md", cwd=CACHE_DIR)
        git("checkout", UPSTREAM_REF, cwd=CACHE_DIR)
    else:
        git("fetch", "--depth", "1", "origin", UPSTREAM_REF, cwd=CACHE_DIR)
        git("checkout", "--force", "FETCH_HEAD", cwd=CACHE_DIR)
    return CACHE_DIR


def listing(snap):
    """上游 preprints/ 与 lean/docs/ 的全部文件路径。"""
    out = git("ls-tree", "-r", "-z", "--name-only", "HEAD", "--", "preprints", "lean/docs", cwd=snap)
    return {p for p in out.split("\0") if p}


def load_json(path):
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    return None


def history_latest(snap):
    p = os.path.join(snap, "history.md")
    if not os.path.exists(p):
        return "", ""
    txt = open(p, encoding="utf-8").read()
    m = re.search(r"^## (.+)$", txt, re.M)
    if not m:
        return "", ""
    nxt = re.search(r"^## ", txt[m.end():], re.M)
    body = txt[m.end(): m.end() + nxt.start()] if nxt else txt[m.end():]
    return m.group(1).strip(), body.strip()


def readme_counts(text):
    """上游 README 的总数声明 "The current catalogue contains 752 manuscripts organized into 380 families"。
    返回 (论文数, 家族数)；找不到返回 None。"""
    m = re.search(r"contains\s+(\d+)\s+manuscripts\s+organi[sz]ed\s+into\s+(\d+)\s+famil", text)
    return (int(m.group(1)), int(m.group(2))) if m else None


def annotate(entries, paths):
    """对照上游文件清单，补上每个家族有没有 Lean 说明（lean）、每个条目指向的文件是否存在（exists）。"""
    lean_ids = {m.group(1) for p in paths for m in [re.fullmatch(r"lean/docs/(\d{3})\.md", p)] if m}
    for e in entries:
        e["lean"] = e["id"] in lean_ids
        for p in e["papers"] + e["lean_docs"]:
            p["exists"] = bool(p["path"]) and p["path"] in paths


def find_problems(entries, readme_text):
    """一致性检查，返回问题列表（要先 annotate）。有问题时不写 data/；--check 时写进报告。

    "全绿但数字不对"最危险：这里除了检查文件存在，还把解析出的论文/家族总数与上游 README 自己声明的总数对账，
    这样上游以后再引入新的条目种类（例如 385 号家族把 Lean 说明列进论文栏），会在同步时当场暴露。"""
    problems = []
    ids = [e["id"] for e in entries]
    if len(set(ids)) != len(ids):
        problems.append("overview.tex 里有重复的家族编号")
    stray = [(e["id"], p["path"]) for e in entries for p in e["papers"] if not (p["path"] or "").startswith("preprints/")]
    if stray:
        problems.append("%d 个条目既不是 preprints/ 下的论文、也不是 lean/docs/NNN.md 的 Lean 说明，例如 %s"
                        "（上游可能引入了新的条目种类，需要先让 parse_overview 认识它）" % (len(stray), stray[:3]))
    wrong = [(e["id"], d["path"]) for e in entries for d in e["lean_docs"] if d["path"] != "lean/docs/%s.md" % e["id"]]
    if wrong:
        problems.append("Lean 说明条目挂在了别的家族名下：%s" % wrong[:3])
    miss = [(e["id"], p["path"]) for e in entries for p in e["papers"] + e["lean_docs"] if p["path"] and not p["exists"]]
    if miss:
        problems.append("%d 个条目在上游找不到对应文件，例如 %s" % (len(miss), miss[:3]))
    left = parse_overview.leftover_commands(entries)
    if left:
        problems.append("标题/摘要里残留 LaTeX 命令：%s" % left)
    claimed, got = readme_counts(readme_text), (sum(len(e["papers"]) for e in entries), len(entries))
    if claimed is None:
        problems.append("在上游 README 里找不到“N manuscripts organized into M families”这句总数声明，无法交叉核对"
                        "（README 改了措辞？请更新 sync_upstream.readme_counts）")
    elif claimed != got:
        problems.append("解析结果与上游 README 声明的总数对不上：README 写 %d 篇/%d 个家族，解析得到 %d 篇/%d 个家族" % (claimed + got))
    return problems


def build_data(snap):
    with open(os.path.join(snap, "overview.tex"), encoding="utf-8") as f:
        subjects, entries = parse_overview.parse(f.read())
    annotate(entries, listing(snap))
    readme = os.path.join(snap, "README.md")
    problems = find_problems(entries, open(readme, encoding="utf-8").read() if os.path.exists(readme) else "")
    h_title, _ = history_latest(snap)
    meta = {
        "repo": UPSTREAM_REPO,
        "ref": UPSTREAM_REF,
        "commit": git("rev-parse", "HEAD", cwd=snap).strip(),
        "commit_date": git("show", "-s", "--format=%cI", "HEAD", cwd=snap).strip(),
        "commit_subject": git("show", "-s", "--format=%s", "HEAD", cwd=snap).strip(),
        "families": len(entries),
        "papers": sum(len(e["papers"]) for e in entries),
        "lean_families": sum(1 for e in entries if e["lean"]),
        "history_latest": h_title,
    }
    return {"subjects": subjects, "families": entries}, meta, problems


def short(sha):
    return (sha or "")[:7] or "（无）"


KIND_ORDER = ["标题", "摘要", "学科", "论文", "Lean 说明"]


def guide_files(src_dir=None):
    """{家族编号: 该家族的导览所在的 src/*.txt}：扫描各文件里的 "## NNN" 块头（术语表和 18-primers 用别的块头，不会混进来）。"""
    src_dir = src_dir or os.path.join(REPO_DIR, "src")
    out = {}
    if not os.path.isdir(src_dir):
        return out
    for name in sorted(os.listdir(src_dir)):
        if not name.endswith(".txt"):
            continue
        with open(os.path.join(src_dir, name), encoding="utf-8") as f:
            for m in re.finditer(r"^## (\d{3})[ \t]*$", f.read(), re.M):
                out.setdefault(m.group(1), "src/" + name)
    return out


def affected_guides(O, N, add, rem, reasons, files):
    """把"需要人工处理的导览"按文件分组，返回 {文件: [说明, ...]}，让维护者照着文件一个个改。

    新增的家族要新写，建议放进"同学科里编号最大的那个家族"所在的文件（新稿一般追加在同一学科的末尾）；
    内容有变化的要重新核对；上游删掉的要删除导览或加 warn:。"""
    todo, fresh = {}, {}

    def put(path, note):
        todo.setdefault(path, []).append(note)

    for i in add:
        same = [j for j, f in O.items() if f.get("subject_id") == N[i].get("subject_id") and j in files]
        where = files[max(same)] if same else "（新学科 %s 还没有导览文件，需要新建）" % N[i].get("subject", "")
        fresh.setdefault(where, []).append(i)
    for where, ids in fresh.items():
        put(where, "新增 %s，要新写导览" % " ".join("`%s`" % i for i in ids))
    for i in sorted(reasons):
        what = "、".join(sorted(reasons[i], key=KIND_ORDER.index))
        put(files.get(i, "（找不到 `%s` 的导览）" % i), "`%s`：%s有变化，要重新核对" % (i, what))
    for i in rem:
        put(files.get(i, "（找不到 `%s` 的导览）" % i), "`%s`：上游已经删除，导览要删掉或加 `warn:`" % i)
    return todo


def make_report(old, old_meta, new, new_meta, snap, files=None):
    O = {f["id"]: f for f in (old or {}).get("families", [])}
    N = {f["id"]: f for f in new["families"]}
    reasons = {}   # 家族编号 -> 变化的种类（KIND_ORDER 里的词）
    L = ["# 上游同步报告", ""]
    L.append("- 上游：`%s@%s`（%s）" % (UPSTREAM_REPO, short(new_meta["commit"]), new_meta["commit_date"]))
    if old_meta:
        L.append("- 之前对应：`%s`（%s）" % (short(old_meta.get("commit")), old_meta.get("commit_date", "")))
    L.append("- 家族 %d → %d；论文 %d → %d；有 Lean 说明的家族 %d → %d" % (
        len(O), len(N), sum(len(f["papers"]) for f in O.values()), new_meta["papers"],
        sum(1 for f in O.values() if f.get("lean")), new_meta["lean_families"]))
    L.append("")
    changes = 0

    add, rem = sorted(set(N) - set(O)), sorted(set(O) - set(N))
    if add or rem:
        changes += 1
        L.append("## 家族增删")
        for i in add:
            L.append("- 新增 `%s` %s" % (i, N[i]["title"]))
        for i in rem:
            L.append("- 删除 `%s` %s" % (i, O[i]["title"]))
        L.append("")

    tchg = [i for i in N if i in O and N[i]["title"] != O[i]["title"]]
    dchg = [i for i in N if i in O and N[i]["desc"] != O[i]["desc"]]
    schg = [i for i in N if i in O and N[i]["subject_id"] != O[i]["subject_id"]]
    if tchg or dchg or schg:
        changes += 1
        L.append("## 标题/摘要/学科变化（这些家族的指导需要重新核对）")
        for i in sorted(set(tchg) | set(dchg) | set(schg)):
            L.append("- `%s`" % i)
            if i in tchg:
                L.append("  - 标题：%s → %s" % (O[i]["title"], N[i]["title"]))
                reasons.setdefault(i, set()).add("标题")
            if i in dchg:
                L.append("  - 摘要有改动（旧 %d 字 → 新 %d 字）" % (len(O[i]["desc"]), len(N[i]["desc"])))
                reasons.setdefault(i, set()).add("摘要")
            if i in schg:
                L.append("  - 学科：%s → %s" % (O[i]["subject"], N[i]["subject"]))
                reasons.setdefault(i, set()).add("学科")
        L.append("")

    pchg = []
    for i in N:
        if i not in O:
            continue
        a = {p["title"]: p["path"] for p in O[i]["papers"]}
        b = {p["title"]: p["path"] for p in N[i]["papers"]}
        gone = [t for t in a if t not in b]
        new_ = [t for t in b if t not in a]
        moved = [t for t in b if t in a and a[t] != b[t]]
        if gone or new_ or moved:
            pchg.append((i, gone, new_, moved))
    if pchg:
        changes += 1
        L.append("## 论文变化（撤回/新增/修订版换了目录）")
        for i, gone, new_, moved in pchg:
            reasons.setdefault(i, set()).add("论文")
            parts = []
            if gone:
                parts.append("移除 %d 篇：%s" % (len(gone), "；".join(t[:60] for t in gone)))
            if new_:
                parts.append("新增 %d 篇：%s" % (len(new_), "；".join(t[:60] for t in new_)))
            if moved:
                parts.append("目录改名 %d 篇（多为修订版）" % len(moved))
            L.append("- `%s` %s：%s" % (i, N[i]["title"][:50], "；".join(parts)))
        L.append("")

    lo = {i for i, f in O.items() if f.get("lean")}
    ln = {i for i, f in N.items() if f.get("lean")}
    if lo != ln:
        changes += 1
        L.append("## Lean 说明变化")
        if ln - lo:
            L.append("- 新增：" + " ".join("`%s`" % i for i in sorted(ln - lo)))
        if lo - ln:
            L.append("- 去掉：" + " ".join("`%s`" % i for i in sorted(lo - ln)))
        L.append("")
        for i in (lo ^ ln) & set(O) & set(N):
            reasons.setdefault(i, set()).add("Lean 说明")

    todo = affected_guides(O, N, add, rem, reasons, guide_files() if files is None else files)
    if todo:
        L.append("## 需要人工处理的导览（按文件）")
        for path in sorted(todo):
            L.append("- %s：%s" % ("`%s`" % path if path.startswith("src/") else path, "；".join(todo[path])))
        L.append("")

    if not changes:
        L.append("解析出的数据与上次完全一致。")
        L.append("")
    h_title, h_body = history_latest(snap)
    if h_title:
        L.append("## 上游 history.md 最新条目：%s" % h_title)
        L.append("")
        L.extend(h_body.splitlines()[:40])
        L.append("")
    L.append("> 下一步：人工判断受影响的指导是否要改写（被撤回/改动的结果尤其要处理），"
             "必要时在对应的 `src/*.txt` 块里加 `warn:` 字段；然后运行 `python tools/build.py --strict`。")
    return "\n".join(L) + "\n", changes


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--src", help="已有的上游 git 检出目录")
    ap.add_argument("--check", action="store_true", help="只检查，上游有变化时退出码为 1，不写文件")
    ap.add_argument("--report", help="把变更报告另存为 Markdown 文件")
    args = ap.parse_args()

    old, old_meta = load_json(FAMILIES), load_json(UPSTREAM_JSON)
    if args.check and old_meta and not args.src:
        head = remote_head()
        if head and head == old_meta.get("commit"):
            print("上游没有新提交（%s），无需同步。" % short(head))
            return 0

    snap = ensure_snapshot(args.src)
    new, meta, problems = build_data(snap)
    report, changes = make_report(old, old_meta, new, meta, snap)
    meta["synced_at"] = datetime.datetime.now().astimezone().strftime("%Y-%m-%d")   # 取自系统时钟

    sys.stdout.reconfigure(encoding="utf-8")
    print(report)
    for p in problems:
        print("[问题] " + p)
    if args.report:
        with open(args.report, "w", encoding="utf-8", newline="\n") as f:
            f.write(report)
            for p in problems:
                f.write("\n- ⚠️ " + p)

    drift = bool(changes) or not old_meta or old_meta.get("commit") != meta["commit"]
    if args.check:
        return 1 if drift else 0
    if problems:
        print("存在上述问题，未写入 data/。请先处理。")
        return 2
    os.makedirs(os.path.dirname(FAMILIES), exist_ok=True)
    with open(FAMILIES, "w", encoding="utf-8", newline="\n") as f:
        json.dump(new, f, ensure_ascii=False, indent=1)
        f.write("\n")
    with open(UPSTREAM_JSON, "w", encoding="utf-8", newline="\n") as f:
        json.dump(meta, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print("已写入 data/families.json 与 data/upstream.json（对应上游 %s）。" % short(meta["commit"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
