"""The chat app for your document assistant.

Run it from the terminal:
    streamlit run streamlit_app.py

The app does no searching or answering itself. It calls answer_question in
assistant.py, the same function the tests use, so the assistant
you test is the one that is live.
"""

import streamlit as st

from assistant import answer_question
from helpers import config, pinecone_calls
from pipeline.generate import build_prompt

# Read the title and other settings from settings.toml.
# The wide layout gives the chat more room beside the sidebar.
settings = config.settings
st.set_page_config(
    page_title=settings.app_title,
    page_icon="📚",
    layout="wide",
)


# Each topic supplies its document buttons, starter questions and practice quiz.
# A quiz contains the question, answer choices, correct choice and explanation.
# The filenames also populate the dropdown when PDFs are absent on Streamlit Cloud.
TOPICS = {
    "NumPy": {
        "files": ["numpy-user.pdf", "numpy-ref.pdf"],
        "questions": [
            "Which NumPy attribute returns the total number of array elements?",
            "How does the shape of a NumPy array differ from its size?",
        ],
        "quiz": (
            "What is the size of a 2 by 3 array?",
            ["2", "3", "6"],
            "6",
            "There are two rows of three elements.",
        ),
    },
    "Python": {
        "files": ["thinkpython2.pdf", "ScipyLectures-simple.pdf"],
        "questions": [
            "Which Python list method adds an element to the end of a list?",
            "How do you assign a value to a Python variable?",
        ],
        "quiz": (
            "Which list method adds one item at the end?",
            ["append", "sort", "pop"],
            "append",
            "append adds its argument as one new item.",
        ),
    },
    "Statistics": {
        "files": ["thinkstats2.pdf", "thinkbayes.pdf", "ahss_direct_download.pdf"],
        "questions": [
            "What is the probability of a hypothesis before observing data called?",
            "How does a posterior probability differ from a prior probability?",
        ],
        "quiz": (
            "Which probability describes a belief before observing data?",
            ["Prior", "Posterior"],
            "Prior",
            "The prior represents belief before updating with observations.",
        ),
    },
    "R": {
        "files": ["R-intro.pdf", "R-data.pdf", "R-FAQ.pdf", "R-lang.pdf"],
        "questions": [
            "How do you create a vector in R?",
            "How do you read a data table into R?",
        ],
        "quiz": (
            "Which R expression makes a two-element numeric vector?",
            ["c(1, 2)", "1 + 2"],
            "c(1, 2)",
            "c combines the two numbers into a vector.",
        ),
    },
}


# ---------- Index check and answer display ----------

@st.cache_data(ttl=600)
def index_problem():
    """Check that the index exists and uses the configured embedding model."""
    # A successful check can be reused for ten minutes across Streamlit reruns.
    return pinecone_calls.check_embed_model()


def show_turn(turn):
    """Display one stored question and answer, including its cited passages."""
    with st.chat_message("user"):
        st.write(turn["question"])

    with st.chat_message("assistant"):
        answer = turn["answer"]
        st.markdown(answer.text)

        if answer.sources:
            with st.expander("View source"):
                # where() returns a reference such as "numpy-user.pdf#3-4".
                # dict.fromkeys removes duplicate references and keeps their order.
                references = dict.fromkeys(source.where() for source in answer.sources)

                for reference in references:
                    filename, pages = reference.rsplit("#", 1)
                    st.markdown(f"**{filename}** · p. {pages}")

                    # Multiple retrieved chunks can share a page range.
                    # Display each matching excerpt under the same citation.
                    for chunk in turn["chunks"]:
                        if chunk.where() == reference:
                            st.text(chunk.text)


# ---------- Chat history and navigation ----------

# Streamlit reruns this file after a widget interaction. Session state keeps
# the visitor's conversations and current selections available between reruns.
state = st.session_state

if "chats" not in state:
    # Each entry in chats is a list of turns. chat_id selects the active list.
    # If the earlier UI left turns in this session, use them as the first chat.
    state.chats = [list(state.get("turns", []))]
    state.chat_id = 0
    state.topic = "NumPy"
    state.screen = "Ask"


def open_chat(index):
    """Switch to an existing conversation and display its messages."""
    state.chat_id = index
    state.screen = "Ask"


def new_chat():
    """Start a conversation, reusing the current one if it is already empty."""
    if state.chats[state.chat_id]:
        state.chats.append([])
        open_chat(len(state.chats) - 1)
    else:
        state.screen = "Ask"


def ask(question):
    """Queue a suggested question for the same pipeline used by typed questions."""
    # Button callbacks run before the next rerun. The Ask screen reads this
    # pending question once it is ready to submit it.
    state.pending_question = question
    state.screen = "Ask"


def browse_topic():
    """Open the topic browser after the sidebar topic changes."""
    state.screen = "Browse topics"


def choose_document(filename):
    """Select a PDF in the sidebar dropdown and return to the chat."""
    # "document" is the widget key used by the Search in dropdown below.
    state.document = filename
    state.screen = "Ask"


