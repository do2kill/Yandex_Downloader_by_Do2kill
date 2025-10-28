import streamlit as st
import requests
import os
from datetime import datetime
from urllib.parse import urlencode
import base64

# Page Configuration
st.set_page_config(
    page_title="Yandex Disk Downloader By Do2kill",
    page_icon="📥",
    layout="centered"
)

# Custom CSS
st.markdown("""
    <style>
    .main {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
    }
    .stButton>button {
        width: 100%;
        background-color: #4f46e5;
        color: white;
        font-weight: bold;
        padding: 0.75rem;
        border-radius: 0.5rem;
        border: none;
        font-size: 1.1rem;
    }
    .stButton>button:hover {
        background-color: #4338ca;
    }
    .success-box {
        padding: 1rem;
        background-color: #d1fae5;
        border-left: 4px solid #10b981;
        border-radius: 0.5rem;
        margin: 1rem 0;
    }
    .error-box {
        padding: 1rem;
        background-color: #fee2e2;
        border-left: 4px solid #ef4444;
        border-radius: 0.5rem;
        margin: 1rem 0;
    }
    .info-box {
        padding: 1rem;
        background-color: #dbeafe;
        border-left: 4px solid #3b82f6;
        border-radius: 0.5rem;
        margin: 1rem 0;
    }
    </style>
""", unsafe_allow_html=True)

# Initialize session state
if 'download_history' not in st.session_state:
    st.session_state.download_history = []

def get_download_url(public_key):
    """Get direct download URL from Yandex API"""
    base_url = "https://cloud-api.yandex.net/v1/disk/public/resources/download?"
    params = {"public_key": public_key}
    
    try:
        response = requests.get(base_url + urlencode(params), timeout=10)
        response.raise_for_status()
        download_url = response.json().get("href")
        return download_url
    except Exception as e:
        raise Exception(f"Failed to get download URL: {str(e)}")

def get_file_info(public_key):
    """Get file information from Yandex API"""
    base_url = "https://cloud-api.yandex.net/v1/disk/public/resources?"
    params = {"public_key": public_key}
    
    try:
        response = requests.get(base_url + urlencode(params), timeout=10)
        response.raise_for_status()
        data = response.json()
        return {
            'name': data.get('name', 'unknown'),
            'size': data.get('size', 0)
        }
    except:
        return {'name': 'unknown', 'size': 0}

def format_size(size_bytes):
    """Convert bytes to human readable format"""
    for unit in ['B', 'KB', 'MB', 'GB']:
        if size_bytes < 1024.0:
            return f"{size_bytes:.2f} {unit}"
        size_bytes /= 1024.0
    return f"{size_bytes:.2f} TB"

def download_file(url):
    """Download file from Yandex Disk"""
    try:
        # Validate URL
        if not url or not ("disk.yandex" in url or "yadi.sk" in url):
            return None, "Please enter a valid Yandex Disk URL (disk.yandex.com or yadi.sk)"
        
        # Get file info first
        with st.spinner("📋 Getting file information..."):
            file_info = get_file_info(url)
            file_size = file_info.get('size', 0)
            
            if file_size > 0:
                st.info(f"**File Size:** {format_size(file_size)}")
        
        # Get download URL
        with st.spinner("🔗 Getting download link..."):
            download_url = get_download_url(url)
            
        if not download_url:
            return None, "Could not get download URL from Yandex"
        
        # Download the file
        with st.spinner("⬇️ Downloading file... Please wait"):
            response = requests.get(download_url, stream=True, timeout=30)
            response.raise_for_status()
            
            # Get filename
            filename = file_info.get('name', 'yandex_file')
            if "Content-Disposition" in response.headers:
                content_disposition = response.headers["Content-Disposition"]
                if "filename=" in content_disposition:
                    filename = content_disposition.split("filename=")[1].strip('"')
            
            # Read file content
            file_content = b""
            total_size = int(response.headers.get('content-length', 0))
            
            if total_size > 0:
                progress_bar = st.progress(0)
                downloaded = 0
                
                for chunk in response.iter_content(chunk_size=8192):
                    if chunk:
                        file_content += chunk
                        downloaded += len(chunk)
                        progress = int((downloaded / total_size) * 100)
                        progress_bar.progress(progress)
                
                progress_bar.empty()
            else:
                file_content = response.content
            
            # Add to history
            st.session_state.download_history.append({
                "filename": filename,
                "size": format_size(len(file_content)),
                "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "url": url[:50] + "..." if len(url) > 50 else url
            })
            
            return file_content, filename
            
    except requests.Timeout:
        return None, "Download timeout. The file might be too large or connection is slow."
    except Exception as e:
        return None, f"Error: {str(e)}"

# Header
st.markdown("""
    <div style='text-align: center; padding: 2rem 0; background: white; border-radius: 1rem; margin-bottom: 2rem;'>
        <h1 style='color: #4f46e5; margin: 0;'>📥 Yandex Disk Downloader</h1>
        <p style='color: #6b7280; margin-top: 0.5rem;'>Download files from Yandex Disk easily</p>
    </div>
""", unsafe_allow_html=True)

# Main container
with st.container():
    st.markdown("### 🔗 Enter Yandex Disk URL")
    
    # URL Input
    url = st.text_input(
        "Paste your Yandex Disk link here",
        placeholder="https://disk.yandex.com/d/xxxxx or https://yadi.sk/xxxxx",
        help="Paste the public share link from Yandex Disk"
    )
    
    # Download button
    if st.button("⬇️ Download File", type="primary"):
        if not url:
            st.error("⚠️ Please enter a Yandex Disk URL")
        else:
            file_content, result = download_file(url)
            
            if file_content:
                st.success(f"✅ Downloaded: **{result}**")
                
            