# Kịch bản Thuyết trình Đồ án: mod_classengage
**Người trình bày:** 2 (P1, P2)
**Tông giọng:** Tự nhiên, sinh viên năm cuối, chuyên nghiệp nhưng không quá cứng nhắc.
**Thời lượng:** ~12-14 phút.

---

### **Slide 1: Tiêu đề (Title)**
**Hình ảnh:** Tên đề tài "mod_classengage", Tên nhóm, Logo trường.

**P1:** Xin chào hội đồng và các bạn. Nhóm mình là [Tên nhóm], hôm nay tụi mình rất vui được trình bày về đồ án tốt nghiệp: **mod_classengage**. Đây là một hệ thống tương tác lớp học tích hợp AI, được xây dựng chuyên biệt cho nền tảng Moodle. Mình là [Tên 1]...

**P2:** ...và mình là [Tên 2]. Sau đây tụi mình xin phép bắt đầu.

---

### **Slide 2: Vấn đề (Problem Statement)**
**Hình ảnh:** Lớp học nhàm chán, sinh viên dùng điện thoại. Text: "Thụ động", "Thiếu phản hồi tức thì".

**P1:** Ý tưởng của dự án bắt nguồn từ một thực tế: các buổi giảng truyền thống thường khá thụ động. Sinh viên ngồi nghe slide mà ít có sự tương tác, và giảng viên thì rất khó biết được cả lớp có đang hiểu bài hay không cho đến khi... bài kiểm tra giữa kỳ diễn ra.

**P1:** Các công cụ như Kahoot hay Quizizz rất hay, nhưng chúng là nền tảng bên ngoài. Việc chuyển đổi qua lại làm gián đoạn bài giảng, và điểm số không được đồng bộ tự động về Moodle.

---

### **Slide 3: Giải pháp (Solution Overview)**
**Hình ảnh:** Logo mod_classengage, từ khóa: "Native Moodle Plugin", "AI-Powered", "Real-time".

**P1:** Giải pháp của tụi mình, **mod_classengage**, giải quyết vấn đề này. Đây là một "native plugin" của Moodle, giúp biến các bài giảng slide tĩnh thành các buổi quiz tương tác thời gian thực.

**P1:** Giảng viên có thể upload slide, hệ thống dùng AI để tự sinh câu hỏi, và sinh viên tham gia ngay trên laptop hoặc thiết bị clicker vật lý - tất cả đều nằm gọn trong Moodle.

---

### **Slide 4: Kiến trúc Hệ thống (System Architecture)**
**Hình ảnh:** Sơ đồ 5 lớp (Content, Session, Real-time Engagement, Analytics, Data).

**P2:** Về mặt kỹ thuật, hệ thống được chia thành 5 lớp riêng biệt để đảm bảo khả năng mở rộng.

**P2:** Đầu tiên là **Content Management Layer** xử lý file upload. Tiếp theo là **Session Management Layer** điều phối trạng thái. **Real-time Engagement Layer** xử lý tương tác thời gian thực. Dữ liệu đi qua **Analytics Layer**, và cuối cùng lưu trữ tại **Data Layer**.

---

### **Slide 5: Quản lý Nội dung (Content Management)**
**Hình ảnh:** Giao diện upload slide `slides.php`, xử lý file, lưu trữ Moodle File API.

**P2:** Mọi thứ bắt đầu từ nội dung. Tụi mình xây dựng tính năng upload slide hỗ trợ kéo thả file PDF hoặc PowerPoint thông qua `slides.php`.

**P2:** Bên dưới, class `slide_processor` sẽ validate file và trích xuất nội dung văn bản. Việc trích xuất này là bước đệm quan trọng cho tính năng tiếp theo...

---

### **Slide 6: Sinh câu hỏi bằng AI (AI Question Generation)**
**Hình ảnh:** Sơ đồ: Slide Text -> NLP Service -> JSON -> Ngân hàng câu hỏi.

**P2:** ...đó là tự động sinh câu hỏi bằng AI. Thay vì giảng viên phải nhập tay từng câu hỏi, hệ thống sẽ làm thay việc đó.

**P2:** Tụi mình tích hợp NLP service bên ngoài. Văn bản từ slide được gửi đi phân tích, service trả về JSON các câu hỏi trắc nghiệm, và hệ thống tự động lưu chúng ở trạng thái "pending" để giảng viên duyệt và sử dụng.

---

### **Slide 7: Hệ thống Quiz Thời gian thực (Live Quiz System)**
**Hình ảnh:** Vòng đời Session: Ready -> Active -> Completed. Luồng AJAX Polling.

**P1:** Khi nội dung đã sẵn sàng, chúng ta đến với tính năng cốt lõi: Live Quiz.

**P1:** Class `session_manager` đóng vai trò "nhạc trưởng". Tụi mình sử dụng kỹ thuật **AJAX polling** để đảm bảo câu hỏi hiện ra đồng bộ trên màn hình của tất cả sinh viên, giúp thu thập câu trả lời tức thì.

---

### **Slide 8: Đa phương thức tham gia (Dual Participation Modes)**
**Hình ảnh:** Giao diện Web vs Thiết bị Clicker + Hub.

**P1:** Một điểm đặc biệt là tính bao quát (inclusivity). Tụi mình hỗ trợ **Dual Participation Modes**.

