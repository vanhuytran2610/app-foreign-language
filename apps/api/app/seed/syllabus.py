"""Khung chương trình học: 5 lĩnh vực × 5 cấp × 4 bài. Dùng chung cho cả 3 ngôn ngữ.

Nội dung chi tiết từng bài nằm ở app/seed/curriculum/<lang>/<domain>/level<N>.json.
Bài đánh dấu `(có sẵn)` là bài mẫu trong lessons_<lang>.py, giữ vị trí số 1 của cấp 1.
"""

# Chuẩn tham chiếu cho từng cấp của khóa (dùng khi soạn từ vựng/ngữ pháp)
LEVEL_STANDARD = {
    "en": {1: "CEFR A1", 2: "CEFR A2", 3: "CEFR B1", 4: "CEFR B2", 5: "CEFR C1"},
    "zh": {1: "HSK 1–2", 2: "HSK 2–3", 3: "HSK 3–4", 4: "HSK 4–5", 5: "HSK 5–6"},
    "ko": {1: "TOPIK I – cấp 1", 2: "TOPIK I – cấp 2", 3: "TOPIK II – cấp 3", 4: "TOPIK II – cấp 4", 5: "TOPIK II – cấp 5"},
}

LESSONS_PER_LEVEL = 4
PRESEEDED = {("comm", 1): 1, ("hotel", 1): 1}  # số bài có sẵn ở đầu cấp

SYLLABUS: dict[str, dict[int, list[str]]] = {
    "comm": {
        1: ["Chào hỏi & giới thiệu bản thân (có sẵn)", "Số đếm, tuổi & số điện thoại", "Gia đình & nghề nghiệp", "Thời gian: giờ, ngày, thứ"],
        2: ["Mua sắm & hỏi giá", "Hỏi đường & phương tiện đi lại", "Gọi đồ ăn uống ở quán", "Sở thích & hẹn gặp bạn bè"],
        3: ["Thời tiết & kế hoạch cuối tuần", "Đi khám bệnh & mua thuốc", "Thuê nhà & trao đổi với chủ nhà", "Ngân hàng, bưu điện & đổi tiền"],
        4: ["Phàn nàn & đổi trả hàng", "Mời, nhận lời & từ chối khéo", "Kể lại chuyến du lịch", "Xử lý sự cố: mất đồ, lỡ chuyến, gọi trợ giúp"],
        5: ["Bày tỏ quan điểm & tranh luận lịch sự", "Văn hóa, phong tục & lễ hội", "Bàn luận tin tức đời sống", "Phỏng vấn xin việc"],
    },
    "office": {
        1: ["Chào hỏi & giới thiệu ở nơi làm việc", "Đồ dùng & khu vực văn phòng", "Phòng ban & chức danh", "Lịch làm việc: giờ giấc & hẹn lịch"],
        2: ["Nghe & gọi điện thoại công việc", "Nhờ việc & đề nghị giúp đỡ đồng nghiệp", "Đặt lịch họp & phòng họp", "Viết email ngắn thường ngày"],
        3: ["Báo cáo tiến độ công việc", "Trong cuộc họp: nêu ý kiến, đồng ý, phản đối", "Đi công tác: vé, khách sạn, chi phí", "Xin nghỉ phép & quy định công ty"],
        4: ["Thuyết trình & trình bày số liệu", "Đàm phán với đối tác", "Xử lý khiếu nại của khách hàng", "Góp ý & phản hồi trong nhóm"],
        5: ["Email trang trọng & báo cáo", "Phỏng vấn tuyển dụng", "Đánh giá hiệu suất & đặt mục tiêu", "Hợp đồng & điều khoản"],
    },
    "hotel": {
        1: ["Đón khách & làm thủ tục nhận phòng (có sẵn)", "Giới thiệu phòng & tiện nghi", "Số phòng, tầng & giờ phục vụ", "Chỉ đường trong khách sạn"],
        2: ["Nhận đặt phòng qua điện thoại", "Buồng phòng: dọn phòng & đồ dùng", "Trả phòng & thanh toán", "Dịch vụ: giặt là, báo thức, gọi taxi"],
        3: ["Giới thiệu điểm tham quan & tour", "Spa, hồ bơi & tiện ích resort", "Đặt phòng đoàn & yêu cầu đặc biệt", "Xử lý yêu cầu qua điện thoại nội bộ"],
        4: ["Xử lý phàn nàn về phòng", "Overbooking & đổi phòng", "Khách gặp sự cố: mất đồ, ốm, khẩn cấp", "Chính sách hủy phòng, phụ phí & hoàn tiền"],
        5: ["Upsell nâng hạng phòng & dịch vụ", "Tổ chức sự kiện, tiệc cưới, hội nghị", "Phản hồi đánh giá trực tuyến", "Chăm sóc khách VIP & khách quen"],
    },
    "restaurant": {
        1: ["Chào đón & xếp bàn", "Món ăn & đồ uống cơ bản", "Thực đơn, số lượng & giá", "Dụng cụ ăn uống & yêu cầu đơn giản"],
        2: ["Nhận đặt bàn qua điện thoại", "Gọi món & ghi order", "Giới thiệu món & khẩu vị", "Thanh toán & chia hóa đơn"],
        3: ["Dị ứng & yêu cầu ăn kiêng", "Giới thiệu đồ uống & rượu vang", "Phối hợp giữa bếp & phục vụ", "Giới thiệu món Việt cho khách nước ngoài"],
        4: ["Xử lý phàn nàn về món ăn", "Món ra chậm & nhầm order", "Đặt tiệc & thực đơn đoàn", "Tình huống đặc biệt: trẻ em, người khuyết tật, khách say"],
        5: ["Phản hồi đánh giá trực tuyến", "An toàn vệ sinh thực phẩm", "Quản lý ca & đào tạo nhân viên", "Upsell, set menu & khuyến mãi"],
    },
    "it": {
        1: ["Máy tính & thiết bị", "Thao tác phần mềm cơ bản", "Vị trí & công việc trong nhóm IT", "Báo sự cố đơn giản cho bộ phận IT"],
        2: ["Họp daily stand-up", "Mô tả lỗi (bug report)", "Tài khoản, mật khẩu & bảo mật cơ bản", "Hỗ trợ người dùng qua điện thoại/chat"],
        3: ["Lập kế hoạch sprint & ước lượng", "Review code & góp ý", "Giải thích kiến trúc & quy trình triển khai", "Cơ sở dữ liệu & API"],
        4: ["Làm rõ yêu cầu với khách hàng nước ngoài", "Xử lý sự cố production", "Đàm phán phạm vi & deadline", "Bảo mật & sự cố an ninh"],
        5: ["Thuyết trình kỹ thuật & demo sản phẩm", "Viết tài liệu kỹ thuật", "Phỏng vấn kỹ thuật", "Retrospective & cải tiến quy trình"],
    },
}


def planned(domain: str, level: int) -> list[str]:
    """Các chủ đề cần soạn trong file JSON (bỏ bài có sẵn)."""
    return SYLLABUS[domain][level][PRESEEDED.get((domain, level), 0):]
