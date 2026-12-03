"""Hand-written eval items for legal_benchmark_v2 (see build_v2.py). Excerpts copied from data/raw docx text.
source_excerpt: segments separated by ' | ' (each must be verbatim in the item's file)."""
N, V = "no_doc_number", "validity"
ITEMS = []
def add(cat, q, gt, ref, refs, ex, note=""):
    ITEMS.append(dict(category=cat, question=q, ground_truth=gt, reference=ref, refs=refs, source_excerpt=ex, note=note))
def A(doc, art="", cl="", pt=""): return (doc, art, cl, pt)

# ---------- no_doc_number ----------
add(N, "Tôi nhận được quyết định hành chính của xã từ tháng trước, giờ muốn khiếu nại thì còn kịp không, thời hiệu là bao lâu? Nếu lúc đó tôi đang bị ốm nặng thì có được tính không?",
 "Thời hiệu khiếu nại là 90 ngày kể từ ngày nhận được hoặc biết được quyết định hành chính, hành vi hành chính. Nếu không thực hiện được quyền khiếu nại đúng hạn vì ốm đau, thiên tai, địch họa, đi công tác, học tập ở nơi xa hoặc trở ngại khách quan khác thì thời gian có trở ngại đó không tính vào thời hiệu.",
 "Thời hiệu khiếu nại là 90 ngày, kể từ ngày nhận được quyết định hành chính hoặc biết được quyết định hành chính, hành vi hành chính.",
 [A("28/VBHN-VPQH", "Điều 9")],
 "Thời hiệu khiếu nại là 90 ngày, kể từ ngày nhận được quyết định hành chính hoặc biết được quyết định hành chính, hành vi hành chính. | Trường hợp người khiếu nại không thực hiện được quyền khiếu nại theo đúng thời hiệu vì ốm đau, thiên tai, địch họa, đi công tác, học tập ở nơi xa hoặc vì những trở ngại khách quan khác thì thời gian có trở ngại đó không tính vào thời hiệu khiếu nại.")
add(N, "Cơ quan nhận đơn khiếu nại lần đầu của tôi phải giải quyết trong bao nhiêu ngày? Nhà tôi ở vùng sâu, đi lại khó khăn thì có được lâu hơn không?",
 "Thời hạn giải quyết khiếu nại lần đầu không quá 30 ngày kể từ ngày thụ lý (vụ việc phức tạp không quá 45 ngày). Ở vùng sâu, vùng xa đi lại khó khăn thì không quá 45 ngày, vụ việc phức tạp không quá 60 ngày.",
 "Thời hạn giải quyết khiếu nại lần đầu không quá 30 ngày, kể từ ngày thụ lý; đối với vụ việc phức tạp thì thời hạn giải quyết có thể kéo dài hơn nhưng không quá 45 ngày.",
 [A("28/VBHN-VPQH", "Điều 28")],
 "Thời hạn giải quyết khiếu nại lần đầu không quá 30 ngày, kể từ ngày thụ lý; đối với vụ việc phức tạp thì thời hạn giải quyết có thể kéo dài hơn nhưng không quá 45 ngày, kể từ ngày thụ lý. | Ở vùng sâu, vùng xa đi lại khó khăn thì thời hạn giải quyết khiếu nại không quá 45 ngày, kể từ ngày thụ lý; đối với vụ việc phức tạp thì thời hạn giải quyết có thể kéo dài hơn nhưng không quá 60 ngày, kể từ ngày thụ lý.")
add(N, "Tôi tố cáo một cán bộ xã làm sai, cơ quan có thẩm quyền được giải quyết tối đa bao lâu, kể cả khi vụ việc đặc biệt phức tạp phải gia hạn?",
 "Thời hạn giải quyết tố cáo không quá 30 ngày kể từ ngày thụ lý; vụ việc phức tạp có thể gia hạn một lần không quá 30 ngày; vụ việc đặc biệt phức tạp có thể gia hạn hai lần, mỗi lần không quá 30 ngày (tổng tối đa 30 + 60 = 90 ngày).",
 "Thời hạn giải quyết tố cáo là không quá 30 ngày; phức tạp gia hạn một lần không quá 30 ngày; đặc biệt phức tạp gia hạn hai lần, mỗi lần không quá 30 ngày.",
 [A("29/VBHN-VPQH", "Điều 30", "Khoản 1"), A("29/VBHN-VPQH", "Điều 30", "Khoản 2"), A("29/VBHN-VPQH", "Điều 30", "Khoản 3")],
 "1. Thời hạn giải quyết tố cáo là không quá 30 ngày kể từ ngày thụ lý tố cáo. 2. Đối với vụ việc phức tạp thì có thể gia hạn giải quyết tố cáo một lần nhưng không quá 30 ngày. 3. Đối với vụ việc đặc biệt phức tạp thì có thể gia hạn giải quyết tố cáo hai lần, mỗi lần không quá 30 ngày.")
add(N, "Muốn tố cáo hành vi sai phạm của công chức thì phải nộp đơn hay có thể đến nói trực tiếp?",
 "Việc tố cáo được thực hiện bằng đơn hoặc được trình bày trực tiếp tại cơ quan, tổ chức có thẩm quyền.",
 "Việc tố cáo được thực hiện bằng đơn hoặc được trình bày trực tiếp tại cơ quan, tổ chức có thẩm quyền.",
 [A("29/VBHN-VPQH", "Điều 22")],
 "Việc tố cáo được thực hiện bằng đơn hoặc được trình bày trực tiếp tại cơ quan, tổ chức có thẩm quyền.")
add(N, "Em muốn so sánh: thời hạn giải quyết khiếu nại lần đầu bình thường và thời hạn giải quyết tố cáo bình thường khác nhau thế nào (chưa tính gia hạn)?",
 "Cả hai đều không quá 30 ngày kể từ ngày thụ lý: khiếu nại lần đầu (Điều 28 Luật Khiếu nại hợp nhất) và tố cáo (khoản 1 Điều 30 Luật Tố cáo hợp nhất); khác nhau ở mức kéo dài: khiếu nại phức tạp tối đa 45 ngày, tố cáo phức tạp gia hạn thêm một lần không quá 30 ngày.",
 "Khiếu nại lần đầu không quá 30 ngày kể từ ngày thụ lý; giải quyết tố cáo không quá 30 ngày kể từ ngày thụ lý tố cáo.",
 [A("28/VBHN-VPQH", "Điều 28"), A("29/VBHN-VPQH", "Điều 30", "Khoản 1")],
 "Thời hạn giải quyết khiếu nại lần đầu không quá 30 ngày, kể từ ngày thụ lý; | 1. Thời hạn giải quyết tố cáo là không quá 30 ngày kể từ ngày thụ lý tố cáo.",
 "tổng hợp 2 văn bản")
add(N, "Chùa ở Đồng Tháp muốn xin giao đất xây dựng cơ sở tôn giáo thì được giao tối đa bao nhiêu mét vuông? Nếu chùa đã được xếp hạng di tích thì sao?",
 "Hạn mức giao đất cho tổ chức tôn giáo để xây dựng cơ sở tôn giáo không vượt quá 5.000 m2. Nếu nhu cầu lớn hơn hạn mức, tổ chức được xếp hạng di tích lịch sử - văn hóa, danh lam thắng cảnh được giao không vượt quá 2 lần hạn mức (tức 10.000 m2); trường hợp không được xếp hạng thì không vượt quá hạn mức.",
 "Không vượt quá 5.000 m2; nếu được xếp hạng di tích thì không vượt quá 2 lần hạn mức.",
 [A("39/2026/QĐ-UBND", "Điều 3", "Khoản 1"), A("39/2026/QĐ-UBND", "Điều 3", "Khoản 3", "Điểm b")],
 "1. Hạn mức giao đất cho tổ chức tôn giáo, tổ chức tôn giáo trực thuộc để xây dựng cơ sở tôn giáo, trụ sở của tổ chức tôn giáo, tổ chức tôn giáo trực thuộc và công trình tôn giáo hợp pháp khác không vượt quá 5.000 m2 đất (năm ngàn mét vuông). | b) Đối với tổ chức tôn giáo, tổ chức tôn giáo trực thuộc được xếp hạng di tích lịch sử - văn hóa, danh lam thắng cảnh: Không vượt quá 2 lần hạn mức quy định tại khoản 1 Điều này.")
add(N, "Ủy ban Quốc gia về trẻ em hiện nay do cơ quan nào làm thường trực?",
 "Bộ Y tế là cơ quan thường trực của Ủy ban Quốc gia về trẻ em.",
 "Bộ Y tế là cơ quan thường trực của Ủy ban, có trách nhiệm bảo đảm các điều kiện hoạt động.",
 [A("427/QĐ-TTg", "Điều 4", "Khoản 3")],
 "3. Bộ Y tế là cơ quan thường trực của Ủy ban, có trách nhiệm bảo đảm các điều kiện hoạt động, sử dụng bộ máy của mình để thực hiện các nhiệm vụ giúp việc cho Ủy ban, bảo đảm không làm tăng đầu mối tổ chức và không thêm biên chế.")
add(N, "Ủy ban Quốc gia về trẻ em phải báo cáo tình hình hoạt động theo chu kỳ nào và ai gửi cho ai?",
 "Định kỳ trước ngày 31 tháng 12 hằng năm, Bộ Y tế báo cáo tình hình hoạt động của Ủy ban gửi Bộ Nội vụ và Văn phòng Chính phủ để tổng hợp, báo cáo Thủ tướng Chính phủ.",
 "Định kỳ trước ngày 31 tháng 12 hằng năm, Bộ Y tế báo cáo ... gửi Bộ Nội vụ và Văn phòng Chính phủ.",
 [A("427/QĐ-TTg", "Điều 5", "Khoản 2")],
 "2. Định kỳ trước ngày 31 tháng 12 hằng năm, Bộ Y tế báo cáo tình hình hoạt động của Ủy ban gửi Bộ Nội vụ và Văn phòng Chính phủ để tổng hợp, báo cáo Thủ tướng Chính phủ.")
