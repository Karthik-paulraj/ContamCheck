"""ContamCheck UI Components — Prompt Studio.

Components for the Model Interrogation / Prompt Studio.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Iterator, Optional

import streamlit as st

from contamcheck.backends.registry import get_backend
from contamcheck.dashboard.components.core import (
    loading_state,
    status_badge,
    divider,
    card,
)
from contamcheck.dashboard.state import get_session_state


@dataclass
class PromptMessage:
    """A single message in a conversation."""
    role: str  # "user" | "assistant" | "system"
    content: str
    timestamp: float = field(default_factory=time.time)
    metadata: dict = field(default_factory=dict)


@dataclass
class GenerationMetadata:
    """Metadata about a generation request."""
    model: str = ""
    provider: str = ""
    latency_ms: float = 0.0
    first_token_ms: float = 0.0
    input_tokens: int | None = None
    output_tokens: int | None = None
    total_tokens: int | None = None
    tokens_per_second: float | None = None
    error: str | None = None


class ConversationState:
    """Manages conversation state for the Prompt Studio."""

    def __init__(self):
        self._init_state()

    def _init_state(self) -> None:
        """Initialize session state keys for conversation."""
        ss = st.session_state
        if "ps_conversation" not in ss:
            ss.ps_conversation = []
        if "ps_system_prompt" not in ss:
            ss.ps_system_prompt = "You are a helpful AI assistant."
        if "ps_current_response" not in ss:
            ss.ps_current_response = ""
        if "ps_generating" not in ss:
            ss.ps_generating = False
        if "ps_stop_requested" not in ss:
            ss.ps_stop_requested = False
        if "ps_metadata" not in ss:
            ss.ps_metadata = None
        if "ps_prompt_history" not in ss:
            ss.ps_prompt_history = []
        if "ps_templates" not in ss:
            ss.ps_templates = {}

    @property
    def conversation(self) -> list[PromptMessage]:
        """Get current conversation as PromptMessage objects."""
        ss = st.session_state
        return [PromptMessage(**msg) if isinstance(msg, dict) else msg for msg in ss.ps_conversation]

    def add_message(self, role: str, content: str, metadata: dict | None = None) -> None:
        """Add a message to the conversation."""
        ss = st.session_state
        msg = PromptMessage(role=role, content=content, metadata=metadata or {})
        ss.ps_conversation.append(msg)

    def set_response(self, content: str) -> None:
        """Set the current response being generated."""
        st.session_state.ps_current_response = content

    def clear_response(self) -> None:
        """Clear the current response."""
        st.session_state.ps_current_response = ""

    def get_response(self) -> str:
        """Get the current response."""
        return st.session_state.ps_current_response

    @property
    def system_prompt(self) -> str:
        return st.session_state.ps_system_prompt

    @system_prompt.setter
    def system_prompt(self, value: str) -> None:
        st.session_state.ps_system_prompt = value

    @property
    def generating(self) -> bool:
        return st.session_state.ps_generating

    @generating.setter
    def generating(self, value: bool) -> None:
        st.session_state.ps_generating = value

    @property
    def stop_requested(self) -> bool:
        return st.session_state.ps_stop_requested

    @stop_requested.setter
    def stop_requested(self, value: bool) -> None:
        st.session_state.ps_stop_requested = value

    def request_stop(self) -> None:
        """Request generation to stop."""
        st.session_state.ps_stop_requested = True

    def clear_stop(self) -> None:
        """Clear stop request."""
        st.session_state.ps_stop_requested = False

    def new_conversation(self) -> None:
        """Start a new conversation, preserving system prompt."""
        ss = st.session_state
        ss.ps_conversation = []
        ss.ps_current_response = ""
        ss.ps_generating = False
        ss.ps_stop_requested = False
        ss.ps_metadata = None

    @property
    def metadata(self) -> GenerationMetadata | None:
        data = st.session_state.ps_metadata
        if data and isinstance(data, dict):
            return GenerationMetadata(**data)
        return data

    @metadata.setter
    def metadata(self, value: GenerationMetadata | None) -> None:
        if value is None:
            st.session_state.ps_metadata = None
        else:
            st.session_state.ps_metadata = {
                "model": value.model,
                "provider": value.provider,
                "latency_ms": value.latency_ms,
                "first_token_ms": value.first_token_ms,
                "input_tokens": value.input_tokens,
                "output_tokens": value.output_tokens,
                "total_tokens": value.total_tokens,
                "tokens_per_second": value.tokens_per_second,
                "error": value.error,
            }

    def add_to_history(self, prompt: str) -> None:
        """Add a prompt to history."""
        ss = st.session_state
        if prompt and prompt not in ss.ps_prompt_history:
            ss.ps_prompt_history.insert(0, prompt)
            # Keep only last 20
            ss.ps_prompt_history = ss.ps_prompt_history[:20]

    def get_history(self) -> list[str]:
        return st.session_state.ps_prompt_history

    def save_template(self, name: str, prompt: str) -> None:
        ss = st.session_state
        ss.ps_templates[name] = prompt

    def get_template(self, name: str) -> str | None:
        return st.session_state.ps_templates.get(name)

    def list_templates(self) -> dict[str, str]:
        return st.session_state.ps_templates

    def delete_template(self, name: str) -> bool:
        ss = st.session_state
        if name in ss.ps_templates:
            del ss.ps_templates[name]
            return True
        return False


def render_system_prompt_editor(conv: ConversationState) -> None:
    """Render the system prompt editor."""
    st.markdown("**System Prompt**")
    
    new_prompt = st.text_area(
        "System Prompt",
        value=conv.system_prompt,
        height=100,
        key="ps_system_prompt_input",
        label_visibility="collapsed",
        help="Instructions that guide the model's behavior throughout the conversation",
    )
    
    col1, col2 = st.columns([1, 4])
    with col1:
        if st.button("Save", key="ps_save_system", use_container_width=True):
            conv.system_prompt = new_prompt
            st.success("System prompt saved")
    with col2:
        if st.button("Reset to Default", key="ps_reset_system", use_container_width=True):
            default = "You are a helpful AI assistant."
            conv.system_prompt = default
            st.rerun()


def render_prompt_composer(conv: ConversationState) -> Optional[str]:
    """Render the user prompt composer. Returns prompt if submitted."""
    st.markdown("**User Prompt**")
    
    prompt = st.text_area(
        "Your Prompt",
        value="",
        height=150,
        key="ps_user_prompt_input",
        label_visibility="collapsed",
        placeholder="Enter your prompt here...",
        disabled=conv.generating,
    )
    
    col1, col2, col3 = st.columns([1, 1, 4])
    with col1:
        send_clicked = st.button(
            "▶ Send" if not conv.generating else "⏳ Generating...",
            type="primary",
            use_container_width=True,
            disabled=conv.generating or not prompt.strip(),
            key="ps_send_btn",
        )
    with col2:
        if st.button(
            "■ Stop" if conv.generating else "🗑 Clear",
            use_container_width=True,
            disabled=not conv.generating and not prompt.strip(),
            key="ps_stop_clear_btn",
        ):
            if conv.generating:
                conv.request_stop()
            else:
                st.rerun()
    with col3:
        if st.button("🆕 New Chat", use_container_width=True, disabled=conv.generating, key="ps_new_chat"):
            conv.new_conversation()
            st.rerun()
    
    return prompt if send_clicked and prompt.strip() else None


def render_streaming_response(conv: ConversationState, placeholder: st.delta_generator.DeltaGenerator) -> None:
    """Render the streaming response in real-time."""
    response = conv.get_response()
    if response:
        with placeholder.container():
            st.markdown(response)


def render_response_metadata(metadata: GenerationMetadata | None) -> None:
    """Render generation metadata."""
    if not metadata:
        return
    
    with st.expander("📊 Generation Metadata", expanded=False):
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.metric("Provider", metadata.provider or "—")
            st.metric("Model", metadata.model or "—")
        
        with col2:
            if metadata.first_token_ms > 0:
                st.metric("Time to First Token", f"{metadata.first_token_ms:.0f} ms")
            else:
                st.metric("Latency", f"{metadata.latency_ms:.0f} ms")
            
            if metadata.tokens_per_second:
                st.metric("Throughput", f"{metadata.tokens_per_second:.1f} tok/s")
        
        with col3:
            if metadata.input_tokens is not None:
                st.metric("Input Tokens", metadata.input_tokens)
            if metadata.output_tokens is not None:
                st.metric("Output Tokens", metadata.output_tokens)
            if metadata.total_tokens is not None:
                st.metric("Total Tokens", metadata.total_tokens)
        
        if metadata.error:
            st.error(f"Error: {metadata.error}")


def render_prompt_history_sidebar(conv: ConversationState) -> Optional[str]:
    """Render prompt history in sidebar. Returns selected prompt if any."""
    history = conv.get_history()
    if not history:
        return None
    
    with st.sidebar:
        st.markdown("---")
        st.markdown("**📜 Prompt History**")
        for i, prompt in enumerate(history):
            truncated = prompt[:50] + ("..." if len(prompt) > 50 else "")
            if st.button(truncated, key=f"ps_history_{i}", use_container_width=True):
                return prompt
    return None


def render_template_manager(conv: ConversationState) -> Optional[str]:
    """Render template manager. Returns selected template prompt if any."""
    templates = conv.list_templates()
    
    st.markdown("**💾 Prompt Templates**")
    
    if templates:
        selected = st.selectbox(
            "Load Template",
            ["— Select —"] + list(templates.keys()),
            key="ps_template_select",
        )
        if selected != "— Select —":
            col1, col2 = st.columns([3, 1])
            with col1:
                if st.button("Load", key="ps_load_template", use_container_width=True):
                    return templates[selected]
            with col2:
                if st.button("🗑", key="ps_delete_template", help="Delete template"):
                    conv.delete_template(selected)
                    st.rerun()
    else:
        st.caption("No templates saved yet")
    
    # Save current as template
    with st.expander("Save as Template"):
        name = st.text_input("Template Name", key="ps_template_name")
        if st.button("Save Current Prompt", key="ps_save_template"):
            if name:
                # Would need access to current prompt - handled by caller
                st.info("Use 'Save as Template' from prompt composer")
    
    return None


def generate_streaming(
    backend,
    system_prompt: str,
    conversation: list[PromptMessage],
    user_prompt: str,
    max_tokens: int,
    temperature: float,
    top_p: float,
    conv: ConversationState,
) -> Iterator[tuple[str, GenerationMetadata]]:
    """Generate a streaming response using the backend.
    
    Yields (chunk, metadata) tuples. The final yield has complete metadata.
    """
    import time
    from langchain_core.messages import HumanMessage, SystemMessage, AIMessage
    
    start_time = time.perf_counter()
    first_token_time = None
    full_response = ""
    chunk_count = 0
    
    try:
        # Build messages for the conversation
        messages = []
        if system_prompt:
            messages.append(SystemMessage(content=system_prompt))
        for msg in conversation:
            if msg.role == "user":
                messages.append(HumanMessage(content=msg.content))
            elif msg.role == "assistant":
                messages.append(AIMessage(content=msg.content))
        messages.append(HumanMessage(content=user_prompt))
        
        client = None
        # Get the client from the backend
        if hasattr(backend, '_get_client'):
            client = backend._get_client()
        else:
            # Fallback for other backends
            yield "Error: Backend doesn't support streaming", GenerationMetadata(error="Streaming not supported")
            return
        
        from langchain_core.messages import HumanMessage, SystemMessage, AIMessage
        
        first_token_received = False
        full_response = ""
        
        for chunk in backend.stream(user_prompt):  # Simplified - would need proper message passing
            if conv.stop_requested:
                break
                
            if not first_token_received:
                first_token_received = True
            
            full_response += chunk
            yield chunk, GenerationMetadata(
                model=backend.model_name,
                provider=backend.backend_name,
                latency_ms=(time.perf_counter() - start_time) * 1000,
            )
        
        # Final metadata
        elapsed = (time.perf_counter() - start_time) * 1000
        first_token_ms = 0  # Would need more sophisticated tracking
        
        yield "", GenerationMetadata(
            model=backend.model_name,
            provider=backend.backend_name,
            latency_ms=elapsed,
            first_token_ms=first_token_ms,
        )
        
    except Exception as e:
        yield "", GenerationMetadata(
            model=backend.model_name,
            provider=backend.backend_name,
            latency_ms=(time.perf_counter() - start_time) * 1000,
            error=str(e),
        )


def render_prompt_studio(
    backend,
    system_prompt: str,
    conversation: list[PromptMessage],
    max_tokens: int,
    temperature: float,
    top_p: float,
    conv: ConversationState,
) -> None:
    """Main Prompt Studio render function."""
    
    st.markdown("---")
    st.markdown("## 🎨 Prompt Studio")
    
    # System Prompt
    render_system_prompt_editor(conv)
    divider()
    
    # User Prompt Composer
    submitted_prompt = render_prompt_composer(conv)
    
    # Response area
    st.markdown("**Response**")
    response_placeholder = st.empty()
    
    # Handle generation
    if submitted_prompt and not conv.generating:
        conv.generating = True
        conv.clear_stop()
        conv.clear_response()
        conv.add_message("user", submitted_prompt)
        conv.add_to_history(submitted_prompt)
        
        # Generate streaming response
        with st.spinner("Generating..."):
            full_response = ""
            metadata = None
            
            try:
                # For now, use simple generate since streaming needs proper message format
                # TODO: Implement proper streaming with conversation history
                backend_result = backend.generate(
                    f"{system_prompt}\n\nUser: {submitted_prompt}\n\nAssistant:",
                    max_tokens=512,
                )
                
                if backend_result:
                    conv.set_response(backend_result)
                    conv.add_message("assistant", backend_result)
                else:
                    conv.set_response("Error: No response generated")
                    
            except Exception as e:
                conv.set_response(f"Error: {str(e)}")
            finally:
                conv.generating = False
                conv.clear_stop()
                st.rerun()
    
    # Show current response
    response = conv.get_response()
    if response:
        with response_placeholder.container():
            st.markdown(response)
            render_response_metadata(conv.metadata)
    
    # Show conversation history
    if conv.conversation:
        divider()
        st.markdown("**Conversation History**")
        for msg in conv.conversation:
            if msg.role == "system":
                continue
            with st.chat_message(msg.role):
                st.markdown(msg.content)


def divider() -> None:
    """Render a divider."""
    st.markdown('<hr style="border: none; border-top: 1px solid var(--cc-border); margin: var(--cc-space-5) 0;">', unsafe_allow_html=True)


# Need to import Optional
from typing import Optional