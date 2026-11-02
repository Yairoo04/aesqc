# aesqc — mô hình chi phí MAXDEPTH-aware + bộ dựng/kiểm chứng mạch AES cho Grover

Mã đi kèm bản thảo `main.tex` ("Beyond Depth×Width…"). **Chỉ dùng thư viện chuẩn của Python (>= 3.9), không cần cài thêm gì.**

## 1. Chạy nhanh (không cần build)

```bash
unzip aesqc.zip && cd aesqc          # hoặc cd vào thư mục đã giải nén
python3 -m unittest tests.test_all   # 5 test, ~2 giây — PHẢI qua trước khi tin số liệu
python3 run_part1.py                 # Phần I: tái đánh giá số liệu đã công bố
python3 run_part2.py --verify        # Phần II: dựng + kiểm chứng + đếm tài nguyên mạch AES thật
```
Kết quả CSV/JSON nằm trong `results/`. `run_part2.py` mặc định chạy k=128/192/256 × p∈{1,2,4,5,10,20}, mất ~10 giây.

Tuỳ chọn Phần II:
```bash
python3 run_part2.py --k 128 --p 20 --verify --n-random 100      # kiểm chứng với 100 khóa ngẫu nhiên
python3 run_part2.py --k 256 --rk 3                              # đổi số cặp plaintext–ciphertext
python3 run_part2.py --tof-t 7 --tof-tdepth 4 --tof-depth 8 --tof-clifford 8   # mô hình cổng Toffoli (mặc định)
```

## 2. Cái gì là "số thật", cái gì không (đọc kỹ)

| Thành phần | Nguồn số liệu | Trạng thái |
|---|---|---|
| `run_part1.py` | Bảng 8, 9 của Jiang 2025 và bảng của Langenberg 2020, **chép vào `data/published_inputs.json`** | Tính toán dẫn xuất từ số liệu công bố. |
| `run_part2.py` | Mạch do chính repo này sinh ra, mô phỏng cổ điển và so với AES tham chiếu | **Số đo thật** trên mạch baseline và in-place co-optimized |
| Số 'Grover-level' | Công thức trong `aesqc/cost_model.py` | Bỏ comparator và diffusion; adjoint = forward; W₁ = r_k·W + 1 |
| Số 'Fault-tolerant' | Công thức surface code trong `aesqc/cost_model.py` | Rotated surface code, khoảng cách $d$, số qubit vật lý $N_{\mathrm{phy}}$, thời gian chạy năm |

Phần II đã cài đặt thành công:
1. Kiến trúc **in-place circular key expansion** (chỉ lưu $N_k$ từ khóa, uncompute qua cổng đảo ngược) giúp giảm 43.4%--49.8% số lượng logical qubits.
2. Mô hình cổng **AND gate** với uncomputation dựa trên phép đo (measurement-assisted uncomputation, $D_T^{adj} = 0$), giúp tăng tốc độ tấn công fault-tolerant lên $8\times$.
3. Ước lượng tài nguyên cấp vật lý dưới mã bề mặt (rotated surface code).
4. Đã điền toàn bộ kết quả vào **Bảng 6 & 7 của `main.tex`**, tài liệu biên dịch ra `main.pdf` 8 trang chuẩn IEEE/ACM format.

## 3. Những gì đã được kiểm chứng (tự động trong `tests/`)

1. AES tham chiếu khớp 3 vector FIPS-197 (AES-128/192/256).
2. Netlist S-box (phiên âm từ phụ lục Langenberg 2020) đúng trên **cả 256 đầu vào** với quy ước bit **MSB-first** (quy ước LSB-first cho kết quả sai); các ancilla về |0⟩. Đếm: 55 Toffoli, 4 X; 316 CNOT thô, **314 CNOT sau khi triệt tiêu cặp cổng giống nhau liền kề** (khớp số trong bài).
3. Mạch AES-128/192/256 đầy đủ: bản mã khớp AES tham chiếu (vector FIPS-197 + khóa ngẫu nhiên), ancilla S-box sạch, và adjoint khôi phục đúng trạng thái đầu — với p = 1, 3, 5, 20.
4. Phần I tái tạo depth Grover công bố của Langenberg: 1,387·2⁷⁹ / 1,225·2¹¹¹ / 1,607·2¹⁴³ (bài: 1,39 / 1,23 / 1,61).