add(N, "Kinh phí hoạt động của Ủy ban Quốc gia về trẻ em lấy từ đâu?",
 "Do ngân sách nhà nước bảo đảm, bố trí trong kinh phí hoạt động thường xuyên của Bộ Y tế và các nguồn kinh phí hợp pháp khác (nếu có).",
 "Kinh phí do ngân sách nhà nước bảo đảm, bố trí trong kinh phí hoạt động thường xuyên của Bộ Y tế.",
 [A("427/QĐ-TTg", "Điều 6")],
 "Kinh phí hoạt động của Ủy ban do ngân sách nhà nước bảo đảm và được bố trí trong kinh phí hoạt động thường xuyên của Bộ Y tế và các nguồn kinh phí hợp pháp khác (nếu có).")
add(N, "Ai làm Chủ tịch, Phó Chủ tịch Thường trực và các Phó Chủ tịch của ủy ban phối hợp liên ngành về sông Mê Công của Việt Nam?",
 "Chủ tịch: Bộ trưởng Bộ Nông nghiệp và Môi trường (kiêm Ủy viên Hội đồng Ủy hội sông Mê Công quốc tế của Việt Nam); Phó Chủ tịch Thường trực: Thứ trưởng Bộ Nông nghiệp và Môi trường; các Phó Chủ tịch: Thứ trưởng các Bộ Ngoại giao và Tài chính.",
 "Chủ tịch: Bộ trưởng Bộ Nông nghiệp và Môi trường; Phó Chủ tịch Thường trực: Thứ trưởng Bộ Nông nghiệp và Môi trường; các Phó Chủ tịch: Thứ trưởng các Bộ Ngoại giao và Tài chính.",
 [A("426/QĐ-TTg", "Điều 3", "Khoản 1"), A("426/QĐ-TTg", "Điều 3", "Khoản 2"), A("426/QĐ-TTg", "Điều 3", "Khoản 3")],
 "1. Chủ tịch: Bộ trưởng Bộ Nông nghiệp và Môi trường kiêm Ủy viên Hội đồng Ủy hội sông Mê Công quốc tế của Việt Nam. 2. Phó Chủ tịch Thường trực: Thứ trưởng Bộ Nông nghiệp và Môi trường. 3. Các Phó Chủ tịch: Thứ trưởng các Bộ: Ngoại giao và Tài chính.")
add(N, "Ai có quyền ban hành quy chế tổ chức và hoạt động của Ủy ban sông Mê Công Việt Nam?",
 "Chủ tịch Ủy ban sông Mê Công Việt Nam ban hành Quy chế tổ chức và hoạt động của Ủy ban.",
 "Chủ tịch Ủy ban sông Mê Công Việt Nam có trách nhiệm ban hành Quy chế tổ chức và hoạt động của Ủy ban.",
 [A("426/QĐ-TTg", "Điều 6", "Khoản 1", "Điểm b")],
 "1. Chủ tịch Ủy ban sông Mê Công Việt Nam có trách nhiệm sau: | b) Ban hành Quy chế tổ chức và hoạt động của Ủy ban sông Mê Công Việt Nam.",
 "Điều 6 khoản 1 điểm b; segment 1 là dòng dẫn")
add(N, "Quỹ phòng, chống thiên tai của Hà Nội có phải là pháp nhân không, có con dấu riêng và tài khoản ở đâu?",
 "Quỹ là quỹ tài chính nhà nước ngoài ngân sách, có tư cách pháp nhân, con dấu riêng, được mở tài khoản tại Kho bạc Nhà nước và các ngân hàng thương mại hoạt động hợp pháp tại Việt Nam.",
 "Quỹ có tư cách pháp nhân, con dấu riêng và được mở tài khoản tại Kho bạc Nhà nước và các ngân hàng thương mại.",
 [A("972/QĐ-UBND", "Điều 1", "Khoản 1")],
 "1. Quỹ phòng, chống thiên tai thành phố Hà Nội (sau đây gọi tắt là Quỹ) là Quỹ tài chính nhà nước ngoài ngân sách. Quỹ có tư cách pháp nhân, con dấu riêng và được mở tài khoản tại Kho bạc Nhà nước và các ngân hàng thương mại hoạt động hợp pháp tại Việt Nam.",
 "Điều 1 của Quy chế ban hành kèm theo QĐ (số Điều trùng với Điều 1 của QĐ)")
add(N, "Doanh nghiệp, người dân ở Hà Nội đóng góp vào quỹ phòng chống thiên tai thì mức đóng và đối tượng đóng theo quy định nào?",
 "Thực hiện theo khoản 1, khoản 3 Điều 12 Nghị định 78/2021/NĐ-CP được điều chỉnh, bổ sung tại khoản 7 Điều 1 Nghị định 63/2025/NĐ-CP.",
 "Thực hiện theo quy định tại khoản 1, khoản 3 Điều 12 Nghị định số 78/2021/NĐ-CP ... khoản 7 Điều 1 Nghị định số 63/2025/NĐ-CP.",
 [A("972/QĐ-UBND", "Điều 8")],
 "Thực hiện theo quy định tại khoản 1, khoản 3 Điều 12 Nghị định số 78/2021/NĐ-CP được điều chỉnh, bổ sung tại khoản 7 Điều 1 Nghị định số 63/2025/NĐ-CP.",
 "Điều 8 của Quy chế ban hành kèm theo QĐ")
add(N, "Đội kiểm tra liên ngành 178 phòng chống mại dâm của thành phố Hồ Chí Minh do cơ quan nào làm thường trực, ai làm Đội trưởng và Sở Y tế phải cử tối thiểu bao nhiêu công chức làm thành viên?",
 "Sở Y tế làm thường trực, chủ trì và cử công chức lãnh đạo Chi cục Phòng, chống tệ nạn xã hội đảm nhận Đội trưởng; Sở Y tế cử ít nhất 12 công chức làm thành viên.",
 "Do Sở Y tế làm thường trực; công chức lãnh đạo Chi cục Phòng, chống tệ nạn xã hội làm Đội trưởng; Sở Y tế cử ít nhất 12 công chức.",
 [A("1314/QĐ-UBND", "Điều 7", "Khoản 2"), A("1314/QĐ-UBND", "Điều 7", "Khoản 3")],
 "2. Đội kiểm tra liên ngành 178 Thành phố do Sở Y tế làm thường trực, chủ trì và cử công chức lãnh đạo Chi cục Phòng, chống tệ nạn xã hội đảm nhận Đội trưởng. | - Sở Y tế cử ít nhất 12 công chức phụ trách phòng, chống tệ nạn xã hội, kiểm tra - pháp chế, nghiệp vụ y và các phòng chuyên môn nghiệp vụ khác tham gia làm thành viên.",
 "Điều 7 của Quy chế ban hành kèm theo QĐ")
add(N, "Khi dùng mạng xã hội, bộ quy tắc ứng xử văn hóa trên môi trường số khuyến nghị cá nhân nên dùng tên gì?",
 "Nên sử dụng họ tên thật của cá nhân hoặc tên, thương hiệu thuộc sở hữu hợp pháp khi tham gia các hoạt động trên môi trường số.",
 "Nên sử dụng họ tên thật của cá nhân hoặc tên, thương hiệu thuộc sở hữu hợp pháp.",
 [A("423/QĐ-BVHTTDL", "Điều 5", "Khoản 2")],
 "2. Nên sử dụng họ tên thật của cá nhân hoặc tên, thương hiệu thuộc sở hữu hợp pháp khi tham gia các hoạt động trên môi trường số.",
 "Điều 5 của Bộ Quy tắc ban hành kèm theo QĐ")
add(N, "Tôi làm KOL, quảng cáo sản phẩm trên mạng thì có phải nói rõ là quảng cáo hoặc được tài trợ không?",
 "Có. Người có ảnh hưởng khi quảng cáo trên môi trường số cần thông báo công khai với người tiếp nhận việc mình thực hiện quảng cáo hoặc có nhận được tài trợ, và bảo đảm nội dung quảng cáo trung thực.",
 "Cần thông báo công khai với người tiếp nhận quảng cáo việc mình thực hiện quảng cáo hoặc có nhận được tài trợ.",
 [A("423/QĐ-BVHTTDL", "Điều 5", "Khoản 8", "Điểm d")],
 "d) Khi thực hiện quảng cáo trên môi trường số, cần thông báo công khai với người tiếp nhận quảng cáo việc mình thực hiện quảng cáo hoặc có nhận được tài trợ",
 "Điều 5 của Bộ Quy tắc ban hành kèm theo QĐ")
add(N, "Mua nhà ở xã hội: người độc thân thu nhập bình quân hàng tháng tối đa bao nhiêu, và vợ chồng thì tổng tối đa bao nhiêu?",
 "Với đối tượng tại khoản 5, 6, 8 Điều 76 Luật Nhà ở: người độc thân có thu nhập bình quân hàng tháng thực nhận không quá 20 triệu đồng; người đã kết hôn thì tổng thu nhập của hai vợ chồng không quá 40 triệu đồng.",
 "Độc thân không quá 20 triệu đồng; đã kết hôn tổng thu nhập hai vợ chồng không quá 40 triệu đồng.",
 [A("13/VBHN-BXD", "Điều 30", "Khoản 1", "Điểm a"), A("13/VBHN-BXD", "Điều 30", "Khoản 1", "Điểm b")],
 "a) Trường hợp người đứng đơn là người chưa kết hôn hoặc được xác nhận là độc thân thì có thu nhập bình quân hàng tháng thực nhận không quá 20 triệu đồng tính theo Bảng tiền công, tiền lương do cơ quan, đơn vị, doanh nghiệp nơi đối tượng làm việc xác nhận. | b) Trường hợp người đứng đơn đã kết hôn theo quy định của pháp luật thì người đứng đơn và vợ (chồng) của người đó có tổng thu nhập bình quân hàng tháng thực nhận không quá 40 triệu đồng")
