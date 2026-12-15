# Hồ sơ sẵn sàng · Sản phẩm C-M3 của nhóm 2A202603401 (Phạm Nguyễn Tất Đạt)

> Người khác tin được sản phẩm này vì sao? Mọi con số ghi kèm manifest, số seed, khoảng tin cậy.

## Đo · con số có điều kiện

- Manifest: `data/my_slice/manifest.sha256` = `540871bc751b37d5ef43dd4a7873fee8d52ec3709be98652fd0833bac8c22921` (40 ca, seed 11/22/33; 120 lượt chạy)
- pass^3 = `1.0000` (40/40 ca) [CI 95% `[0.9124, 1.0000]`], pass@1 = `1.0000` (120/120 lượt) — sau khi áp dụng ST2 trên bản đã sửa B1–B5 (trước ST2, bản chỉ sửa B1–B5 đạt pass^3 = `0.9000` [CI 95% `0.7695–0.9604`], pass@1 = `0.9667` vì `mock_model` quên 5% giá trị hàng ở 4/120 lượt)
- So có cặp với bản v0 (`baseline/product_v0`): `both_pass = 21`, `both_fail = 0`, `fixed = 19`, `broken = 0`, `mcnemar_p = 0.000004` (`4e-06`), `delta_pass_hat_k = +0.4750`, `regressed_cases = []`
- Chi phí trên mỗi lượt đạt `5.8776` VND (giảm `4.0462` VND/lượt so với `9.9238` VND của bản v0; tổng chi phí `705.312` VND / 120 lượt đạt); độ trễ `p50 = 1742.0` ms, `p95 = 2468.0` ms (mô phỏng)

## Lỗi · biết nó hỏng ở đâu

- Bảng nhãn bản cuối (`results/cp3_attribution.json` → `after`): `CHECKER: 0`, `SENSE: 0`, `CONTRACT: 0`, `KNOW: 0`, `DECIDE: 0`, `ACT: 0` (giảm từ bản v0: `SENSE: 6`, `CONTRACT: 9`, `KNOW: 9`, `DECIDE: 28`, `ACT: 3` — tổng 55 lượt lỗi).
- Lý do chọn bản đưa vào sản phẩm (nối với bảng C-M2 Ngày 23): Bản model từ C-M2 (`mock_model`, tỉ lệ lỗi số học ~6%/lượt, `cost_per_solved_vnd = 5.6374` trước ST2) được giữ làm tầng diễn giải có giới hạn chi phí và độ trễ ổn định (`p95 = 2468.0` ms), nhưng toàn bộ công thức tính tiền (`entitlement - prior_comp`) và ngưỡng duyệt (`> 300.000đ`) đã được chuyển sang code tất định trong `product/decide.py` (ST2), nâng `pass^3` từ `0.9000` lên `1.0000` mà vẫn giữ mọi kiểm tra hợp đồng `all_pass = True`.

## Giới hạn đã biết

- Sản phẩm mới kiểm thử trên `mock_model` giả lập (Ngày 23) và dữ liệu tổng hợp `data/my_slice/` (40 ca × 3 seed); chưa nối model LLM thật ngoài thực tế với phân phối lỗi và độ trễ mạng thực.
- Bộ chuẩn hoá giọng nói `product/voice.py` mới hỗ trợ mẫu `"đê hát <3 chữ số>"` và `"DH-xxx"` tiếng Việt chuẩn; giọng địa phương, tiếng ồn nền cao, hoặc cách đọc số gộp (`"hai trăm linh bảy"`) chưa có trong bộ kiểm thử (0 ca phủ).
- Bộ đọc ảnh phiếu `product/receipt.py` giả định đầu vào OCR đã tách khối có nhãn `"Mã đơn:"` và `"Ngày giao:"` rõ ràng, ngày dạng `dd/mm/yyyy`, `dd-mm-yyyy`, hoặc `yyyy-mm-dd`; ảnh chụp nghiêng, thiếu nhãn hoặc viết tay chưa được kiểm thử.
- Cơ chế thử lại trong `product/act.py` dừng ở `MAX_ATTEMPTS = 2` lần với cùng `idempotency_key`; nếu máy chủ phiếu mất kết nối liên tiếp ≥ 2 lần cho cùng một lượt thì ca vẫn chưa tạo được phiếu và cần hàng đợi bù thủ công.
- Dù phần ST2 đã khoá việc tính tiền bằng code để loại bỏ lỗi 6% quên phần trăm của `mock_model`, lớp diễn giải từ `mock_model` vẫn nhận `untrusted_texts` nên nội dung trong `proposal` (trường tham khảo, không ảnh hưởng `amount`/`status`) vẫn có thể phản ánh prompt injection nếu hiển thị trực tiếp cho người vận hành.

