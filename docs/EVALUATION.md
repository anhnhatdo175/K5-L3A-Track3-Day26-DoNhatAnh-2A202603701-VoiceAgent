# Đánh giá grounding và giọng nói

## 1. Retrieval offline

Chạy `voice-agent eval` với bộ `eval/questions.json`:

```text
Retrieval accuracy: 100% (21/21)
```

Gồm 17 câu trong phạm vi và 4 câu ngoài phạm vi. Đây là đánh giá retrieval offline,
không phải điểm chất lượng transcript hay câu trả lời thoại.

## 2. Kiểm tra Groq LLM + tool (văn bản, không phải giọng nói)

Đã chạy smoke test qua API Groq với prompt hiện tại, `KB_MIN_SCORE=0.55` và tool
`search_knowledge`:

| Câu nhập | Retrieval | Kết quả |
| --- | --- | --- |
| “voice agent là cái gì vậy” | Tìm đúng mục “Voice agent là cái gì vậy?” | Trả lời dựa trên mục FAQ, có nhắc STT, LLM, knowledge base và TTS |
| “giá vàng hôm nay bao nhiêu” | `found=false` | Từ chối vì không có trong tài liệu |
| “Cho toi hoi Parkinson hoat dong ra sao” (câu tái hiện transcript Piper→Whisper sai) | `found=false` | Từ chối vì không có thông tin phù hợp |

Trường hợp cuối kiểm tra lại transcript STT tổng hợp sai bằng prompt mới. Đây là kiểm tra
văn bản và không được tính là phiên microphone thật.

## 3. Kiểm tra thoại thực tế

| Trạng thái | Câu hỏi nói | Transcript mic | Trả lời bot | Đánh giá |
| --- | --- | --- | --- | --- |
| Chưa chạy realtime | Chưa có | Chưa có | Chưa có | Cần mở client và kiểm tra bằng micro thật |

Piper→Groq Whisper đã được thử riêng bằng audio tổng hợp, nhưng STT nghe sai nhiều cụm tiếng
Anh như “voice agent”, “pipeline cascade” và “STT”. Vì giọng Piper tổng hợp không đại diện
cho người nói thật, các kết quả này chỉ là chẩn đoán, không tính là transcript hoặc độ chính
xác thoại. Chưa xác minh barge-in, echo hay latency đầu-cuối qua WebRTC.

## 4. Đo latency sau STT

Script [`benchmark_post_stt_latency.py`](../scripts/benchmark_post_stt_latency.py) chạy cùng
5 câu eval cho mỗi cấu hình, từ lúc transcript đã có tới frame audio Piper đầu tiên:

| `LLM_MAX_TOKENS` | Latency TB | Audio tạo thành công | Retrieval đúng |
| ---: | ---: | ---: | ---: |
| 150 | 1.346 s (chỉ 3 lượt có audio) | 3/5 | 5/5 |
| 300 | 2.613 s | 5/5 | 5/5 |
| 450 | 6.636 s | 5/5 | 5/5 |

Đây là thời gian thực của Groq LLM/tool và Piper local trong một lần chạy; không gồm
microphone, VAD, STT, WebRTC hoặc phát âm thanh. 300 tokens là lựa chọn hiện tại vì tạo audio
đủ 5/5. 150 nhanh hơn trên các lượt có audio nhưng không tạo được 2/5 câu trả lời; 450 chậm
hơn mà không tăng độ đúng retrieval. Không dùng số này để khẳng định latency thoại end-to-end.

## 5. Tổng hợp

| Chỉ số | Kết quả |
| --- | --- |
| Retrieval offline | 21/21 (17 trong phạm vi, 4 ngoài phạm vi) |
| Smoke test text: câu trong phạm vi | Retrieval đúng, model trả lời theo FAQ |
| Smoke test text: câu ngoài phạm vi | `found=false`, model từ chối |
| Smoke test text: transcript lệch chủ đề | `found=false`, model từ chối |
| Trả lời đúng bằng giọng người thật | Chưa đo |
| Từ chối đúng bằng giọng người thật | Chưa đo |
| Barge-in và latency end-to-end | Chưa đo |

## 6. Phân tích lỗi và bước tiếp theo

Heading FAQ được viết theo cách người dùng có thể hỏi; thay đổi này đưa eval offline từ
14/18 lên 21/21. Ngưỡng local `KB_MIN_SCORE=0.55` giữ kết quả offline 21/21 và giảm nguy cơ
trả lời theo một mục chỉ khớp từ khóa. Audio Piper tổng hợp làm lộ lỗi nhận diện thuật ngữ
tiếng Anh; cần thử bằng giọng người thật để biết đây có phải lỗi thực tế hay không.

Việc còn lại là nói trực tiếp với microphone qua client, ghi transcript và câu trả lời thật,
thử barge-in, rồi cập nhật kết quả. Không có kết quả voice hoặc video demo nào được giả định
trong báo cáo này.
