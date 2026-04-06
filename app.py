import uuid
import streamlit as st
from main import chat

st.set_page_config(page_title="Customer Service", page_icon="🎧", layout="wide")
st.title("🎧 Customer Service Swarm")
st.caption("Decentralized swarm: Sales, Support, and Billing agents with automatic handoffs")

with st.sidebar:
    st.header("Demo Orders")
    st.markdown(
        """
| Order # | Product | Status | Amount |
|---------|---------|--------|--------|
| 12345 | Wireless Headphones | delivered | $79.99 |
| 12346 | USB-C Cable | shipped | $12.99 |
| 12347 | Laptop Stand | processing | $45.00 |
        """
    )
    st.divider()
    st.header("Example Requests")
    examples = [
        "I need a refund for order #12345, the product was defective",
        "What is the status of order #12346?",
        "My laptop stand (order #12347) hasn't arrived yet",
        "I have a technical issue with my headphones",
    ]
    for ex in examples:
        if st.button(ex, use_container_width=True):
            st.session_state.messages.append({"role": "user", "content": ex})
            st.rerun()

    st.divider()
    if st.button("New Session", use_container_width=True):
        st.session_state.messages = []
        st.session_state.thread_id = str(uuid.uuid4())
        st.rerun()

# Initialize session state
if "messages" not in st.session_state:
    st.session_state.messages = []
if "thread_id" not in st.session_state:
    st.session_state.thread_id = str(uuid.uuid4())

# Render chat history
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

# Handle pending user message (from sidebar button click)
if st.session_state.messages and st.session_state.messages[-1]["role"] == "user":
    last = st.session_state.messages[-1]["content"]
    with st.chat_message("user"):
        st.markdown(last)
    with st.chat_message("assistant"):
        with st.spinner("Connecting to the right agent..."):
            try:
                response = chat(last, thread_id=st.session_state.thread_id)
                st.markdown(response)
                st.session_state.messages.append({"role": "assistant", "content": response})
            except Exception as e:
                st.error(f"Error: {e}")

# Chat input
if prompt := st.chat_input("How can we help you today?"):
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)
    with st.chat_message("assistant"):
        with st.spinner("Connecting to the right agent..."):
            try:
                response = chat(prompt, thread_id=st.session_state.thread_id)
                st.markdown(response)
                st.session_state.messages.append({"role": "assistant", "content": response})
            except Exception as e:
                st.error(f"Error: {e}")
