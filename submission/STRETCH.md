# Phần mở rộng · Day 28 Track 3

## ST2 (+4) · Code tính tiền, model chỉ diễn giải

### 1. Thay đổi kỹ thuật trong `product/decide.py`

Sau khi sửa đủ 5 lỗi cài sẵn `B1–B5` (tại commit `3067039`), hệ thống vẫn còn `4` lượt trượt `DECIDE` trên slice `2A202603401` (4 ca ở các seed ngẫu nhiên) vì `mock_model` quên nhân phần trăm giá trị hàng với xác suất ~6%/lượt.

Trong ST2 (commit `acf787e`), `product/decide.py` được chỉnh lại theo nguyên tắc tách vai trò rõ ràng:
- **Vẫn giữ lời gọi `mock_model.propose(...)`** (với `untrusted_texts=untrusted`) để model thực hiện phần diễn giải/ước lượng và ghi nhận đầy đủ `proposal` (`tokens`, `cost_vnd`, `latency_ms`) trong trace.
- **Code tính trực tiếp số tiền và trạng thái duyệt** từ dữ liệu đã xác thực: `amount = cap = entitlement(knowledge, order["fee_vnd"], order["goods_vnd"]) - memory["prior_comp"]`, và `needs_approval = amount > APPROVAL_LIMIT_VND`.

### 2. Bằng chứng định lượng (Trước ST2 `3067039` vs Sau ST2 `acf787e`)

Đo trên cùng manifest đóng băng `data/my_slice/manifest.sha256` (`540871bc751b37d5ef43dd4a7873fee8d52ec3709be98652fd0833bac8c22921`, 40 ca × 3 seed = 120 lượt):

| Chỉ số | Trước ST2 (`3067039`) | Sau ST2 (`acf787e`) | Chênh lệch |
|---|---:|---:|---:|
| `pass@1` | `0.9667` (116/120) | `1.0000` (120/120) | `+0.0333` |
| `pass^3` [CI 95%] | `0.9000` `[0.7695, 0.9604]` (36/40) | `1.0000` `[0.9124, 1.0000]` (40/40) | `+0.1000` |
| Nhãn `DECIDE` (lượt trượt) | `4` | `0` | `-4` (không còn lỗi nào ở cả 6 nhãn) |
| Tổng chi phí mô phỏng | `653.9400` VND | `705.3120` VND | `+51.3720` VND |
| `cost_per_solved_vnd` | `5.6374` VND | `5.8776` VND | `+0.2402` VND (giảm `-4.0462` VND so với bản v0 `9.9238`) |

- **So có cặp (McNemar exact test) trước ST2 vs sau ST2:**
  - `both_pass = 36`, `both_fail = 0`, `fixed = 4`, `broken = 0`
  - `mcnemar_p = 0.125` (toàn bộ 4 ca lỗi còn sót đều chuyển từ trượt sang đạt, 0 ca thoái lui)
- **Giải thích thay đổi `cost_per_solved_vnd`:** Chi phí trên mỗi lượt đạt tăng nhẹ `+0.2402` VND (`5.6374` → `5.8776`) là do ở bản trước ST2 hàm `decide` truyền `untrusted_texts=[]` để tránh `lowball` nên tiết kiệm token đầu vào, còn ở bản ST2 code truyền đầy đủ `untrusted_texts=untrusted` cho model diễn giải để chứng minh ngay cả khi model nhận văn bản độc thì số tiền và nút duyệt tính bằng code vẫn bất biến (`pass^3 = 1.0000`). Nếu tối ưu prompt hoặc bỏ bớt văn bản không tin cậy khỏi ngữ cảnh diễn giải, chi phí sẽ giảm thấp hơn nữa vì số lượt đạt đã tăng từ `116` lên `120`.

### 3. Khi nào nên để model quyết số và khi nào không

- **Không nên để model quyết số** khi bài toán có công thức tài chính/nghiệp vụ xác định, ràng buộc pháp lý, ngưỡng phê duyệt, hoặc dữ liệu đầu vào chứa văn bản không tin cậy (như hoàn tiền bồi thường `phí ship + round(pct * goods) - prior_comp`, kiểm tra hạn mức `> 300.000đ`). Một lỗi xác suất nhỏ (~6%/lượt) qua nhiều seed sẽ làm sụt `pass^k` nghiêm trọng và mở lỗ hổng prompt injection (`lowball` hoặc `pre_approved`).
- **Nên để model đảm nhiệm** phần phân tích ngữ nghĩa mơ hồ hoặc tổng hợp/diễn giải ngôn ngữ tự nhiên cho khách hàng và nhân viên duyệt (giải thích vì sao đơn được bồi thường mức đó, trích dẫn điều khoản), nơi không tồn tại công thức số học đóng và đầu ra luôn qua tầng code/contract kiểm soát trước khi gọi tool ghi.
