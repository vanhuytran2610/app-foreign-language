HOTEL_CHECKIN = {
    "title": "Welcoming guests & check-in",
    "objectives_vi": "Chào khách, hỏi đặt phòng, xin hộ chiếu và giao thẻ phòng bằng tiếng Anh.",
    "steps": [
        {"id": "v1", "type": "vocab_card", "term": "reservation", "reading": "/ˌrezərˈveɪʃn/", "meaning_vi": "sự đặt phòng trước", "pos": "danh từ",
         "example": {"text": "Do you have a reservation?", "vi": "Quý khách có đặt phòng trước không?"}},
        {"id": "v2", "type": "vocab_card", "term": "passport", "reading": "/ˈpæspɔːrt/", "meaning_vi": "hộ chiếu", "pos": "danh từ",
         "example": {"text": "May I see your passport, please?", "vi": "Cho tôi xem hộ chiếu của quý khách được không ạ?"}},
        {"id": "v3", "type": "vocab_card", "term": "key card", "reading": "/ˈkiː kɑːrd/", "meaning_vi": "thẻ phòng", "pos": "danh từ",
         "example": {"text": "Here is your key card.", "vi": "Đây là thẻ phòng của quý khách."}},
        {"id": "v4", "type": "vocab_card", "term": "check in", "reading": "/tʃek ɪn/", "meaning_vi": "làm thủ tục nhận phòng", "pos": "cụm động từ",
         "example": {"text": "I'd like to check in, please.", "vi": "Tôi muốn làm thủ tục nhận phòng."}},
        {"id": "v5", "type": "vocab_card", "term": "breakfast", "reading": "/ˈbrekfəst/", "meaning_vi": "bữa sáng", "pos": "danh từ",
         "example": {"text": "Breakfast is served from 6 to 10 a.m.", "vi": "Bữa sáng phục vụ từ 6 đến 10 giờ sáng."}},
        {"id": "p1", "type": "pron_word", "text": "reservation", "reading": "/ˌrezərˈveɪʃn/", "vi": "sự đặt phòng trước"},
        {"id": "m1", "type": "match_pairs", "pairs": [
            {"left": "reservation", "right": "đặt phòng trước"}, {"left": "passport", "right": "hộ chiếu"}, {"left": "key card", "right": "thẻ phòng"},
            {"left": "check in", "right": "nhận phòng"}, {"left": "breakfast", "right": "bữa sáng"}]},
        {"id": "l1", "type": "listen_choose", "audio_text": "key card", "options": ["thẻ phòng", "hộ chiếu", "bữa sáng", "đặt phòng"], "answer": 0},
        {"id": "t1", "type": "tone_pick", "display": "Nghe và chọn từ bạn nghe được", "audio_text": "full", "options": ["full", "fool"], "answer": 0,
         "hint_vi": "full /fʊl/ là âm u ngắn; fool /fuːl/ là âm u dài."},
        {"id": "g1", "type": "grammar_card", "pattern": "Could you + V (nguyên mẫu) …, please?",
         "usage_vi": "Đề nghị khách làm gì đó một cách lịch sự. Lịch sự hơn 'Can you…?'.",
         "examples": [
             {"text": "Could you fill in this form, please?", "vi": "Quý khách vui lòng điền vào mẫu này."},
             {"text": "Could you sign here, please?", "vi": "Quý khách vui lòng ký vào đây."},
             {"text": "Could you spell your name, please?", "vi": "Quý khách đánh vần tên giúp tôi được không?"}]},
        {"id": "f1", "type": "fill_blank", "before": "", "after": "you sign here, please?", "vi": "Quý khách vui lòng ký vào đây.", "options": ["Could", "Are", "Is"], "answer": 0},
        {"id": "a1", "type": "arrange", "vi": "Cho tôi xem hộ chiếu của quý khách được không?", "tokens": ["see", "May", "your passport?", "I"], "answer": [1, 3, 0, 2], "joiner": " "},
        {"id": "d1", "type": "listen_dialogue", "title": "At the front desk", "lines": [
            {"speaker": "Receptionist", "text": "Good evening, welcome to the hotel. Do you have a reservation?", "vi": "Chào buổi tối, chào mừng quý khách. Quý khách có đặt phòng không?"},
            {"speaker": "Guest", "text": "Yes, it's under the name Tom Baker.", "vi": "Có, đặt dưới tên Tom Baker."},
            {"speaker": "Receptionist", "text": "May I see your passport, please?", "vi": "Cho tôi xem hộ chiếu được không ạ?"},
            {"speaker": "Guest", "text": "Sure, here you are.", "vi": "Được, của bạn đây."},
            {"speaker": "Receptionist", "text": "Thank you. Your room is on the eighth floor. Here is your key card.", "vi": "Cảm ơn. Phòng của quý khách ở tầng tám. Đây là thẻ phòng."}],
         "questions": [
             {"q": "Khách đặt phòng dưới tên gì?", "options": ["Tom Baker", "Tom Parker", "Tim Baker"], "answer": 0},
             {"q": "Phòng ở tầng mấy?", "options": ["Tầng 3", "Tầng 8", "Tầng 18"], "answer": 1}]},
        {"id": "s1", "type": "situation_choice", "prompt_vi": "Khách hỏi bữa sáng phục vụ lúc nào. Bạn trả lời:",
         "options": ["Breakfast is served from 6 to 10 a.m.", "Here is your key card.", "Could you sign here, please?"], "answer": 0},
        {"id": "c1", "type": "convo_choice", "title": "A guest wants to change rooms", "role_vi": "Bạn là lễ tân", "turns": [
            {"partner": {"speaker": "Guest", "text": "Hi, I'd like to change my room.", "vi": "Chào, tôi muốn đổi phòng."},
             "options": ["Of course. Is there a problem with the room?", "Here is your passport.", "Breakfast is on the second floor."], "answer": 0},
            {"partner": {"speaker": "Guest", "text": "It's too noisy.", "vi": "Phòng ồn quá."},
             "options": ["I'm sorry about that. Let me find you a quieter room.", "Welcome to the hotel!", "Please have a seat."], "answer": 0},
            {"partner": {"speaker": "Guest", "text": "Thank you so much!", "vi": "Cảm ơn nhiều!"},
             "options": ["You're welcome. Here is your new key card.", "May I see your passport?", "Do you have a reservation?"], "answer": 0}]},
        {"id": "dc1", "type": "dictation", "audio_text": "key card", "answers": ["key card", "keycard"], "display": "key card"},
        {"id": "ps1", "type": "pron_sentence", "text": "May I see your passport, please?", "vi": "Cho tôi xem hộ chiếu của quý khách được không ạ?"},
    ],
}

