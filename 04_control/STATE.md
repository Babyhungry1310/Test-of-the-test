PHASE: EXECUTE
CYCLE: CYC-08
PROFILE: SHORT

## Handover board (updated: 2026-11-29, base đã kiểm @ 9899902)
### 1. Progress
- CYC-01…CYC-07 | PASS | chi tiết theo thẻ cycle và RVW tương ứng
- CYC-08 | BUILD | Kaizen Đợt 1 | Bước 1, Bước 2 DONE; cửa sổ trước Bước 3 DONE: TK-0062…TK-0066, F24, F58 (#111–#119); ghi nhận ở DEC-0036; O3.6 (#121), TK-0061 (#122), TK-0042 (#124), DEC-0039 (#125) DONE
### 2. Open risks
- RSK-0004 | OPEN | HIGH | owner: OWNER | Tác tử có shell trên máy OWNER có thể tự đẩy thẻ git hoặc merge
- RSK-0005 | OPEN | MEDIUM | owner: LEAD | Kết quả PROVISIONAL trên nền tích hợp tạm bị hiểu là nghiệm thu hoặc lệch với main thực tế
- RSK-0006 | OPEN | MEDIUM | owner: LEAD | LEAD tự chọn model: REVIEWER cùng dòng với WORKER, model thực tế khác tên tuyến, hạn mức chưa xác minh
- RSK-0001 | OPEN | MEDIUM | owner: LEAD | Ngân hàng câu hỏi thật có thể chứa tên học viên
### 3. Recent decisions
- DEC-0045 | ACTIVE | TK-0044 L03: strict drift verify và đối chứng V2
- DEC-0044 | ACTIVE | Cấp L06 để sửa E20 và C1 trong TK-0043 R2
- DEC-0043 | ACTIVE | Soát thẻ: mỗi done_when có phép kiểm đối chiếu được trước khi giao
- DEC-0042 | ACTIVE | TK-0043: nâng max_loops lên 3 để sửa E40 trong R2, không mở R3
- DEC-0041 | ACTIVE | Mở lại TK-0043 sau R1 BLOCKED
- DEC-0040 | ACTIVE | Ghi nhận TK-0042 và kết quả DEC-0039; cập nhật CYC-08
- DEC-0039 | ACTIVE | Quy tắc vận hành Đợt 1: gói bằng chứng, manifest, ngoại lệ bằng chứng model
- DEC-0038 | ACTIVE | Ghi nhận TK-0061 (B3a0): phân vai, G5, model UNKNOWN, việc sửa công cụ còn treo
- DEC-0037 | ACTIVE | O3.6 — thẻ Bước 3: chốt E5/E7/E16/E18, nguồn TK-0056, cách làm PR P3b
- Danh sách DEC ACTIVE đầy đủ: `04_control/decisions/`.
### 4. Next action
- TK-0044 R1: sau merge DEC-0045, Terra cập nhật #134 và chạy L03; gate kiểm JSON G7 rồi Luna review vòng 2/3. TK-0067 xử lý SAME_MODEL trước Đ5-C.
- Task sửa harness/ (TK-0055, TK-0046) và TK-0045 (.github/, O3.1) cần lệnh OWNER 🔒 trước khi mở PR.
- Chuỗi Bước 3–5: TK-0055 → TK-0043 → TK-0044 → TK-0045 → TK-0056 → TK-0046 → TK-0047 → Bước 4, 5; đồ thị SRC-0003 mục 2
- Câu mở DEC-0036 C1, C2: chờ OWNER
- Gate chuẩn: tools/gate.py v5 từ checkout origin/main, với --run-verify --run-tools-tests
### 5. Never do
- Không xuất PDF.
- Không dùng tên học viên thật trong dữ liệu thử.
- Không sửa `harness/` trong các chu kỳ thử khung; không chọn phương án của RFC-0001.
- Không sửa sản phẩm và bằng chứng của CYC-01, CYC-02.
- Không tuyên bố `scan` chặn được mọi prompt injection.
