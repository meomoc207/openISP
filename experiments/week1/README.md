# Tuần 1: đo openISP và các lỗi đã sửa

Thư mục này do Claude viết (18/12/2026) cho task "ISP for hard weather condition". Mọi script ở đây là mã tự viết, không thuộc openISP gốc.

## Các lỗi đã sửa

Năm chỗ sửa trên upstream `231add9`, mỗi chỗ một lỗi (đánh dấu `# FIX:` trong code):

| Chỗ sửa | Lỗi | Hậu quả khi chưa sửa |
| --- | --- | --- |
| CCM | `astype(np.uint8)` trên dữ liệu 10 bit | Giá trị > 255 và < 0 bị quay vòng |
| Pipeline | CSC đọc ảnh CCM thay vì ảnh GC | Ảnh ra không có gamma |
| FCS | `uint8 * gain` tràn số, offset 128 bị nhân theo | Mọi giá trị U, V = 128, ảnh ra xám |
| Config | Khoá AWB không bao giờ khớp, `fcs_edge_max` đọc nhầm | Sửa `config.csv` không có tác dụng với AWB |
| EE, BNF | NumPy 2 báo `OverflowError`; BNF in từng điểm ảnh | Không chạy được với NumPy 2; rất chậm |

`config.csv` giữ nguyên `fcs_gain = 32`, tức sắc độ ở vùng phẳng bị nhân 32/256. Đây là tham số cần chỉnh, không phải lỗi; `--fcs-gain 256` để so sánh.

## Tái lập trên Windows (PowerShell)

```powershell
# tu thu muc goc cua repo
py -3.12 -m venv .venv; .\.venv\Scripts\Activate.ps1
pip install -r experiments\week1\requirements.txt
cd experiments\week1; .\run_week1.ps1          # them -Cr2 <file> va -Upstream <ban goc 231add9> neu muon so sanh
```

Mỗi ảnh 1080p mất khoảng 6–7 phút (khối BNF chiếm 77%); lần chạy mặc định có 2 ảnh, khoảng 15 phút.

## Tái lập trên Linux/macOS

```bash
python3.12 -m venv env && . env/bin/activate && pip install -r requirements.txt
git clone https://github.com/cruxopen-labs/openISP upstream && git -C upstream checkout 231add9
# CR2 mẫu: https://github.com/letmaik/rawpy/tree/728a5aaee1e01a6e65cbc14885fc0e9d4fc47986/test
UPSTREAM=$PWD/upstream CR2=/duong/dan/RAW_CANON_5DMARK2_PREPROD.CR2 ./run_week1.sh
```

Kết quả (JSON, PNG) ghi vào `results/`. Hình vẽ bằng `plot_results.py` từ chính các file JSON đó.

## Script

- `openisp_runner.py`: gọi lần lượt các lớp trong `model/` theo thứ tự của `isp_pipeline.py`, tắt NLM, đo thời gian từng khối, ghi JSON. Đọc được `.RAW` của openISP và ARW/NEF/CR2/DNG qua rawpy (`load_camera_raw`).
- `compare_ref.py`: PSNR so với ảnh LibRaw (`rawpy.postprocess`) cùng vùng cắt.
- `plot_results.py`: biểu đồ thời gian và lưới ảnh so sánh.