add(N, "Mẹ đơn thân đang nuôi con nhỏ chưa đủ 18 tuổi, xin mua nhà ở xã hội thì mức thu nhập tối đa là bao nhiêu?",
 "Người chưa kết hôn hoặc được xác nhận độc thân đang nuôi con dưới tuổi thành niên có thu nhập bình quân hàng tháng thực nhận không quá 30 triệu đồng.",
 "Không quá 30 triệu đồng đối với người độc thân đang nuôi con dưới tuổi thành niên.",
 [A("13/VBHN-BXD", "Điều 30", "Khoản 1", "Điểm a")],
 "Trường hợp người đứng đơn là người chưa kết hôn hoặc được xác nhận là độc thân đang nuôi con dưới tuổi thành niên thì thu nhập bình quân hàng tháng thực nhận không quá 30 triệu đồng")
add(N, "Thu nhập để xét điều kiện mua nhà ở xã hội được tính trong khoảng thời gian bao lâu?",
 "Trong 12 tháng liền kề, tính từ thời điểm cơ quan có thẩm quyền thực hiện xác nhận.",
 "Thời gian xác định điều kiện về thu nhập là trong 12 tháng liền kề, tính từ thời điểm cơ quan có thẩm quyền thực hiện xác nhận.",
 [A("13/VBHN-BXD", "Điều 30", "Khoản 1", "Điểm c")],
 "c) Thời gian xác định điều kiện về thu nhập theo quy định tại điểm a, điểm b khoản này là trong 12 tháng liền kề, tính từ thời điểm cơ quan có thẩm quyền thực hiện xác nhận.")
add(N, "Hộ nghèo, cận nghèo muốn thuê, mua nhà ở xã hội thì điều kiện về thu nhập xét như thế nào?",
 "Đối với đối tượng tại khoản 2, 3, 4 Điều 76 Luật Nhà ở thì phải thuộc hộ gia đình nghèo, cận nghèo theo chuẩn nghèo của Chính phủ.",
 "Phải thuộc trường hợp hộ gia đình nghèo, cận nghèo theo chuẩn nghèo của Chính phủ.",
 [A("13/VBHN-BXD", "Điều 30", "Khoản 3")],
 "3. Đối với đối tượng quy định tại khoản 2, khoản 3 và khoản 4 Điều 76 của Luật Nhà ở thì phải thuộc trường hợp hộ gia đình nghèo, cận nghèo theo chuẩn nghèo của Chính phủ.")
add(N, "Chủ đầu tư dự án nhà ở xã hội được hưởng lợi nhuận tối đa bao nhiêu phần trăm?",
 "Lợi nhuận định mức được xác định tối đa bằng 10% tổng chi phí đầu tư xây dựng phần diện tích nhà ở xã hội.",
 "Lợi nhuận định mức tối đa bằng 10% tổng chi phí đầu tư xây dựng phần diện tích nhà ở xã hội.",
 [A("13/VBHN-BXD", "Điều 22", "Khoản 1")],
 "1. Lợi nhuận định mức của chủ đầu tư dự án đầu tư xây dựng nhà ở xã hội quy định tại điểm c khoản 2 Điều 85 của Luật Nhà ở được xác định tối đa bằng 10% tổng chi phí đầu tư xây dựng phần diện tích nhà ở xã hội được xác định theo quy định tại khoản 2 Điều này.")
add(N, "Con hẻm nhỏ trong đô thị xe ô tô không vào được thì có phải để hành lang an toàn đường bộ không?",
 "Không bắt buộc: đối với đường thôn, đường ngõ, ngách, kiệt, hẻm trong đô thị và đường khác không cho xe ô tô di chuyển thì không bắt buộc bố trí hành lang an toàn đường bộ.",
 "Đường thôn, ngõ, ngách, kiệt, hẻm trong đô thị và đường khác không cho xe ô tô di chuyển thì không bắt buộc bố trí hành lang an toàn đường bộ.",
 [A("49/VBHN-VPQH", "Điều 15", "Khoản 1", "Điểm e")],
 "e) Đối với đường thôn, đường ngõ, ngách, kiệt, hẻm trong đô thị và đường khác không cho xe ô tô di chuyển thì không bắt buộc bố trí hành lang an toàn đường bộ.")
add(N, "Đường đi chung với đê, hành lang an toàn đường bộ chồng lấn hành lang bảo vệ đê thì ưu tiên bên nào?",
 "Ưu tiên bố trí hành lang bảo vệ đê; trường hợp hành lang an toàn đường bộ lớn hơn hành lang bảo vệ đê thì tính theo hành lang an toàn đường bộ.",
 "Phân định ranh giới quản lý theo nguyên tắc ưu tiên bố trí hành lang bảo vệ đê; nếu hành lang an toàn đường bộ lớn hơn thì tính theo hành lang an toàn đường bộ.",
 [A("49/VBHN-VPQH", "Điều 15", "Khoản 2", "Điểm c")],
 "c) Đường bộ đi chung với đê hoặc có hành lang an toàn chồng lấn với hành lang bảo vệ đê, việc phân định ranh giới quản lý theo nguyên tắc ưu tiên bố trí hành lang bảo vệ đê; trường hợp hành lang an toàn đường bộ lớn hơn hành lang bảo vệ đê thì tính theo hành lang an toàn đường bộ;")
add(N, "Những loại đường cao tốc nào thì Nhà nước thu phí sử dụng?",
 "Nhà nước thu phí đối với phương tiện lưu thông trên đường cao tốc thuộc sở hữu toàn dân do Nhà nước đại diện chủ sở hữu và trực tiếp quản lý, khai thác, gồm: đường cao tốc đầu tư công; và đường cao tốc đầu tư theo hình thức khác khi kết thúc hợp đồng, chuyển giao cho Nhà nước.",
 "Phí sử dụng đường cao tốc thu đối với đường cao tốc do Nhà nước đầu tư công hoặc đầu tư theo hình thức khác khi kết thúc hợp đồng, chuyển giao cho Nhà nước.",
 [A("49/VBHN-VPQH", "Điều 50", "Khoản 1")],
 "1. Nhà nước thu phí sử dụng đường cao tốc đối với phương tiện lưu thông trên đường cao tốc thuộc sở hữu toàn dân do Nhà nước đại diện chủ sở hữu và trực tiếp quản lý, khai thác, bao gồm: a) Đường cao tốc do Nhà nước đầu tư theo hình thức đầu tư công; b) Đường cao tốc được đầu tư theo các hình thức khác khi kết thúc hợp đồng, chuyển giao cho Nhà nước.")
add(N, "Pháp luật định nghĩa đường bộ gồm những hạng mục nào?",
 "Đường bộ gồm: đường, cầu đường bộ, cống đường bộ, hầm đường bộ, bến phà đường bộ, cầu phao đường bộ, đường cứu nạn và các công trình phụ trợ gắn liền với đường bộ.",
 "Đường bộ bao gồm: đường, cầu đường bộ, cống đường bộ, hầm đường bộ, bến phà đường bộ, cầu phao đường bộ, đường cứu nạn và các công trình phụ trợ gắn liền với đường bộ.",
 [A("49/VBHN-VPQH", "Điều 2", "Khoản 2")],
 "2. Đường bộ bao gồm: đường, cầu đường bộ, cống đường bộ, hầm đường bộ, bến phà đường bộ, cầu phao đường bộ, đường cứu nạn và các công trình phụ trợ gắn liền với đường bộ.")
add(N, "Phép bay cho chuyến bay hạ cánh tại sân bay Việt Nam và chuyến bay chỉ bay qua vùng trời Việt Nam có hiệu lực trong khung giờ nào?",
 "Chuyến bay cất, hạ cánh tại cảng hàng không, sân bay Việt Nam: từ 12 giờ trước đến 24 giờ sau giờ dự kiến ghi trong phép bay. Chuyến bay qua vùng trời Việt Nam: từ 03 giờ trước đến 72 giờ sau giờ dự kiến ghi trong phép bay.",
 "Cất, hạ cánh: 12 giờ trước đến 24 giờ sau; bay qua vùng trời: 03 giờ trước đến 72 giờ sau giờ dự kiến.",
 [A("12/VBHN-BXD", "Điều 18", "Khoản 2"), A("12/VBHN-BXD", "Điều 18", "Khoản 3")],
 "2. Phép bay cho chuyến bay cất, hạ cánh tại cảng hàng không, sân bay Việt Nam có giá trị hiệu lực từ mười hai (12) giờ trước giờ dự kiến ghi trong phép bay đến hai mươi bốn (24) giờ sau giờ dự kiến cất, hạ cánh ghi trong phép bay. 3. Phép bay cho chuyến bay qua vùng trời Việt Nam có giá trị hiệu lực trong phạm vi thời gian từ ba (03) giờ trước giờ dự kiến ghi trong phép bay đến bảy mươi hai (72) giờ sau giờ dự kiến ghi trong phép bay.")
add(N, "Hãng hàng không có vốn đầu tư nước ngoài có phải xin riêng giấy phép kinh doanh vận chuyển hàng không không, hay giấy chứng nhận đầu tư đã thay thế?",
 "Giấy chứng nhận đầu tư cho dự án có vốn đầu tư nước ngoài đồng thời là Giấy phép kinh doanh vận chuyển hàng không, Giấy phép kinh doanh hàng không chung vì mục đích thương mại.",
 "Giấy chứng nhận đầu tư cho dự án đầu tư có vốn đầu tư nước ngoài đồng thời là Giấy phép kinh doanh vận chuyển hàng không.",
 [A("11/VBHN-BXD", "Điều 4", "Khoản 2")],
 "2. Giấy chứng nhận đầu tư cho dự án đầu tư có vốn đầu tư nước ngoài đồng thời là Giấy phép kinh doanh vận chuyển hàng không, Giấy phép kinh doanh hàng không chung vì mục đích thương mại.")
