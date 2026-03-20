"""
7_AI_Assistant.py
─────────────────
Claude-powered CRM agent.
Ask questions in plain English — Claude queries the database and answers.

Examples:
  "How many members attended last Sunday?"
  "Show me all pending approvals"
  "Who was absent from the most recent service?"
  "Give me a summary of this week's attendance"
  "How many new seekers do we have today?"
"""

import streamlit as st
import anthropic
import json
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from auth import require_login, show_user_info_sidebar, current_campus_id, has_role
from database import (
    get_dashboard_stats,
    get_all_members,
    get_all_events,
    get_attendance_for_event,
    get_absent_members,
    get_recent_attendance_summary,
    get_all_campuses,
    get_attendance_count,
    get_visitors_for_event,
    count_new_seekers,
)

st.set_page_config(page_title="AI Assistant | Church CRM", page_icon="🤖", layout="wide")
require_login()
show_user_info_sidebar()

# ─────────────────────────────────────────────────────────────────────────────
# API KEY SETUP
# ─────────────────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("### 🔑 Claude API Key")
    api_key = st.text_input(
        "Enter your Anthropic API key",
        type="password",
        placeholder="sk-ant-...",
        help="Get your free API key at console.anthropic.com",
        key="api_key_input",
    )
    if not api_key:
        # fall back to environment variable
        api_key = os.environ.get("ANTHROPIC_API_KEY", "")
    if api_key:
        st.success("API key loaded ✓")
    else:
        st.warning("Enter your API key above to use the AI Assistant.")

    st.markdown("---")
    st.markdown("**Example questions:**")
    st.markdown("""
- How many members do we have?
- Show pending approvals
- Who attended last Sunday?
- Who was absent from the latest event?
- How many new seekers today?
- Give me an attendance trend summary
    """)

# ─────────────────────────────────────────────────────────────────────────────
# TOOL DEFINITIONS  (what Claude can call)
# ─────────────────────────────────────────────────────────────────────────────
CRM_TOOLS = [
    {
        "name": "get_dashboard_stats",
        "description": (
            "Returns key dashboard metrics: total approved members, "
            "today's attendance count, missing members, pending approvals, "
            "new seekers today, and number of events today. "
            "Use this for general overview questions."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "campus_id": {
                    "type": ["integer", "null"],
                    "description": "Filter by campus ID. Pass null for all campuses.",
                }
            },
            "required": [],
        },
    },
    {
        "name": "get_members",
        "description": (
            "Returns a list of church members. Can filter by status "
            "(Approved, Pending, Verified, Rejected) and campus. "
            "Use for questions about members, approvals, or member counts."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "status": {
                    "type": ["string", "null"],
                    "enum": ["Approved", "Pending", "Verified", "Rejected", None],
                    "description": "Member status to filter by. Pass null for all statuses.",
                },
                "campus_id": {
                    "type": ["integer", "null"],
                    "description": "Campus ID to filter by. Pass null for all campuses.",
                },
                "limit": {
                    "type": "integer",
                    "description": "Maximum number of members to return. Default 20.",
                    "default": 20,
                },
            },
            "required": [],
        },
    },
    {
        "name": "get_events",
        "description": (
            "Returns a list of church events (services, prayer meetings, etc.). "
            "Use for questions about events or when you need an event_id "
            "to look up attendance."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "campus_id": {
                    "type": ["integer", "null"],
                    "description": "Filter by campus ID. Pass null for all campuses.",
                },
                "limit": {
                    "type": "integer",
                    "description": "Maximum number of events to return. Default 10.",
                    "default": 10,
                },
            },
            "required": [],
        },
    },
    {
        "name": "get_event_attendance",
        "description": (
            "Returns the list of members who attended a specific event. "
            "Requires an event_id (get it from get_events first). "
            "Use for 'who attended X service?' questions."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "event_id": {
                    "type": "integer",
                    "description": "The ID of the event to look up attendance for.",
                }
            },
            "required": ["event_id"],
        },
    },
    {
        "name": "get_absent_members",
        "description": (
            "Returns the list of approved members who did NOT attend a specific event. "
            "Requires an event_id. Use for 'who was absent from X service?' questions."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "event_id": {
                    "type": "integer",
                    "description": "The ID of the event.",
                },
                "campus_id": {
                    "type": ["integer", "null"],
                    "description": "Filter by campus. Pass null for all campuses.",
                },
            },
            "required": ["event_id"],
        },
    },
    {
        "name": "get_attendance_trend",
        "description": (
            "Returns attendance numbers for the most recent events. "
            "Use for trend questions like 'how has attendance been this month?'"
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "campus_id": {
                    "type": ["integer", "null"],
                    "description": "Filter by campus. Pass null for all campuses.",
                },
                "limit": {
                    "type": "integer",
                    "description": "Number of recent events to include. Default 5.",
                    "default": 5,
                },
            },
            "required": [],
        },
    },
    {
        "name": "get_campuses",
        "description": "Returns the list of all church campuses with their IDs and names.",
        "input_schema": {
            "type": "object",
            "properties": {},
            "required": [],
        },
    },
]

