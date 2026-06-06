from __future__ import annotations

import html
import random

import gradio as gr

from analytics.logs import load_session_logs, summarize_session_logs
from analytics.plots import build_latency_figure, build_mode_figure
from config import APP_TAGLINE, APP_TITLE, load_css
from modes.debate import run_debate, run_debate_streaming
from modes.mirror import end_mirror_session, send_mirror_message, start_mirror_session, toggle_mirror_advisor
from models.client import ModelClient
from models.schemas import DebateResult, DebateTurn, MirrorResult, MirrorSession, Trait
from prompt_samples import DEBATE_TOPICS, MIRROR_DESCRIPTIONS


def render_result_card(label: str, who: str, body: str, variant: str = "for") -> str:
    return (
        f'<div class="result-card {html.escape(variant)}">'
        f'<div class="card-label"><span>{html.escape(label)}</span><span class="who {html.escape(variant)}">{html.escape(who)}</span></div>'
        f'<div class="card-body">{html.escape(body)}</div>'
        f"</div>"
    )


def render_traits_html(traits: list[Trait]) -> str:
    if not traits:
        return '<div class="traits-reveal"><em>No traits yet. Run Mirror Mode to surface them.</em></div>'
    items = "".join(
        f'<span class="tag">{html.escape(trait.name)} → {html.escape(trait.inversion)}</span>'
        for trait in traits
    )
    evidence = "".join(
        f"<div class='key'>{html.escape(trait.name)}</div><em>{html.escape(trait.evidence)}</em>"
        for trait in traits
    )
    return f'<div class="traits-reveal">{items}{evidence}</div>'


def render_advisor_html(advisors: list) -> str:
    if not advisors:
        return '<div class="advisor-card placeholder">Bad advisor is off. Turn it on for one more layer of delightful trouble.</div>'
    cards = []
    for advisor in advisors:
        cards.append(
            "<div class='advisor-card'>"
            f"<div class='name'>{html.escape(advisor.name)}</div>"
            f"<div class='body'>{html.escape(advisor.advice)}</div>"
            "</div>"
        )
    return "".join(cards)


def render_debate_result(result: DebateResult) -> tuple[str, str]:
    transcript_card = render_debate_transcript(result.transcript)
    judge_card = render_result_card("judge", "meta-summary", result.judge_summary, "mirror")
    return transcript_card, judge_card


def render_debate_transcript(transcript: list[DebateTurn]) -> str:
    if not transcript:
        return '<div class="debate-transcript empty"><div class="card-body placeholder">The debate transcript will appear here.</div></div>'

    grouped_turns: dict[int, list[DebateTurn]] = {}
    for turn in transcript:
        grouped_turns.setdefault(turn.round_index, []).append(turn)

    round_blocks: list[str] = []
    for round_index, turns in grouped_turns.items():
        turn_cards = []
        for turn in turns:
            side = "for" if turn.speaker.lower() == "for" else "against"
            turn_cards.append(
                "<article class='debate-turn "
                + html.escape(side)
                + "'>"
                + "<div class='debate-turn-head'>"
                + f"<span>{html.escape(turn.speaker)}</span>"
                + f"<em>{html.escape(turn.persona)}</em>"
                + "</div>"
                + f"<div class='debate-turn-body'>{html.escape(turn.content)}</div>"
                + "</article>"
            )

        round_blocks.append(
            "<section class='debate-round'>"
            + f"<div class='debate-round-label'>round {round_index}</div>"
            + "<div class='debate-round-grid'>"
            + "".join(turn_cards)
            + "</div>"
            + "</section>"
        )

    return f"<div class='debate-transcript'>{''.join(round_blocks)}</div>"


def render_mirror_result(result: MirrorResult) -> tuple[str, str, str]:
    traits_card = render_traits_html(result.traits)
    alter_ego_card = render_result_card("alter ego", "mirror mode", result.alter_ego, "mirror")
    advisor_card = render_advisor_html(result.advisors)
    return traits_card, alter_ego_card, advisor_card


def render_analytics():
    dataframe = load_session_logs()
    summary = summarize_session_logs()
    mode_figure = build_mode_figure(dataframe)
    latency_figure = build_latency_figure(dataframe)
    summary_html = (
        "<div class='traits-reveal'>"
        f"<div class='key'>runs</div><em>{summary['runs']}</em>"
        f"<div class='key'>modes</div><em>{html.escape(str(summary['modes']))}</em>"
        "</div>"
    )
    return summary_html, mode_figure, latency_figure