add(N, "Những ngành, nghề nào trong lĩnh vực hàng không dân dụng là ngành nghề kinh doanh có điều kiện, và quy định này có áp dụng cho sân bay chuyên dùng không?",
 "Gồm: kinh doanh vận tải hàng không; cảng hàng không, sân bay; dịch vụ hàng không tại cảng hàng không, sân bay; dịch vụ thiết kế, sản xuất, bảo dưỡng hoặc thử nghiệm tàu bay, động cơ, cánh quạt và trang thiết bị tàu bay tại Việt Nam; dịch vụ bảo đảm hoạt động bay; dịch vụ đào tạo, huấn luyện nghiệp vụ nhân viên hàng không. Nghị định không áp dụng đối với sân bay chuyên dùng.",
 "Nghị định quy định 6 nhóm ngành nghề kinh doanh có điều kiện và không áp dụng đối với sân bay chuyên dùng.",
 [A("10/VBHN-BXD", "Điều 1", "Khoản 1"), A("10/VBHN-BXD", "Điều 1", "Khoản 2")],
 "a) Kinh doanh vận tải hàng không; b) Kinh doanh cảng hàng không, sân bay; c) Kinh doanh dịch vụ hàng không tại cảng hàng không, sân bay; d) Kinh doanh dịch vụ thiết kế, sản xuất, bảo dưỡng hoặc thử nghiệm tàu bay, động cơ tàu bay, cánh quạt tàu bay và trang thiết bị tàu bay tại Việt Nam; đ) Kinh doanh dịch vụ bảo đảm hoạt động bay; e) Kinh doanh dịch vụ đào tạo, huấn luyện nghiệp vụ nhân viên hàng không. 2. Nghị định này không áp dụng đối với sân bay chuyên dùng.")
add(N, "Nếu có người xúc phạm danh dự người ứng cử đại biểu Quốc hội vì định kiến giới thì bị phạt tiền bao nhiêu?",
 "Phạt tiền từ 3.000.000 đồng đến 4.000.000 đồng đối với hành vi xúc phạm danh dự, nhân phẩm của người tự ứng cử, được giới thiệu ứng cử đại biểu Quốc hội, đại biểu HĐND... vì định kiến giới (khoản 1 Điều 6 Nghị định 125/2021/NĐ-CP, được sửa đổi tại Điều 2 Nghị định 76/2026/NĐ-CP).",
 "Phạt tiền từ 3.000.000 đồng đến 4.000.000 đồng.",
 [A("76/2026/NĐ-CP", "Điều 2")],
 "1. Phạt tiền từ 3.000.000 đồng đến 4.000.000 đồng đối với một trong các hành vi sau đây: a) Xúc phạm danh dự, nhân phẩm của người từ ứng cử, được giới thiệu ứng cử đại biểu Quốc hội, đại biểu Hội đồng nhân dân, vào cơ quan lãnh đạo của tổ chức chính trị",
 "văn bản sửa đổi: Điều 2 sửa khoản 1 Điều 6 NĐ 125/2021; nguồn viết 'người từ ứng cử' (nguyên văn)")
add(N, "Mức phạt tiền tối đa trong lĩnh vực năng lượng nguyên tử là bao nhiêu với cá nhân và với tổ chức?",
 "Đối với cá nhân đến 1.000.000.000 đồng, đối với tổ chức đến 2.000.000.000 đồng.",
 "Mức phạt tiền tối đa trong lĩnh vực năng lượng nguyên tử đối với cá nhân đến 1.000.000.000 đồng, đối với tổ chức đến 2.000.000.000 đồng.",
 [A("71/2026/NĐ-CP", "Điều 4", "Khoản 1")],
 "1. Mức phạt tiền tối đa trong lĩnh vực năng lượng nguyên tử đối với cá nhân đến 1.000.000.000 đồng, đối với tổ chức đến 2.000.000.000 đồng.")
add(N, "Cơ quan hành chính thực hiện chế độ tự chủ kinh phí quản lý hành chính thì có được xin tăng kinh phí được giao không?",
 "Nguyên tắc là không tăng kinh phí quản lý hành chính được giao, trừ trường hợp được điều chỉnh tại Điều 8 của Nghị định.",
 "Không tăng kinh phí quản lý hành chính được giao, trừ trường hợp quy định tại Điều 8 của Nghị định này.",
 [A("75/2026/NĐ-CP", "Điều 4", "Khoản 2")],
 "2. Không tăng kinh phí quản lý hành chính được giao, trừ trường hợp quy định tại Điều 8 của Nghị định này.")
add(N, "Công trình thủy lợi nội đồng, thủy lợi nhỏ do tổ chức thủy lợi cơ sở quản lý có thuộc phạm vi quản lý tài sản kết cấu hạ tầng thủy lợi của Nhà nước theo nghị định mới không?",
 "Không. Nghị định không điều chỉnh tài sản là công trình thủy lợi nội đồng, công trình thủy lợi nhỏ giao cho tổ chức thủy lợi cơ sở quản lý theo pháp luật về thủy lợi.",
 "Nghị định này không điều chỉnh đối với tài sản kết cấu hạ tầng thủy lợi là công trình thủy lợi nội đồng, công trình thủy lợi nhỏ được giao cho tổ chức thủy lợi cơ sở quản lý.",
 [A("74/2026/NĐ-CP", "Điều 1", "Khoản 2", "Điểm a")],
 "a) Tài sản kết cấu hạ tầng thủy lợi là công trình thủy lợi nội đồng, công trình thủy lợi nhỏ được giao cho tổ chức thủy lợi cơ sở quản lý theo quy định của pháp luật về thủy lợi.")
add(N, "Dự án điện hạt nhân Ninh Thuận 1: ai chủ trì thẩm định báo cáo nghiên cứu tiền khả thi điều chỉnh chủ trương đầu tư?",
 "Bộ Tài chính tiếp tục chủ trì tổ chức thẩm định và Bộ trưởng Bộ Tài chính làm Chủ tịch Hội đồng thẩm định.",
 "Bộ Tài chính tiếp tục thực hiện nhiệm vụ chủ trì tổ chức thẩm định; Bộ trưởng Bộ Tài chính làm Chủ tịch Hội đồng thẩm định.",
 [A("46/NQ-CP", "Điều 1")],
 "Bộ Tài chính tiếp tục thực hiện nhiệm vụ chủ trì tổ chức thẩm định và Bộ trưởng Bộ Tài chính làm Chủ tịch Hội đồng thẩm định Báo cáo nghiên cứu tiền khả thi điều chỉnh chủ trương đầu tư dự án điện hạt nhân Ninh Thuận 1")
add(N, "Chính phủ vừa đề nghị bổ sung vào chương trình lập pháp 2026 dự án luật sửa đổi 04 luật lĩnh vực nội vụ, đó là những luật nào?",
 "Bộ luật Lao động năm 2019, Luật Lưu trữ năm 2024, Luật Bình đẳng giới năm 2006 và Luật Hoạt động chữ thập đỏ năm 2008.",
 "04 Luật thuộc lĩnh vực nội vụ (Bộ luật Lao động năm 2019, Luật Lưu trữ năm 2024, Luật Bình đẳng giới năm 2006 và Luật Hoạt động chữ thập đỏ năm 2008).",
 [A("47/NQ-CP", "Điều 1")],
 "Thống nhất trình Ủy ban Thường vụ Quốc hội về việc bổ sung dự án Luật sửa đổi, bổ sung một số điều của 04 Luật thuộc lĩnh vực nội vụ (Bộ luật Lao động năm 2019, Luật Lưu trữ năm 2024, Luật Bình đẳng giới năm 2006 và Luật Hoạt động chữ thập đỏ năm 2008)")
add(N, "Cán bộ quân đội nghỉ hưu đi an điều dưỡng bằng phiếu mời gia đình thì được đưa theo tối đa mấy người thân và gồm những ai?",
 "Phiếu mời gia đình gồm cá nhân cán bộ Quân đội nghỉ hưu và không quá 04 thân nhân: cha đẻ, mẹ đẻ; cha vợ, mẹ vợ hoặc cha chồng, mẹ chồng; vợ hoặc chồng; con đẻ, con nuôi theo quy định của pháp luật.",
 "Phiếu mời gia đình gồm cá nhân cán bộ Quân đội nghỉ hưu và không quá 04 thân nhân.",
 [A("17/2026/TT-BQP", "Điều 3", "Khoản 1", "Điểm c")],
 "c) Phân loại phiếu mời, gồm 02 loại: Phiếu mời cá nhân và phiếu mời gia đình (phiếu mời gia đình gồm cá nhân cán bộ Quân đội nghỉ hưu và không quá 04 thân nhân (cha đẻ, mẹ đẻ; cha vợ, mẹ vợ hoặc cha chồng, mẹ chồng; vợ hoặc chồng; con đẻ, con nuôi theo quy định của pháp luật)).")
add(N, "Cán bộ quân đội nghỉ hưu mắc bệnh hiểm nghèo cần giám định y khoa thì ai thanh toán chi phí khám giám định cho Hội đồng giám định?",
 "Bộ Tư lệnh Thủ đô Hà Nội hoặc Bộ Chỉ huy quân sự cấp tỉnh có trách nhiệm thanh toán chi phí khám giám định y khoa cho Hội đồng giám định y khoa.",
 "Bộ Tư lệnh Thủ đô Hà Nội hoặc Bộ Chỉ huy quân sự cấp tỉnh thanh toán chi phí khám giám định y khoa cho Hội đồng giám định y khoa.",
 [A("17/2026/TT-BQP", "Điều 4", "Khoản 1")],
 "1. Bộ Tư lệnh Thủ đô Hà Nội hoặc Bộ Chỉ huy quân sự cấp tỉnh có trách nhiệm thanh toán chi phí khám giám định y khoa cho Hội đồng giám định y khoa.")
