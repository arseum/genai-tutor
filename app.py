import json

import streamlit as st

from genai_tutor.config import Settings
from genai_tutor.content import Library
from genai_tutor.provider import ProviderError
from genai_tutor.session import TutorSession
from genai_tutor.skills import ERRORS


def start_session(name, generate_exercises):
    if "session" in st.session_state:
        st.session_state.session.close()
        del st.session_state["session"]
        del st.session_state["reply"]
    session = TutorSession(Settings(generate_exercises=generate_exercises))
    reply = session.start(name)
    st.session_state.session = session
    st.session_state.reply = reply
    st.session_state.messages = [("assistant", reply["text"])]
    st.session_state.turn = st.session_state.get("turn", 0) + 1


def send_answer(answer):
    reply = st.session_state.session.answer(answer)
    st.session_state.reply = reply
    st.session_state.messages.append(("user", answer))
    st.session_state.messages.append(("assistant", reply["text"]))
    st.session_state.turn += 1


def show_profile(profile):
    st.subheader("Profil")
    library = Library(Settings().data_dir)
    for concept in library.concepts:
        if concept.id in profile["mastery"]:
            value = profile["mastery"][concept.id]
            st.progress(value, text=f"{concept.title} : {value:.0%}")
        else:
            st.caption(f"{concept.title} : pas encore évalué")
    if profile["errors"]:
        st.subheader("Erreurs rencontrées")
        for tag, count in profile["errors"].items():
            st.write(f"- {ERRORS[tag][0]} ({count})")


def show_sidebar():
    with st.sidebar:
        name = st.text_input("Prénom", placeholder="sans espace")
        generate_exercises = st.toggle("Exercices générés par le modèle", value=True)
        if st.button("Commencer ou reprendre", type="primary"):
            try:
                with st.spinner("Le tuteur se prépare..."):
                    start_session(name, generate_exercises)
            except (ValueError, ProviderError) as error:
                st.error(str(error))
        if "reply" in st.session_state:
            show_profile(st.session_state.reply["profile"])


def show_messages():
    for role, text in st.session_state.messages:
        with st.chat_message(role):
            if role == "user":
                st.code(text, language="python")
            else:
                st.markdown(text)


def show_answer_form(reply):
    turn = st.session_state.turn
    starter = reply["exercise"]["starter"]
    with st.form(f"form_{turn}"):
        answer = st.text_area("Ton code, ou une question", value=starter, height=220, key=f"answer_{turn}")
        submitted = st.form_submit_button("Envoyer")
    if submitted:
        if answer.strip() == starter.strip():
            answer = ""
        try:
            with st.spinner("Le tuteur corrige..."):
                send_answer(answer)
        except (RuntimeError, ProviderError) as error:
            st.error(str(error))
        else:
            st.rerun()


def show_tutor():
    reply = st.session_state.reply
    show_messages()
    if not reply["finished"]:
        show_answer_form(reply)
    elif reply["type"] == "escalation":
        st.warning("Session terminée : demande l'aide de ton enseignant.")
    else:
        st.success("Session terminée.")


def show_trace():
    events = st.session_state.reply["trace"]
    rows = []
    for event in events:
        details = {key: value for key, value in event.items() if key not in ("t", "node", "event")}
        rows.append(
            {
                "temps (s)": event["t"],
                "nœud": event["node"],
                "événement": event["event"],
                "détails": json.dumps(details, ensure_ascii=False, default=str),
            }
        )
    st.dataframe(rows, hide_index=True)
    lines = "\n".join(json.dumps(event, ensure_ascii=False, default=str) for event in events)
    st.download_button("Télécharger la trace", lines, file_name="trace.jsonl")


st.set_page_config(page_title="Tuteur Python", page_icon="🐍")
st.title("Tuteur Python adaptatif")
show_sidebar()
if "reply" in st.session_state:
    tutor_tab, trace_tab = st.tabs(["Tuteur", "Trace"])
    with tutor_tab:
        show_tutor()
    with trace_tab:
        show_trace()
else:
    st.info("Entre ton prénom à gauche puis clique sur « Commencer ou reprendre ».")
