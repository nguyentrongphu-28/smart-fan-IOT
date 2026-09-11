# Smart Fan IoT — Hướng dẫn deploy

## Cấu trúc thư mục

```
smart-fan-IOT-main/
├── backend/         ← FastAPI backend (Python)
└── frontend/        ← Dashboard web (HTML/CSS/JS)
    ├── index.html
    ├── style.css
    └── app.js
```

---

## 1. Chạy Backend

```bash
cd backend
source venv/bin/activate     # hoặc: venv\Scripts\activate (Windows)
uvicorn api:app --host 0.0.0.0 --port 8000 --reload
```

Backend sẽ chạy tại: `http://localhost:8000`

---

## 2. Serve Frontend (local)

Mở file `frontend/index.html` bằng trình duyệt, **hoặc** dùng một static server:

```bash
cd frontend
npx -y serve .
# hoặc dùng Python:
python3 -m http.server 3000
```

Frontend truy cập backend tại `http://localhost:8000` theo mặc định.

---

## 3. Public hóa với Cloudflare Tunnel

### 3a. Cài đặt `cloudflared`

```bash
# Ubuntu / Debian
wget https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-amd64.deb
sudo dpkg -i cloudflared-linux-amd64.deb
```

### 3b. Tạo tunnel tạm thời (không cần tài khoản)

```bash
# Tunnel cho Backend API
cloudflared tunnel --url http://localhost:8000
```

Cloudflare sẽ in ra một URL dạng:
```
https://xxxx-xxxx-xxxx.trycloudflare.com
```

### 3c. Cập nhật URL trong frontend

Mở file `frontend/app.js`, tìm dòng:

```js
const BASE_URL = window.location.hostname === "localhost"
  ? "http://localhost:8000"
  : `${window.location.protocol}//${window.location.hostname}`;
```

Nếu bạn serve frontend từ một host khác, đổi thành:

```js
const BASE_URL = "https://xxxx-xxxx-xxxx.trycloudflare.com";
```

### 3d. Tunnel cố định (cần tài khoản Cloudflare miễn phí)

```bash
# Đăng nhập
cloudflared tunnel login

# Tạo tunnel
cloudflared tunnel create smart-fan

# Config file: ~/.cloudflared/config.yml
# ingress:
#   - hostname: smartfan.yourdomain.com
#     service: http://localhost:8000
#   - service: http_status:404

# Chạy
cloudflared tunnel run smart-fan
```

---

## 4. API Endpoints

| Method | Path                       | Mô tả                              |
|--------|----------------------------|------------------------------------|
| GET    | `/`                        | Health check                       |
| GET    | `/sensor/latest`           | Dữ liệu cảm biến mới nhất          |
| GET    | `/sensor/history?limit=50` | Lịch sử (mặc định 100, tối đa 1000)|
| POST   | `/fan/speed`               | Đặt tốc độ quạt (`{"speed": 70}`)  |
| POST   | `/fan/auto`                | Bật chế độ AUTO (AI điều khiển)    |
| GET    | `/status`                  | Trạng thái đầy đủ của hệ thống     |

---

## 5. Tính năng Dashboard

- **Thẻ KPI**: Nhiệt độ · Độ ẩm · Tốc độ quạt · Thời gian cập nhật
- **Đồng hồ tốc độ** (gauge bán nguyệt) thời gian thực
- **Biểu đồ lịch sử**: Nhiệt độ · Độ ẩm · Tốc độ quạt (Chart.js)
- **Bảng dữ liệu** đầy đủ timestamp, nhiệt độ, độ ẩm, tốc độ gió
- **Chế độ AUTO/MANUAL** với slider điều chỉnh trực tiếp
- **Điều khiển bằng giọng nói** tiếng Việt (Web Speech API) — xem mục 6
- **Responsive** hoàn toàn (`@media`) — hoạt động trên laptop và mobile
- Tự động làm mới mỗi **5 giây**

---

## 6. Điều khiển bằng giọng nói (Voice Control)

> **Yêu cầu:** Trình duyệt Chromium / Chrome + kết nối Internet (Google Speech API).  
> Firefox chưa hỗ trợ Web Speech API.

### Cách dùng

1. Chuyển sang chế độ **MANUAL** (hoặc nhấn thẳng vào mic — tự động chuyển).
2. Nhấn nút **🎤 mic** màu xanh trong phần điều khiển.
3. Nói lệnh bằng tiếng Việt → slider & gauge cập nhật ngay, lệnh gửi lên backend.
4. Nhấn mic lần 2 khi đang nghe để **dừng** sớm.

### Bảng lệnh hỗ trợ

#### Tốc độ quạt (chế độ MANUAL)

| Câu nói | Tốc độ |
|---------|--------|
| `"tắt"` · `"dừng"` · `"tắt quạt"` | 0 % |
| `"thấp"` · `"chậm"` · `"nhỏ"` · `"yếu"` | 25 % |
| `"vừa"` · `"trung bình"` · `"bình thường"` | 50 % |
| `"cao"` · `"nhanh"` · `"mạnh"` | 75 % |
| `"cao nhất"` · `"tối đa"` · `"full"` · `"hết cỡ"` | 100 % |
| `"ba mươi"` · `"năm mươi lăm"` · `"bảy mươi"` | 30 · 55 · 70 % |
| `"một trăm"` | 100 % |
| `"70%"` · `"85 phần trăm"` · `"42"` | giá trị trực tiếp |

#### Chuyển chế độ

| Câu nói | Hành động |
|---------|-----------|
| `"auto"` · `"tự động"` · `"bật auto"` | Bật AUTO (AI điều khiển) |
| `"chế độ tự động"` · `"bật tự động"` | Bật AUTO |
| `"chuyển auto"` · `"chế độ AI"` · `"bật AI"` | Bật AUTO |
| `"thủ công"` · `"manual"` | Bật MANUAL |

### Phản hồi trạng thái

| Màu status | Ý nghĩa |
|-----------|---------|
| 🔵 Xanh cyan | Đang chờ / sẵn sàng |
| 🟠 Cam | 🎤 Đang nghe… |
| 🟢 Xanh lá | ✅ Lệnh thực hiện thành công |
| 🔴 Đỏ | ❌ Lỗi (mic bị từ chối, không nghe thấy, v.v.) |
