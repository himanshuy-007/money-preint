import os
import sys
import subprocess
import streamlit as st

# Ensure we're in the right directory
root_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.realpath(__file__))))
if root_dir not in sys.path:
    sys.path.append(root_dir)

from app.services.fifa_presets import FIFA_PRESETS, get_category_ids
from app.services.multilang import get_supported_language_codes, LANGUAGE_CONFIGS

st.set_page_config(page_title="FIFA 2026 Generator", page_icon="⚽", layout="wide")

st.title("⚽ FIFA 2026 — Money Printer Factory")
st.markdown("Automated batch generator for FIFA 2026 YouTube Shorts. Select your options below and start the money printer!")

# --- Form Controls ---
col1, col2 = st.columns(2)

with col1:
    st.subheader("Content Strategy")
    mode = st.radio("Generation Mode", ["Random (Pick 1 topic)", "Specific Category", "All Categories"])
    
    category = None
    if mode == "Specific Category":
        cat_options = get_category_ids()
        cat_labels = [f"{FIFA_PRESETS[c]['label']} ({c})" for c in cat_options]
        selected_label = st.selectbox("Select Category", cat_labels)
        category = selected_label.split("(")[-1].replace(")", "")
        
    count = st.number_input("Videos per category", min_value=1, max_value=20, value=1)

with col2:
    st.subheader("Distribution & Scaling")
    
    all_langs = get_supported_language_codes()
    lang_labels = [f"{LANGUAGE_CONFIGS[l]['flag']} {LANGUAGE_CONFIGS[l]['name']} ({l})" for l in all_langs]
    selected_langs = st.multiselect("Multi-Language Generation", lang_labels, default=[lang_labels[0]])
    lang_codes = [l.split("(")[-1].replace(")", "") for l in selected_langs]
    
    st.markdown("---")
    seo_enabled = st.checkbox("🔍 SEO Title Optimizer", value=True, help="Auto-fetch trending YouTube searches to optimize titles.")
    upload_enabled = st.checkbox("📤 Auto-Upload to YouTube", value=False, help="Requires client_secrets.json to be set up.")
    dry_run = st.checkbox("👀 Dry Run", value=False, help="See what would be generated without spending API credits.")

# --- Action Button ---
if st.button("🚀 Start Money Printer", type="primary"):
    cmd = [sys.executable, "generate_fifa_videos.py"]
    
    if mode == "Random (Pick 1 topic)":
        cmd.append("--random")
    elif mode == "Specific Category":
        cmd.extend(["--category", category, "--count", str(count)])
    elif mode == "All Categories":
        cmd.extend(["--all", "--count", str(count)])
        
    if lang_codes:
        cmd.extend(["--languages", ",".join(lang_codes)])
        
    if seo_enabled:
        cmd.append("--seo")
    if upload_enabled:
        cmd.append("--upload")
    if dry_run:
        cmd.append("--dry-run")
        
    st.markdown("---")
    st.subheader("Terminal Output")
    
    # Real-time console output rendering
    console_box = st.empty()
    console_text = []
    
    st.info(f"Running command: `{' '.join(cmd)}`")
    
    try:
        # Run process and capture output line-by-line
        process = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1,
            cwd=root_dir,
            env=os.environ.copy()
        )
        
        for line in iter(process.stdout.readline, ''):
            if line:
                console_text.append(line.strip())
                # Keep only last 100 lines for performance
                display_text = "\n".join(console_text[-100:])
                console_box.code(display_text, language="bash")
                
        process.stdout.close()
        return_code = process.wait()
        
        if return_code == 0:
            st.success("✅ Generation completed successfully!")
        else:
            st.error(f"❌ Process failed with code {return_code}")
            
    except Exception as e:
        st.error(f"Failed to start process: {str(e)}")
