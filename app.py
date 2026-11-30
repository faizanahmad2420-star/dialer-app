import streamlit as st
from supabase import create_client

st.set_page_config(page_title="Dialer Leads", layout="centered")

# --- Hide menu and block text selection / right click ---
st.markdown("""
<style>
#MainMenu, header, footer {visibility: hidden;}
* {
  -webkit-user-select: none;
  -moz-user-select: none;
  user-select: none;
}
/* allow copying only from the phone box */
.phone-box {
  -webkit-user-select: all;
  user-select: all;
  font-size: 36px;
  font-weight: bold;
  padding: 16px;
  border: 2px solid #888;
  border-radius: 8px;
  text-align: center;
}
</style>
<script>
document.addEventListener('contextmenu', e => e.preventDefault());
</script>
""", unsafe_allow_html=True)

db = create_client(st.secrets["SUPABASE_URL"], st.secrets["SUPABASE_KEY"])
AGENTS = dict(st.secrets["AGENTS"])  # e.g. {"ali": "pass1", "sara": "pass2"}

# --- Login ---
if "agent" not in st.session_state:
    st.title("Agent Login")
    user = st.text_input("Username")
    pwd = st.text_input("Password", type="password")
    if st.button("Login"):
        if user in AGENTS and AGENTS[user] == pwd:
            st.session_state.agent = user
            st.rerun()
        else:
            st.error("Wrong username or password")
    st.stop()

agent = st.session_state.agent
st.write(f"Logged in as: {agent}")

# --- Fetch ONE lead for this agent ---
def get_next_lead():
    res = (db.table("leads")
             .select("id,name,phone,email")
             .eq("assigned_to", agent)
             .eq("status", "new")
             .order("id")
             .limit(1)
             .execute())
    return res.data[0] if res.data else None

if "lead" not in st.session_state:
    st.session_state.lead = get_next_lead()
    if st.session_state.lead:
        db.table("view_log").insert({
            "agent": agent,
            "lead_id": st.session_state.lead["id"]
        }).execute()

lead = st.session_state.lead

if lead is None:
    st.success("No more leads assigned to you.")
    st.stop()

st.subheader(lead["name"] or "")
st.markdown(f'<div class="phone-box">{lead["phone"]}</div>', unsafe_allow_html=True)

# --- Mark result and move to next ---
result = st.selectbox("Call result",
    ["called", "no answer", "not interested", "interested", "wrong number"])

if st.button("Save and Next"):
    db.table("leads").update({"status": result}).eq("id", lead["id"]).execute()
    del st.session_state["lead"]
    st.rerun()