# ─────────────────────────────────────────────────────────────────────────────
# TOOL EXECUTOR  (maps Claude's tool calls → database functions)
# ─────────────────────────────────────────────────────────────────────────────
def execute_tool(tool_name: str, tool_input: dict) -> str:
    """Run the requested tool and return a JSON string result."""
    try:
        if tool_name == "get_dashboard_stats":
            campus_id = tool_input.get("campus_id")
            result = get_dashboard_stats(campus_id=campus_id)
            return json.dumps(result)

        elif tool_name == "get_members":
            status = tool_input.get("status")
            campus_id = tool_input.get("campus_id")
            limit = tool_input.get("limit", 20)
            members = get_all_members(campus_id=campus_id, status=status)[:limit]
            # Return only key fields to keep context small
            simplified = [
                {
                    "id": m["id"],
                    "name": f"{m['first_name']} {m['last_name']}",
                    "phone": m.get("phone", "—"),
                    "email": m.get("email", "—"),
                    "status": m["status"],
                    "campus": m.get("campus_name", "—"),
                    "rfid_card": m.get("rfid_card_id", "Not issued"),
                    "registered": (m.get("created_at") or "")[:10],
                }
                for m in members
            ]
            return json.dumps({"count": len(simplified), "members": simplified})

        elif tool_name == "get_events":
            campus_id = tool_input.get("campus_id")
            limit = tool_input.get("limit", 10)
            events = get_all_events(campus_id=campus_id)[:limit]
            simplified = [
                {
                    "id": e["id"],
                    "name": e["name"],
                    "type": e["event_type"],
                    "date": e["event_date"],
                    "time": e.get("event_time", ""),
                    "campus": e.get("campus_name", "—"),
                    "attendance": get_attendance_count(e["id"]),
                }
                for e in events
            ]
            return json.dumps({"count": len(simplified), "events": simplified})

        elif tool_name == "get_event_attendance":
            event_id = tool_input["event_id"]
            attendance = get_attendance_for_event(event_id)
            simplified = [
                {
                    "name": f"{a['first_name']} {a['last_name']}",
                    "method": a["method"],
                    "check_in_time": (a.get("check_in_time") or "")[:19],
                }
                for a in attendance
            ]
            return json.dumps({"count": len(simplified), "attendees": simplified})

        elif tool_name == "get_absent_members":
            event_id = tool_input["event_id"]
            campus_id = tool_input.get("campus_id")
            absent = get_absent_members(event_id, campus_id=campus_id)
            simplified = [
                {
                    "name": f"{a['first_name']} {a['last_name']}",
                    "phone": a.get("phone", "—"),
                    "campus": a.get("campus_name", "—"),
                }
                for a in absent
            ]
            return json.dumps({"count": len(simplified), "absent_members": simplified})

        elif tool_name == "get_attendance_trend":
            campus_id = tool_input.get("campus_id")
            limit = tool_input.get("limit", 5)
            summary = get_recent_attendance_summary(campus_id=campus_id, limit=limit)
            return json.dumps({"events": summary})

        elif tool_name == "get_campuses":
            campuses = get_all_campuses()
            return json.dumps({"campuses": [{"id": c["id"], "name": c["name"]} for c in campuses]})

        else:
            return json.dumps({"error": f"Unknown tool: {tool_name}"})

    except Exception as e:
        return json.dumps({"error": str(e)})


