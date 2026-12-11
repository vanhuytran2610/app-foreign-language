"""Bài mẫu tiếng Trung. Phiên âm được validator đối chiếu bằng pypinyin khi seed."""

HOTEL_CHECKIN = {
    "title": "Đón khách & làm thủ tục nhận phòng",
    "objectives_vi": "Chào khách, hỏi đặt phòng, xin hộ chiếu và giao thẻ phòng bằng tiếng Trung.",
    "steps": [
        {"id": "v1", "type": "vocab_card", "term": "护照", "reading": "hùzhào", "meaning_vi": "hộ chiếu", "pos": "danh từ",
         "example": {"text": "请给我您的护照。", "reading": "Qǐng gěi wǒ nín de hùzhào.", "vi": "Xin đưa tôi hộ chiếu của quý khách."}},
        {"id": "v2", "type": "vocab_card", "term": "预订", "reading": "yùdìng", "meaning_vi": "đặt trước", "pos": "động từ",
         "example": {"text": "您有预订吗？", "reading": "Nín yǒu yùdìng ma?", "vi": "Quý khách có đặt phòng trước không?"}},
        {"id": "v3", "type": "vocab_card", "term": "房卡", "reading": "fángkǎ", "meaning_vi": "thẻ phòng", "pos": "danh từ",
         "example": {"text": "这是您的房卡。", "reading": "Zhè shì nín de fángkǎ.", "vi": "Đây là thẻ phòng của quý khách."}},
        {"id": "v4", "type": "vocab_card", "term": "入住", "reading": "rùzhù", "meaning_vi": "nhận phòng (check-in)", "pos": "động từ",
         "example": {"text": "我想办理入住。", "reading": "Wǒ xiǎng bànlǐ rùzhù.", "vi": "Tôi muốn làm thủ tục nhận phòng."}},
        {"id": "v5", "type": "vocab_card", "term": "早餐", "reading": "zǎocān", "meaning_vi": "bữa sáng", "pos": "danh từ",
         "example": {"text": "早餐在二楼。", "reading": "Zǎocān zài èr lóu.", "vi": "Bữa sáng ở tầng hai."}},
        {"id": "p1", "type": "pron_word", "text": "护照", "reading": "hùzhào", "vi": "hộ chiếu"},
        {"id": "m1", "type": "match_pairs", "pairs": [
            {"left": "护照", "right": "hộ chiếu"}, {"left": "预订", "right": "đặt trước"}, {"left": "房卡", "right": "thẻ phòng"},
            {"left": "入住", "right": "nhận phòng"}, {"left": "早餐", "right": "bữa sáng"}]},
        {"id": "l1", "type": "listen_choose", "audio_text": "房卡", "options": ["thẻ phòng", "hộ chiếu", "bữa sáng", "đặt trước"], "answer": 0},
        {"id": "t1", "type": "tone_pick", "display": "房", "audio_text": "房", "options": ["fāng", "fáng", "fǎng", "fàng"], "answer": 1,
         "hint_vi": "Thanh 2 (´) đi lên, giống dấu sắc kéo dài."},
        {"id": "g1", "type": "grammar_card", "pattern": "请 + động từ (+ tân ngữ)", "reading": "qǐng …",
         "usage_vi": "Mời / đề nghị lịch sự. Lễ tân dùng rất nhiều khi yêu cầu khách làm gì đó.",
         "examples": [
             {"text": "请坐。", "reading": "Qǐng zuò.", "vi": "Mời ngồi."},
             {"text": "请稍等。", "reading": "Qǐng shāo děng.", "vi": "Xin vui lòng đợi một chút."},
             {"text": "请出示您的护照。", "reading": "Qǐng chūshì nín de hùzhào.", "vi": "Xin quý khách xuất trình hộ chiếu."}],
         "note_vi": "Dùng 您 (nín) thay cho 你 (nǐ) để thể hiện sự tôn trọng với khách."},
        {"id": "f1", "type": "fill_blank", "before": "", "after": "稍等。", "vi": "Xin vui lòng đợi một chút.", "options": ["请", "是", "有"], "answer": 0},
        {"id": "a1", "type": "arrange", "vi": "Xin quý khách xuất trình hộ chiếu.", "tokens": ["您的", "请", "护照", "出示"], "answer": [1, 3, 0, 2], "joiner": ""},
        {"id": "d1", "type": "listen_dialogue", "title": "Tại quầy lễ tân", "lines": [
            {"speaker": "Lễ tân", "text": "您好，欢迎光临！请问您有预订吗？", "reading": "Nín hǎo, huānyíng guānglín! Qǐngwèn nín yǒu yùdìng ma?", "vi": "Xin chào, chào mừng quý khách! Quý khách có đặt phòng trước không?"},
            {"speaker": "Khách", "text": "有，我叫李明。", "reading": "Yǒu, wǒ jiào Lǐ Míng.", "vi": "Có, tôi tên là Lý Minh."},
            {"speaker": "Lễ tân", "text": "请出示您的护照。", "reading": "Qǐng chūshì nín de hùzhào.", "vi": "Xin quý khách xuất trình hộ chiếu."},
            {"speaker": "Khách", "text": "好的，给您。", "reading": "Hǎo de, gěi nín.", "vi": "Vâng, gửi bạn."},
            {"speaker": "Lễ tân", "text": "这是您的房卡，房间在八楼。", "reading": "Zhè shì nín de fángkǎ, fángjiān zài bā lóu.", "vi": "Đây là thẻ phòng của quý khách, phòng ở tầng tám."}],
         "questions": [
             {"q": "Khách tên là gì?", "options": ["Lý Minh", "Lý Hoa", "Vương Minh"], "answer": 0},
             {"q": "Phòng của khách ở tầng mấy?", "options": ["Tầng 3", "Tầng 8", "Tầng 10"], "answer": 1}]},
        {"id": "s1", "type": "situation_choice", "prompt_vi": "Khách hỏi bữa sáng ở đâu. Bạn trả lời:",
         "options": ["早餐在二楼。", "我叫李明。", "请出示您的护照。"], "answer": 0, "explain_vi": "早餐在二楼 = Bữa sáng ở tầng hai."},
        {"id": "c1", "type": "convo_choice", "title": "Khách muốn đổi phòng", "role_vi": "Bạn là lễ tân", "turns": [
            {"partner": {"speaker": "Khách", "text": "你好，我想换房间。", "reading": "Nǐ hǎo, wǒ xiǎng huàn fángjiān.", "vi": "Chào bạn, tôi muốn đổi phòng."},
             "options": ["好的，请问有什么问题吗？", "这是您的护照。", "早餐在二楼。"], "answer": 0, "why_vi": "Hỏi lại lý do một cách lịch sự."},
            {"partner": {"speaker": "Khách", "text": "房间太吵了。", "reading": "Fángjiān tài chǎo le.", "vi": "Phòng ồn quá."},
             "options": ["对不起，我马上帮您换一间安静的房间。", "欢迎光临！", "请坐。"], "answer": 0, "why_vi": "Xin lỗi và đưa ra giải pháp."},
            {"partner": {"speaker": "Khách", "text": "谢谢！", "reading": "Xièxie!", "vi": "Cảm ơn!"},
             "options": ["不客气，这是您的新房卡。", "请出示您的护照。", "您有预订吗？"], "answer": 0, "why_vi": "Đáp lời cảm ơn và giao thẻ phòng mới."}]},
        {"id": "dc1", "type": "dictation", "audio_text": "房卡", "answers": ["房卡", "fangka", "fang ka"], "display": "房卡 (fángkǎ)",
         "hint_vi": "Gõ chữ Hán hoặc pinyin không dấu."},
        {"id": "ps1", "type": "pron_sentence", "text": "请出示您的护照。", "reading": "Qǐng chūshì nín de hùzhào.", "vi": "Xin quý khách xuất trình hộ chiếu."},
    ],
}

