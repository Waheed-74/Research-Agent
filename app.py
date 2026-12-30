import re
import time

import streamlit as st

from researcher import MODELS, search_web, write_report

st.set_page_config(page_title="Research Desk", page_icon="🔎", layout="centered")

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,600&family=Source+Sans+3:wght@400;600&display=swap');
.stApp, .stApp p, .stApp li, .stApp input, .stApp button p {font-family:'Source Sans 3',sans-serif;}
.stApp h1, .stApp h2, .stApp h3 {font-family:'Fraunces',Georgia,serif; color:#14213D;}
.block-container {max-width:820px; padding-top:3.5rem;}
.hero {background:#14213D; border-radius:20px; padding:2.4rem 2.2rem; margin-bottom:1.6rem;
       box-shadow:10px 10px 0 #FFD84D;}
.hero h1 {color:#fff !important; font-size:clamp(2rem,6vw,3.2rem); margin:0; padding:0;}
.hero p {color:#DCE4FF; font-size:1.15rem; margin:.6rem 0 0;}
.stButton button, .stDownloadButton button, .stFormSubmitButton button {border-radius:10px; font-weight:600;}
[data-testid="stForm"] {background:#fff; border-radius:16px;}
</style>
<div class="hero"><h1>Research Desk</h1>
<p>Type a topic. Get a clear report with sources you can check.</p></div>
""", unsafe_allow_html=True)


def secret_key() -> str:
    try:
        return st.secrets.get("GEMINI_API_KEY", "")
    except Exception:  # no secrets file yet
        return ""


@st.cache_data(ttl=3600, max_entries=200, show_spinner=False)
def cached_search(topic: str):
    sources = search_web(topic)
    if not sources:
        raise RuntimeError("NO_RESULTS")  # errors are not cached
    return sources


st.session_state.setdefault("history", [])
st.session_state.setdefault("last_run", 0.0)

with st.sidebar:
    st.header("Settings")
    length = st.radio("Report length", ["Short", "Standard", "Detailed"], index=1)
    first = st.selectbox("Preferred model", MODELS,
                         help="If it is busy, the next models are tried automatically.")
    own_key = st.text_input("Your Gemini API key (optional)", type="password",
                            help="Use your own free quota. It is not saved by this app.")
    st.caption("On the free tier, Google may use what you type to improve its products. "
               "Avoid private information.")

with st.form("research"):
    topic = st.text_input("What should I research?", max_chars=200,
                          placeholder="e.g. Solar energy adoption in Pakistan")
    submitted = st.form_submit_button("Write report", type="primary", width="stretch")

if submitted:
    topic = topic.strip()
    api_key = own_key.strip() or secret_key()
    wait = 30 - (time.time() - st.session_state.last_run)
    if len(topic) < 4:
        st.warning("Enter a topic with at least 4 characters.")
    elif not api_key:
        st.error("No API key found. Paste one in the sidebar, or add GEMINI_API_KEY to secrets.")
    elif wait > 0 and not own_key:
        st.info(f"Please wait {int(wait) + 1} seconds, then try again.")
    else:
        with st.status("Researching…", expanded=True) as status:
            try:
                st.write("Searching the web")
                sources = cached_search(topic)
                st.write(f"Found {len(sources)} sources. Writing your report")
                st.session_state.last_run = time.time()
                words = {"Short": 400, "Standard": 800, "Detailed": 1400}[length]
                order = [first] + [m for m in MODELS if m != first]
                report, model = write_report(
                    api_key, topic, sources, words, order,
                    on_switch=lambda m: st.write(f"{m} is unavailable. Trying another model"),
                )
                st.session_state.history.insert(
                    0, {"topic": topic, "report": report, "model": model, "sources": sources})
                del st.session_state.history[5:]
                status.update(label="Report ready", state="complete", expanded=False)
            except Exception as error:
                status.update(label="Report not created", state="error")
                text = str(error)
                if text == "NO_RESULTS":
                    st.error("The search returned nothing. Wait a minute or reword the topic.")
                elif text == "ALL_MODELS_BUSY":
                    st.error("All free models are at their limit. Try later or use your own key.")
                elif "API_KEY_INVALID" in text or "API key not valid" in text:
                    st.error("That API key was rejected. Copy it again from Google AI Studio.")
                else:
                    print(f"Report error: {error!r}")  # visible in Streamlit Cloud logs
                    st.error("Something went wrong. Open 'Manage app' to read the logs.")

history = st.session_state.history
if not history:
    st.caption("Your reports will appear here. They stay until you close or refresh the page.")
else:
    index = 0
    if len(history) > 1:
        index = st.selectbox("Your reports", range(len(history)),
                             format_func=lambda i: history[i]["topic"])
    item = history[index]
    links = "\n".join(
        f"{n}. [{s['title'].translate(str.maketrans('', '', '[]'))}](<{s['url']}>)"
        for n, s in enumerate(item["sources"], 1))
    report_tab, source_tab = st.tabs(["Report", f"Sources ({len(item['sources'])})"])
    with report_tab:
        with st.container(border=True):
            st.markdown(item["report"])
        st.caption(f"Written by {item['model']}. AI can make mistakes, so check key facts.")
        slug = re.sub(r"[^a-z0-9]+", "-", item["topic"].lower()).strip("-") or "report"
        st.download_button("Download report", f"{item['report']}\n\n## Sources\n\n{links}\n",
                           file_name=f"{slug}.md", mime="text/markdown",
                           on_click="ignore", width="stretch")
    with source_tab:
        st.markdown(links)
