import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build  # noqa: E402
import check_site  # noqa: E402


def parse(src):
    p = check_site.Page()
    p.feed(src)
    p.close()
    return p


class NestedInteractive(unittest.TestCase):
    """交互元素里不能再放交互元素：浏览器会把外层链接截断，卡片就裂成两半（实验室首页曾经这样坏过）。
    这类错误只有读原始 HTML 才看得出来：浏览器改写后的 DOM、脚本报错、axe 全都一切正常。"""

    def test_link_inside_link(self):
        self.assertEqual(parse('<a href="x.html"><b>卡片</b><p>相关：<a href="y.html">y</a></p></a>').nested, ["<a> 套在 <a> 里"])

    def test_button_inside_link_and_link_inside_button(self):
        self.assertEqual(parse('<a href="x"><button>去</button></a>').nested, ["<button> 套在 <a> 里"])
        self.assertEqual(parse('<button><a href="x">去</a></button>').nested, ["<a> 套在 <button> 里"])

    def test_form_controls_inside_link(self):
        self.assertEqual(parse('<a href="x"><input type="text"><select></select><textarea></textarea></a>').nested,
                         ["<input> 套在 <a> 里", "<select> 套在 <a> 里", "<textarea> 套在 <a> 里"])

    def test_siblings_are_fine(self):
        self.assertEqual(parse('<div><a href="x">a</a><a href="y">b</a><button>c</button></div>').nested, [])

    def test_state_is_reset_after_the_outer_link_closes(self):
        self.assertEqual(parse('<a href="x">a</a><p><a href="y">b</a></p><button>c</button>').nested, [])

    def test_anchor_without_href_is_not_a_link(self):
        self.assertEqual(parse('<a name="top"><a href="y">b</a></a>').nested, [])
        self.assertEqual(parse('<a href="x"><a name="top"></a></a>').nested, [])

    def test_hidden_input_is_not_interactive(self):
        self.assertEqual(parse('<label class="btn"><a href="x">a</a><input type="hidden"></label>').nested, [])
        self.assertEqual(parse('<a href="x"><input type="hidden"></a>').nested, [])

    def test_many_levels_report_the_nearest_interactive_ancestor(self):
        self.assertEqual(parse('<button><div><span><a href="x">a</a></span></div></button>').nested, ["<a> 套在 <button> 里"])


class Landmarks(unittest.TestCase):
    def test_main_is_counted(self):
        self.assertEqual(parse("<main></main>").mains, 1)
        self.assertEqual(parse("<div></div>").mains, 0)
        self.assertEqual(parse("<main></main><main></main>").mains, 2)

    def test_layout_adds_a_skip_link_before_the_header(self):
        html = build.layout("标题", '<main class="page"><h1>x</h1></main>', "", "")
        self.assertIn('<a class="skip" href="#main">跳到正文</a>', html)
        self.assertEqual(html.count('id="main"'), 1)
        self.assertLess(html.index('class="skip"'), html.index("<header"))      # 它得是 Tab 的第一站
        self.assertIn("main", parse(html).ids)                                  # 链接有落点

    def test_only_the_first_main_gets_the_id(self):
        html = build.layout("标题", '<main class="page">a</main><main>b</main>', "", "")
        self.assertEqual(html.count('id="main"'), 1)

    def test_404_page_has_no_skip_link(self):
        """404 页带 <base href>，页内的 #main 会被解析到首页去，所以不放。"""
        html = build.layout("没找到", '<main class="page">x</main>', "", "", base_href="https://example.com/site/")
        self.assertNotIn('class="skip"', html)


class RealMarkup(unittest.TestCase):
    def test_labs_index_has_no_nested_links(self):
        """线上的实验室首页就是这里出的问题：卡片是 <a>，里面又列了“相关问题”的 <a>。"""
        used_by = {lab: ["001", "002", "003"] for lab in build.LAB_META}
        html = build.page_labs(used_by)
        self.assertEqual(parse(html).nested, [])
        cards = html.count('class="subj-card lab-card"')
        self.assertEqual(cards, sum(1 for lab in build.LAB_META if build.lab_exists(lab)))
        self.assertGreaterEqual(cards, 30)
        # 每张卡片：一个主链接 + 相关问题的链接，且相关问题的链接在主链接外面
        first = html[html.index('class="subj-card lab-card"'):]
        first = first[: first.index('</p></div>')]
        self.assertEqual(first.count('class="card-main"'), 1)
        self.assertGreater(first.index('<p class="rel">'), first.index("</a>"))

    def test_videos_cover_all_labs_and_have_no_nested_links(self):
        videos = build.load_videos()
        self.assertEqual(set(videos.keys()), set(build.LAB_META.keys()))
        used_by = {lab: ["001"] for lab in build.LAB_META}
        items_by_id = {"001": {"zh": "示例问题"}}
        vhtml = build.page_videos(videos, used_by, items_by_id)
        self.assertEqual(parse(vhtml).nested, [])
        self.assertEqual(vhtml.count('class="video-card"'), len(build.LAB_META))
        lhtml = build.page_lab("primes", "<p>lab</p>", used_by, items_by_id, video=videos["primes"])
        self.assertIn('id="video"', lhtml)
        self.assertEqual(parse(lhtml).nested, [])


if __name__ == "__main__":
    unittest.main()
