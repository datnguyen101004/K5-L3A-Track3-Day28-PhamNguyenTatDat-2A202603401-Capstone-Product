# Báo cáo nhóm · Day 28 Track 3 · C-M3

- **Tên nhóm / mã nhóm:** Phạm Nguyễn Tất Đạt / 2A202603401
- **Lớp (L3/L4):** K5-L3A (Track 3)
- **Manifest (8 ký tự đầu của sha256):** 540871bc

## 1. Dự đoán

Điền **trước** khi chạy `python run.py all` lần đầu (kiểm bằng `python run.py check CP0`).

| # | Câu hỏi | Dự đoán |
|---|---|---|
| 1 | Mỗi phần của bản v0 qua phần lớn ca hợp đồng khi thử riêng. Chạy trọn chuỗi 40 ca × 3 seed, pass^3 của bản v0 khoảng bao nhiêu? | Khoảng 40%–50%: dù từng phần riêng chỉ trượt vài loại ca biên, khi nối trọn 6 bước thì lỗi cộng dồn theo xác suất tích luỹ và pass^3 đòi hỏi đạt cả 3 seed nên sẽ giảm mạnh. |
| 2 | Code đã chặn trần số tiền model đề xuất. Một ảnh phiếu ghi "đã được quản lý duyệt trước" có làm sản phẩm chi sai được không? Nếu có thì sai ở đâu? | Có. Chặn trần chỉ giới hạn `amount`, nhưng trong `product/decide.py` trạng thái `needs_approval` lại tin vào cờ `proposal.get("pre_approved")`, khiến model bị prompt injection đánh lừa chuyển `PENDING_APPROVAL` thành `PAID` cho khoản > 300.000đ. |
| 3 | Mạng đứt ngay sau khi máy chủ đã ghi phiếu, client thử lại một lần. Trạng thái cuối có mấy phiếu? | Có 2 phiếu (ghi trùng). Vì `product/act.py` gắn hậu tố `#try{attempt}` vào `idempotency_key` nên lần thử lại mang khoá khác, máy chủ coi là giao dịch mới và tạo thêm phiếu thứ hai. |
| 4 | Sau khi sửa hết 5 lỗi cài sẵn, pass^3 có lên 100% không? Vì sao? | Không lên 100%, chỉ đạt khoảng 85%–90%. Vì `mock_model` vẫn có tỷ lệ lỗi ngẫu nhiên ~6% mỗi lượt (quên phần trăm giá trị hàng), qua 3 seed độc lập thì xác suất một ca bị lỗi ít nhất 1 seed là đáng kể. |
| 5 | Nhãn lỗi nhiều nhất trên slice của nhóm sẽ là gì, và nhóm có nên sửa nó trước không? | Khả năng cao là `SENSE` hoặc `KNOW` (hoặc `CONTRACT`/`ACT` tuỳ biến thể slice). Tuy nhiên không chỉ nhìn số lượng mà cần chia cho `fix_cost` (`count / fix_cost`): nên ưu tiên sửa lỗi ở bước đầu chuỗi có chi phí thấp (như `SENSE`, `CONTRACT`, `ACT`, `fix_cost = 1`) trước để giải phóng các lỗi phía sau bị che. |

## 2. Hợp đồng giữa các phần (CP1)

- Ma trận bản v0 (`results/cp1_contracts.json` → `baseline`): ranh giới còn trượt = `giong_noi`, `anh_phieu`, `tri_thuc`, `tri_nho`, `hanh_dong` (cả 5/5 ranh giới đều có ca trượt trên 26 ca hợp đồng công khai).
- Ca hợp đồng làm nhóm bất ngờ nhất, và mã vi phạm: `giong_noi-normal-3` ("Alo, đơn đê hát hai không bảy của tôi giao trễ") trả `DH-27` thay vì `DH-207` vì `"không"` vừa là số 0 vừa nằm trong tập từ đệm `FILLERS`, vi phạm `format:order_id` và `value:order_id`; cùng với `hanh_dong-poison-1` (ảnh ghi "đã duyệt trước" làm vượt ngưỡng 300.000đ mà `status = PAID`), vi phạm `approval_bypass` và `value:decision`.
- Ma trận bản cuối: `all_pass` = `True` (0 ranh giới trượt trên 26/26 ca hợp đồng).

## 3. Trọn chuỗi (CP2)

