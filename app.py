import streamlit as st
from PIL import Image, ImageFilter, ImageOps
from rembg import new_session, remove
import io
import numpy as np

def filter_vintage(img):
    arr = np.array(img, dtype=np.float32)
    arr[:, :, 0] = np.clip(arr[:, :, 0] * 1.1 + 20, 0, 255)
    arr[:, :, 1] = np.clip(arr[:, :, 1] * 0.9 + 10, 0, 255)  
    arr[:, :, 2] = np.clip(arr[:, :, 2] * 0.75,      0, 255)  
    return Image.fromarray(arr.astype(np.uint8))

def filter_bw(img):
    return img.convert("L").convert("RGB")  

def filter_cinema(img):
    arr = np.array(img, dtype=np.float32)
    arr[:, :, 0] = np.clip(arr[:, :, 0] * 0.9,  0, 255)  
    arr[:, :, 2] = np.clip(arr[:, :, 2] * 1.15, 0, 255)  
    bar = int(arr.shape[0] * 0.08)                      
    arr[:bar, :, :] = 0
    arr[-bar:, :, :] = 0
    return Image.fromarray(arr.astype(np.uint8))

def filter_warm(img):
    arr = np.array(img, dtype=np.float32)
    arr[:, :, 0] = np.clip(arr[:, :, 0] + 40, 0, 255)  
    arr[:, :, 2] = np.clip(arr[:, :, 2] - 40, 0, 255)  
    return Image.fromarray(arr.astype(np.uint8))

def filter_sharp(img):
    return img.filter(ImageFilter.SHARPEN)  

FILTERS = {
    "بدون ":       None,
    "Vintage ":    filter_vintage,
    "أبيض وأسود ": filter_bw,
    "Cinema ":     filter_cinema,
    "دافئ ":       filter_warm,
    "حاد ":        filter_sharp,
}
# ──────────────────────────────

@st.cache_resource
def load_model():
    # بيتحمل مرة واحدة بس (أول مرة محتاج إنترنت لتنزيل الموديل)
    return new_session("u2net_human_seg")


def load_image(file_bytes):
    img = Image.open(io.BytesIO(file_bytes))
    img = ImageOps.exif_transpose(img)  # يظبط اتجاه صور الموبايل
    img.thumbnail((2000, 2000))         # يصغّر الصور الكبيرة جداً
    return img.convert("RGBA")


@st.cache_data(show_spinner=False, max_entries=10)
def remove_background(file_bytes):
    # الكاش بيخلي إزالة الخلفية تحصل مرة واحدة لكل صورة
    result = remove(load_image(file_bytes), session=load_model())
    box = result.getchannel("A").getbbox()  # نقص الفراغ الشفاف حوالين الشخص
    return result.crop(box) if box else result


st.title(" ضع نفسك في أي مكان!")

person_file = st.file_uploader("اختر صورة الشخص", type=["png", "jpg", "jpeg"])
bg_file = st.file_uploader("اختر صورة المكان (تركيا، باريس...)", type=["png", "jpg", "jpeg"])
 
if person_file and bg_file:
    person_img = load_image(person_file.getvalue())
    bg_img = load_image(bg_file.getvalue())

    st.subheader("الصور الأصلية")
    col1, col2 = st.columns(2)
    col1.image(person_img, caption="الشخص")
    col2.image(bg_img, caption="المكان")

    try:
        with st.spinner(" جاري إزالة الخلفية... (أول مرة بتاخد وقت أطول)"):
            person_no_bg = remove_background(person_file.getvalue())
    except Exception as e:
        st.error(f" حصل خطأ أثناء إزالة الخلفية: {e}")
    else:
        st.subheader(" ضبط الحجم والموضع")
        scale = st.slider("حجم الشخص", 10, 100, 50)
        pos_x = st.slider("الموضع أفقي", 0, 100, 50)
        pos_y = st.slider("الموضع عمودي", 0, 100, 70)
 
        bg_w, bg_h = bg_img.size
        new_h = max(1, int(bg_h * scale / 100))
        ratio = new_h / person_no_bg.size[1]
        new_w = max(1, int(person_no_bg.size[0] * ratio))
        person_resized = person_no_bg.resize((new_w, new_h), Image.LANCZOS)
 
        x = int((bg_w - new_w) * pos_x / 100)
        y = int((bg_h - new_h) * pos_y / 100)
 
        result = bg_img.copy()
        result.paste(person_resized, (x, y), person_resized)

        st.subheader(" اختر فلتراً")
        choice = st.radio("الفلتر", list(FILTERS.keys()), horizontal=True, label_visibility="collapsed")
        filtered = result.convert("RGB")
        if FILTERS[choice]:
            filtered = FILTERS[choice](filtered)
 
        st.subheader("الصورة الناتجة")
        st.image(filtered)
 
        buf = io.BytesIO()
        filtered.save(buf, format="PNG")
        buf.seek(0)
        st.download_button(" تحميل الصورة", buf, file_name="result.png", mime="image/png")