# ---------- Configuration and available documents ----------

missing = config.missing_values()
if missing:
    st.error(f"Missing settings: {', '.join(missing)}. Check your app secrets or .env.")
    st.stop()

turns = state.chats[state.chat_id]

# Count completed questions across this visitor's chats, so starting another
# conversation preserves the per-visit limit from settings.toml.
limit_reached = sum(map(len, state.chats)) >= settings.max_questions_per_visit

# Combine the topic catalogue with any PDFs present in the configured folder.
# The set removes duplicates. Pinecone supplies the indexed text at search time.
documents = {
    filename
    for topic in TOPICS.values()
    for filename in topic["files"]
}
document_folder = config.ROOT / settings.documents_folder
documents.update(path.name for path in document_folder.glob("*.pdf"))


# ---------- Sidebar ----------

with st.sidebar:
    st.button("＋ New chat", type="primary", on_click=new_chat, use_container_width=True)

    # The visible label "All documents" corresponds to the Python value None.
    # A selected filename is passed to answer_question as the retrieval filter.
    source = st.selectbox(
        "Search in",
        [None, *sorted(documents)],
        key="document",
        format_func=lambda filename: filename or "All documents",
    )

    # The topic controls starter questions and quizzes. The PDF dropdown
    # independently controls which documents the assistant searches.
    st.radio("Topics", list(TOPICS), key="topic", on_change=browse_topic)

    st.subheader("Recent chats")

    # Show the most recently created chats first. Use each chat's first
    # question as its label and its index as a unique button key.
    for index in reversed(range(len(state.chats))):
        history = state.chats[index]
        if history:
            st.button(
                history[0]["question"],
                key=f"chat_{index}",
                on_click=open_chat,
                args=(index,),
            )


# ---------- Main navigation and topic browser ----------

topic = TOPICS[state.topic]
prompts = topic["questions"]

st.title(settings.app_title)
screen = st.segmented_control(
    "Navigation",
    ["Ask", "Browse topics"],
    key="screen",
    label_visibility="collapsed",
)

if screen == "Browse topics":
    st.subheader(state.topic)
    st.caption("Choose a document to search")

    # Clicking a filename selects that PDF and opens the Ask screen.
    for filename in topic["files"]:
        st.button(filename, on_click=choose_document, args=(filename,))

    st.subheader("Starter questions")
    for prompt in prompts:
        st.button(prompt, on_click=ask, args=(prompt,), disabled=limit_reached)

    # Finish this rerun here so chat controls only appear on the Ask screen.
    st.stop()


# ---------- Ask screen ----------

# Redisplay stored answers when the visitor changes a widget or reopens a chat.
# The retrieved chunks were saved with each turn, so citations can reopen too.
for turn in turns:
    show_turn(turn)

if limit_reached:
    st.info("You've reached the question limit for this visit.")
    st.stop()

if turns:
    st.caption("Explore next")
    related, practice = st.columns(2)

    # Suggest a question from the selected topic that differs from the last
    # question in the conversation. Use the first prompt as a fallback.
    next_prompt = next(
        (prompt for prompt in prompts if prompt != turns[-1]["question"]),
        prompts[0],
    )
    related.button(next_prompt, on_click=ask, args=(next_prompt,))

    # The quiz is checked locally using the answer in TOPICS.
    # index=None leaves every choice unselected until the visitor picks one.
    with practice.expander(f"Quiz me on {state.topic}"):
        question_text, options, correct, explanation = topic["quiz"]
        choice = st.radio(
            question_text,
            options,
            index=None,
            key=f"quiz_{state.chat_id}_{state.topic}",
        )
        if choice == correct:
            st.success(f"Correct. {explanation}")
        elif choice:
            st.info("Try again.")
else:
    # An empty conversation starts with clickable example questions.
    st.caption("Choose a starter question or ask your own.")
    for prompt in prompts:
        st.button(prompt, on_click=ask, args=(prompt,))


# ---------- Submit a question ----------

typed = st.chat_input(f"Ask about {source or 'your documents'}…")

# pop() reads and removes a queued button question. This prevents the same
# question from being submitted again on the next Streamlit rerun.
question = state.pop("pending_question", None) or typed

if question:
    try:
        with st.spinner("Searching your documents…"):
            # Delay the remote index check until the first question. Visitors
            # can open the UI and browse topics before contacting Pinecone.
            problem = index_problem()
            if problem:
                # Allow the next submission to check again if the index is fixed.
                index_problem.clear()
                st.error(problem)
                st.stop()

            # The pipeline retrieves relevant chunks and generates the answer.
            # Each request uses this question and the currently selected PDF.
            answer, chunks = answer_question(question, source=source)

    except (Exception, SystemExit) as error:
        st.error(f"Couldn't answer “{question}”: {error}")
        st.stop()

    # Save the completed turn before rerunning. show_turn() will display it
    # from history, and the visitor can reopen its sources later in this chat.
    turns.append({"question": question, "answer": answer, "chunks": chunks})
    st.rerun()