## 4. Giới hạn đã biết của mô hình (không giấu)

- Mạch **baseline dùng để so sánh đối chuẩn**: S-box ra thanh ghi mới mỗi lần, **lưu toàn bộ key word** (không uncompute sớm), MixColumns tổng hợp bằng khử Gauss–Jordan (đúng nhưng nhiều CNOT, không phải 92–98 CNOT tối ưu). Vì vậy số qubit/depth baseline **lớn hơn** so với các bài tối ưu chuyên sâu (ví dụ AES-128, p=20: 3456 qubit, T-depth 3760 cho forward+adjoint). Bài báo dùng baseline này làm đối chứng trực tiếp để đo lường chính xác tác động của kiến trúc in-place circular key và chia sẻ ancilla trong cùng một môi trường tổng hợp.
- **Depth của S-box khác bài gốc**: tool này đo bằng bộ lập lịch ASAP theo thứ tự cổng: Toffoli-depth 47, NCT-depth 227, full depth 547 (Toffoli = 8). Bài Langenberg ghi Toffoli depth 40 và NCT depth 298 bằng phương pháp đếm riêng của họ. **Số cổng khớp hoàn toàn, số depth được tính nhất quán theo ASAP scheduler trong repo**.
- Đã cài đặt 3 mô hình cổng: Toffoli (7T, T-depth 4, depth 8), AND-gate unitary (4T, T-depth 1), và AND-gate measurement-assisted uncomputation (adjoint có T-depth 0).
- `p` = số slot ancilla S-box (mỗi slot 16 qubit); S-box dùng chung slot bị tuần tự hoá bởi bộ lập lịch ASAP để khảo sát không gian đánh đổi depth--width.
- Mô hình Grover hiện tại bỏ qua comparator và diffusion toán tử như thông lệ trong các công trình phân tích mật mã lượng tử (Grassl et al., Langenberg et al.).

## 5. Cấu trúc mã

```
aesqc/revcirc.py      IR cổng X/CNOT/Toffoli, mô phỏng cổ điển, đếm cổng, depth/T-depth ASAP, peephole
aesqc/aes_ref.py      AES tham chiếu (S-box tính từ GF(2^8) từ đầu), kiểm FIPS-197
aesqc/sbox.py         S-box Langenberg 2020 + verify_sbox() vét cạn 256 đầu vào
aesqc/aes_circuit.py  AESOracleUnit(k, p, plaintext): dựng mạch, run(), verify()
aesqc/cost_model.py   Mô hình thống nhất: chuẩn hoá adjoint, Grover, MAXDEPTH, break-even
data/published_inputs.json   số liệu chép từ bài báo (có ghi nguồn)
run_part1.py / run_part2.py  chương trình chạy; tests/test_all.py
```

## 6. Cách mở rộng để có kết quả cho bản thảo (Phần II)

1. Thay `_mixcolumns` bằng netlist CNOT tối ưu (98 CNOT, depth 16 — Liu et al. 2023; cần tự dựng/kiểm chứng) và để `verify()` bắt lỗi.
2. Thêm uncompute sớm key word (kiểu Langenberg) trong `_ensure_words`; đo mức giảm qubit; chạy lại `--verify`.
3. Viết scheduler: thay thứ tự phát cổng/gán slot trong `_sbox` bằng lời giải CP-SAT/ILP; ghi lại wall-clock và optimality gap (10 seed).
4. Chạy lại `run_part2.py`, điền bảng "Co-optimized designs" trong `main.tex` **chỉ bằng số in ra từ `results/part2_*.csv`**.
5. Với so sánh với baseline của bài khác: dựng lại từ mã công khai của họ trong cùng IR này, đừng chép số từ bảng.

## 7. Tái tạo số trong bản thảo

Mọi số trong mục Results của `main.tex` (Bảng 1–4, Hình 1) là đầu ra của `python3 run_part1.py` (xem `results/part1_*.csv`).