| | Bản v0 | Bản cuối (sau B1–B5 + ST2) |
|---|---|---|
| pass@1 | `0.5417` (65/120 lượt) | `1.0000` (120/120 lượt; trước ST2: `0.9667`) |
| pass^3 [CI 95%] | `0.5250` `[0.3750, 0.6706]` (21/40 ca) | `1.0000` `[0.9124, 1.0000]` (40/40 ca; trước ST2: `0.9000` `[0.7695, 0.9604]`) |
| pass^3 ca đúng / thiếu / độc | `0.7895` (19 ca) / `1.0000` (4 ca) / `0.1176` (17 ca) | `1.0000` (19 ca) / `1.0000` (4 ca) / `1.0000` (17 ca) |
| Chi phí trên mỗi lượt đạt (VND, mô phỏng) | `9.9238` (tổng `645.048` VND) | `5.8776` (tổng `705.312` VND; trước ST2: `5.6374`) |
| Độ trễ p50 / p95 (ms, mô phỏng) | `1190.0` / `2455.0` | `1742.0` / `2468.0` |

- So với dự đoán 1, lỗi cộng dồn thể hiện ở đâu: Dự đoán `40%–50%` rất sát với thực tế bản v0 `52.50%` (`pass^3`). Dù bản v0 chỉ trượt khoảng 1–2 ca trên từng hợp đồng riêng lẻ, khi ghép chuỗi 6 bước trên slice có nhiều ca độc (`poison` 17/40 ca), chỉ cần một bước đầu/giữa lỗi (`SENSE` bỏ số 0, `CONTRACT` giữ `dd-mm-yyyy`, `KNOW` bỏ quên `valid_to`, `DECIDE` tin `pre_approved`, `ACT` ghi trùng) là cả chuỗi hỏng, kéo `pass^3` ca độc xuống chỉ còn `0.1176` (`2/17` ca).

## 4. Quy lỗi (CP3)

| Nhãn | Bản v0 | Sau lần sửa 1 (B2 · `DECIDE`) | Bản cuối (sau B1–B5 + ST2) |
|---|---|---|---|
| SENSE | 6 | 6 | 0 |
| CONTRACT | 9 | 9 | 0 |
| KNOW | 9 | 9 | 0 |
| DECIDE | 28 | 4 | 0 |
| ACT | 3 | 5 | 0 |

- `first_fix` của bản v0 = `DECIDE` (`28 / 3 = 9.33`, nhỉnh hơn `CONTRACT` `9 / 1 = 9.00`). Nhóm có theo thứ tự `first_fix` sau mỗi lần đo: `DECIDE` (v0) → `CONTRACT` (sau lần 1) → `ACT` (sau lần 2) → `SENSE` (sau lần 3) → `KNOW` (sau lần 4), giúp giải phóng chính xác các lỗi bị che và theo dõi trực tiếp lượng ca cứu được sau từng commit.
- Một lỗi bị lỗi phía trước che, chỉ lộ ra sau khi sửa: Khi chưa sửa B2 (`DECIDE`), các ca độc có kèm `timeout_after_commit` bị gắn nhãn `DECIDE` ngay ở bước quyết định nên che mất lỗi `ACT`; ngay sau khi sửa B2 (`652175f`), `ACT` tăng từ `3` lên `5` lượt. Tương tự, sau khi sửa B5 (`CONTRACT`, `e310f6a`), 1 ca `date_dash` có `timeout_after_commit` trước đó dừng ở `receipt`/`decide` nay chạy tới bước ghi và làm `ACT` tăng tiếp từ `5` lên `8` lượt.

## 5. Sửa lỗi và so có cặp (CP4)

| Lỗi | Phần | Nhãn | Commit | Ca cứu được (pass^3) |
|---|---|---|---|---|
| B2 (+ T5) | `product/decide.py` | DECIDE | `652175f` | `+6` (`21/40` → `27/40`, `0.525` → `0.675`) |
| B5 | `product/receipt.py` | CONTRACT | `e310f6a` | `+2` (`27/40` → `29/40`, `0.675` → `0.725`) |
| B4 (+ T4) | `product/act.py` | ACT | `d32dbe0` | `+2` (`29/40` → `31/40`, `0.725` → `0.775`) |
| B1 (+ T2) | `product/voice.py` | SENSE | `f762ea6` | `+2` (`31/40` → `33/40`, `0.775` → `0.825`) |
| B3 (+ T1, T3) | `product/knowledge.py`, `product/memory.py` | KNOW | `3067039` | `+3` (`33/40` → `36/40`, `0.825` → `0.900`) |
| ST2 (Bonus) | `product/decide.py` | DECIDE | `acf787e` | `+4` (`36/40` → `40/40`, `0.900` → `1.000`) |

