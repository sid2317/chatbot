"""Thumbline Practice Coach: a small RAG chatbot (Streamlit + Gemini)."""
from pathlib import Path

import streamlit as st
from ddgs import DDGS
from google import genai
from google.genai import types

CHAT_MODEL = "gemini-3.5-flash-lite"
EMBED_MODEL = "gemini-embedding-2"
TOP_K = 4
HERE = Path(__file__).parent

ROUTING = """
You are given excerpts from the knowledge file. If the question is about guitar
or music theory and the excerpts and web results do not answer it, and no web
results have been provided yet, reply with exactly: SEARCH: <short search query>
Off-topic, copyright, pain, billing and scheduling questions never need a search.
"""


@st.cache_resource
def get_client():
    return genai.Client(api_key=st.secrets["GEMINI_API_KEY"])


def embed(text):
    result = get_client().models.embed_content(model=EMBED_MODEL, contents=text)
    return result.embeddings[0].values


def similarity(a, b):
    dot = sum(x * y for x, y in zip(a, b))
    norm = (sum(x * x for x in a) * sum(y * y for y in b)) ** 0.5
    return dot / norm if norm else 0.0


@st.cache_resource
def build_index():
    """Split the knowledge file by section and embed each section once."""
    text = (HERE / "knowledge.md").read_text(encoding="utf-8")
    sections = [s.strip() for s in text.split("\n## ")[1:]]
    return [(s.split("\n")[0], s, embed(s)) for s in sections]


def retrieve(question):
    query = embed(question)
    ranked = sorted(build_index(), key=lambda c: similarity(query, c[2]), reverse=True)
    return [(title, body) for title, body, _ in ranked[:TOP_K]]


def web_search(query):
    try:
        return list(DDGS().text(query, max_results=4))
    except Exception:
        return []


def generate(prompt):
    system = (HERE / "instructions.md").read_text(encoding="utf-8") + ROUTING
    response = get_client().models.generate_content(
        model=CHAT_MODEL,
        contents=prompt,
        config=types.GenerateContentConfig(system_instruction=system, temperature=0.2),
    )
    return (response.text or "").strip()


def answer(question, history):
    previous = [m["content"] for m in history if m["role"] == "user"][-1:]
    sections = retrieve(" ".join(previous + [question]))
    excerpts = "\n\n".join(f"[{title}]\n{body}" for title, body in sections)
    chat = "\n".join(f'{m["role"]}: {m["content"]}' for m in history[-6:])
    prompt = f"Conversation so far:\n{chat}\n\nKnowledge file excerpts:\n{excerpts}\n\nQuestion: {question}"

    reply, links = generate(prompt), []
    if reply.startswith("SEARCH:"):
        results = web_search(reply.removeprefix("SEARCH:").strip())
        links = [(r["title"], r["href"]) for r in results]
        web = "\n\n".join(f'{r["title"]} ({r["href"]})\n{r["body"]}' for r in results)
        reply = generate(f"{prompt}\n\nWeb results:\n{web or 'No results found.'}")
        if reply.startswith("SEARCH:"):
            reply = "I could not find a reliable answer. Please ask your teacher."
    return reply, sections, links


def show(message):
    with st.chat_message(message["role"]):
        st.markdown(message["content"])
        if message.get("links"):
            st.markdown("**Web results checked:**\n" + "\n".join(f"- [{t}]({u})" for t, u in message["links"]))
        if message.get("sections"):
            with st.expander("Retrieved from the knowledge file"):
                for _, body in message["sections"]:
                    st.text(body)


st.title("Thumbline Practice Coach")
st.caption("Fingerstyle guitar help for students of Thumbline Academy (a fictional school). Do not enter personal information.")

st.session_state.setdefault("messages", [])
for m in st.session_state.messages:
    show(m)

question = st.chat_input("Ask about your practice", max_chars=500)
if question:
    show({"role": "user", "content": question})
    try:
        with st.spinner("Looking it up..."):
            reply, sections, links = answer(question, st.session_state.messages)
    except Exception as error:
        print(f"Request failed: {error}")
        st.error("The coach could not answer. It may have hit the free usage limit. Please try again in a minute.")
    else:
        message = {"role": "assistant", "content": reply, "sections": sections, "links": links}
        st.session_state.messages += [{"role": "user", "content": question}, message]
        show(message)
