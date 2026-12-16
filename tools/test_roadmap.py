import contextlib
import io
import os
import sys
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build  # noqa: E402


def item(i, lv, lab=""):
    return {"id": i, "s": 1, "lv": lv, "lab": lab}


# 路线页的写法：每个学科都得列出来（{{count:1}}），所以测试页里也带上
HEAD = "共 {{count:1}} 个，其中 {{low:1}} 个是 ★1–★2。"


def starters(*links):
    return HEAD + '<section class="blk" id="starters"><div class="related">' + "".join(links) + "</div></section>"


def link(i, label="某个问题", mark=False):
    return '<a href="p/%s.html"><span class="no">%s</span>%s%s</a>' % (i, i, label, "&nbsp;🧪" if mark else "")


def run(html, items):
    with mock.patch.object(build, "WARN", []), contextlib.redirect_stdout(io.StringIO()):
        out = build.roadmap_numbers(html, items, [{"id": 1, "zh": "数论"}], {"nl": 3})
        return out, list(build.WARN)


ITEMS = [item("001", 1, "a"), item("002", 1), item("003", 2, "b"), item("004", 2), item("005", 2), item("006", 3)]


class Starters(unittest.TestCase):
    """路线页“入门问题”清单里的数字从清单本身数出来；手写的部分（编号、🧪 记号、顺序）和数据核对。
    以前写死“20 个”“18 个”“前 8 个”：增删一个问题，页面上的数字就悄悄过期了。"""

    def numbers(self, *links):
        html = starters(*links) + "{{starters}}|{{starters_lv1}}|{{starters_lv2}}|{{starters_lab}}|{{starters_nolab}}"
        out, warns = run(html, ITEMS)
        return out.rsplit("</section>", 1)[1], warns

    def test_everything_is_counted_from_the_list(self):
        got, warns = self.numbers(link("001", mark=True), link("002"), link("003", mark=True), link("004"))
        self.assertEqual(got, "4|2|2|2|002 和 004")
        self.assertEqual(warns, [])

    def test_no_lab_ids_are_joined_like_prose(self):
        self.assertEqual(self.numbers(link("002"))[0].split("|")[4], "002")
        self.assertEqual(self.numbers(link("002"), link("004"), link("005"))[0].split("|")[4], "002、004 和 005")
        self.assertEqual(self.numbers(link("001", mark=True))[0].split("|")[4], "")

    def test_adding_a_problem_changes_the_numbers(self):
        before, _ = self.numbers(link("001", mark=True), link("003", mark=True))
        after, warns = self.numbers(link("001", mark=True), link("003", mark=True), link("005"))
        self.assertEqual((before, after), ("2|1|1|2|", "3|1|2|2|005"))
        self.assertEqual(warns, [])

    def test_unknown_problem(self):
        _, warns = self.numbers(link("001", mark=True), link("999"))
        self.assertEqual(warns, ["路线页的入门清单里有不存在的问题 999"])

    def test_duplicate(self):
        _, warns = self.numbers(link("001", mark=True), link("001", mark=True))
        self.assertEqual(warns, ["路线页的入门清单里 001 出现了不止一次"])

    def test_only_one_and_two_stars(self):
        _, warns = self.numbers(link("001", mark=True), link("006"))
        self.assertEqual(warns, ["路线页的入门清单只收 ★1–★2，但 006 是 ★3"])

    def test_lab_mark_must_match_the_data(self):
        _, warns = self.numbers(link("002", mark=True), link("001"))
        self.assertEqual(sorted(warns), ["路线页的入门清单里 001 有互动实验，但没标 🧪", "路线页的入门清单里 002 标了 🧪，但它没有互动实验"])

    def test_one_star_before_two_stars(self):
        _, warns = self.numbers(link("003", mark=True), link("001", mark=True))
        self.assertEqual(warns, ["路线页的入门清单应该先列 ★1、再列 ★2（页面文字就是这么写的）"])

    def test_page_without_the_section_still_builds(self):
        out, warns = run(HEAD + "{{starters}}", ITEMS)
        self.assertTrue(out.endswith("0"))
        self.assertEqual(warns, [])

    def test_other_links_in_the_section_are_not_picks(self):
        html = starters(link("001", mark=True)).replace("</section>", '<p><a href="roadmap.html">别处</a></p></section>') + "{{starters}}"
        out, warns = run(html, ITEMS)
        self.assertTrue(out.endswith("1"))
        self.assertEqual(warns, [])


class RealRoadmap(unittest.TestCase):
    def test_the_hand_typed_twenty_is_gone(self):
        """页面里不能再手写入门清单的数量：清单一改，数字就过期。"""
        with open(os.path.join(build.SG, "src", "roadmap.html"), encoding="utf-8") as f:
            src = f.read()
        self.assertNotRegex(src, r"\d+ 个入门问题")
        self.assertEqual(src.count("{{starters}}"), 3)
        self.assertIn("p/385.html", src)


if __name__ == "__main__":
    unittest.main()