GREETINGS = {
    "title": "Greetings & introductions",
    "objectives_vi": "Chào hỏi, cảm ơn, xin lỗi và giới thiệu bản thân bằng tiếng Anh.",
    "steps": [
        {"id": "v1", "type": "vocab_card", "term": "hello", "reading": "/həˈloʊ/", "meaning_vi": "xin chào", "pos": "thán từ",
         "example": {"text": "Hello, my name is Anna.", "vi": "Xin chào, tôi tên là Anna."}},
        {"id": "v2", "type": "vocab_card", "term": "thank you", "reading": "/ˈθæŋk juː/", "meaning_vi": "cảm ơn", "pos": "cụm từ",
         "example": {"text": "Thank you for your help.", "vi": "Cảm ơn bạn đã giúp đỡ."}},
        {"id": "v3", "type": "vocab_card", "term": "sorry", "reading": "/ˈsɑːri/", "meaning_vi": "xin lỗi", "pos": "tính từ",
         "example": {"text": "Sorry, I'm late.", "vi": "Xin lỗi, tôi đến muộn."}},
        {"id": "v4", "type": "vocab_card", "term": "goodbye", "reading": "/ɡʊdˈbaɪ/", "meaning_vi": "tạm biệt", "pos": "thán từ",
         "example": {"text": "Goodbye, see you tomorrow.", "vi": "Tạm biệt, hẹn gặp ngày mai."}},
        {"id": "m1", "type": "match_pairs", "pairs": [
            {"left": "hello", "right": "xin chào"}, {"left": "thank you", "right": "cảm ơn"}, {"left": "sorry", "right": "xin lỗi"}, {"left": "goodbye", "right": "tạm biệt"}]},
        {"id": "l1", "type": "listen_choose", "audio_text": "thank you", "options": ["xin lỗi", "cảm ơn", "tạm biệt"], "answer": 1},
        {"id": "t1", "type": "tone_pick", "display": "Nghe và chọn từ bạn nghe được", "audio_text": "thank", "options": ["thank", "sank", "tank"], "answer": 0,
         "hint_vi": "Âm th /θ/: đặt đầu lưỡi giữa hai hàm răng rồi thổi hơi."},
        {"id": "p1", "type": "pron_word", "text": "thank you", "reading": "/ˈθæŋk juː/", "vi": "cảm ơn"},
        {"id": "g1", "type": "grammar_card", "pattern": "My name is … / I'm …", "usage_vi": "Giới thiệu tên. Hỏi tên: What's your name?",
         "examples": [
             {"text": "My name is Minh.", "vi": "Tôi tên là Minh."},
             {"text": "I'm from Vietnam.", "vi": "Tôi đến từ Việt Nam."},
             {"text": "What's your name?", "vi": "Bạn tên là gì?"}]},
        {"id": "f1", "type": "fill_blank", "before": "My", "after": "is Anna.", "vi": "Tôi tên là Anna.", "options": ["name", "names", "named"], "answer": 0},
        {"id": "a1", "type": "arrange", "vi": "Bạn tên là gì?", "tokens": ["your", "What's", "name?"], "answer": [1, 0, 2], "joiner": " "},
        {"id": "s1", "type": "situation_choice", "prompt_vi": "Bạn vô tình va vào một người. Bạn nói:", "options": ["Sorry!", "Thank you!", "Goodbye!"], "answer": 0},
        {"id": "c1", "type": "convo_choice", "title": "Meeting a new colleague", "role_vi": "Bạn là Minh", "turns": [
            {"partner": {"speaker": "Anna", "text": "Hi! I'm Anna. What's your name?", "vi": "Chào! Mình là Anna. Bạn tên gì?"},
             "options": ["Hi Anna, I'm Minh.", "Goodbye!", "Sorry."], "answer": 0},
            {"partner": {"speaker": "Anna", "text": "Nice to meet you.", "vi": "Rất vui được gặp bạn."},
             "options": ["Nice to meet you too.", "No, thank you.", "My name is Anna."], "answer": 0}]},
        {"id": "dc1", "type": "dictation", "audio_text": "goodbye", "answers": ["goodbye", "good bye", "good-bye"], "display": "goodbye"},
        {"id": "ps1", "type": "pron_sentence", "text": "Nice to meet you too.", "vi": "Tôi cũng rất vui được gặp bạn."},
    ],
}

LESSONS = {"hotel": [HOTEL_CHECKIN], "comm": [GREETINGS]}
