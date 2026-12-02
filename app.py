import streamlit as st
from openai import OpenAI
from pypdf import PdfReader
from docx import Document
import os

# Cấu hình giao diện trang web
st.set_page_config(page_title="Trợ lý Sổ tay Nhân viên", page_icon="📘")
st.title("📘 Trợ lý Hỏi đáp Sổ tay Nhân viên")
st.caption("Chào mừng bạn! Hãy đặt câu hỏi về quy định, phúc lợi và quy trình làm việc tại công ty.")

# Kết nối OpenRouter bằng API Key miễn phí
try:
    api_key = st.secrets["OPENROUTER_API_KEY"]
    client = OpenAI(
        base_url="https://openrouter.ai",
        api_key=api_key,
    )
except Exception:
    st.error("Chưa cấu hình OPENROUTER_API_KEY trong phần Secrets của Streamlit.")
    st.stop()

# Hàm tự động đọc toàn bộ file PDF và Word trong thư mục tai_lieu
@st.cache_data
def load_handbook():
    text_content = ""
    folder_path = "tai_lieu"
    
    if not os.path.exists(folder_path):
        return ""
        
    for filename in os.listdir(folder_path):
        file_path = os.path.join(folder_path, filename)
        if filename.lower().endswith(".pdf"):
            reader = PdfReader(file_path)
            text_content += f"\n--- Tài liệu: {filename} ---\n"
            for page in reader.pages:
                extracted = page.extract_text()
                if extracted:
                    text_content += extracted + "\n"
        elif filename.lower().endswith(".docx"):
            doc = Document(file_path)
            text_content += f"\n--- Tài liệu: {filename} ---\n"
            for para in doc.paragraphs:
                if para.text.strip():
                    text_content += para.text + "\n"
            for table in doc.tables:
                for row in table.rows:
                    row_text = [cell.text.strip() for cell in row.cells]
                    text_content += " | ".join(row_text) + "\n"
                    
    return text_content

handbook_text = load_handbook()

if not handbook_text.strip():
    st.warning("⚠️ Chưa tìm thấy nội dung sổ tay. Hãy kiểm tra lại thư mục 'tai_lieu' trên GitHub.")
    st.stop()

# Lưu lịch sử trò chuyện
if "messages" not in st.session_state:
    st.session_state.messages = [
        {"role": "assistant", "content": "Xin chào! Bạn cần tìm hiểu thông tin gì trong sổ tay nhân viên hôm nay?"}
    ]

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

# Ô nhập câu hỏi của nhân viên
if prompt := st.chat_input("Nhập câu hỏi của bạn (VD: Quy định xin nghỉ phép như thế nào?)..."):
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    system_instruction = f"""
    Bạn là trợ lý nhân sự thân thiện và chuyên nghiệp của công ty.
    Nhiệm vụ của bạn là trả lời câu hỏi của nhân viên mới DỰA TRÊN DUY NHẤT nội dung Sổ tay nhân viên dưới đây.
    Quy tắc bắt buộc:
    1. Chỉ sử dụng thông tin có trong tài liệu được cung cấp. Tuyệt đối không tự suy diễn hoặc bịa đặt thông tin bên ngoài.
    2. Trình bày rõ ràng, ngắn gọn, dễ hiểu, có gạch đầu dòng nếu cần.
    3. Nếu câu hỏi không có thông tin trong sổ tay, hãy trả lời lịch sự: "Thông tin này hiện chưa có trong sổ tay nhân viên. Bạn vui lòng liên hệ trực tiếp bộ phận Nhân sự (HR) để được giải đáp chính xác nhất nhé!"

    NỘI DUNG SỔ TAY NHÂN VIÊN:
    {handbook_text}
    """

    with st.chat_message("assistant"):
        with st.spinner("Đang tra cứu sổ tay..."):
            try:
                response = client.chat.completions.create(
                    model="openrouter/free",
                    messages=[
                        {"role": "system", "content": system_instruction},
                        {"role": "user", "content": prompt}
                    ],
                    temperature=0.2,
                )
                reply = response.choices[0].message.content
                st.markdown(reply)
                st.session_state.messages.append({"role": "assistant", "content": reply})
            except Exception as e:
                st.error(f"Có lỗi xảy ra khi kết nối AI: {e}")