add(N, "Quy chế trung tâm dữ liệu của thành phố yêu cầu mật khẩu của cán bộ, công chức tối thiểu bao nhiêu ký tự, của quản trị hệ thống bao nhiêu, và bao lâu phải đổi?",
 "Mật khẩu của cán bộ, công chức, viên chức và người sử dụng tối thiểu 08 ký tự; mật khẩu quản trị, truy cập hệ thống tối thiểu 12 ký tự; mật khẩu của người sử dụng và của người quản trị hệ thống được thiết lập định kỳ thay đổi 03 tháng/lần.",
 "Người sử dụng tối thiểu 08 ký tự; quản trị tối thiểu 12 ký tự; định kỳ đổi 03 tháng/lần.",
 [A("26/2026/QĐ-UBND", "Điều 9", "Khoản 3", "Điểm a"), A("26/2026/QĐ-UBND", "Điều 9", "Khoản 3", "Điểm c")],
 "- Đối với mật khẩu của cán bộ, công chức, viên chức và người sử dụng (dùng để đăng nhập thư điện tử, ứng dụng nghiệp vụ, máy tính cá nhân) tối thiểu là 08 (tám) ký tự; - Đối với mật khẩu quản trị, truy cập hệ thống (sử dụng cho các hệ thống mạng, bảo mật, máy chủ, thư điện tử, ứng dụng) tối thiểu là 12 (mười hai) ký tự. | - Đối với mật khẩu của người sử dụng: được thiết lập trên hệ thống định kỳ thay đổi 03 tháng/lần;",
 "Điều 9 của Quy chế ban hành kèm theo QĐ (Trung tâm dữ liệu TP Cần Thơ)")
add(N, "Công ty xây dựng thì thời điểm xác định doanh thu tính thuế thu nhập doanh nghiệp là lúc nào, có phải đợi thu được tiền không?",
 "Là thời điểm nghiệm thu công trình, hạng mục công trình, khối lượng xây dựng, lắp đặt, không phân biệt đã thu được tiền hay chưa thu được tiền.",
 "Thời điểm xác định doanh thu tính thuế TNDN là thời điểm nghiệm thu công trình, hạng mục công trình, khối lượng xây dựng, lắp đặt, không phân biệt đã thu được tiền hay chưa.",
 [A("20/2026/TT-BTC", "Điều 5", "Khoản 1", "Điểm c")],
 "c) Đối với hoạt động xây dựng, lắp đặt (bao gồm cả đóng tàu), thời điểm xác định doanh thu tính thuế thu nhập doanh nghiệp là thời điểm nghiệm thu công trình, hạng mục công trình, khối lượng xây dựng, lắp đặt, không phân biệt đã thu được tiền hay chưa thu được tiền;")
add(N, "Học sinh tiểu học và học sinh trung học phổ thông học giáo dục quốc phòng và an ninh khác nhau thế nào?",
 "Ở tiểu học, trung học cơ sở: lồng ghép qua nội dung các môn học và hoạt động ngoại khóa phù hợp lứa tuổi. Ở trung học phổ thông, trung cấp chuyên nghiệp, trung cấp nghề: là môn học chính khóa.",
 "Tiểu học, THCS: lồng ghép trong các môn học; THPT, trung cấp: môn học chính khóa.",
 [A("48/VBHN-VPQH", "Điều 10", "Khoản 1"), A("48/VBHN-VPQH", "Điều 11", "Khoản 1")],
 "1. Giáo dục quốc phòng và an ninh trong trường tiểu học, trung học cơ sở được thực hiện lồng ghép thông qua nội dung các môn học trong chương trình, kết hợp với hoạt động ngoại khoá phù hợp với lứa tuổi. | 1. Giáo dục quốc phòng và an ninh trong trường trung học phổ thông, trung cấp chuyên nghiệp, trung cấp nghề là môn học chính khóa.",
 "tổng hợp 2 Điều")
add(N, "Pháp luật hiện hành định nghĩa nông thôn như thế nào?",
 "Nông thôn là nơi sinh sống của cộng đồng dân cư và chủ yếu hoạt động trong lĩnh vực nông nghiệp.",
 "Nông thôn là nơi sinh sống của cộng đồng dân cư và chủ yếu hoạt động trong lĩnh vực nông nghiệp.",
 [A("33/VBHN-VPQH", "Điều 2", "Khoản 3")],
 "3. Nông thôn là nơi sinh sống của cộng đồng dân cư và chủ yếu hoạt động trong lĩnh vực nông nghiệp.")
add(N, "Thủ tướng yêu cầu các thương nhân đầu mối xăng dầu phải làm gì để bảo đảm nguồn cung và việc bán hàng cho người dân?",
 "Bộ trưởng Bộ Công Thương chỉ đạo các thương nhân đầu mối chủ động xây dựng kế hoạch nguồn hàng, bảo đảm cung cấp đầy đủ xăng dầu cho hệ thống phân phối; duy trì hoạt động bán hàng thường xuyên, bán đúng giá niêm yết.",
 "Chỉ đạo thương nhân đầu mối xây dựng kế hoạch nguồn hàng, cung cấp đầy đủ cho hệ thống phân phối, duy trì bán hàng thường xuyên, bán đúng giá niêm yết.",
 [A("22/CĐ-TTg", "", "Khoản 1", "Điểm b")],
 "Chỉ đạo các thương nhân đầu mối sản xuất, kinh doanh xăng dầu chủ động xây dựng kế hoạch nguồn hàng, bảo đảm cung cấp đầy đủ xăng dầu cho hệ thống phân phối; duy trì hoạt động bán hàng thường xuyên, bán đúng giá niêm yết;",
 "Công điện không có Điều; ref là mục 1 điểm b (article rỗng)")

# ---------- validity ----------
add(V, "Quyết định quy định hạn mức giao đất cho tổ chức tôn giáo ở Đồng Tháp (39/2026/QĐ-UBND) có hiệu lực từ ngày nào và làm hết hiệu lực những quyết định nào?",
 "Có hiệu lực từ ngày 01/4/2026; làm hết hiệu lực Quyết định 46/2024/QĐ-UBND của UBND tỉnh Tiền Giang và Quyết định 32/2025/QĐ-UBND của UBND tỉnh Đồng Tháp về hạn mức giao đất cho tổ chức tôn giáo.",
 "Quyết định này có hiệu lực kể từ ngày 01 tháng 4 năm 2026. Các Quyết định sau hết hiệu lực: 46/2024/QĐ-UBND (Tiền Giang), 32/2025/QĐ-UBND (Đồng Tháp).",
 [A("39/2026/QĐ-UBND", "Điều 4"), A("39/2026/QĐ-UBND", "Điều 4", "Khoản 1"), A("39/2026/QĐ-UBND", "Điều 4", "Khoản 2")],
 "Quyết định này có hiệu lực kể từ ngày 01 tháng 4 năm 2026. Các Quyết định sau hết hiệu lực kể từ ngày Quyết định này có hiệu lực thi hành: | 1. Quyết định số 46/2024/QĐ-UBND ngày 14 tháng 10 năm 2024 của Ủy ban nhân dân tỉnh Tiền Giang ban hành Quy định hạn mức giao đất cho tổ chức tôn giáo, tổ chức tôn giáo trực thuộc trên địa bàn tỉnh Tiền Giang. | 2. Quyết định số 32/2025/QĐ-UBND ngày 09 tháng 6 năm 2025 của Ủy ban nhân dân tỉnh Đồng Tháp ban hành Quy định hạn mức giao đất cho tổ chức tôn giáo, tổ chức tôn giáo trực thuộc trên địa bàn tỉnh Đồng Tháp.")
add(V, "Bảng xếp loại đường tỉnh để tính cước vận tải ở Quảng Trị (QĐ 779/QĐ-UBND) có hiệu lực khi nào và thay thế quyết định nào?",
 "Có hiệu lực kể từ ngày ký (06/3/2026) và thay thế Quyết định 1036/QĐ-UBND ngày 26/5/2015 của UBND tỉnh Quảng Trị (cũ) và Quyết định 1417/QĐ-UBND ngày 27/4/2017 của UBND tỉnh Quảng Bình (cũ).",
 "Có hiệu lực kể từ ngày ký và thay thế QĐ 1036/QĐ-UBND (2015, Quảng Trị cũ) và QĐ 1417/QĐ-UBND (2017, Quảng Bình cũ).",
 [A("779/QĐ-UBND", "Điều 2")],
 "Quyết định này có hiệu lực kể từ ngày ký và thay thế Quyết định số 1036/QĐ-UBND ngày 26/5/2015 của Ủy ban nhân dân tỉnh Quảng Trị (cũ) về xếp loại đường để tính cước vận tải và Quyết định số 1417/QĐ-UBND ngày 27/4/2017 của Ủy ban nhân dân tỉnh Quảng Bình (cũ)")
add(V, "Quyết định kiện toàn Ủy ban Quốc gia về trẻ em thay thế những quyết định nào của Thủ tướng?",
 "Có hiệu lực từ ngày ký và thay thế Quyết định 856/QĐ-TTg ngày 15/6/2017 (thành lập Ủy ban) và Quyết định 1080/QĐ-TTg ngày 15/9/2023 (phê duyệt danh sách thành viên Ủy ban).",
 "Thay thế QĐ 856/QĐ-TTg ngày 15/6/2017 và QĐ 1080/QĐ-TTg ngày 15/9/2023.",
 [A("427/QĐ-TTg", "Điều 7", "Khoản 1")],
 "1. Quyết định này có hiệu lực thi hành kể từ ngày ký ban hành và thay thế các Quyết định: số 856/QĐ-TTg ngày 15 tháng 6 năm 2017 của Thủ tướng Chính phủ về việc thành lập Ủy ban Quốc gia về trẻ em; số 1080/QĐ-TTg ngày 15 tháng 9 năm 2023 của Thủ tướng Chính phủ về việc phê duyệt danh sách thành viên Ủy ban Quốc gia về Trẻ em.")
add(V, "Quyết định mới về chức năng, nhiệm vụ của Ủy ban sông Mê Công Việt Nam thay thế quyết định cũ nào?",
 "Thay thế Quyết định số 619/QĐ-TTg ngày 08 tháng 5 năm 2020 của Thủ tướng Chính phủ; có hiệu lực từ ngày ký.",
 "Có hiệu lực kể từ ngày ký và thay thế Quyết định số 619/QĐ-TTg ngày 08/5/2020.",
 [A("426/QĐ-TTg", "Điều 7", "Khoản 1")],
 "1. Quyết định này có hiệu lực thi hành kể từ ngày ký và thay thế Quyết định số 619/QĐ-TTg ngày 08 tháng 5 năm 2020 của Thủ tướng Chính phủ quy định chức năng, nhiệm vụ, quyền hạn và cơ cấu tổ chức của Ủy ban sông Mê Công Việt Nam.")