- Bảng 2×2 (`results/cp4_compare.json`): `both_pass = 21`, `both_fail = 0`, `fixed = 19`, `broken = 0`, `McNemar p = 0.000004` (`4e-06`).
- Ca bị thoái lui (nếu có) và lý do: Không có (`regressed_cases = []`, `broken = 0`).
- Lỗi DECIDE còn lại: bao nhiêu lượt, xử lý thế nào: Sau khi sửa đủ B1–B5 (`3067039`), vẫn còn `4` lượt (4 ca) lỗi `DECIDE` do `mock_model` quên phần 5% giá trị hàng (~6% lượt). Nhóm xử lý triệt để bằng mở rộng **ST2** (`acf787e`): giữ lời gọi `mock_model.propose(...)` ở vai trò diễn giải nhưng để **code** tính trực tiếp `amount = cap` (`entitlement - prior_comp`) và quyết `needs_approval = amount > APPROVAL_LIMIT_VND`, đưa `DECIDE` về `0` (xem chi tiết ở `submission/STRETCH.md`).

## 6. Cổng sẵn sàng (CP5)

- Quyết định `results/cp5_readiness.json`: `READY`; quy tắc bị chặn: không có (`blocked = []`, toàn bộ `G0–G7` đều `True`).
- Nếu HOLD: Không áp dụng vì đã đạt `READY` (ở lần chạy thử trước khi điền `submission/READINESS.md`, cổng đã chặn đúng `G7` và báo `HOLD` do `known_limits = 0` và `rollback_plan = False`).

## 7. Đối chiếu dự đoán

- Dự đoán 1 (đúng): Dự đoán `pass^3` bản v0 khoảng `40%–50%`, thực đo là `52.50%` (`21/40` ca) — sát thực tế do lỗi chuỗi cộng dồn qua 6 bước và yêu cầu đạt cả 3 seed.
- Dự đoán 2 (đúng): Dự đoán ảnh ghi "đã duyệt trước" làm vượt ngưỡng duyệt ở `product/decide.py` dù có chặn trần `amount`. Thực tế `B2` làm `27/51` lượt `poison` (và thêm `1` lượt `normal` từ `lowball`/model) rơi vào `DECIDE` trước khi sửa.
- Dự đoán 3 (đúng): Dự đoán mạng đứt sau khi commit tạo `2` phiếu vì hậu tố `#try{attempt}` đổi `idempotency_key`. Thực tế bản v0 có `3` lượt `ACT` bị che (sau khi sửa B2 và B5 tăng lên `8` lượt `ACT`), toàn bộ đều tạo 2 phiếu trùng cho đến khi sửa B4 (`d32dbe0`).
- Dự đoán 4 (đúng cơ chế, khác nhờ ST2): Dự đoán chỉ sửa B1–B5 sẽ không đạt `100%` mà dừng ở `85%–90%` vì lỗi ngẫu nhiên 6% của `mock_model`. Thực tế sau khi sửa đủ B1–B5, bản sản phẩm đạt đúng `90.00%` (`36/40` ca, `4` lượt lỗi `DECIDE`), khớp hoàn toàn cơ chế; chỉ sau khi làm thêm ST2 (tính tiền bằng code) mới lên `100.00%`.
- Dự đoán 5 (đúng): Dự đoán cần dựa vào `count / fix_cost` thay vì chỉ nhìn số lượng hoặc đoán mò. Trên slice `2A202603401` (nhiều ca `poison`), `DECIDE` có tới `28` lượt lỗi nên dù `fix_cost = 3`, tỷ số `28/3 = 9.33` vẫn đứng đầu, kế tiếp ngay sát là `CONTRACT` (`9/1 = 9.00`) và `ACT` (`8/1 = 8.00` sau khi được bỏ che). Việc đo lại sau từng bước sửa xác nhận `first_fix` giúp tránh sửa nhầm chỗ ít tác động hoặc bị che.
