# Ôn thi Sinh học đại cương (SHĐC) – HCMUT

Web app tĩnh để ôn thi cuối kỳ môn Sinh học đại cương: **Thực vật** (ch.8, 9, 11, 12), **Vi sinh vật** (ch.1–4), **Động vật** (ch.13–17), **Sinh thái**.

## Tính năng
- **Ôn tập**: theo chủ đề → chương → *Lý thuyết* (lấy từ PDF ôn tập, có hình, bảng, khung Phải nhớ/Bẫy) và *Quiz* (chấm ngay, có giải thích và link tới mục lý thuyết).
- **Kiểm tra**:
  - *Theo chủ đề*: chọn số câu, tuỳ chọn tính giờ; chấm xong gợi ý mục cần học lại kèm link.
  - *Đề thi thử*: 80 câu / 70 phút, cân bằng 4 chủ đề (20 câu mỗi chủ đề, chia đều theo chương).
- **Sổ câu sai**: lưu câu sai, gom "ý hay sai" theo mục lý thuyết; trả lời đúng 2 lần liên tiếp thì câu rời sổ.
- **Sổ câu sai** có 4 tab: Ý hay sai (gom theo mục lý thuyết), Câu sai, Lịch sử làm bài, Sao lưu (chép mã / tải file .txt, khôi phục kiểu gộp, xóa toàn bộ tiến độ).
- **Ghi chú** theo mục lý thuyết và theo câu hỏi.
- 858 câu hỏi (PDF ôn tập, đề thi thử, bộ trắc nghiệm ĐH Võ Trường Toản, quiz Gemini); đã bỏ các câu chỉ hỏi nhớ tên chất / con số / nội dung slide (trừ chương 12).

## Chạy
Cách nhanh nhất: **bấm đúp vào `index.html`** (dữ liệu được nạp từ `data.js`).

Hoặc chạy bằng web server tĩnh:
```bash
python3 -m http.server 8000
# mở http://localhost:8000
```
Hoặc bật **GitHub Pages** (Settings → Pages → Deploy from branch `main`, thư mục `/`).

Lưu trữ: khi chạy trong Claude artifact, tiến độ lưu vào tài khoản Claude; khi chạy ở nơi khác, lưu vào `localStorage` của trình duyệt.

## Cấu trúc
```
index.html      giao diện + toàn bộ logic (HTML/CSS/JS thuần, không cần build)
data.js         bản sao data.json dạng script (để mở trực tiếp file index.html)
data.json       { topics: [...chương, mục, khối lý thuyết], questions: [...] }
img/            hình cắt từ PDF
tools/          script Python tạo data.json từ các file PDF
  extract.py    đọc PDF (pdfplumber): dòng chữ + định dạng, bảng, hình, khung
  build.py      tách chương / section / câu hỏi / đáp án / giải thích
  finalize.py   lọc câu hỏi, thêm chương 12, đề thử số 1, câu từ Drive (drive_vtt.py) và Gemini (gemini_questions.json); gắn câu hỏi vào mục lý thuyết (TF-IDF)
```
Tạo lại dữ liệu (cần các file PDF ôn tập):
```bash
pip install pdfplumber pillow
cd tools && python3 extract.py tv dv vs st && python3 build.py && python3 finalize.py
```
(Đường dẫn PDF đặt trong `extract.py`.)
