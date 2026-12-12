# Knowledge base — Hướng dẫn Voice Agent Day 26

## Voice agent là cái gì vậy?
Voice agent là hệ thống trò chuyện bằng giọng nói: nhận giọng người dùng qua STT, xử lý bằng LLM, tra cứu knowledge base bằng tool, rồi phát câu trả lời bằng TTS theo thời gian thực.

## Pipeline cascade STT LLM TTS hoạt động như thế nào?
Pipeline cascade nối Microphone và WebRTC với VAD, rồi STT chuyển giọng thành văn bản, LLM xử lý câu hỏi và gọi search_knowledge, TTS tổng hợp câu trả lời phát qua loa. Phiên trò chuyện được ghi ở transcript JSONL.

## Speech-to-Text STT dùng để làm gì?
Speech-to-Text là mô hình chuyển âm thanh thành văn bản. Dự án hỗ trợ OpenAI hoặc Deepgram cho STT.

## Text-to-Speech TTS tổng hợp giọng nói thế nào?
Text-to-Speech là mô hình chuyển văn bản thành âm thanh. Dự án hỗ trợ OpenAI hoặc Cartesia và cho phép chỉnh model, giọng đọc, tốc độ cùng hướng dẫn cách đọc.

## VAD phát hiện giọng nói là gì?
Voice Activity Detection xác định người dùng đang nói hay im lặng. Dự án dùng Silero VAD và tham số VAD_STOP_SECS để quyết định thời gian im lặng trước khi kết thúc lượt.

## Độ trễ latency trong voice agent là gì?
Độ trễ là khoảng thời gian từ lúc người dùng ngừng nói đến lúc nghe âm thanh đầu tiên của bot. Nó gồm thời gian VAD, STT, tool search, LLM sinh token đầu và TTS sinh âm thanh đầu.

## Làm sao giảm độ trễ để bot phản hồi nhanh hơn?
Có thể giảm VAD_STOP_SECS, dùng model LLM nhỏ và nhanh, giới hạn LLM_MAX_TOKENS, bật streaming TTS và đặt dịch vụ gần người dùng.

## Barge-in hay ngắt lời là gì?
Barge-in là khả năng người dùng nói chen ngang khi bot đang nói. Khi ALLOW_INTERRUPTIONS bằng true, bot dừng phát để lắng nghe câu mới.

## Function calling tra cứu tài liệu để làm gì?
Function calling cho phép LLM gọi công cụ search_knowledge để lấy thông tin từ FAQ. Câu trả lời phải dựa trên kết quả tìm kiếm thay vì tự đoán.

## Pipecat là framework hay thư viện gì?
Pipecat là framework Python mã nguồn mở để ghép transport, VAD, STT, LLM, tool và TTS thành voice agent thời gian thực.

## Cài đặt dự án cần những gì?
Môi trường chạy Python từ 3.11 đến dưới 3.14, trình duyệt Chrome hoặc Edge, micro và API key của provider đã chọn. Các dependency được cài bằng python -m pip install -e ".[dev]".

## Cách chạy voice agent trên localhost?
Chạy lệnh voice-agent run, rồi mở http://localhost:7860/client trong Chrome hoặc Edge, nhấn Connect và cho phép micro.

## Các lệnh kiểm tra không cần API là gì?
voice-agent ask "<câu>" xem kết quả tìm kiếm; voice-agent eval đánh giá retrieval; pytest -q chạy test offline; ruff check . kiểm tra lint.

## Knowledge base cần đạt tối thiểu bao nhiêu mục?
Knowledge base cần tối thiểu 15 mục, mỗi mục bắt đầu bằng một heading cấp hai ## và có câu trả lời bên dưới.

## Bộ câu eval phải có bao nhiêu câu?
Bộ eval tối thiểu gồm 15 câu và ít nhất 3 câu ngoài phạm vi. Câu trong phạm vi khai báo expect bằng đúng heading FAQ; câu ngoài phạm vi khai báo expect null.

## Submission check kiểm tra những gì?
voice-agent submission-check kiểm tra tài liệu không còn TODO, FAQ và eval đủ số lượng, retrieval đạt ít nhất 80 phần trăm, report có link video Google Drive và .env chưa được commit.

## Hỏi câu ngoài tài liệu thì bot xử lý thế nào?
Agent phải lịch sự nói rằng chưa có thông tin trong tài liệu và không đoán hoặc bịa dữ kiện. Có thể gợi ý chủ đề nằm trong knowledge base.