# ─────────────────────────────────────────────────────────────────────────────
# CLAUDE AGENT LOOP
# ─────────────────────────────────────────────────────────────────────────────
SYSTEM_PROMPT = """You are a friendly and helpful AI assistant for a Church CRM & Membership Management System.

You have access to tools that let you query the church database for:
- Member counts and details (approved, pending, etc.)
- Attendance records for events and services
- Event information (Sunday services, prayer meetings, etc.)
- Dashboard statistics (total members, today's attendance, absent members, new seekers)
- Campus information

Always be helpful and concise. When showing lists, use bullet points.
When showing numbers, be clear and specific.
If the user asks something you can't get from the tools, say so politely.

Format your responses clearly with:
- Markdown bold for key numbers and names
- Bullet points for lists
- Short paragraphs for explanations

You represent a church, so be warm, professional, and respectful in tone."""


def run_agent(user_message: str, conversation_history: list) -> tuple[str, list]:
    """
    Run the Claude agent with tool use.
    Returns (final_response_text, updated_conversation_history).
    """
    client = anthropic.Anthropic(api_key=api_key)

    # Build message history for this call
    messages = conversation_history + [{"role": "user", "content": user_message}]

    MAX_ITERATIONS = 8  # prevent infinite loops

    for iteration in range(MAX_ITERATIONS):
        response = client.messages.create(
            model="claude-opus-4-6",
            max_tokens=2048,
            system=SYSTEM_PROMPT,
            tools=CRM_TOOLS,
            messages=messages,
        )

        # ── Claude is done ────────────────────────────────────────────────────
        if response.stop_reason == "end_turn":
            final_text = " ".join(
                block.text for block in response.content if block.type == "text"
            )
            # Append the final assistant message to history
            messages.append({"role": "assistant", "content": response.content})
            return final_text, messages

        # ── Claude wants to call tools ────────────────────────────────────────
        if response.stop_reason == "tool_use":
            # Add Claude's response (which includes tool_use blocks) to history
            messages.append({"role": "assistant", "content": response.content})

            # Execute every tool Claude requested
            tool_results = []
            for block in response.content:
                if block.type == "tool_use":
                    result_text = execute_tool(block.name, block.input)
                    tool_results.append({
                        "type": "tool_result",
                        "tool_use_id": block.id,
                        "content": result_text,
                    })

            # Feed all results back as a user message
            messages.append({"role": "user", "content": tool_results})
            # Loop again so Claude can process the tool results

        else:
            # Unexpected stop reason
            break

    return "I'm sorry, I couldn't complete that request. Please try again.", messages


# ─────────────────────────────────────────────────────────────────────────────
# STREAMLIT CHAT UI
# ─────────────────────────────────────────────────────────────────────────────
st.markdown("## 🤖 AI Assistant")
st.markdown("Ask me anything about your church members, attendance, or events — in plain English!")
st.markdown("---")

# Initialise conversation state
if "chat_messages" not in st.session_state:
    st.session_state.chat_messages = []          # displayed messages (role, content)
if "agent_history" not in st.session_state:
    st.session_state.agent_history = []          # raw API history (with tool blocks)

# Display existing chat
for msg in st.session_state.chat_messages:
    with st.chat_message(msg["role"], avatar="🧑" if msg["role"] == "user" else "🤖"):
        st.markdown(msg["content"])

# User input
user_input = st.chat_input("Ask something… e.g. 'How many members attended last Sunday?'")

if user_input:
    if not api_key:
        st.error("Please enter your Anthropic API key in the sidebar first.")
        st.stop()

    # Show the user message immediately
    st.session_state.chat_messages.append({"role": "user", "content": user_input})
    with st.chat_message("user", avatar="🧑"):
        st.markdown(user_input)

    # Run the agent
    with st.chat_message("assistant", avatar="🤖"):
        with st.spinner("Thinking…"):
            try:
                reply, updated_history = run_agent(
                    user_message=user_input,
                    conversation_history=st.session_state.agent_history,
                )
                st.session_state.agent_history = updated_history
                st.markdown(reply)
                st.session_state.chat_messages.append({"role": "assistant", "content": reply})
            except anthropic.AuthenticationError:
                st.error("Invalid API key. Please check your Anthropic API key in the sidebar.")
            except anthropic.RateLimitError:
                st.error("Rate limit reached. Please wait a moment and try again.")
            except Exception as e:
                st.error(f"Something went wrong: {e}")

# Clear conversation button
if st.session_state.chat_messages:
    if st.button("🗑️ Clear Conversation", key="clear_chat"):
        st.session_state.chat_messages = []
        st.session_state.agent_history = []
        st.rerun()