def build_header() -> str:
    return f"""
    <div class="topbar-row">
      <div class="topbar-left">
        <div class="brand">{APP_TITLE}<span class="dot">.</span></div>
        <div class="tagline">{APP_TAGLINE}</div>
      </div>
      <div class="helper">debate, reflect, invert, repeat</div>
    </div>
    """


def build_app() -> gr.Blocks:
    client = ModelClient()
    css = load_css()

    with gr.Blocks(title=APP_TITLE) as demo:
        gr.HTML(build_header())

        with gr.Tabs():
            with gr.Tab("Debate"):
                gr.HTML('<div class="section-label"><span class="num">01</span><span class="lbl">debate mode</span></div>')
                gr.HTML('<div class="helper">write one topic. let two personalities fight over it.</div>')

                with gr.Column(elem_classes=["debate-stack"]):
                    topic = gr.Textbox(
                        label="TOPIC",
                        placeholder="Should cities be car-free?",
                        lines=2,
                        elem_classes=["line-input", "debate-topic"],
                    )
                    random_topic_btn = gr.Button("random topic", elem_id="random-debate-btn")
                    random_topic_btn.click(
                        fn=lambda: random.choice(DEBATE_TOPICS),
                        outputs=topic,
                    )

                    with gr.Row(elem_classes=["persona-row"]):
                        with gr.Column(elem_classes=["persona-col"]):
                            for_persona = gr.Dropdown(
                                label="FOR PERSONA",
                                choices=["idealist strategist", "wry optimist", "precision maximalist", "chaos gremlin"],
                                value="idealist strategist",
                            )
                        with gr.Column(elem_classes=["persona-col"]):
                            against_persona = gr.Dropdown(
                                label="against persona",
                                choices=["skeptical engineer", "tiny accountant", "skeptical poet", "bureaucratic realist"],
                                value="skeptical engineer",
                            )

                with gr.Accordion("advanced debate settings", open=False):
                    with gr.Column(elem_classes=["advanced-stack"]):
                        max_rounds = gr.Slider(1, 10, value=5, step=1, label="max rounds")
                        aggression = gr.Slider(1, 10, value=6, step=1, label="aggression")
                        rigor = gr.Slider(1, 10, value=7, step=1, label="rigor")
                        judge_enabled = gr.Checkbox(value=True, label="include neutral summary", elem_classes=["judge-toggle"])

                debate_button = gr.Button("launch debate", elem_id="debate-btn")

                transcript_output = gr.HTML('<div class="debate-transcript empty"><div class="card-body placeholder">The debate transcript will appear here.</div></div>')
                judge_output = gr.HTML(render_result_card("judge", "waiting", "The neutral summary will appear here.", "mirror"))

                def _run_debate_stream(topic, for_persona, against_persona, max_rounds, aggression, rigor, judge_enabled):
                    if not topic or not topic.strip():
                        yield (
                            '<div class="debate-transcript empty"><div class="card-body placeholder">Enter a topic to start the debate.</div></div>',
                            render_result_card("judge", "waiting", "The neutral summary will appear here.", "mirror"),
                        )
                        return

                    for result in run_debate_streaming(
                        topic=topic,
                        for_persona=for_persona,
                        against_persona=against_persona,
                        max_rounds=int(max_rounds),
                        aggression=int(aggression),
                        rigor=int(rigor),
                        summary_enabled=bool(judge_enabled),
                        client=client,
                    ):
                        transcript_html, judge_html = render_debate_result(result)
                        yield transcript_html, judge_html

                debate_button.click(
                    fn=_run_debate_stream,
                    inputs=[topic, for_persona, against_persona, max_rounds, aggression, rigor, judge_enabled],
                    outputs=[transcript_output, judge_output],
                )

            with gr.Tab("Mirror"):
                gr.HTML('<div class="section-label"><span class="num">02</span><span class="lbl">mirror mode</span></div>')
                gr.HTML('<div class="helper">describe yourself. your mirror will emerge and talk back.</div>')

                # Session state: persona, history, flags, summary, traits
                mirror_session = gr.State({
                    "persona": "",
                    "history": [],
                    "is_bad_advisor": False,
                    "is_ended": False,
                    "summary": "",
                    "traits": [],
                })

                # --- SETUP AREA ---
                with gr.Column(visible=True) as mirror_setup_col:
                    mirror_setup_input = gr.Textbox(
                        label="describe yourself",
                        placeholder="I tend to overthink decisions. I value honesty but avoid conflict...",
                        lines=3,
                        elem_classes=["line-input", "debate-topic"],
                    )
                    random_mirror_btn = gr.Button("random description", elem_id="random-mirror-btn")
                    random_mirror_btn.click(
                        fn=lambda: random.choice(MIRROR_DESCRIPTIONS),
                        outputs=mirror_setup_input,
                    )
                    with gr.Accordion("session tweaks", open=False):
                        with gr.Column(elem_classes=["advanced-stack"]):
                            mirror_inversion = gr.Slider(1, 5, value=2, step=1, label="inversion depth")
                            mirror_reveal = gr.Checkbox(value=True, label="reveal latent traits")
                            mirror_bad_advisor = gr.Checkbox(value=False, label="enable bad advisor")
                    start_session_btn = gr.Button("start mirror session", elem_id="mirror-btn")

                # --- CHAT AREA ---
                with gr.Column(visible=False) as mirror_chat_col:
                    # Header row: title + toggle only
                    with gr.Row(elem_classes=["persona-row"]):
                        gr.HTML('<div class="session-title">mirror session</div>')
                        bad_advisor_toggle = gr.Checkbox(label="bad advisor", value=False)

                    # Traits panel (only visible when reveal_traits was checked at setup)
                    mirror_traits_html = gr.HTML(elem_classes=["mirror-traits-panel"])

                    mirror_chatbot = gr.Chatbot(
                        elem_classes=["mirror-chat"],
                        height=420,
                        show_label=False,
                    )

                    # Input + send row
                    with gr.Row(elem_classes=["mirror-send-row"]):
                        mirror_msg = gr.Textbox(
                            show_label=False,
                            placeholder="say something to your mirror...",
                            lines=1,
                            scale=8,
                            elem_classes=["line-input", "mirror-msg-input"],
                        )
                        send_btn = gr.Button("send", scale=1, elem_classes=["mirror-send-btn"])

                    # End session — bottom of chat area
                    with gr.Row():
                        end_session_btn = gr.Button("end session", elem_classes=["clear-btn", "mirror-end-btn"])

                # --- SUMMARY AREA ---
                with gr.Column(visible=False) as mirror_summary_col:
                    mirror_summary_html = gr.HTML()
                    new_session_btn = gr.Button("start new session", elem_id="mirror-btn")

                # ---- Event handlers ----

                def _format_history(history):
                    """Gradio 6 Chatbot expects {"role": "user"/"assistant", "content": "..."}"""
                    return [{"role": msg["role"], "content": msg["content"]} for msg in history]

                def _render_traits(traits):
                    if not traits:
                        return ""
                    items = "".join(
                        f'<span class="tag">{html.escape(t.name)} &rarr; {html.escape(t.inversion)}</span>'
                        for t in traits
                    )
                    return f'<div class="traits-reveal">{items}</div>'

                def _start_mirror(text, is_bad, inv_depth, reveal, state):
                    session = start_mirror_session(text, bool(is_bad), int(inv_depth), bool(reveal), client)
                    chat_history = _format_history([msg.model_dump() for msg in session.history])
                    traits_html = _render_traits(session.traits)
                    return (
                        chat_history,
                        session.model_dump(),
                        traits_html,
                        gr.update(visible=False),   # setup
                        gr.update(visible=True),    # chat
                        gr.update(visible=False),   # summary
                    )

                start_session_btn.click(
                    fn=_start_mirror,
                    inputs=[mirror_setup_input, mirror_bad_advisor, mirror_inversion, mirror_reveal, mirror_session],
                    outputs=[mirror_chatbot, mirror_session, mirror_traits_html, mirror_setup_col, mirror_chat_col, mirror_summary_col],
                )

                def _send_mirror(msg, state):
                    if not msg or not msg.strip():
                        return gr.update(), state, ""
                    session = send_mirror_message(msg, MirrorSession(**state), client)
                    chat_history = _format_history([msg.model_dump() for msg in session.history])
                    return chat_history, session.model_dump(), ""

                send_btn.click(
                    fn=_send_mirror,
                    inputs=[mirror_msg, mirror_session],
                    outputs=[mirror_chatbot, mirror_session, mirror_msg],
                )

                def _toggle_advisor(checked, state):
                    session = toggle_mirror_advisor(MirrorSession(**state), checked)
                    return session.model_dump()

                bad_advisor_toggle.change(
                    fn=_toggle_advisor,
                    inputs=[bad_advisor_toggle, mirror_session],
                    outputs=mirror_session,
                )

                def _end_mirror(state):
                    session = end_mirror_session(MirrorSession(**state), client)
                    chat_history = _format_history([msg.model_dump() for msg in session.history])
                    summary_body = html.escape(session.summary).replace("\n", "<br>")
                    summary_card = (
                        f'<div class="result-card mirror">'
                        f'<div class="card-label"><span>session summary</span><span class="who mirror">mirror mode</span></div>'
                        f'<div class="card-body">{summary_body}</div>'
                        f"</div>"
                    ) if session.summary else ""
                    return (
                        chat_history,
                        session.model_dump(),
                        summary_card,
                        gr.update(visible=False),      # chat
                        gr.update(visible=True),       # summary
                        gr.update(interactive=False),  # msg
                        gr.update(visible=False),      # send
                        gr.update(visible=False),      # end session
                    )

                end_session_btn.click(
                    fn=_end_mirror,
                    inputs=mirror_session,
                    outputs=[
                        mirror_chatbot, mirror_session, mirror_summary_html,
                        mirror_chat_col, mirror_summary_col,
                        mirror_msg, send_btn, end_session_btn,
                    ],
                )

                def _reset_mirror():
                    empty_state = {
                        "persona": "",
                        "history": [],
                        "is_bad_advisor": False,
                        "is_ended": False,
                        "summary": "",
                        "traits": [],
                    }
                    return (
                        [],                           # chatbot
                        empty_state,                  # state
                        "",                           # traits html
                        "",                           # summary html
                        gr.update(visible=True),      # setup
                        gr.update(visible=False),     # chat
                        gr.update(visible=False),     # summary
                        gr.update(value="", interactive=True),  # msg
                        gr.update(visible=True),      # send
                        gr.update(value=False),       # toggle
                        gr.update(visible=True),      # end session
                    )

                new_session_btn.click(
                    fn=_reset_mirror,
                    outputs=[
                        mirror_chatbot, mirror_session, mirror_traits_html, mirror_summary_html,
                        mirror_setup_col, mirror_chat_col, mirror_summary_col,
                        mirror_msg, send_btn, bad_advisor_toggle, end_session_btn,
                    ],
                )

            with gr.Tab("Analytics"):
                gr.HTML('<div class="section-label"><span class="num">03</span><span class="lbl">session analytics</span></div>')
                summary_output = gr.HTML()
                with gr.Row(elem_classes=["results-row"]):
                    mode_plot = gr.Plot(label="mode frequency")
                    latency_plot = gr.Plot(label="latency")
                refresh_analytics = gr.Button("refresh analytics", elem_id="debate-btn")

                refresh_analytics.click(fn=render_analytics, inputs=None, outputs=[summary_output, mode_plot, latency_plot])
                demo.load(fn=render_analytics, inputs=None, outputs=[summary_output, mode_plot, latency_plot])

        # Mirror-mode theming: set body[data-mode] based on active tab
        demo.load(
            fn=lambda: None,
            inputs=None,
            outputs=None,
            js="""
            () => {
                function setMode() {
                    const tabs = document.querySelectorAll('[role="tab"]');
                    let activeText = 'debate';
                    tabs.forEach(function(tab) {
                        if (tab.getAttribute('aria-selected') === 'true') {
                            activeText = tab.textContent.trim().toLowerCase();
                        }
                    });
                    if (activeText === 'mirror') {
                        document.body.setAttribute('data-mode', 'mirror');
                    } else {
                        document.body.removeAttribute('data-mode');
                    }
                }
                setMode();
                const tablist = document.querySelector('[role="tablist"]');
                if (tablist) {
                    tablist.addEventListener('click', function() {
                        setTimeout(setMode, 50);
                        setTimeout(setMode, 150);
                    });
                }
                const observer = new MutationObserver(function(mutations) {
                    mutations.forEach(function(mutation) {
                        if (mutation.type === 'attributes' && mutation.attributeName === 'aria-selected') {
                            setMode();
                        }
                    });
                });
                document.querySelectorAll('[role="tab"]').forEach(function(tab) {
                    observer.observe(tab, { attributes: true });
                });
            }
            """
        )

    demo._the_other_you_css = css  # keep the stylesheet available to the launcher
    return demo
