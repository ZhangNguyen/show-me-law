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
assert H.subquestions("Mẹ đơn thân nuôi con chưa đủ 18 tuổi, xin mua nhà thì thu nhập tối đa là bao nhiêu?") == ["Mẹ đơn thân nuôi con chưa đủ 18 tuổi xin mua nhà thì thu nhập tối đa là bao nhiêu"]
assert len(H.subquestions("Bộ bỏ từ ngày nào, tỉnh bỏ từ ngày nào và bỏ mấy thủ tục?")) == 3
assert len(H.subquestions("Thời hạn giải quyết là bao lâu?")) == 1
H.CFG.update({"CHECKLIST": True, "PROMPT": "v2"}); p1 = H.gen_prompt("Thời hạn giải quyết là bao lâu?", [])
H.CFG["CHECKLIST"] = False; assert p1 == H.gen_prompt("Thời hạn giải quyết là bao lâu?", []), "C1 must not touch 1-part questions"
H.CFG["CHECKLIST"] = True; assert "MỖI vế" in H.gen_prompt("Bộ bỏ từ ngày nào, tỉnh bỏ từ ngày nào và bỏ mấy thủ tục?", [])
H.CFG.update({"CHECKLIST": False, "PROMPT": "v1"})
print("test_h C1 ok")
assert H.INT_REF.findall("theo Điều 16 của Luật này và Điều 3 Nghị định số 343/2025/NĐ-CP") == ["16"]
assert H.INT_REF.findall("khoản 1 Điều 2 Thông tư này; khoản 2 Điều 2 Thông tư số 05") == ["2"]
assert H.INT_REF.findall("quy định tại Điều 7.") == ["7"]
print("test_h M4 ok")