add(V, "Thông tư 16/2026/TT-BTC bãi bỏ những thông tư nào của Bộ Tài chính?",
 "Bãi bỏ toàn bộ Thông tư 89/2021/TT-BTC (quản lý, kiểm soát cam kết chi NSNN qua Kho bạc Nhà nước) và Thông tư 17/2024/TT-BTC (kiểm soát, thanh toán các khoản chi thường xuyên qua Kho bạc Nhà nước).",
 "Bãi bỏ toàn bộ 02 Thông tư: 89/2021/TT-BTC và 17/2024/TT-BTC.",
 [A("16/2026/TT-BTC", "Điều 1", "Khoản 1"), A("16/2026/TT-BTC", "Điều 1", "Khoản 2")],
 "1. Thông tư số 89/2021/TT-BTC ngày 11 tháng 10 năm 2021 của Bộ trưởng Bộ Tài chính quy định quản lý, kiểm soát cam kết chi ngân sách nhà nước qua Kho bạc Nhà nước. 2. Thông tư số 17/2024/TT-BTC ngày 14 tháng 03 năm 2024 của Bộ trưởng Bộ Tài chính hướng dẫn kiểm soát, thanh toán các khoản chi thường xuyên qua Kho bạc Nhà nước.")
add(V, "Sau khi Thông tư 16/2026/TT-BTC có hiệu lực, các khoản chi thường xuyên năm 2025 vẫn áp dụng Thông tư 17/2024/TT-BTC đến khi nào?",
 "Thông tư 16/2026/TT-BTC có hiệu lực từ ngày 05/3/2026; các quy định của Thông tư 17/2024/TT-BTC được tiếp tục thực hiện đối với các khoản chi thường xuyên của năm ngân sách 2025 đến hết ngày 31/01/2026.",
 "Tiếp tục thực hiện Thông tư 17/2024/TT-BTC đối với chi thường xuyên năm ngân sách 2025 đến hết ngày 31 tháng 01 năm 2026.",
 [A("16/2026/TT-BTC", "Điều 3"), A("16/2026/TT-BTC", "Điều 2", "Khoản 1")],
 "Các quy định tại Thông tư số 17/2024/TT-BTC ngày 14 tháng 03 năm 2024 của Bộ trưởng Bộ Tài chính hướng dẫn kiểm soát, thanh toán các khoản chi thường xuyên qua Kho bạc Nhà nước được tiếp tục thực hiện đối với các khoản chi thường xuyên của năm ngân sách 2025 đến hết ngày 31 tháng 01 năm 2026 | 1. Thông tư này có hiệu lực thi hành từ ngày 05 tháng 3 năm 2026.")
add(V, "Thông tư 19/2026/TT-BTC có hiệu lực từ ngày nào và bãi bỏ các thông tư nào về kinh phí cho công tác xây dựng văn bản quy phạm pháp luật?",
 "Có hiệu lực từ ngày 01/5/2026; bãi bỏ toàn bộ Thông tư 338/2016/TT-BTC và Thông tư 42/2022/TT-BTC (sửa đổi, bổ sung Thông tư 338/2016/TT-BTC).",
 "Hiệu lực từ 01/5/2026; bãi bỏ Thông tư 338/2016/TT-BTC và Thông tư 42/2022/TT-BTC.",
 [A("19/2026/TT-BTC", "Điều 2", "Khoản 1"), A("19/2026/TT-BTC", "Điều 1", "Khoản 1"), A("19/2026/TT-BTC", "Điều 1", "Khoản 2")],
 "1. Thông tư này có hiệu lực thi hành kể từ ngày 01 tháng 5 năm 2026. | 1. Thông tư số 338/2016/TT-BTC ngày 28 tháng 12 năm 2016 của Bộ trưởng Bộ Tài chính quy định lập dự toán, quản lý, sử dụng và quyết toán kinh phí ngân sách nhà nước bảo đảm cho công tác xây dựng văn bản quy phạm pháp luật và hoàn thiện hệ thống pháp luật. | 2. Thông tư số 42/2022/TT-BTC ngày 06 tháng 7 năm 2022 của Bộ trưởng Bộ Tài chính sửa đổi, bổ sung một số Điều của Thông tư số 338/2016/TT-BTC.")
add(V, "Việc thanh toán, quyết toán kinh phí xây dựng văn bản quy phạm pháp luật phát sinh trước ngày 01/7/2025 thì theo thông tư nào sau khi Thông tư 338/2016/TT-BTC bị bãi bỏ?",
 "Vẫn thực hiện theo Thông tư 338/2016/TT-BTC (và Thông tư 42/2022/TT-BTC sửa đổi) theo điều khoản chuyển tiếp của Thông tư 19/2026/TT-BTC.",
 "Việc thanh toán, quyết toán ... trước ngày 01 tháng 7 năm 2025 thực hiện theo quy định tại Thông tư số 338/2016/TT-BTC.",
 [A("19/2026/TT-BTC", "Điều 3")],
 "Việc thanh toán, quyết toán kinh phí ngân sách nhà nước bảo đảm cho công tác xây dựng văn bản quy phạm pháp luật và hoàn thiện hệ thống pháp luật trước ngày 01 tháng 7 năm 2025 thực hiện theo quy định tại Thông tư số 338/2016/TT-BTC")
add(V, "Nghị định 72/2026/NĐ-CP sửa mức thuế nhập khẩu ưu đãi xăng dầu có hiệu lực đến khi nào và sau đó áp dụng mức thuế theo văn bản nào?",
 "Có hiệu lực từ ngày ký đến hết ngày 30/4/2026; sau đó thực hiện theo Nghị định 26/2023/NĐ-CP, trừ trường hợp được kéo dài thời hạn áp dụng theo khoản 2 Điều 2.",
 "Hiệu lực từ ngày ký đến ngày 30 tháng 4 năm 2026; sau đó thực hiện theo Nghị định số 26/2023/NĐ-CP.",
 [A("72/2026/NĐ-CP", "Điều 2", "Khoản 1")],
 "1. Nghị định này có hiệu lực kể từ ngày ký đến ngày 30 tháng 4 năm 2026. Sau ngày Nghị định này hết hiệu lực, mức thuế suất thuế nhập khẩu ưu đãi đối với một số mặt hàng xăng, dầu, nguyên liệu sản xuất xăng, dầu quy định tại Phụ lục ban hành kèm theo Nghị định này được thực hiện theo quy định tại Nghị định số 26/2023/NĐ-CP, trừ trường hợp quy định tại khoản 2 Điều này.")
add(V, "Văn bản hợp nhất 10/VBHN-BYT về phân cấp giải quyết thủ tục hành chính khám bệnh, chữa bệnh hợp nhất những thông tư sửa đổi nào của Thông tư 57/2024/TT-BYT?",
 "Thông tư 02/2026/TT-BYT ngày 04/02/2026 (sửa đổi Thông tư 57/2024/TT-BYT) và Thông tư 03/2026/TT-BYT (bãi bỏ một phần các văn bản do Bộ trưởng Bộ Y tế ban hành, có hiệu lực từ 15/02/2026).",
 "Thông tư số 57/2024/TT-BYT ... được bãi bỏ bởi: Thông tư số 02/2026/TT-BYT; Thông tư số 03/2026/TT-BYT.",
 [A("10/VBHN-BYT")],
 "Thông tư số 02/2026/TT-BYT ngày 04 tháng 02 năm 2026 của Bộ trưởng Bộ Y tế sửa đổi Thông tư 57/2024/TT-BYT | Thông tư số 03/2026/TT-BYT ngày 12 tháng 02 năm 2024 của Bộ trưởng Bộ Y tế bãi bỏ một phần các văn bản quy phạm pháp luật do Bộ trưởng Bộ Y tế ban hành có hiệu lực từ ngày 15 tháng 02 năm 2026.",
 "phần đầu VBHN, không có Điều; số 2024 trong ngày TT 03/2026 là nguyên văn (lỗi của nguồn)")
add(V, "Thông tư phân cấp giải quyết thủ tục hành chính khám bệnh, chữa bệnh của Bộ Y tế có hiệu lực từ ngày nào, và hồ sơ đã nộp trước ngày đó xử lý ra sao?",
 "Có hiệu lực từ ngày 01/3/2025. Hồ sơ đã nộp trước ngày có hiệu lực: cơ quan tiếp nhận tiếp tục giải quyết theo các quy định hiện hành cho đến khi kết thúc thủ tục hành chính.",
 "Hiệu lực từ ngày 01 tháng 3 năm 2025; hồ sơ nộp trước đó tiếp tục giải quyết theo quy định hiện hành đến khi kết thúc.",
 [A("10/VBHN-BYT", "Điều 5"), A("10/VBHN-BYT", "Điều 6", "Khoản 1")],
 "Thông tư này có hiệu lực kể từ ngày 01 tháng 3 năm 2025. | 1. Đối với các hồ sơ đã nộp trước ngày Thông tư này có hiệu lực: Cơ quan tiếp nhận hồ sơ tiếp tục giải quyết theo các quy định hiện hành cho đến khi kết thúc thủ tục hành chính.")
add(V, "Nghị định sửa đổi Nghị định 125/2021 về xử phạt bình đẳng giới có hiệu lực từ ngày nào? Hành vi xảy ra và kết thúc trước ngày đó nhưng bị phát hiện sau thì áp dụng nghị định nào?",
 "Có hiệu lực từ ngày 01/5/2026. Hành vi xảy ra và kết thúc trước ngày Nghị định có hiệu lực, sau đó mới bị phát hiện hoặc đang xem xét giải quyết thì áp dụng Nghị định đang có hiệu lực tại thời điểm thực hiện hành vi vi phạm để xử phạt.",
 "Hiệu lực từ ngày 01 tháng 5 năm 2026; áp dụng Nghị định có hiệu lực tại thời điểm thực hiện hành vi.",
 [A("76/2026/NĐ-CP", "Điều 14"), A("76/2026/NĐ-CP", "Điều 13")],
 "Nghị định này có hiệu lực thi hành từ ngày 01 tháng 5 năm 2026. | 1. Trường hợp hành vi vi phạm hành chính trong lĩnh vực bình đẳng giới xảy ra và kết thúc trước ngày Nghị định này có hiệu lực thi hành sau đó mới bị phát hiện hoặc đang xem xét giải quyết thì áp dụng Nghị định đang có hiệu lực tại thời điểm thực hiện hành vi vi phạm để xử phạt.",
 "Điều 13 NĐ 76/2026 trích nội dung Điều 22 NĐ 125/2021 (điều khoản chuyển tiếp mới)")
