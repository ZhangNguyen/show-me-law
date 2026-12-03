r"""H self-check for the pure helpers (no World, no LLM). Run: python test_h.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import h_core as H

assert H.quote_segs("thay thế các Quyết định: số 856/QĐ-TTg ...; số 1080/QĐ-TTg ngày 15") == ["thay thế các Quyết định: số 856/QĐ-TTg", "; số 1080/QĐ-TTg ngày 15"]
assert H.in_order(["a b c d e f g h", "x y z w v u t"], "a b c d e f g h 123 x y z w v u t")
assert not H.in_order(["x y z w v u t", "a b c d e f g h"], "a b c d e f g h 123 x y z w v u t")
txt = "Điều 3. Hiệu lực\n1. Quyết định này có hiệu lực từ ngày ký.\n2. Bãi bỏ Quyết định số 5/QĐ-UBND ngày 1."
assert H.clause_of(txt, "Bãi bỏ Quyết định số 5/QĐ-UBND") == "Khoản 2"
assert H.clause_of(txt, "Hiệu lực") == ""
n = {"lines": ["PHỤ LỤC I", "1. Mục một dài", "‖ STT | Tên", "‖ 1 | A"], "rows": [{"text": "‖ 1 | A", "header": "‖ STT | Tên", "stt": "1"}]}
assert H.make_slices(n) == ["1. Mục một dài", "‖ STT | Tên", "‖ STT | Tên\n‖ 1 | A"], H.make_slices(n)
print("test_h ok")
H.CFG["QUOTE"] = "v2"
assert H.quote_segs("mật khẩu [...] tối thiểu là 08 ký tự; Kinh doanh cảng hàng không") == ["mật khẩu", "tối thiểu là 08 ký tự", "Kinh doanh cảng hàng không"]
import llm
assert llm.parse_json('{"a": 1}"}', robust=True) == {"a": 1} and llm.parse_json('{"a": 1}"}') is None
print("test_h v2 ok")
# H2/B1 self-checks
B = [({"a": 1}, "Điều 5. A\n1. x y z"), ({"a": 2}, "1. x y z"), ({"a": 3}, "Điều 5. A\n1. x y z"), ({"a": 4}, "khác")]
assert [r["a"] for r, _ in H.dedup_blocks(B)] == [1, 4], H.dedup_blocks(B)
nodes = [{"kind": "dieu", "article": "Điều 1", "text": "có hiệu lực kể từ ngày 01 tháng 01 năm 2026"},
         {"kind": "dieu", "article": "Điều 9", "text": "Điều 9. Hiệu lực\nThông tư này có hiệu lực kể từ ngày 01 tháng 01 năm 2026"}]
assert H.pick_node(nodes, ["có hiệu lực kể từ ngày 01 tháng 01 năm 2026"], {"article": "Điều 9"}, "")["article"] == "Điều 9"
assert H.pick_node(nodes, ["thông tư này có hiệu lực"], {"article": ""}, "")["article"] == "Điều 9"
assert H.pick_node(nodes, ["có hiệu lực kể từ ngày"], {"article": ""}, "")["article"] == "Điều 1"  # no hint -> first (v2)
assert H.orig_case("đối với hoạt động", "c) Đối với hoạt động x") == "Đối với hoạt động"
print("test_h H2 ok")
# H2 protocol: per-question Perf decomposition must reproduce rubric Perf (needs runs/e06r3q_M2_dev.jsonl + judge_sol)
import protocol, rubric, json as _j
_g = H.load_set("dev"); _c = protocol.config(_g, [os.path.join(H.OUT, "e06r3q_M2_dev.jsonl")])
assert abs(_c["perf_s"][0] - rubric.rubric("e06r3q", "M2", "dev")["Perf"]) < 0.01, _c["perf_s"]
print("test_h protocol ok")
assert H.subquestions("Mẹ đơn thân nuôi con chưa đủ 18 tuổi, xin mua nhà thì thu nhập tối đa là bao nhiêu?") == ["Mẹ đơn thân nuôi con chưa đủ 18 tuổi xin mua nhà thì thu nhập tối đa là bao nhiêu"]
assert len(H.subquestions("Bộ bỏ từ ngày nào, tỉnh bỏ từ ngày nào và bỏ mấy thủ tục?")) == 3
assert len(H.subquestions("Thời hạn giải quyết là bao lâu?")) == 1
print("test_h checklist ok")
