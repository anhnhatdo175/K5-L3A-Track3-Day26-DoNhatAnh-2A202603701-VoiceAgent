# Voice Agent Architecture Record

Team cập nhật tài liệu này cùng source. Ghi quyết định kiểm chứng được (số liệu, file, lệnh),
không ghi API key. `voice-agent submission-check` fail nếu còn chữ `TODO`.

> 👀 Xem bài mẫu đã điền đầy đủ, có sơ đồ và biểu đồ: [`ARCHITECTURE.example.md`](docs/examples/ARCHITECTURE.example.md)

## 1. System overview

Mô tả luồng từ âm thanh người dùng đến âm thanh trả lời, gồm transport, VAD, STT, LLM, tool,
TTS và nơi ghi transcript. Sửa sơ đồ nếu bạn thay đổi pipeline.

```text
Mic ─► WebRTC ─► VAD ─► STT ─► LLM ◄──► search_knowledge
                                │
Loa ◄── WebRTC ◄──────── TTS ◄──┘
```

Domain đã chọn là hướng dẫn sử dụng Voice Agent trong lab Day 26. Người dùng mục tiêu là
sinh viên đang cài đặt và thử nghiệm agent. Phạm vi gồm kiến trúc pipeline, STT, LLM, TTS,
VAD, ngắt lời, cài đặt, lệnh kiểm tra, tuning và nộp bài. Câu hỏi ngoài nội dung FAQ phải
bị từ chối thay vì trả lời bằng kiến thức ngoài tài liệu.

## 2. Thành phần và cấu hình chốt

| Thành phần | Provider / model | Tham số chính | Lý do chọn |
| --- | --- | --- | --- |
| STT | Groq Whisper `whisper-large-v3-turbo` qua endpoint OpenAI-compatible | `STT_BASE_URL=https://api.groq.com/openai/v1` | Nhận dạng đa ngôn ngữ, dùng cùng Groq key |
| LLM | Groq `openai/gpt-oss-20b` | temperature `0.3`, tối đa `300` token | Đã xác nhận API và tool call `search_knowledge` |
| TTS | Piper `vi_VN-vais1000-medium`, chạy cục bộ | `TTS_PROVIDER=piper`, tốc độ `1.0` | Không cần API key TTS; voice model được tải vào cache máy |
| VAD / turn-taking | Silero VAD | stop `0.2s`, confidence `0.7`, interruption bật | Baseline nhanh nhưng có thể cắt khi người dùng ngập ngừng |
| Knowledge base | 17 mục trong `knowledge/faq.md`, lấy từ tài liệu lab | `KB_TOP_K=3`, `KB_MIN_SCORE=0.55` | Ngưỡng được chọn để từ chối các truy vấn STT sai lệch, vẫn giữ 21/21 eval |

## 3. Grounding và an toàn

System prompt yêu cầu trả lời ngắn, rõ ràng, bằng tiếng Việt và chỉ sử dụng kết quả
`search_knowledge`. LLM phải gọi tool với câu hỏi kiến thức; `found=true` không đủ để trả lời
nếu kết quả không liên quan hoặc tên riêng trong câu hỏi không có trong kết quả. Khi không tìm
được câu trả lời trực tiếp, bot từ chối thay vì suy đoán. Log chỉ ghi transcript cần kiểm chứng;
không ghi API key hoặc nội dung `.env`.

## 4. Thí nghiệm tuning

Benchmark dưới đây đo từ lúc transcript đã có tới frame audio đầu tiên. Nó không phải thời
gian từ lúc người dùng ngừng nói; microphone, VAD, STT và WebRTC chưa nằm trong phép đo.
Mỗi cấu hình dùng cùng 5 câu eval.

| # | `LLM_MAX_TOKENS` | Latency TB sau STT (s) | Có audio / 5 | Retrieval đúng / 5 | Nhận xét |
| --- | ---: | ---: | ---: | ---: | --- |
| 1 | 150 | 1.346 (3 câu có audio) | 3 / 5 | 5 / 5 | Nhanh nhất trên các lượt có output, nhưng 2 câu không tạo được câu trả lời |
| 2 | 300 | 2.613 (5 câu) | 5 / 5 | 5 / 5 | Đủ output cả 5 câu; trade-off ổn định hơn |
| 3 | 450 | 6.636 (5 câu) | 5 / 5 | 5 / 5 | Chậm nhất, không tăng độ đúng retrieval |

Đo bằng `python scripts/benchmark_post_stt_latency.py`: cùng 5 câu eval, cùng Groq
`openai/gpt-oss-20b`, STT đã có sẵn dưới dạng văn bản, tool retrieval thật và Piper local.
Thời gian tính từ lúc có transcript tới frame audio đầu tiên; không gồm microphone, VAD,
STT, WebRTC hay thời gian phát ra loa. Trung bình chỉ tính các lượt có audio. Đây là đo
component thật, không phải latency end-to-end của giọng nói.

Cấu hình hiện tại chọn `LLM_MAX_TOKENS=300`: cả 5 lượt đều sinh audio, retrieval 5/5.
150 có latency trung bình thấp hơn trên 3 lượt thành công nhưng không trả lời được 2/5;
450 chậm hơn mà không cải thiện retrieval. Kết quả là một lần đo nên có thể dao động theo
mạng. Thử riêng Piper→Whisper bằng âm thanh tổng hợp cho thấy STT nghe sai nhiều thuật ngữ
tiếng Anh; không dùng kết quả đó thay cho thử nghiệm bằng giọng người thật.

## 5. Failure policy

| Tình huống | Hành vi mong muốn | Đã kiểm tra? |
| --- | --- | --- |
| Câu hỏi ngoài tài liệu | Từ chối lịch sự, gợi ý chủ đề khác | Có, kiểm tra offline |
| STT nghe sai / câu mơ hồ | Hỏi lại một câu ngắn | Chưa kiểm tra bằng microphone |
| Người dùng ngắt lời | Dừng TTS và chuyển sang lượt nghe mới khi interruption bật | Chưa kiểm tra bằng video |
| Provider lỗi 401/429/timeout | Dừng gọi, ghi lỗi không có secret, báo người dùng thử lại | Phần cấu hình có kiểm tra key; chưa chạy lỗi provider |
| Người dùng im lặng lâu | VAD kết thúc lượt hoặc giữ trạng thái chờ theo smart-turn | Chưa kiểm tra bằng microphone |

## 6. Reproducibility

Môi trường phát triển: Windows, Python 3.12.10, Pipecat 1.18.0. Cài dependency bằng
`python -m pip install -e ".[dev]"`. Cấu hình local dùng Groq GPT-OSS cho LLM, Groq Whisper
qua `STT_BASE_URL` cho STT và Piper local cho TTS. Lệnh offline: `pytest -q`,
`voice-agent eval`, `voice-agent submission-check`. Chạy realtime bằng `voice-agent run`,
kết nối `http://localhost:7860/client`. Đã kiểm tra API Groq, tool call, Piper sinh audio
và Groq Whisper nhận audio tổng hợp. Đã đo riêng LLM/tool/Piper từ transcript tới frame
audio đầu tiên; bảng mục 4 không bao gồm latency đầu-cuối. Chưa đánh giá giọng nói bằng
microphone, barge-in hoặc latency qua WebRTC.
