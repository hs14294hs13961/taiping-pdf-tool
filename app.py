import streamlit as st
from PIL import Image, ImageDraw, ImageFont
import io
import os
import requests

# --- 頁面設定 ---
st.set_page_config(page_title="太平國小學習成果 PDF 合成器", layout="centered")
st.title("📄 新竹縣太平國小 學生學習成果合成工具")
st.markdown("---")

# --- 輔助函式：下載中文字型 (解決雲端無字型問題) ---
@st.cache_resource
def get_chinese_font():
    font_url = "https://github.com/googlefonts/noto-cjk/raw/main/Sans/OTF/TraditionalChinese/NotoSansCJKtc-Regular.otf"
    font_path = "NotoSansCJKtc-Regular.otf"
    
    if not os.path.exists(font_path):
        with st.spinner("正在下載中文字型檔 (初次執行需時較久)..."):
            try:
                response = requests.get(font_url)
                with open(font_path, "wb") as f:
                    f.write(response.content)
            except:
                st.error("字型下載失敗，標題可能無法顯示中文。")
                return None
    return font_path

# --- 輔助函式：製作封面圖片 ---
def create_cover_page(text, width=1200, height=1600):
    # 建立白色背景
    img = Image.new('RGB', (width, height), color=(255, 255, 255))
    draw = ImageDraw.Draw(img)
    
    font_path = get_chinese_font()
    font_size = 60
    
    # 載入字型
    if font_path:
        try:
            font = ImageFont.truetype(font_path, font_size)
        except:
            font = ImageFont.load_default()
    else:
        font = ImageFont.load_default()

    # 計算文字位置 (置中)
    # 使用 textbbox 來計算文字大小 (Pillow >= 9.2.0)
    left, top, right, bottom = draw.textbbox((0, 0), text, font=font)
    text_width = right - left
    text_height = bottom - top
    
    x = (width - text_width) / 2
    y = (height - text_height) / 3  # 放在垂直 1/3 處比較美觀
    
    # 繪製文字 (黑色)
    draw.text((x, y), text, font=font, fill=(0, 0, 0))
    
    return img

# --- 側邊欄：設定 ---
with st.sidebar:
    st.header("⚙️ 輸出設定")
    compression_level = st.slider("壓縮強度", 30, 95, 60, help="數值越低檔案越小")
    max_width = st.number_input("圖片最大寬度", value=1200)

# --- 主畫面 ---

# 1. 輸入科目
subject = st.text_input("請輸入科目：", placeholder="例如：國語")

# 2. 上傳圖片
uploaded_files = st.file_uploader("上傳圖片 (支援多選)", type=["png", "jpg", "jpeg"], accept_multiple_files=True)

# 3. 圖片排序區
final_order_files = []
if uploaded_files:
    st.info("💡 提示：請在下方選單中，依照您想要的順序「重新選取」圖片。")
    
    # 建立檔名對應字典
    file_map = {f.name: f for f in uploaded_files}
    file_names = list(file_map.keys())
    
    # 使用 multiselect 讓使用者決定順序
    selected_names = st.multiselect(
        "請調整圖片順序 (拖曳標籤或依序點選)：",
        options=file_names,
        default=file_names # 預設維持上傳順序
    )
    
    # 根據使用者選擇的順序建立最終清單
    final_order_files = [file_map[name] for name in selected_names]

# --- 合成邏輯 ---
if st.button("開始合成 PDF") and subject and final_order_files:
    with st.spinner('正在繪製封面並壓縮圖片...'):
        try:
            image_list = []
            
            # A. 製作封面
            title_text = f"新竹縣太平國小{subject}學生學習成果"
            cover_img = create_cover_page(title_text, width=max_width)
            image_list.append(cover_img)
            
            # B. 處理使用者圖片
            for file in final_order_files:
                img = Image.open(file)
                if img.mode in ("RGBA", "P"):
                    img = img.convert("RGB")
                
                # 壓縮尺寸
                if img.width > max_width:
                    ratio = max_width / float(img.width)
                    new_height = int(float(img.height) * ratio)
                    img = img.resize((max_width, new_height), Image.Resampling.LANCZOS)
                
                image_list.append(img)
            
            # C. 儲存為 PDF
            pdf_buffer = io.BytesIO()
            image_list[0].save(
                pdf_buffer, "PDF", 
                resolution=100.0, 
                save_all=True, 
                append_images=image_list[1:], 
                optimize=True, 
                quality=compression_level
            )
            
            pdf_buffer.seek(0)
            file_name = f"{title_text}.pdf"
            
            st.success("✅ 合成完成！")
            st.download_button("📥 下載 PDF", data=pdf_buffer, file_name=file_name, mime="application/pdf")
            
        except Exception as e:
            st.error(f"發生錯誤：{e}")
elif not subject:
    st.warning("⚠️ 請記得輸入科目名稱")
elif not final_order_files and uploaded_files:
    st.warning("⚠️ 請確認排序選單中至少有一張圖片")