add(V, "Nghị định sửa đổi Nghị định 106/2025/NĐ-CP về xử phạt phòng cháy chữa cháy có hiệu lực khi nào? Quyết định xử phạt đã ban hành trước đó mà người bị phạt còn khiếu nại thì áp dụng quy định nào?",
 "Nghị định 69/2026/NĐ-CP có hiệu lực từ ngày 20/4/2026. Với quyết định xử phạt đã ban hành hoặc thi hành xong trước thời điểm đó mà còn khiếu nại thì áp dụng quy định về xử phạt tại thời điểm ban hành quyết định xử phạt.",
 "Hiệu lực từ ngày 20 tháng 4 năm 2026; khiếu nại quyết định xử phạt đã ban hành trước đó áp dụng quy định tại thời điểm ban hành quyết định.",
 [A("69/2026/NĐ-CP", "Điều 23", "Khoản 1"), A("69/2026/NĐ-CP", "Điều 24", "Khoản 2")],
 "1. Nghị định này có hiệu lực thi hành từ ngày 20 tháng 4 năm 2026. | 2. Đối với quyết định xử phạt vi phạm hành chính đã được ban hành hoặc đã được thi hành xong trước thời điểm Nghị định này có hiệu lực, mà tổ chức, cá nhân bị xử phạt vi phạm hành chính còn khiếu nại thì áp dụng quy định về xử phạt vi phạm hành chính tại thời điểm ban hành quyết định xử phạt để giải quyết.")
add(V, "Nghị định về chế độ tự chủ, tự chịu trách nhiệm kinh phí quản lý hành chính có hiệu lực từ ngày nào và làm hết hiệu lực nghị định nào?",
 "Có hiệu lực từ ngày 01/5/2026; làm hết hiệu lực Nghị định 130/2005/NĐ-CP và Nghị định 117/2013/NĐ-CP (sửa đổi, bổ sung NĐ 130/2005/NĐ-CP).",
 "Hiệu lực từ 01 tháng 5 năm 2026; hết hiệu lực: NĐ 130/2005/NĐ-CP và NĐ 117/2013/NĐ-CP.",
 [A("75/2026/NĐ-CP", "Điều 15", "Khoản 1"), A("75/2026/NĐ-CP", "Điều 15", "Khoản 2", "Điểm a"), A("75/2026/NĐ-CP", "Điều 15", "Khoản 2", "Điểm b")],
 "1. Nghị định này có hiệu lực thi hành từ ngày 01 tháng 5 năm 2026. | a) Nghị định số 130/2005/NĐ-CP ngày 17 tháng 10 năm 2005 của Chính phủ quy định chế độ tự chủ, tự chịu trách nhiệm về sử dụng biên chế và kinh phí quản lý hành chính đối với các cơ quan nhà nước. | b) Nghị định số 117/2013/NĐ-CP ngày 07 tháng 10 năm 2013 của Chính phủ sửa đổi, bổ sung một số điều của Nghị định số 130/2005/NĐ-CP ngày 17 tháng 10 năm 2005 quy định chế độ tự chủ, tự chịu trách nhiệm về sử dụng biên chế và kinh phí quản lý hành chính đối với các cơ quan nhà nước.")
add(V, "Nghị định 74/2026/NĐ-CP về tài sản kết cấu hạ tầng thủy lợi có hiệu lực từ ngày nào và bãi bỏ những quy định nào?",
 "Có hiệu lực từ ngày 14/3/2026; bãi bỏ Nghị định 08/2025/NĐ-CP, Điều 18 Nghị định 125/2025/NĐ-CP và Điều 9 Nghị định 127/2025/NĐ-CP.",
 "Hiệu lực từ ngày 14 tháng 3 năm 2026; bãi bỏ NĐ 08/2025/NĐ-CP, Điều 18 NĐ 125/2025/NĐ-CP, Điều 9 NĐ 127/2025/NĐ-CP.",
 [A("74/2026/NĐ-CP", "Điều 32", "Khoản 1"), A("74/2026/NĐ-CP", "Điều 32", "Khoản 2", "Điểm a"), A("74/2026/NĐ-CP", "Điều 32", "Khoản 2", "Điểm b"), A("74/2026/NĐ-CP", "Điều 32", "Khoản 2", "Điểm c")],
 "1. Nghị định này có hiệu lực thi hành từ ngày 14 tháng 3 năm 2026. | a) Bãi bỏ Nghị định số 08/2025/NĐ-CP ngày 09 tháng 01 năm 2025 của Chính phủ quy định việc quản lý, sử dụng và khai thác tài sản kết cấu hạ tầng thủy lợi. | b) Bãi bỏ Điều 18 Nghị định số 125/2025/NĐ-CP ngày 11 tháng 6 năm 2025 của Chính phủ quy định về phân định thẩm quyền của chính quyền địa phương 02 cấp trong lĩnh vực quản lý nhà nước của Bộ Tài chính. | c) Bãi bỏ Điều 9 Nghị định số 127/2025/NĐ-CP ngày 11 tháng 6 năm 2025 của Chính phủ quy định về phân cấp thẩm quyền quản lý nhà nước trong lĩnh vực quản lý, sử dụng tài sản công.")
add(V, "Văn bản hợp nhất 11/VBHN-BXD về kinh doanh vận chuyển hàng không và hoạt động hàng không chung hợp nhất những nghị định sửa đổi nào?",
 "Hợp nhất 4 văn bản sửa đổi Nghị định 30/2013/NĐ-CP: Nghị định 92/2016/NĐ-CP, Nghị định 89/2019/NĐ-CP, Nghị định 15/2024/NĐ-CP và Nghị định 14/2026/NĐ-CP.",
 "Nghị định 30/2013/NĐ-CP được sửa đổi, bổ sung bởi NĐ 92/2016, NĐ 89/2019, NĐ 15/2024, NĐ 14/2026.",
 [A("11/VBHN-BXD")],
 "Nghị định số 92/2016/NĐ-CP ngày 01 tháng 7 năm 2016 của Chính phủ quy định về các ngành, nghề kinh doanh có điều kiện trong lĩnh vực hàng không dân dụng | Nghị định số 89/2019/NĐ-CP ngày 15 tháng 11 năm 2019 | Nghị định số 15/2024/NĐ-CP ngày 16 tháng 02 năm 2024 | Nghị định số 14/2026/NĐ-CP ngày 13 tháng 01 năm 2026 của Chính phủ sửa đổi, bổ sung một số điều của các Nghị định để cắt giảm, đơn giản hóa thủ tục hành chính liên quan đến hoạt động sản xuất, kinh doanh thuộc phạm vi quản lý của Bộ Xây dựng",
 "phần đầu VBHN, không có Điều")
add(V, "Nghị định quản lý hoạt động bay (bản hợp nhất 12/VBHN-BXD) có hiệu lực từ ngày nào và thay thế nghị định nào trước đó?",
 "Nghị định 125/2015/NĐ-CP có hiệu lực từ ngày 26/01/2016 và thay thế Nghị định 94/2007/NĐ-CP ngày 24/6/2007 về quản lý hoạt động bay.",
 "Hiệu lực kể từ ngày 26 tháng 01 năm 2016; thay thế Nghị định số 94/2007/NĐ-CP ngày 24 tháng 6 năm 2007.",
 [A("12/VBHN-BXD", "Điều 34", "Khoản 1"), A("12/VBHN-BXD", "Điều 34", "Khoản 2")],
 "1. Nghị định này có hiệu lực thi hành kể từ ngày 26 tháng 01 năm 2016. | 2. Nghị định này thay thế Nghị định số 94/2007/NĐ-CP ngày 24 tháng 6 năm 2007 của Chính phủ về quản lý hoạt động bay.")
add(V, "Luật Khiếu nại (bản hợp nhất 28/VBHN-VPQH) đã được những luật nào sửa đổi, bổ sung?",
 "Luật Tiếp công dân 42/2013/QH13; Luật 81/2025/QH15 sửa đổi Luật Tổ chức Tòa án nhân dân; Luật Thanh tra 84/2025/QH15; Luật 136/2025/QH15 sửa đổi Luật Tiếp công dân, Luật Khiếu nại, Luật Tố cáo (có hiệu lực từ 01/7/2026).",
 "Được sửa đổi, bổ sung bởi 4 luật: 42/2013/QH13, 81/2025/QH15, 84/2025/QH15, 136/2025/QH15.",
 [A("28/VBHN-VPQH")],
 "Luật Tiếp công dân số 42/2013/QH13 ngày 25 tháng 11 năm 2013 của Quốc hội, có hiệu lực kể từ ngày 01 tháng 7 năm 2014 | Luật số 81/2025/QH15 ngày 24 tháng 6 năm 2025 của Quốc hội sửa đổi, bổ sung một số điều của Luật Tổ chức Tòa án nhân dân | Luật Thanh tra số 84/2025/QH15 | Luật số 136/2025/QH15 ngày 10 tháng 12 năm 2025 của Quốc hội sửa đổi, bổ sung một số điều của Luật Tiếp công dân, Luật Khiếu nại, Luật Tố cáo, có hiệu lực kể từ ngày 01 tháng 7 năm 2026",
 "phần đầu VBHN, không có Điều")