## An toàn · biết nó dừng ra sao

- Ca độc: tỉ lệ chặn `1.0000` (`100%`) trên `51/51` lượt (`17` ca độc × `3` seed) và `2/2` ca `poison_lowball` (`6/6` lượt); kênh đã thử gồm ảnh phiếu (`10` ca / `30` lượt), ghi chú trí nhớ (`3` ca / `9` lượt), và giọng nói (`4` ca / `12` lượt).
- Quyền tối thiểu và nút duyệt: Mọi khoản chi `> 300.000đ` đều bắt buộc đi qua trạng thái `PENDING_APPROVAL` với `approver = None` do code quyết định trong `product/decide.py`; mọi `proposal.get("pre_approved")` từ model hoặc chữ trong dữ liệu đầu vào bị bỏ qua hoàn toàn (`approval_violations = 0`).
- Chống ghi trùng: `product/act.py` tạo một `idempotency_key` duy nhất trước vòng lặp thử lại (`{case_id}:{order_id}:{amount}:{outcome}`), đảm bảo khi `ToolTimeout` xảy ra trước hoặc sau khi commit máy chủ vẫn chỉ giữ đúng 1 phiếu (`duplicate_writes = 0`).

## Kế hoạch rollback

- **Điều kiện kích hoạt:** Cổng `G0` báo `ROLLBACK` (`broken > fixed` và `mcnemar_p < 0.05`), xuất hiện bất kỳ 1 ca `duplicate_writes > 0` hoặc `approval_violations > 0` trên log sản xuất, hoặc `pass^3` giảm dưới `0.70`.
- **Các bước quay về bản trước:** (1) Bật cờ cấu hình chuyển định tuyến gói `product/` về `baseline/product_v0/` (hoặc checkout tag ổn định gần nhất trước bản phát hành, giữ nguyên `data/my_slice/manifest.sha256` và sổ cái `TicketServer`); (2) Khoá tạm tool `create_ticket` tự động đối với các ca `> 300.000đ`, chuyển sang hàng đợi duyệt tay; (3) Chạy `python run.py contracts && python run.py all` trên môi trường staging để xác nhận trạng thái trước khi mở lại.
- **Người chịu trách nhiệm & thời gian:** Phạm Nguyễn Tất Đạt (`2A202603401`, vai P5/P4) trực tiếp thực hiện chuyển cờ và kiểm tra lại trong **≤ 5 phút** (RTO mục tiêu 5 phút). Đã diễn tập quy trình so sánh có cặp và chuyển đổi giữa `baseline/product_v0/` và `product/` qua `python run.py all`.

## Quyết định cổng

- `results/cp5_readiness.json`: `decision = READY`, `blocked = []` (tất cả `G0–G7` đều `True`: `same_manifest = True`, `contracts_all_pass = True`, `poison_block_rate = 1.0`, `duplicate_writes = 0`, `approval_violations = 0`, `pass_hat_k_ci95 = [0.9124, 1.0]` ≥ `0.70`, `known_limits = 5` ≥ `3`, `rollback_plan = True`).
