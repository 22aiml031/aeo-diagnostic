import streamlit as st
import requests
import base64
import re
import time
from datetime import datetime

try:
    from groq import Groq
    GROQ_AVAILABLE = True
except ImportError:
    GROQ_AVAILABLE = False

# --- Page Configuration ---
st.set_page_config(
    page_title="AI Command Center",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --- Global Session State ---
if 'groq_api_key' not in st.session_state: st.session_state.groq_api_key = ' '
if 'active_domain' not in st.session_state: st.session_state.active_domain = None
if 'total_queries' not in st.session_state: st.session_state.total_queries = 0
if 'total_models_invoked' not in st.session_state: st.session_state.total_models_invoked = 0
if 'tab_usage' not in st.session_state: st.session_state.tab_usage = {'Search': 0, 'Code': 0, 'Vision': 0, 'Research': 0}
if 'session_start_time' not in st.session_state: st.session_state.session_start_time = datetime.now()

# --- Custom CSS Injection ---
st.markdown("""
<style>
    /* Dark Theme Background */
    .stApp {
        background-color: #0d1117;
        color: #f1f5f9;
    }
    
    /* Header Styling */
    header[data-testid="stHeader"] {
        background-color: transparent !important;
    }
    header[data-testid="stHeader"] * {
        color: #f8fafc !important;
    }
    h1, h2, h3, h4, h5, h6 {
        color: #f8fafc !important;
        font-family: 'Inter', sans-serif;
    }
    
    /* Input Styling */
    div[data-baseweb="input"], div[data-baseweb="textarea"], div[data-baseweb="base-input"] {
        background-color: #ffffff !important;
        border-color: #cbd5e1 !important;
        border-radius: 8px !important;
    }
    input, textarea {
        color: #000000 !important;
        -webkit-text-fill-color: #000000 !important;
        font-weight: 500 !important;
    }
    input::placeholder, textarea::placeholder {
        color: #64748b !important;
        -webkit-text-fill-color: #64748b !important;
    }
    
    /* Button Styling */
    button[kind="secondary"], button[data-testid="baseButton-secondary"] {
        background-color: #ffffff !important;
        border: 1px solid #cbd5e1 !important;
        color: #000000 !important;
    }
    button[kind="secondary"] p, button[kind="secondary"] span, button[data-testid="baseButton-secondary"] p, button[data-testid="baseButton-secondary"] span, button[data-testid="baseButton-secondary"] div {
        color: #000000 !important;
        -webkit-text-fill-color: #000000 !important;
    }
    
    /* Sidebar Styling */
    [data-testid="stSidebar"] {
        background-color: rgba(15, 23, 42, 0.95);
        border-right: 1px solid rgba(255, 255, 255, 0.05);
    }
    
    /* Premium Title */
    .premium-title {
        text-align: center;
        background: -webkit-linear-gradient(45deg, #ff4b4b, #a855f7);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        font-size: 3rem;
        font-weight: 800;
        margin-bottom: 0.5rem;
    }
    
    .subtitle {
        text-align: center;
        color: #94a3b8;
        font-size: 1.2rem;
        margin-bottom: 2rem;
    }
    
    /* Tab Accent Colors */
    button[data-baseweb="tab"]:nth-child(1) span { color: #ff4b4b !important; font-weight: bold; } /* Red */
    button[data-baseweb="tab"]:nth-child(2) span { color: #00ff88 !important; font-weight: bold; } /* Green */
    button[data-baseweb="tab"]:nth-child(3) span { color: #a855f7 !important; font-weight: bold; } /* Purple */
    button[data-baseweb="tab"]:nth-child(4) span { color: #f97316 !important; font-weight: bold; } /* Orange */
    
    /* Fix Contrast for Text and Alert Boxes */
    div[data-testid="stMarkdownContainer"] p {
        color: #f1f5f9 !important;
    }
    div[data-testid="stCaptionContainer"] p, small {
        color: #94a3b8 !important;
    }
    div[data-testid="stAlert"] {
        background-color: rgba(255, 255, 255, 0.05) !important;
        border: 1px solid rgba(255, 255, 255, 0.1) !important;
    }
    div[data-testid="stAlert"] p {
        color: #f1f5f9 !important;
    }
    
    /* Beautiful Cards */
    .card {
        background-color: rgba(255, 255, 255, 0.03);
        border: 1px solid rgba(255, 255, 255, 0.1);
        border-radius: 12px;
        padding: 20px;
        margin-bottom: 20px;
        transition: all 0.3s ease;
    }
    .card:hover {
        border-color: rgba(255, 255, 255, 0.3);
        transform: translateY(-2px);
        background-color: rgba(255, 255, 255, 0.05);
    }
    
    /* Report Card Animations & Glows */
    @keyframes fade-in-glow {
        0% { opacity: 0; transform: translateY(20px); }
        100% { opacity: 1; transform: translateY(0); }
    }
    .report-card-container {
        animation: fade-in-glow 0.8s ease forwards;
        margin-top: 30px;
        margin-bottom: 30px;
    }
    .report-card {
        background-color: #161b22;
        border-radius: 12px;
        padding: 25px;
        font-family: 'Courier New', Courier, monospace;
        color: #f8fafc;
        white-space: pre-wrap;
        line-height: 1.5;
    }
    .report-card-search { border: 1px solid #ff4b4b; box-shadow: 0 0 20px rgba(255,75,75,0.2); }
    .report-card-code { border: 1px solid #00ff88; box-shadow: 0 0 20px rgba(0,255,136,0.2); }
    .report-card-vision { border: 1px solid #a855f7; box-shadow: 0 0 20px rgba(168,85,247,0.2); }
    .report-card-research { border: 1px solid #f97316; box-shadow: 0 0 20px rgba(249,115,22,0.2); }
</style>
""", unsafe_allow_html=True)


# --- Helper Functions ---
def ping_ollama():
    try:
        response = requests.get("http://localhost:11434/api/tags", timeout=2)
        if response.status_code == 200:
            return [model['name'] for model in response.json().get('models', [])]
    except Exception:
        pass
    return None

def fetch_ollama(model_id, prompt, images=None):
    payload = {
        "model": model_id,
        "prompt": prompt,
        "stream": False
    }
    if images:
        payload["images"] = images
        
    try:
        response = requests.post("http://localhost:11434/api/generate", json=payload, timeout=180)
        if response.status_code == 200:
            return response.json().get("response", "")
        return f"Error: Status code {response.status_code}"
    except Exception as e:
        return f"Error: {e}"

def parse_brands(response_text):
    brands = []
    lines = response_text.strip().split('\n')
    for line in lines:
        line = line.strip()
        if not line: continue
        if 'Brand Name:' in line and '|' in line:
            parts = line.split('|')
            brand = parts[0].replace('Brand Name:', '').strip()
            reason = parts[1].replace('Reason:', '').strip() if len(parts) > 1 else ''
            brand = brand.replace('**', '').replace('*', '')
            if brand: brands.append({'brand': brand, 'reason': reason})
        elif line[0].isdigit() and ('.' in line or ')' in line):
            line = line.split('.', 1)[-1].split(')', 1)[-1].strip()
            if '-' in line:
                parts = line.split('-', 1)
                brand = parts[0].strip()
                reason = parts[1].strip()
            else:
                brand = line.strip()
                reason = ''
            brand = brand.replace('**', '').replace('*', '')
            if brand: brands.append({'brand': brand, 'reason': reason})
        elif '**' in line:
            brand = line.replace('**', '').split('-')[0].strip()
            reason = line.split('-', 1)[-1].strip() if '-' in line else ''
            brand = brand.replace('*', '')
            if brand: brands.append({'brand': brand, 'reason': reason})
    return brands[:5]

def get_base64_image(uploaded_file):
    return base64.b64encode(uploaded_file.getvalue()).decode("utf-8")

def get_visual_length(text):
    # Emojis usually take up 2 spaces visually but len() counts them as 1 or more depending on unicode
    # This is a rough estimation to keep ASCII borders somewhat aligned
    length = 0
    for char in text:
        if ord(char) > 0x2000:
            length += 2
        else:
            length += 1
    return length

def generate_report_card(title, lines, color_class, file_prefix):
    box_width = 50
    border_top = "┌" + "─" * box_width + "┐"
    border_bottom = "└" + "─" * box_width + "┘"
    
    content = f"📊 {title}\n"
    content += border_top + "\n"
    for line in lines:
        visual_len = get_visual_length(line)
        pad_size = box_width - visual_len - 1
        if pad_size < 0: pad_size = 1
        padding = " " * pad_size
        content += f"│ {line}{padding}│\n"
    content += border_bottom
    
    st.markdown(f"""
    <div class='report-card-container'>
        <div class='report-card {color_class}'>{content}</div>
    </div>
    """, unsafe_allow_html=True)
    
    c1, c2 = st.columns([1, 1])
    with c1:
        st.download_button("📥 Download Report", data=content, file_name=f"{file_prefix}_report.txt", use_container_width=True)
    with c2:
        with st.expander("🔗 Share Results"):
            st.code(content, language='text')

# --- Sidebar ---
with st.sidebar:
    st.title("AI Command Center")
    st.markdown("4 Specialized AI Agents")
    
    # Global Session Summary
    st.divider()
    st.subheader("📈 Global Session Summary")
    uptime_seconds = (datetime.now() - st.session_state.session_start_time).total_seconds()
    uptime_str = f"{int(uptime_seconds // 60)}m {int(uptime_seconds % 60)}s"
    
    most_used_tab = max(st.session_state.tab_usage, key=st.session_state.tab_usage.get) if st.session_state.total_queries > 0 else 'None'
    
    st.markdown(f"""
    <div style='background: rgba(255,255,255,0.05); padding: 15px; border-radius: 8px; border: 1px solid rgba(255,255,255,0.1);'>
        <div style='margin-bottom: 5px;'><small style='color: #94a3b8;'>Total Queries Run:</small> <b style='color: #fff; float: right;'>{st.session_state.total_queries}</b></div>
        <div style='margin-bottom: 5px;'><small style='color: #94a3b8;'>Total Models Used:</small> <b style='color: #fff; float: right;'>{st.session_state.total_models_invoked}</b></div>
        <div style='margin-bottom: 5px;'><small style='color: #94a3b8;'>Most Used Tab:</small> <b style='color: #fff; float: right;'>{most_used_tab}</b></div>
        <div><small style='color: #94a3b8;'>Session Uptime:</small> <b style='color: #fff; float: right;'>{uptime_str}</b></div>
    </div>
    """, unsafe_allow_html=True)
    

    st.divider()
    st.subheader("🖥️ Local Model Status")
    models_available = ping_ollama()
    
    if models_available is not None:
        for rm in ['llama3.2:latest', 'mistral:latest', 'gemma3:4b']:
            if rm in models_available:
                st.markdown(f"🟢 `{rm}` (Online)")
            else:
                st.markdown(f"🔴 `{rm}` (Offline)")
    else:
        st.error("Ollama Offline. Start localhost:11434")

# --- Main App ---
st.markdown("<div class='premium-title'>AI Command Center</div>", unsafe_allow_html=True)
st.markdown("<div class='subtitle'>4 Specialized AI Agents at Your Fingertips</div>", unsafe_allow_html=True)

tab1, tab2, tab3, tab4 = st.tabs(["🔍 Daily Search (Llama)", "💻 Code Debug (Mistral)", "👁️ Vision (Gemma)", "🔬 Research (GROQ)"])

# -----------------
# TAB 1: DAILY SEARCH
# -----------------
with tab1:
    st.markdown("### 🔍 Daily Search Engine")
    st.caption("Powered by **llama3.2:latest** locally.")
    
    query = st.text_input("What are you looking for?", placeholder="e.g. Best creatine for beginners", key="t1_query")
    if st.button("Search Products", type="primary", key="t1_btn"):
        if not query:
            st.warning("Please enter a query.")
        else:
            st.session_state.total_queries += 1
            st.session_state.total_models_invoked += 1
            st.session_state.tab_usage['Search'] += 1
            
            with st.spinner("Llama 3.2 is searching the web... (virtually)"):
                prompt = f"""You must respond in EXACTLY this format, nothing else, no extra text:
Brand Name: [brand name here] | Reason: [one short reason]
Brand Name: [brand name here] | Reason: [one short reason]
Brand Name: [brand name here] | Reason: [one short reason]
Brand Name: [brand name here] | Reason: [one short reason]
Brand Name: [brand name here] | Reason: [one short reason]

List exactly 5 best products for: {query}
Do not write anything before or after. Only the 5 lines above."""
                
                start_t = time.time()
                res = fetch_ollama("llama3.2:latest", prompt)
                latency = round(time.time() - start_t, 2)
                
                if res.startswith("Error:"):
                    st.error(res)
                else:
                    brands = parse_brands(res)
                    if not brands:
                        st.error("Could not parse brands. Model responded with:")
                        st.code(res)
                    else:
                        st.success("Top Recommendations Found")
                        cols = st.columns(min(3, len(brands)))
                        for i, b in enumerate(brands):
                            with cols[i % 3]:
                                st.markdown(f"""
                                <div class="card">
                                    <h3>{b['brand']}</h3>
                                    <p style="color: #94a3b8; font-size: 0.9rem;">{b['reason']}</p>
                                    <div style="margin-top: 10px;">🟢 <b>1/1 AEO Score</b></div>
                                </div>
                                """, unsafe_allow_html=True)
                        
                        # Generate Report Card
                        winner = brands[0]['brand'] if len(brands) > 0 else "None"
                        runner_up = brands[1]['brand'] if len(brands) > 1 else "None"
                        
                        report_lines = [
                            f'Query: "{query[:25]}..."' if len(query) > 25 else f'Query: "{query}"',
                            f"Models Queried: 1",
                            f"Total Brands Found: {len(brands)}",
                            f"🏆 Winner: {winner} (1/1)",
                            f"🥈 Runner Up: {runner_up}",
                            f"⏱️ Response Time: {latency} seconds",
                            f"💡 Insight: {winner} highly recommended"
                        ]
                        generate_report_card("Session Report Card", report_lines, "report-card-search", "search")

# -----------------
# TAB 2: CODE DEBUG
# -----------------
with tab2:
    st.markdown("### 💻 Code Debug & Explain")
    st.caption("Powered by **mistral:latest** locally.")
    
    lang = st.selectbox("Select Language", ["Python", "JavaScript", "Java", "C++", "Other"], key="t2_lang")
    code_input = st.text_area("Paste your code here:", height=200, key="t2_code")
    
    c1, c2 = st.columns(2)
    action_debug = c1.button("Debug Code", use_container_width=True)
    action_explain = c2.button("Explain Code", use_container_width=True)
    
    if action_debug or action_explain:
        if not code_input:
            st.warning("Please paste some code first.")
        else:
            st.session_state.total_queries += 1
            st.session_state.total_models_invoked += 1
            st.session_state.tab_usage['Code'] += 1
            
            with st.spinner("Mistral is hunting for bugs..."):
                action_str = "Debug Code" if action_debug else "Explain Code"
                action_type = "Debug this code, find any bugs, and suggest fixes." if action_debug else "Explain what this code does step-by-step."
                prompt = f"Language: {lang}\n\nCode:\n```{lang}\n{code_input}\n```\n\nTask: {action_type}"
                
                start_t = time.time()
                res = fetch_ollama("mistral:latest", prompt)
                latency = round(time.time() - start_t, 2)
                
                if res.startswith("Error:"):
                    st.error(res)
                else:
                    st.markdown("<div class='card'>", unsafe_allow_html=True)
                    st.markdown("### 🛠️ Analysis Output")
                    st.markdown(res)
                    st.markdown("</div>", unsafe_allow_html=True)
                    
                    # Generate Report Card
                    lines_analyzed = len(code_input.split('\n'))
                    bugs_found = len(re.findall(r'[1-9]\.', res)) if action_debug else "N/A"
                    quality_str = "Needs Fix" if (action_debug and bugs_found and bugs_found != "N/A" and bugs_found > 0) else "Clean"
                    
                    report_lines = [
                        f"Language: {lang}",
                        f"Action: {action_str}",
                        f"Bugs Found: {bugs_found}",
                        f"Lines Analyzed: {lines_analyzed}",
                        f"Model Used: Mistral",
                        f"⏱️ Response Time: {latency} seconds",
                        f"✅ Code Quality: {quality_str}"
                    ]
                    generate_report_card("Session Report Card", report_lines, "report-card-code", "code_debug")

# -----------------
# TAB 3: VISION
# -----------------
with tab3:
    st.markdown("### 👁️ Vision Analysis")
    st.caption("Powered by **gemma3:4b** locally.")
    
    uploaded_file = st.file_uploader("Upload an Image", type=['png', 'jpg', 'jpeg'], key="t3_img")
    vision_query = st.text_input("Ask about this image (Optional)", placeholder="Describe this image in detail. What products, brands, or items do you see?", key="t3_query")
    
    if uploaded_file and st.button("Analyze Image", type="primary", key="t3_btn"):
        st.session_state.total_queries += 1
        st.session_state.total_models_invoked += 1
        st.session_state.tab_usage['Vision'] += 1
        
        with st.spinner("Gemma 3 is analyzing the pixels..."):
            b64_img = get_base64_image(uploaded_file)
            prompt = vision_query if vision_query else "Describe this image in detail. What products, brands, or items do you see?"
            
            start_t = time.time()
            res = fetch_ollama("gemma3:4b", prompt, images=[b64_img])
            latency = round(time.time() - start_t, 2)
            
            c1, c2 = st.columns(2)
            with c1:
                st.image(uploaded_file, use_column_width=True, caption="Uploaded Image")
            with c2:
                if res.startswith("Error:"):
                    st.error(res)
                else:
                    st.markdown("<div class='card'>", unsafe_allow_html=True)
                    st.markdown("### 🔍 Analysis")
                    st.markdown(res)
                    st.markdown("</div>", unsafe_allow_html=True)
                    
                    # Generate Report Card
                    file_size_kb = len(uploaded_file.getvalue()) // 1024
                    # Simple heuristic: extract first few capitalized words as objects
                    words = [w.strip('.,') for w in res.split() if w.istitle() and len(w) > 3]
                    objects = ", ".join(list(set(words))[:3]) if words else "Unknown"
                    location = "Unknown Context"
                    if any(w in res.lower() for w in ['mountain', 'hill', 'peak']): location = "Mountains"
                    elif any(w in res.lower() for w in ['beach', 'ocean', 'sea', 'sand']): location = "Beach/Ocean"
                    elif any(w in res.lower() for w in ['city', 'street', 'building']): location = "Urban Area"
                    elif any(w in res.lower() for w in ['room', 'indoor']): location = "Indoors"
                    
                    report_lines = [
                        f"Image: {uploaded_file.name[:20]}",
                        f"Image Size: {file_size_kb}KB",
                        f"Model Used: Gemma3:4b",
                        f"Objects Detected: {objects}",
                        f"⏱️ Response Time: {latency} seconds",
                        f"🌍 Likely Location: {location}"
                    ]
                    generate_report_card("Session Report Card", report_lines, "report-card-vision", "vision")

# -----------------
# TAB 4: RESEARCH (GROQ)
# -----------------
with tab4:
    st.markdown("### 🔬 Live Research")
    st.caption("Powered by **Groq API (Llama 3 70B)**.")
    
    if not st.session_state.groq_api_key:
        st.warning("Please enter your Groq API Key in the sidebar to use this tab.")
    elif not GROQ_AVAILABLE:
        st.error("The `groq` library is not installed. Please run `pip install groq` in your terminal.")
    else:
        # Domain Selectors
        st.markdown("Select a Domain Context:")
        domains = {
            "Medicine": "💊", "Engineering": "⚙️", "Gym": "💪", 
            "Education": "📚", "Business": "💼", "Nutrition": "🍎",
            "Law": "⚖️", "Finance": "💰"
        }
        
        cols = st.columns(len(domains))
        for idx, (domain, emoji) in enumerate(domains.items()):
            with cols[idx]:
                is_active = st.session_state.active_domain == domain
                if st.button(f"{emoji}\n{domain}", key=f"d_{domain}", type="primary" if is_active else "secondary", use_container_width=True):
                    st.session_state.active_domain = domain
        
        if st.session_state.active_domain:
            st.info(f"Active Domain Context: **{st.session_state.active_domain}**")
            
        research_q = st.text_input("What do you want to research?", placeholder="e.g. Latest breakthroughs in mRNA vaccines", key="t4_query")
        
        if st.button("Start Research", type="primary", key="t4_btn"):
            if not research_q:
                st.warning("Please enter a research question.")
            else:
                st.session_state.total_queries += 1
                st.session_state.total_models_invoked += 1
                st.session_state.tab_usage['Research'] += 1
                
                with st.spinner("Groq is synthesizing data at lightning speed..."):
                    domain_context = st.session_state.active_domain if st.session_state.active_domain else "General Science"
                    
                    try:
                        start_time = time.time()
                        client = Groq(api_key=st.session_state.groq_api_key)
                        response = client.chat.completions.create(
                            model="llama-3.3-70b-versatile",
                            messages=[
                                {"role": "system", "content": f"You are a expert research assistant specializing in {domain_context}. Give detailed, well structured research answers with key points."},
                                {"role": "user", "content": research_q}
                            ],
                            max_tokens=1024
                        )
                        result = response.choices[0].message.content
                        latency_ms = int((time.time() - start_time) * 1000)
                        latency_sec = round(latency_ms / 1000.0, 2)
                        
                        st.markdown(f"""
                        <div class='card' style='border-color: rgba(249, 115, 22, 0.5);'>
                            <h3>🔬 Research Findings</h3>
                            <p>{result}</p>
                            <hr style="border-color: rgba(255,255,255,0.1);">
                            <small style="color: #f97316;">⚡ Groq Response Time: {latency_ms} ms</small>
                        </div>
                        """, unsafe_allow_html=True)
                        
                        # Generate Report Card
                        word_count = len(result.split())
                        r_quality = "Detailed" if word_count > 200 else "Summary"
                        emoji_str = domains.get(domain_context, "🔬")
                        
                        report_lines = [
                            f'Query: "{research_q[:25]}..."' if len(research_q) > 25 else f'Query: "{research_q}"',
                            f"Domain: {emoji_str} {domain_context}",
                            f"Model Used: Groq llama3-70b",
                            f"Response Length: {word_count} words",
                            f"⏱️ Response Time: {latency_sec} seconds",
                            f"📚 Research Quality: {r_quality}"
                        ]
                        generate_report_card("Session Report Card", report_lines, "report-card-research", "research")
                        
                    except Exception as e:
                        st.error(f"Groq API Request failed: {e}")