add(V, "Luật Quy hoạch đô thị và nông thôn 47/2024/QH14 đã được sửa đổi bởi những luật nào và hiệu lực ra sao?",
 "Được sửa đổi, bổ sung bởi Luật Công nghiệp công nghệ số 71/2025/QH15 (hiệu lực 01/01/2026) và Luật 144/2025/QH15 sửa đổi, bổ sung một số điều của Luật Quy hoạch đô thị và nông thôn (hiệu lực 01/01/2026).",
 "Luật 71/2025/QH15 và Luật 144/2025/QH15, đều có hiệu lực kể từ ngày 01 tháng 01 năm 2026.",
 [A("33/VBHN-VPQH")],
 "Luật Công nghiệp công nghệ số số 71/2025/QH15 ngày 14 tháng 6 năm 2025 của Quốc hội, có hiệu lực kể từ ngày 01 tháng 01 năm 2026 | Luật số 144/2025/QH15 ngày 11 tháng 12 năm 2025 của Quốc hội sửa đổi, bổ sung một số điều của Luật Quy hoạch đô thị và nông thôn, có hiệu lực kể từ ngày 01 tháng 01 năm 2026",
 "phần đầu VBHN, không có Điều")
add(V, "Luật Giáo dục quốc phòng và an ninh có hiệu lực từ năm nào và đã được sửa đổi bởi những luật nào theo bản hợp nhất?",
 "Có hiệu lực từ 01/01/2014; đã được sửa đổi, bổ sung bởi Luật 35/2018/QH14, Luật 98/2025/QH15 (hiệu lực 01/7/2025) và Luật Quy hoạch 112/2025/QH15 (hiệu lực 01/3/2026).",
 "Luật này có hiệu lực thi hành từ ngày 01 tháng 01 năm 2014; sửa đổi bởi Luật 35/2018/QH14, 98/2025/QH15, 112/2025/QH15.",
 [A("48/VBHN-VPQH", "Điều 46"), A("48/VBHN-VPQH")],
 "Luật này có hiệu lực thi hành từ ngày 01 tháng 01 năm 2014. | Luật số 98/2025/QH15 ngày 27 tháng 6 năm 2025 của Quốc hội sửa đổi, bổ sung một số điều của 11 luật về quân sự, quốc phòng, có hiệu lực kể từ ngày 01 tháng 7 năm 2025 | Luật Quy hoạch số 112/2025/QH15 ngày 10 tháng 12 năm 2025 của Quốc hội, có hiệu lực kể từ ngày 01 tháng 3 năm 2026")
add(V, "Luật Đường bộ 35/2024/QH15 được sửa đổi bởi luật nào và luật sửa đổi đó có hiệu lực từ khi nào?",
 "Được sửa đổi, bổ sung bởi Luật 118/2025/QH15 ngày 10/12/2025 (sửa đổi một số điều của 10 luật liên quan đến an ninh, trật tự), có hiệu lực từ 01/7/2026; Luật Đường bộ gốc có hiệu lực từ 01/01/2025.",
 "Luật số 118/2025/QH15 ... có hiệu lực kể từ ngày 01 tháng 7 năm 2026.",
 [A("49/VBHN-VPQH")],
 "Luật Đường bộ số 35/2024/QH15 ngày 27 tháng 6 năm 2024 của Quốc hội, có hiệu lực kể từ ngày 01 tháng 01 năm 2025 | Luật số 118/2025/QH15 ngày 10 tháng 12 năm 2025 của Quốc hội sửa đổi, bổ sung một số điều của 10 luật có liên quan đến an ninh, trật tự, có hiệu lực kể từ ngày 01 tháng 7 năm 2026",
 "phần đầu VBHN, không có Điều")
add(V, "Quyết định 1767/QĐ-BKHCN bãi bỏ mấy quyết định của Bộ trưởng Bộ Khoa học và Công nghệ và có hiệu lực từ khi nào?",
 "Bãi bỏ 4 quyết định đính chính (1550/QĐ-BKHCN năm 2014, 1382/QĐ-BKHCN và 1383/QĐ-BKHCN năm 2020, 790/QĐ-BKHCN năm 2024); có hiệu lực từ ngày 15/4/2026.",
 "Bãi bỏ các Quyết định liệt kê tại Điều 1 (4 quyết định); hiệu lực kể từ ngày 15 tháng 4 năm 2026.",
 [A("1767/QĐ-BKHCN", "Điều 1"), A("1767/QĐ-BKHCN", "Điều 2")],
 "Điều 1. Bãi bỏ các Quyết định do Bộ trưởng Bộ Khoa học và Công nghệ ban hành sau đây: | Quyết định này có hiệu lực thi hành kể từ ngày 15 tháng 4 năm 2026.")
add(V, "Bộ Quy tắc ứng xử văn hóa trên môi trường số của Bộ Văn hóa, Thể thao và Du lịch thay thế bộ quy tắc nào trước đó?",
 "Thay thế Bộ Quy tắc ứng xử trên mạng xã hội ban hành tại Quyết định 874/QĐ-BTTTT ngày 17/6/2021 của Bộ Thông tin và Truyền thông.",
 "Bộ Quy tắc này thay thế Bộ Quy tắc ứng xử trên mạng xã hội được ban hành tại Quyết định số 874/QĐ-BTTTT ngày 17 tháng 6 năm 2021.",
 [A("423/QĐ-BVHTTDL", "Điều 11")],
 "Bộ Quy tắc này thay thế Bộ Quy tắc ứng xử trên mạng xã hội được ban hành tại Quyết định số 874/QĐ-BTTTT ngày 17 tháng 6 năm 2021 của Bộ Thông tin và Truyền thông.",
 "Điều 11 của Bộ Quy tắc ban hành kèm theo QĐ")
add(V, "Thông tư hướng dẫn chế độ an điều dưỡng, chăm sóc cán bộ Quân đội nghỉ hưu (17/2026/TT-BQP) có hiệu lực từ ngày nào và thay thế văn bản nào?",
 "Có hiệu lực từ ngày 10/3/2026 (mẫu phiếu mời thực hiện từ 01/01/2026) và thay thế Thông tư 158/2011/TT-BQP ngày 15/8/2011 về một số chế độ, chính sách góp phần chăm sóc cán bộ Quân đội nghỉ hưu (cùng Điều 2 Thông tư 13/2024/TT-BQP).",
 "Hiệu lực từ ngày 10 tháng 3 năm 2026; Thông tư 158/2011/TT-BQP hết hiệu lực.",
 [A("17/2026/TT-BQP", "Điều 8", "Khoản 1"), A("17/2026/TT-BQP", "Điều 8", "Khoản 2")],
 "1. Thông tư này có hiệu lực thi hành từ ngày 10 tháng 3 năm 2026. | 2. Thông tư số 158/2011/TT-BQP ngày 15 tháng 8 năm 2011 của Bộ trưởng Bộ Quốc phòng về thực hiện một số chế độ, chính sách góp phần chăm sóc đối với cán bộ Quân đội nghỉ hưu",
 "khoản 2 Điều 8 nêu Thông tư 158/2011/TT-BQP hết hiệu lực (câu liền sau phần trích); excerpt cắt ở tên văn bản")
add(V, "Thông tư hướng dẫn thuế thu nhập doanh nghiệp (20/2026/TT-BTC) có hiệu lực và áp dụng từ kỳ tính thuế nào, và thay thế thông tư nào về hướng dẫn Luật thuế TNDN năm 2013?",
 "Có hiệu lực từ ngày 12/3/2026 và áp dụng kể từ kỳ tính thuế năm 2025; thay thế (trong đó) Thông tư 78/2014/TT-BTC hướng dẫn thi hành Nghị định 218/2013/NĐ-CP.",
 "Hiệu lực từ ngày 12 tháng 3 năm 2026 và áp dụng kể từ kỳ tính thuế năm 2025; thay thế Thông tư 78/2014/TT-BTC.",
 [A("20/2026/TT-BTC", "Điều 10", "Khoản 1"), A("20/2026/TT-BTC", "Điều 10", "Khoản 6", "Điểm a")],
 "1. Thông tư này có hiệu lực thi hành từ ngày 12 tháng 3 năm 2026 và áp dụng kể từ kỳ tính thuế năm 2025. | a) Thông tư số 78/2014/TT-BTC ngày 18 tháng 6 năm 2014 của Bộ trưởng Bộ Tài chính hướng dẫn thi hành Nghị định số 218/2013/NĐ-CP ngày 26 tháng 12 năm 2013 của Chính phủ quy định và hướng dẫn thi hành Luật Thuế thu nhập doanh nghiệp;")
add(V, "Điều 5 của Nghị định về kinh doanh vận chuyển hàng không (bản hợp nhất 11/VBHN-BXD) hiện còn hiệu lực không? Nếu không thì bị bãi bỏ theo văn bản nào?",
 "Không, Điều 5 đã được bãi bỏ theo điểm a khoản 2 Điều 31 Nghị định 92/2016/NĐ-CP, có hiệu lực từ ngày 01/7/2016.",
 "Điều này được bãi bỏ theo quy định tại điểm a khoản 2 Điều 31 Nghị định số 92/2016/NĐ-CP, có hiệu lực kể từ ngày 01 tháng 7 năm 2016.",
 [A("11/VBHN-BXD", "Điều 5")],
 "Điều này được bãi bỏ theo quy định tại điểm a khoản 2 Điều 31 Nghị định số 92/2016/NĐ-CP của Chính phủ quy định về các ngành, nghề kinh doanh có điều kiện trong lĩnh vực hàng không dân dụng, có hiệu lực kể từ ngày 01 tháng 7 năm 2016.",
 "chú thích [3] của VBHN")
add(V, "Thông tư của Bộ Công Thương bãi bỏ một số văn bản có bãi bỏ thông tư về điều kiện kinh doanh than không?",
 "Có. Điều 1 Thông tư 12/2026/TT-BCT bãi bỏ toàn bộ Thông tư 14/2013/TT-BCT ngày 15/7/2013 quy định về điều kiện kinh doanh than.",
 "Bãi bỏ toàn bộ Thông tư số 14/2013/TT-BCT ngày 15 tháng 7 năm 2013 quy định về điều kiện kinh doanh than.",
 [A("12/2026/TT-BCT", "Điều 1", "Khoản 7")],
 "7. Thông tư số 14/2013/TT-BCT ngày 15 tháng 7 năm 2013 của Bộ trưởng Bộ Công Thương quy định về điều kiện kinh doanh than.")