GREETINGS = {
    "title": "Chào hỏi & giới thiệu bản thân",
    "objectives_vi": "Chào, cảm ơn, xin lỗi, tạm biệt và giới thiệu tên mình.",
    "steps": [
        {"id": "v1", "type": "vocab_card", "term": "你好", "reading": "nǐ hǎo", "meaning_vi": "xin chào", "pos": "câu chào",
         "example": {"text": "你好，我叫李明。", "reading": "Nǐ hǎo, wǒ jiào Lǐ Míng.", "vi": "Xin chào, tôi tên là Lý Minh."}},
        {"id": "v2", "type": "vocab_card", "term": "谢谢", "reading": "xièxie", "meaning_vi": "cảm ơn", "pos": "động từ",
         "example": {"text": "谢谢你！", "reading": "Xièxie nǐ!", "vi": "Cảm ơn bạn!"}},
        {"id": "v3", "type": "vocab_card", "term": "对不起", "reading": "duìbuqǐ", "meaning_vi": "xin lỗi", "pos": "câu xin lỗi",
         "example": {"text": "对不起，我来晚了。", "reading": "Duìbuqǐ, wǒ lái wǎn le.", "vi": "Xin lỗi, tôi đến muộn."}},
        {"id": "v4", "type": "vocab_card", "term": "再见", "reading": "zàijiàn", "meaning_vi": "tạm biệt", "pos": "câu chào",
         "example": {"text": "明天见，再见！", "reading": "Míngtiān jiàn, zàijiàn!", "vi": "Mai gặp, tạm biệt!"}},
        {"id": "m1", "type": "match_pairs", "pairs": [
            {"left": "你好", "right": "xin chào"}, {"left": "谢谢", "right": "cảm ơn"}, {"left": "对不起", "right": "xin lỗi"}, {"left": "再见", "right": "tạm biệt"}]},
        {"id": "l1", "type": "listen_choose", "audio_text": "谢谢", "options": ["xin lỗi", "cảm ơn", "tạm biệt"], "answer": 1},
        {"id": "t1", "type": "tone_pick", "display": "好", "audio_text": "好", "options": ["hāo", "háo", "hǎo", "hào"], "answer": 2,
         "hint_vi": "Thanh 3 (ˇ) xuống rồi lên, giống dấu hỏi."},
        {"id": "p1", "type": "pron_word", "text": "谢谢", "reading": "xièxie", "vi": "cảm ơn"},
        {"id": "g1", "type": "grammar_card", "pattern": "我叫 + tên", "reading": "wǒ jiào …", "usage_vi": "Giới thiệu tên. Hỏi tên người khác: 你叫什么名字？",
         "examples": [
             {"text": "我叫王芳。", "reading": "Wǒ jiào Wáng Fāng.", "vi": "Tôi tên là Vương Phương."},
             {"text": "你叫什么名字？", "reading": "Nǐ jiào shénme míngzi?", "vi": "Bạn tên là gì?"}]},
        {"id": "f1", "type": "fill_blank", "before": "我", "after": "李明。", "vi": "Tôi tên là Lý Minh.", "options": ["叫", "在", "好"], "answer": 0},
        {"id": "a1", "type": "arrange", "vi": "Bạn tên là gì?", "tokens": ["名字", "你", "什么", "叫"], "answer": [1, 3, 2, 0], "joiner": ""},
        {"id": "s1", "type": "situation_choice", "prompt_vi": "Bạn vô tình va vào một người. Bạn nói:", "options": ["对不起！", "谢谢！", "再见！"], "answer": 0},
        {"id": "c1", "type": "convo_choice", "title": "Lần đầu gặp đồng nghiệp", "role_vi": "Bạn là Lý Minh", "turns": [
            {"partner": {"speaker": "Vương Phương", "text": "你好！我叫王芳。你叫什么名字？", "reading": "Nǐ hǎo! Wǒ jiào Wáng Fāng. Nǐ jiào shénme míngzi?", "vi": "Xin chào! Tôi là Vương Phương. Bạn tên gì?"},
             "options": ["你好！我叫李明。", "再见！", "对不起。"], "answer": 0},
            {"partner": {"speaker": "Vương Phương", "text": "认识你很高兴。", "reading": "Rènshi nǐ hěn gāoxìng.", "vi": "Rất vui được làm quen với bạn."},
             "options": ["我也很高兴认识你。", "谢谢，不用了。", "我叫王芳。"], "answer": 0}]},
        {"id": "dc1", "type": "dictation", "audio_text": "再见", "answers": ["再见", "zaijian", "zai jian"], "display": "再见 (zàijiàn)"},
        {"id": "ps1", "type": "pron_sentence", "text": "认识你很高兴。", "reading": "Rènshi nǐ hěn gāoxìng.", "vi": "Rất vui được làm quen với bạn."},
    ],
}

LESSONS = {"hotel": [HOTEL_CHECKIN], "comm": [GREETINGS]}