**P1:** Phần lớn sinh viên dùng giao diện Web. Tuy nhiên, với môi trường internet kém, hệ thống hỗ trợ **Thiết bị Clicker vật lý**. Các thiết bị này gửi tín hiệu về Hub, và Hub sẽ gửi response về hệ thống qua **Web Services REST API** của Moodle.

---

### **Slide 9: Bảng điều khiển Giảng viên - Kiểm soát Session (Session Control)**
**Hình ảnh:** Giao diện Start/Pause session, cấu hình thời gian.

**P1:** Với giảng viên, tụi mình có Control Panel chuyên biệt. Phần đầu tiên là **Kiểm soát Session**.

**P1:** Giảng viên có thể cấu hình thời gian cho từng câu. Khi bắt đầu, họ toàn quyền Start, Pause, hoặc kết thúc quiz, thậm chí gia hạn thời gian ngay lúc đang chạy nếu lớp cần thảo luận thêm.

---

### **Slide 10: Bảng điều khiển Giảng viên - Theo dõi Thời gian thực (Real-Time Monitoring)**
**Hình ảnh:** Màn hình đếm số lượng trả lời, danh sách sinh viên active.

**P1:** Phần thứ hai là **Theo dõi Thời gian thực**.

**P1:** Giảng viên nhìn thấy số lượng câu trả lời nhảy số liên tục. Chế độ "god mode" này giúp họ nắm bắt tình hình lớp học chỉ trong nháy mắt để quyết định khi nào nên chốt câu trả lời.

---

### **Slide 11: Phân tích & Báo cáo - Tổng quan (Dashboard Overview)**
**Hình ảnh:** Tổng quan các chỉ số Engagement, Comprehension, Performance.

**P2:** Sau buổi học, **Analytics Dashboard** sẽ phát huy tác dụng.

**P2:** Hệ thống chia dữ liệu thành 3 nhóm chính: **Chỉ số Tương tác** (tỷ lệ tham gia), **Chỉ số Đọc hiểu** (độ chính xác), và **Chỉ số Hiệu suất** (điểm số theo thời gian).

---

### **Slide 12: Phân tích & Báo cáo - Hiệu suất Câu hỏi (Question Performance)**
**Hình ảnh:** Biểu đồ chi tiết độ khó câu hỏi, heatmap.

**P2:** Đi sâu hơn là màn hình **Hiệu suất Câu hỏi**.

**P2:** Giảng viên có thể thấy ngay câu hỏi nào "khoai" nhất, câu nào cả lớp đều sai. Biểu đồ heatmap giúp nhận diện các lỗ hổng kiến thức để giảng viên kịp thời ôn tập lại.

---

### **Slide 13: Thiết kế Cơ sở dữ liệu (Database Design)**
**Hình ảnh:** Sơ đồ ERD 7 bảng quan hệ với nhau.

**P2:** Về backend, tụi mình thiết kế schema chuẩn hóa với **7 bảng chính**.

**P2:** Các bảng như `classengage_sessions`, `questions`, `responses` được liên kết chặt chẽ. Tụi mình đã tối ưu hóa và đánh index để chịu được tải ghi (write load) lớn trong quá trình quiz diễn ra.

---

### **Slide 14: Tích hợp Moodle (Moodle Integration)**
**Hình ảnh:** Các API Moodle: Database, Files, Events, Gradebook, Web Services, Cache.

**P2:** Là native plugin, việc tích hợp sâu với Core API là bắt buộc.

**P2:** Tụi mình dùng **Gradebook API** để đồng bộ điểm, **Event System** để ghi log tuân thủ GDPR, và đặc biệt là **Moodle Cache API** với TTL 2 giây để giảm tải cho database khi hàng trăm sinh viên cùng poll dữ liệu.

---

### **Slide 15: Kỹ thuật Thực hiện (Technical Implementation)**
**Hình ảnh:** Các thành phần Backend chính: Session Manager, Analytics Engine, Slide Processor...

**P1:** Về mặt cài đặt kỹ thuật (implementation), backend xoay quanh các class chính.

**P1:** `session_manager.php` điều phối vòng đời quiz. `slide_processor.php` lo phần NLP. `analytics_engine.php` tính toán thống kê, và `external.php` cung cấp API cho thiết bị clicker.

---

### **Slide 16: Demo / Luồng hoạt động (Workflow)**
**Hình ảnh:** Sơ đồ User Journey: Tạo nội dung -> Setup -> Tham gia -> Phân tích.

**P1:** *(Thuyết minh demo)* Đây là toàn bộ hành trình người dùng.
**P1:** Bắt đầu từ **Tạo nội dung** (upload slide), đến **Thiết lập Session**, qua giai đoạn **Tham gia trả lời** thời gian thực, và kết thúc bằng việc xem **Phân tích**. Một vòng khép kín.

---

### **Slide 17: Kết luận & Hướng phát triển (Conclusion)**
**Hình ảnh:** Tóm tắt và Bullet points hướng phát triển (Mobile App, Predictive Analytics).

**P2:** Tóm lại, **mod_classengage** đã biến các bài giảng slide tĩnh thành trải nghiệm tương tác thú vị.

**P2:** Sắp tới, tụi mình dự định hỗ trợ **Câu hỏi tự luận**, tích hợp sâu hơn vào **Moodle Mobile App**, và dùng **Predictive Analytics** để dự đoán sớm sinh viên có nguy cơ rớt môn.

**P1 & P2:** Cảm ơn thầy cô và các bạn đã lắng nghe. Tụi mình rất mong nhận được câu hỏi ạ.
