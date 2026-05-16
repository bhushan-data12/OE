import streamlit as st
import os
import json
import io
import pandas as pd
from dotenv import load_dotenv
from data_processor import extract_text_from_pdf, extract_text_from_txt, convert_audio_to_text
from nlp_engine import analyze_meeting_text, local_fallback_analysis
from datetime import datetime

# Load API key from .env if present
load_dotenv(override=True)
ENV_GROQ_KEY = os.getenv("GROQ_API_KEY", "")

# Configure page
st.set_page_config(
    page_title="MeetInsights AI",
    page_icon="🎙️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Premium Custom CSS for modern UI
st.markdown("""
<style>
    /* Metric Typography */
    div[data-testid="stMetricValue"] {
        font-size: 2rem !important;
        font-weight: 700;
        color: #2b5c8f;
    }
    div[data-testid="stMetricLabel"] {
        font-weight: 600;
        font-size: 1.05rem;
        color: #555;
        text-transform: uppercase;
        letter-spacing: 0.5px;
    }
    /* Summary Box Styling */
    .summary-box {
        background: linear-gradient(145deg, #f8f9fa, #e9ecef);
        padding: 25px;
        border-radius: 12px;
        border-left: 6px solid #4a90e2;
        color: #333;
        font-size: 1.15rem;
        line-height: 1.6;
        box-shadow: 0 4px 10px rgba(0,0,0,0.05);
        margin-bottom: 25px;
    }
    /* Headers */
    .dashboard-header {
        font-size: 2.2rem;
        font-weight: 800;
        color: #1e3a5f;
        margin-bottom: -15px;
    }
    /* Card/Expander shadows */
    .st-emotion-cache-1wivap2, [data-testid="stVerticalBlockBorderWrapper"] {
        border-radius: 12px !important;
        box-shadow: 0 4px 12px rgba(0,0,0,0.04) !important;
        background-color: white;
    }
    /* Tags/Keywords styling */
    .keyword-tag {
        display: inline-block;
        background-color: #e2e8f0;
        color: #475569;
        padding: 5px 12px;
        border-radius: 20px;
        margin: 4px;
        font-size: 0.9rem;
        font-weight: 500;
    }
    .main .block-container {
        padding-top: 2rem;
    }
</style>
""", unsafe_allow_html=True)

# Initialize Session State
if 'history' not in st.session_state:
    st.session_state.history = []
if 'current_analysis' not in st.session_state:
    st.session_state.current_analysis = None
if 'current_text' not in st.session_state:
    st.session_state.current_text = None

# Sidebar — History only (API key is backend-only via .env)
with st.sidebar:
    st.title("📜 Analysis History")
    if st.session_state.history:
        for i, item in enumerate(reversed(st.session_state.history)):
            timestamp = item.get("timestamp", "")
            summary_snippet = item.get("results", {}).get("Summary", "No summary")[:50] + "..."
            if st.button(f"Analysis {len(st.session_state.history) - i} ({timestamp})", key=f"hist_{i}"):
                st.session_state.current_analysis = item["results"]
                st.session_state.current_text = item["text"]
                st.rerun()
        if st.button("Clear History"):
            st.session_state.history = []
            st.session_state.current_analysis = None
            st.rerun()
    else:
        st.info("No previous analyses found.")

# Main Application
st.title("🎙️ MeetInsights AI")
st.markdown("### Intelligent Meeting Analysis Platform")
st.markdown("Upload meeting data (audio transcription or notes) to automatically generate summaries, extract decisions, and identify action items.")

# Tabs to separate views (Home, Results)
tab1, tab2 = st.tabs(["🏠 Home & Input", "📊 Results Dashboard"])

with tab1:
    st.header("1. Provide Meeting Data")
    
    input_method = st.radio("Select Input Method:", ["Text/Transcript File (TXT/PDF)", "Audio File (WAV/MP3)", "Manual Text Input"])
    
    meeting_text = ""
    file_uploaded = False
    
    if input_method == "Text/Transcript File (TXT/PDF)":
        uploaded_file = st.file_uploader("Upload TXT or PDF file", type=["txt", "pdf"])
        if uploaded_file is not None:
            if uploaded_file.name.endswith(".pdf"):
                meeting_text = extract_text_from_pdf(uploaded_file)
            else:
                meeting_text = extract_text_from_txt(uploaded_file)
            file_uploaded = True
            st.success(f"Successfully read {uploaded_file.name}")
            with st.expander("Preview Text"):
                st.write(meeting_text[:1000] + "...")
                
    elif input_method == "Audio File (WAV/MP3)":
        st.info("Audio processing requires WAV or MP3. Note: large files might take time to process.")
        uploaded_file = st.file_uploader("Upload Audio File", type=["wav", "mp3"])
        if uploaded_file is not None:
            # We need to save the file temporarily to process it
            temp_path = f"temp_{uploaded_file.name}"
            with open(temp_path, "wb") as f:
                f.write(uploaded_file.getbuffer())
            
            with st.spinner("Converting Audio to Text... This may take a moment."):
                meeting_text = convert_audio_to_text(temp_path)
            
            # Clean up
            if os.path.exists(temp_path):
                os.remove(temp_path)
            
            if meeting_text.startswith("Error"):
                st.error(meeting_text)
            else:
                st.success("Audio converted successfully!")
                file_uploaded = True
                with st.expander("Preview Extracted Text"):
                    st.write(meeting_text[:1000] + "...")
                    
    elif input_method == "Manual Text Input":
        meeting_text = st.text_area("Paste meeting transcript or notes here:", height=250)
        if meeting_text.strip():
            file_uploaded = True

    # Process Button
    st.markdown("---")
    st.header("2. Analyze Meeting")
    if st.button("Generate Insights 🚀", type="primary"):
        if not file_uploaded or not meeting_text.strip():
            st.error("Please provide valid input data first.")
        else:
            with st.spinner("Analyzing meeting data using AI... Please wait."):
                # Use key from .env; fall back to heuristic if not set
                if ENV_GROQ_KEY:
                    results = analyze_meeting_text(meeting_text, ENV_GROQ_KEY)
                else:
                    st.warning("⚠️ No GROQ_API_KEY found in .env — using basic fallback analysis.")
                    results = local_fallback_analysis(meeting_text)
                
                if "error" in results:
                    st.error(results["error"])
                else:
                    # Save state and history
                    st.session_state.current_analysis = results
                    st.session_state.current_text = meeting_text
                    
                    history_item = {
                        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                        "text": meeting_text,
                        "results": results
                    }
                    st.session_state.history.append(history_item)
                    st.success("Analysis Complete! Viewing Results Dashboard.")

with tab2:
    if st.session_state.current_analysis is None:
        st.info("👋 Welcome! Please upload or paste a meeting transcript in the 'Home & Input' tab and click Generate Insights.")
    else:
        results = st.session_state.current_analysis
        
        # Action Buttons Header
        st.markdown("<div class='dashboard-header'>📊 Exec Dashboard</div><br>", unsafe_allow_html=True)
        
        col_title, col_btn = st.columns([7, 3])
        with col_btn:
            report_str = json.dumps(results, indent=4)
            st.download_button(
                label="📥 Export Report (JSON)",
                data=report_str,
                file_name=f"meeting_insights_{datetime.now().strftime('%Y%m%d')}.json",
                mime="application/json",
                use_container_width=True
            )
        
        st.write("") # Spacing
        
        # --- 1. Top Level Metrics ---
        insights = results.get("Insights", {})
        
        st.markdown("##### 🚀 Fast Facts")
        with st.container(border=True):
            m1, m2, m3 = st.columns(3)
            with m1:
                st.metric(label="Sentiment", value=insights.get("sentiment", "Neutral"), delta="Analyzed" if insights.get("sentiment") else None)
            with m2:
                st.metric(label="Total Action Items", value=len(results.get("ActionItems", [])), delta="Assigned tasks")
            with m3:
                st.metric(label="Risk Vectors Identified", value=len(insights.get("risks", [])), delta_color="inverse")

        st.markdown("<br>", unsafe_allow_html=True)
        
        # --- 2. Executive Summary ---
        st.markdown("### 📝 Executive Summary")
        summary_text = results.get("Summary", "No summary available.")
        st.markdown(f"<div class='summary-box'>{summary_text}</div>", unsafe_allow_html=True)
        
        # --- 3. Key Points & Decisions (Side by Side) ---
        col_points, col_decisions = st.columns(2)
        
        with col_points:
            with st.container(border=True):
                st.markdown("### 📌 Key Highlights")
                key_points = results.get("KeyPoints", [])
                for point in key_points:
                    st.markdown(f"- {point}")
                
                st.write("") # spacer
                st.markdown("### 🏷️ Topic Keywords")
                keywords_html = "".join([f"<span class='keyword-tag'>{kw}</span>" for kw in insights.get("keywords", [])])
                st.markdown(keywords_html, unsafe_allow_html=True)

        with col_decisions:
            with st.container(border=True):
                st.markdown("### ⚖️ Final Decisions")
                decisions = results.get("Decisions", [])
                for desc in decisions:
                    st.success(f"**Approved:** {desc}")
                    
                st.write("") # spacer
                st.markdown("### ⚠️ Tracked Risks")
                risks = insights.get("risks", [])
                if not risks or (len(risks)==1 and not risks[0].strip() or risks[0]=="No specific risks identified."):
                     st.info("No immediate risks identified.")
                else:
                    for risk in risks:
                        st.error(f"**Risk:** {risk}")

        st.markdown("<br>", unsafe_allow_html=True)
        
        # --- 4. Action Items (Data Table) ---
        st.markdown("### ✅ Action Items Matrix")
        action_items = results.get("ActionItems", [])
        if action_items and not (len(action_items)==1 and "clear action items" in str(action_items[0].get("task",""))):
            df = pd.DataFrame(action_items)
            if "task" in df.columns:
                df = df.rename(columns={"task": "Task Description", "assigned_person": "Assignee", "deadline": "Deadline"})
            st.dataframe(df, use_container_width=True, hide_index=True)
        else:
            st.info("No actionable tasks were extracted from this meeting.")

            
