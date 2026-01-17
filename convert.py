import streamlit as st
import zipfile
from bs4 import BeautifulSoup
import xml.etree.ElementTree as ET
import pdfplumber
import io

# --- 核心功能 1: EPUB 转 TXT ---
def epub_to_txt(uploaded_file):
    text_output = []
    try:
        with zipfile.ZipFile(uploaded_file, 'r') as z:
            # 找 OPF
            container_xml = z.read('META-INF/container.xml')
            root = ET.fromstring(container_xml)
            opf_path = root.find('.//{urn:oasis:names:tc:opendocument:xmlns:container}rootfile').attrib['full-path']
            
            opf_data = z.read(opf_path)
            opf_root = ET.fromstring(opf_data)
            ns = {'opf': 'http://www.idpf.org/2007/opf'}
            
            manifest = {item.attrib['id']: item.attrib['href'] for item in opf_root.findall('.//opf:manifest/opf:item', ns)}
            spine = [item.attrib['idref'] for item in opf_root.findall('.//opf:spine/opf:itemref', ns)]
            
            opf_dir = "/".join(opf_path.split("/")[:-1])
            
            for item_id in spine:
                file_href = manifest.get(item_id)
                if not file_href: continue
                
                full_path = f"{opf_dir}/{file_href}" if opf_dir else file_href
                
                try:
                    html_content = z.read(full_path)
                    soup = BeautifulSoup(html_content, 'html.parser')
                    text = soup.get_text(separator='\n')
                    text_output.append(text)
                except:
                    pass
    except Exception as e:
        return f"解析出错: {str(e)}"
    
    return "\n\n".join(text_output)

# --- 核心功能 2: PDF 转 TXT ---
def pdf_to_txt(uploaded_file):
    text_output = []
    try:
        with pdfplumber.open(uploaded_file) as pdf:
            for page in pdf.pages:
                text = page.extract_text()
                if text:
                    text_output.append(text)
    except Exception as e:
        return f"PDF解析出错: {str(e)}"
    
    return "\n\n".join(text_output)

# --- 网页界面 ---
st.set_page_config(page_title="格式转换神器", page_icon="📚")

st.title("📚 电子书转 TXT (AI 投喂专用)")
st.write("支持 **EPUB** 和 **PDF** 格式。上传文件，自动提取纯文字供 NotebookLM 使用。")

# 文件上传区
uploaded_file = st.file_uploader("请选择文件 (支持手机上传)", type=["epub", "pdf"])

if uploaded_file is not None:
    file_type = uploaded_file.name.split('.')[-1].lower()
    
    # 开始转换按钮
    if st.button("开始转换"):
        with st.spinner('正在玩命提取文字中...'):
            if file_type == 'epub':
                result_text = epub_to_txt(uploaded_file)
            elif file_type == 'pdf':
                result_text = pdf_to_txt(uploaded_file)
            else:
                result_text = "不支持的格式"

        # 转换完成
        st.success(f"转换成功！文件大小: {len(result_text)} 字")
        
        # 显示下载按钮
        st.download_button(
            label="⬇️ 下载 TXT 文件",
            data=result_text,
            file_name=f"{uploaded_file.name}_converted.txt",
            mime="text/plain"
        )
        
        # 预览前500字
        with st.expander("点击预览前 500 字内容"):
            st.text(result_text[:500] + "...")