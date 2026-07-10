import streamlit as st
import os
import sys
import tempfile
import pandas as pd
from PIL import Image
import glob

sys.path.insert(0, os.path.dirname(__file__))
from src.readers import read_document, _clean_file_name
from src.extractor import extract
from src.normalizer import normalize_record
from src.validator import validate_record
import config

st.set_page_config(page_title="Rental Agreement Extractor", page_icon="📄", layout="wide")

# Load ground truth data
@st.cache_data
def load_ground_truth():
    df_test = pd.read_csv("data/test.csv")
    df_train = pd.read_csv("data/train.csv")
    df_all = pd.concat([df_test, df_train]).set_index("File Name")
    return df_all

df_gt = load_ground_truth()

# Get available demo files
demo_files = sorted(glob.glob("data/test/*") + glob.glob("data/train/*"))

st.title("📄 Rental Agreement Metadata Extractor")
st.markdown("Extract key metadata from rental agreements instantly. Compare AI predictions against ground truth for demo files.")

# Sidebar configuration
with st.sidebar:
    st.header("⚙️ Settings")
    
    input_method = st.radio("Input Method", ["Select Demo Document", "Upload New Document"])
    
    st.markdown("---")
    st.markdown("Choose whether to call the live AI model (requires Anthropic API key) or use the offline cached data.")
    
    mode = st.radio("Extraction Mode", ["Offline (Cached Demo)", "Live API (Anthropic)"])
    force_offline = (mode == "Offline (Cached Demo)")
    
    if not force_offline:
        api_key = st.text_input("Anthropic API Key", type="password", placeholder="sk-ant-...")
        if api_key:
            os.environ["ANTHROPIC_API_KEY"] = api_key
        else:
            st.warning("Please enter your API key to use live extraction.")

selected_file_path = None
uploaded_file_obj = None

if input_method == "Select Demo Document":
    st.markdown("### 1. Select a Demo Document")
    selected_file_path = st.selectbox("Choose a document from the dataset:", [""] + demo_files)
else:
    st.markdown("### 1. Upload Document")
    uploaded_file_obj = st.file_uploader("Drag and drop your rental agreement here", type=['png', 'jpg', 'jpeg', 'docx'])

if selected_file_path or uploaded_file_obj:
    
    # Prepare the file path for reading
    if uploaded_file_obj:
        ext = os.path.splitext(uploaded_file_obj.name)[1].lower()
        with tempfile.NamedTemporaryFile(suffix=ext, delete=False) as tmp:
            tmp.write(uploaded_file_obj.getvalue())
            tmp_path = tmp.name
        original_filename = uploaded_file_obj.name
    else:
        tmp_path = selected_file_path
        original_filename = os.path.basename(selected_file_path)
        ext = os.path.splitext(tmp_path)[1].lower()
    
    # Show layout: left for preview, right for extracted data
    col1, col2 = st.columns([1.2, 1])
    
    with col1:
        st.subheader("Document Preview & Review")
        
    with col2:
        st.subheader("Extracted Metadata")
        
        with st.spinner("Extracting metadata..."):
            try:
                document = read_document(tmp_path)
                # Restore the original filename so offline cache lookups succeed
                document.file_name = _clean_file_name(original_filename)
                
                # Check for ground truth
                has_gt = document.file_name in df_gt.index
                gt_record = df_gt.loc[document.file_name] if has_gt else None
                
                raw = extract(document, model=config.MODEL_NAME, force_offline=force_offline)
                mode_used = raw.pop("_mode", "unknown")
                record = normalize_record(raw)
                warnings = validate_record(record)
                
                st.success(f"Extraction complete! (Mode: `{mode_used}`)")
                
                def render_metric(label, pred_val, gt_col=None):
                    pred_str = str(pred_val) if pred_val else "N/A"
                    if has_gt and gt_col:
                        gt_val = gt_record[gt_col]
                        gt_str = str(gt_val) if pd.notna(gt_val) else "N/A"
                        # Show Ground truth as delta
                        st.metric(label, pred_str, delta=f"Ground Truth: {gt_str}", delta_color="off")
                    else:
                        st.metric(label, pred_str)

                # Display in a nice grid
                st.markdown("#### Core Details")
                m1, m2 = st.columns(2)
                with m1:
                    render_metric("Agreement Value", record['agreement_value'], 'Aggrement Value')
                with m2:
                    render_metric("Renewal Notice (Days)", record['renewal_notice_days'], 'Renewal Notice (Days)')
                
                st.markdown("#### Dates")
                d1, d2 = st.columns(2)
                with d1:
                    render_metric("Start Date", record['agreement_start_date'], 'Aggrement Start Date')
                with d2:
                    render_metric("End Date", record['agreement_end_date'], 'Aggrement End Date')
                
                st.markdown("#### Parties")
                
                def render_party(label, pred_val, gt_col=None):
                    pred_str = str(pred_val) if pred_val else "N/A"
                    st.text_input(f"{label} (AI Extracted)", value=pred_str, disabled=True)
                    if has_gt and gt_col:
                        gt_val = gt_record[gt_col]
                        gt_str = str(gt_val) if pd.notna(gt_val) else "N/A"
                        st.caption(f"**Ground Truth:** {gt_str}")
                
                render_party("Party One", record['party_one'], 'Party One')
                render_party("Party Two", record['party_two'], 'Party Two')
                
                if warnings:
                    st.warning("⚠️ **Validation Warnings**")
                    for w in warnings:
                        st.write(f"- {w}")
                        
            except Exception as e:
                st.error(f"Error processing document: {e}")
            finally:
                if uploaded_file_obj:
                    os.remove(tmp_path)
                    
    # Render preview AFTER reading document so we have document.text for docx
    with col1:
        if ext in ['.png', '.jpg', '.jpeg']:
            image = Image.open(tmp_path)
            st.image(image, use_container_width=True, caption="Original Scanned Document")
        else:
            st.info("Word document preview:")
            # Display the raw text parsed from the document so they can review it
            if 'document' in locals():
                st.text_area("Extracted Document Text", value=document.text, height=600, disabled=True)
