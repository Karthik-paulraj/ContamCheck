"""Models Page — Model Lab with Prompt Studio."""

from __future__ import annotations

import streamlit as st

from contamcheck.backends.registry import get_backend
from contamcheck.dashboard.components import (
    page_hero,
    section_header,
    divider,
    model_manager,
    model_card,
    config_form,
    status_badge,
    empty_state,
    card,
    loading_state,
)
from contamcheck.dashboard.components.prompt_studio import ConversationState
from contamcheck.dashboard.components.history import render_history_sidebar
from contamcheck.dashboard.state import get_session_state
from contamcheck.dashboard.config_store import get_config_store, ModelConfig
from contamcheck.persistence import get_experiment_store


def render() -> None:
    """Render the Model Lab page with two sections: Config + Prompt Studio."""
    ss = get_session_state()
    store = get_config_store()

    # Initialize conversation state
    conv = ConversationState()

    page_hero(
        "Model Lab",
        "Configure model backends, test connections, and interact with models in the Prompt Studio.",
    )

    # =====================================================================
    # SECTION 1: MODEL CONFIGURATION (Top)
    # =====================================================================
    section_header("Model Configuration", "Configure backends, endpoints, and model settings")

    # Active provider status
    col1, col2, col3 = st.columns([2, 2, 1])
    with col1:
        status_badge(ss.selected_backend.upper(), "success" if ss.selected_backend == "simulator" else "running")
        st.caption(f"Backend: {ss.selected_backend}")
    with col2:
        st.caption(f"Model: {ss.selected_model}")
    with col3:
        if st.button("Test Connection", use_container_width=True, key="test_conn_active"):
            _test_current_connection()

    divider()

    # Model configuration manager
    model_manager()

    divider()

    # LM Studio specific section
    if ss.selected_backend == "lmstudio":
        _render_lmstudio_section()

    divider()

    # Quick backend configuration (for current audit)
    section_header("Quick Configuration", "Configure backend for current audit session")

    config = config_form(ss.audit_config)
    ss.audit_config = config

    # =====================================================================
    # SECTION 2: PROMPT STUDIO (Bottom)
    # =====================================================================
    if ss.selected_backend in ("lmstudio", "ollama", "openai", "anthropic"):
        _render_prompt_studio(conv)
    else:
        # Show placeholder for simulator
        st.markdown("---")
        st.markdown("## 🎨 Prompt Studio")
        empty_state(
            "Prompt Studio Unavailable for Simulator",
            "The Prompt Studio requires a real LLM backend (LM Studio, Ollama, OpenAI, or Anthropic). "
            "Select a real backend above to enable interactive prompting.",
        )

    # =====================================================================
    # SECTION 3: HISTORY (Bottom)
    # =====================================================================
    st.markdown("---")
    render_history_sidebar()


def _render_lmstudio_section() -> None:
    """Render LM Studio specific configuration and discovery."""
    ss = get_session_state()
    store = get_config_store()

    section_header("LM Studio", "Configure and connect to LM Studio local server")

    # Get saved config for LM Studio
    model_config = store.get_model_config("lmstudio")

    # Endpoint configuration
    col1, col2 = st.columns([3, 1])
    with col1:
        endpoint = st.text_input(
            "Endpoint",
            value=model_config.base_url if model_config else "http://localhost:1234/v1",
            key="lmstudio_endpoint",
            help="LM Studio OpenAI-compatible endpoint",
        )
    with col2:
        api_key = st.text_input(
            "API Key",
            type="password",
            value=model_config.api_key if model_config else "lm-studio",
            key="lmstudio_api_key",
            help="Dummy key for OpenAI client (default: lm-studio)",
        )

    # Connection test and model discovery
    col1, col2, col3 = st.columns(3)
    with col1:
        if st.button("Test Connection", type="primary", use_container_width=True, key="lmstudio_test"):
            _test_lmstudio_connection(endpoint, api_key)
    with col2:
        if st.button("Discover Models", use_container_width=True, key="lmstudio_discover"):
            _discover_lmstudio_models(endpoint, api_key)
    with col3:
        if st.button("Refresh", use_container_width=True, key="lmstudio_refresh"):
            _discover_lmstudio_models(endpoint, api_key)

    # Display connection status and discovered models
    if "lmstudio_status" in st.session_state:
        _render_lmstudio_status()

    if "lmstudio_models" in st.session_state and st.session_state.lmstudio_models:
        _render_lmstudio_model_selector()

    # Generation settings
    divider()
    _render_lmstudio_generation_settings()

    # Save configuration
    divider()
    if st.button("Save LM Studio Configuration", type="primary", use_container_width=True, key="lmstudio_save"):
        _save_lmstudio_config(endpoint, api_key)


def _render_prompt_studio(conv: ConversationState) -> None:
    """Render the Prompt Studio for real backends."""
    ss = get_session_state()

    # Get the active backend
    if not ss.audit_config:
        st.warning("Configure a backend first")
        return

    backend = get_backend(
        ss.audit_config.backend,
        model_name=ss.selected_model,
        base_url=ss.lmstudio_gen_config.get("base_url") if hasattr(ss, "lmstudio_gen_config") else None,
        api_key=ss.get_model_config(ss.selected_backend).get("api_key") if ss.get_model_config(ss.selected_backend) else None,
        max_tokens=ss.lmstudio_gen_config.get("max_tokens", 512) if hasattr(ss, "lmstudio_gen_config") else 512,
    )

    # Check if backend supports streaming
    can_stream = getattr(backend, "capabilities", None) and getattr(backend.capabilities, "streaming", False)

    # System prompt
    st.markdown("---")
    st.markdown("## 🎨 Prompt Studio")

    # System Prompt
    st.markdown("**System Prompt**")
    system_prompt = st.text_area(
        "System Prompt",
        value=ss.ps_system_prompt,
        height=100,
        key="ps_system_prompt_input",
        label_visibility="collapsed",
        help="Instructions that guide the model's behavior throughout the conversation",
    )
    if system_prompt != ss.ps_system_prompt:
        ss.ps_system_prompt = system_prompt
    
    divider()

    # User Prompt Composer
    st.markdown("**User Prompt**")
    
    col1, col2 = st.columns([4, 1])
    with col1:
        user_prompt = st.text_area(
            "Your Prompt",
            value="",
            height=150,
            key="ps_user_prompt_input",
            label_visibility="collapsed",
            placeholder="Enter your prompt here...",
        )
    with col2:
        st.markdown("<br>", unsafe_allow_html=True)  # spacing
        send_clicked = st.button(
            "▶ Send",
            type="primary",
            use_container_width=True,
            disabled=not user_prompt.strip(),
            key="ps_send_btn",
        )
    
    # Generation controls
    with st.expander("⚙️ Generation Settings"):
        col1, col2 = st.columns(2)
        with col1:
            temperature = st.slider(
                "Temperature",
                0.0, 2.0,
                value=ss.lmstudio_gen_config.get("temperature", 0.2) if hasattr(ss, "lmstudio_gen_config") else 0.2,
                step=0.05,
                key="ps_temperature",
            )
            max_tokens = st.number_input(
                "Max Tokens",
                value=ss.lmstudio_gen_config.get("max_tokens", 512) if hasattr(ss, "lmstudio_gen_config") else 512,
                min_value=1,
                max_value=8192,
                step=64,
                key="ps_max_tokens",
            )
        with col2:
            top_p = st.slider(
                "Top P",
                0.0, 1.0,
                value=ss.lmstudio_gen_config.get("top_p", 0.95) if hasattr(ss, "lmstudio_gen_config") else 0.95,
                step=0.05,
                key="ps_top_p",
            )
            timeout = st.number_input(
                "Timeout (s)",
                value=ss.lmstudio_gen_config.get("timeout", 60) if hasattr(ss, "lmstudio_gen_config") else 60,
                min_value=5,
                max_value=300,
                step=5,
                key="ps_timeout",
            )
    
    # Update session state with generation config
    ss.lmstudio_gen_config = {
        "temperature": temperature,
        "top_p": top_p,
        "max_tokens": max_tokens,
        "timeout": timeout,
    }

    divider()

    # Send button
    if st.button("▶ Send", type="primary", use_container_width=True, disabled=not user_prompt.strip(), key="ps_send_main"):
        _generate_response(conv, user_prompt, ss.ps_system_prompt, ss.selected_backend, ss.selected_model, temperature, top_p, max_tokens)

    # Response area
    st.markdown("**Response**")
    response = ss.ps_current_response
    if response:
        st.markdown(response)
    
    # Show metadata if available
    if ss.ps_metadata:
        _render_response_metadata(ss.ps_metadata)

    divider()

    # Conversation history
    if ss.ps_conversation:
        st.markdown("**Conversation History**")
        for msg in ss.ps_conversation:
            if msg.get("role") == "system":
                continue
            with st.chat_message(msg.get("role", "user")):
                st.markdown(msg.get("content", ""))


def _generate_response(conv: ConversationState, user_prompt: str, system_prompt: str, backend_name: str, model_name: str, temperature: float, top_p: float, max_tokens: int) -> None:
    """Generate a response from the selected backend."""
    ss = get_session_state()
    
    conv.generating = True
    conv.clear_response()
    conv.add_message("user", user_prompt)
    
    try:
        backend = get_backend(
            backend_name,
            model_name=model_name,
            max_tokens=max_tokens,
        )
        
        import time
        start_time = time.perf_counter()
        
        # Try streaming first if supported
        backend_obj = get_backend(backend_name, model_name=model_name)
        can_stream = hasattr(backend_obj, "capabilities") and backend_obj.capabilities.streaming
        
        full_response = ""
        first_token_time = None
        
        if hasattr(backend_obj, "stream") and can_stream:
            # Use streaming
            response_placeholder = st.empty()
            for chunk in backend_obj.stream(user_prompt, max_tokens=max_tokens):
                if chunk:
                    if full_response == "":
                        import time as time_module
                        first_token_time = time_module.perf_counter()
                    full_response += chunk
                    # Update UI incrementally (Streamlit limitation - we can't truly stream, but we accumulate)
                    pass
        else:
            # Fall back to generate
            full_response = backend_obj.generate(user_prompt, max_tokens=max_tokens) or ""
        
        elapsed = (time.perf_counter() - start_time) * 1000
        first_token_ms = 0
        if first_token_time:
            first_token_ms = (first_token_time - start_time) * 1000
        
        # Store response
        conv.set_response(full_response)
        conv.add_message("assistant", full_response)
        
        # Store metadata
        from contamcheck.dashboard.components.prompt_studio import GenerationMetadata
        ss.ps_metadata = {
            "model": model_name,
            "provider": backend_name,
            "latency_ms": elapsed,
            "first_token_ms": first_token_time if first_token_time else 0,
            "input_tokens": None,
            "output_tokens": None,
            "total_tokens": None,
            "tokens_per_second": len(full_response) / (elapsed / 1000) if elapsed > 0 and full_response else None,
            "error": None,
        }
        
        # Persist successful model interaction
        try:
            from contamcheck.persistence import get_experiment_store
            store = get_experiment_store()
            
            generation_config = {
                "temperature": temperature,
                "top_p": top_p,
                "max_tokens": max_tokens,
                "system_prompt": system_prompt,
            }
            
            response_metadata = {
                "latency_ms": elapsed,
                "first_token_ms": first_token_time if first_token_time else 0,
                "tokens_per_second": len(full_response) / (elapsed / 1000) if elapsed > 0 and full_response else None,
            }
            
            store.save_model_interaction(
                provider=backend_name,
                model=model_name,
                system_prompt=system_prompt,
                user_prompt=user_prompt,
                response=full_response,
                generation_config=generation_config,
                response_metadata=response_metadata,
            )
        except Exception as persist_err:
            st.warning(f"Generation completed but failed to persist: {persist_err}")
        
    except Exception as e:
        ss.ps_metadata = {
            "model": model_name,
            "provider": backend_name,
            "latency_ms": 0,
            "first_token_ms": 0,
            "input_tokens": None,
            "output_tokens": None,
            "total_tokens": None,
            "tokens_per_second": None,
            "error": str(e),
        }
    finally:
        conv.generating = False
        st.rerun()


def _render_response_metadata(metadata: dict) -> None:
    """Render generation metadata."""
    with st.expander("📊 Generation Metadata", expanded=False):
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.metric("Provider", metadata.get("provider", "—"))
            st.metric("Model", metadata.get("model", "—"))
        
        with col2:
            if metadata.get("first_token_ms", 0) > 0:
                st.metric("Time to First Token", f"{metadata['first_token_ms']:.0f} ms")
            else:
                st.metric("Latency", f"{metadata['latency_ms']:.0f} ms")
            
            if metadata.get("tokens_per_second"):
                st.metric("Throughput", f"{metadata['tokens_per_second']:.1f} tok/s")
        
        with col3:
            if metadata.get("input_tokens") is not None:
                st.metric("Input Tokens", metadata["input_tokens"])
            if metadata.get("output_tokens") is not None:
                st.metric("Output Tokens", metadata["output_tokens"])
            if metadata.get("total_tokens") is not None:
                st.metric("Total Tokens", metadata["total_tokens"])
        
        if metadata.get("error"):
            st.error(f"Error: {metadata['error']}")


def _test_lmstudio_connection(endpoint: str, api_key: str) -> None:
    """Test LM Studio connection."""
    ss = get_session_state()
    
    with st.spinner("Testing connection..."):
        try:
            backend = get_backend(
                "lmstudio",
                base_url=endpoint,
                api_key=api_key,
                model_name="",  # No model needed for connection test
            )
            success, message = backend.health_check()
            
            if success:
                st.session_state.lmstudio_status = {
                    "connected": True,
                    "message": message,
                    "endpoint": endpoint,
                }
                st.success(f"✓ {message}")
            else:
                st.session_state.lmstudio_status = {
                    "connected": False,
                    "message": message,
                    "endpoint": endpoint,
                }
                st.warning(f"⚠ {message}")
        except Exception as e:
            # Categorize the error for better UX
            error_msg = str(e)
            if "timeout" in error_msg.lower():
                user_msg = f"Connection timeout — LM Studio did not respond within 5 seconds"
            elif "refused" in error_msg.lower() or "connection" in error_msg.lower():
                user_msg = f"Connection refused — Is LM Studio running at {endpoint}?"
            else:
                user_msg = f"Connection failed: {error_msg}"
            
            st.session_state.lmstudio_status = {
                "connected": False,
                "message": user_msg,
                "endpoint": endpoint,
            }
            st.error(f"✗ {user_msg}")


def _discover_lmstudio_models(endpoint: str, api_key: str) -> None:
    """Discover available models from LM Studio."""
    ss = get_session_state()
    
    with st.spinner("Discovering models..."):
        try:
            backend = get_backend(
                "lmstudio",
                base_url=endpoint,
                api_key=api_key,
                model_name="",
            )
            models = backend.list_models()
            st.session_state.lmstudio_models = models
            if models:
                st.success(f"Found {len(models)} model(s)")
            else:
                st.warning("No models found. Make sure a model is loaded in LM Studio.")
        except Exception as e:
            st.session_state.lmstudio_models = []
            # Categorize the error for better UX
            error_msg = str(e)
            if "timeout" in error_msg.lower():
                user_msg = "Request timed out — LM Studio did not respond within 5 seconds"
            elif "refused" in error_msg.lower() or "connection" in error_msg.lower():
                user_msg = f"Connection refused — Is LM Studio running at {endpoint}?"
            else:
                user_msg = f"Failed to discover models: {error_msg}"
            st.error(f"✗ {user_msg}")


def _render_lmstudio_status() -> None:
    """Render LM Studio connection status with detailed state."""
    status = st.session_state.lmstudio_status
    if not status:
        return
    
    if status.get("connected"):
        st.markdown(f"""
        <div class="cc-badge cc-badge--success">● Connected</div>
        """, unsafe_allow_html=True)
        st.caption(f"{status['message']} — {status['endpoint']}")
        
        models = status.get("models", [])
        if models:
            st.caption(f"Models available: {', '.join(models[:3])}{'...' if len(models) > 3 else ''}")
        else:
            st.caption("⚠ No models loaded in LM Studio")
    else:
        # Distinguish between different error types
        message = status.get("message", "Unknown error")
        endpoint = status.get("endpoint", "unknown")
        
        # Determine error type for better UX
        error_type = "error"
        if "timeout" in message.lower():
            error_type = "timeout"
            icon = "⏱"
        elif "refused" in message.lower() or "connection" in message.lower():
            error_type = "connection"
            icon = "✗"
        elif "no models" in message.lower():
            error_type = "no_models"
            icon = "⚠"
        else:
            error_type = "error"
            icon = "✗"
        
        badge_class = {
            "timeout": "cc-badge--warning",
            "connection": "cc-badge--danger",
            "no_models": "cc-badge--warning",
            "error": "cc-badge--danger",
        }.get(error_type, "cc-badge--danger")
        
        st.markdown(f"""
        <div class="cc-badge {badge_class}">{icon} {message}</div>
        """, unsafe_allow_html=True)
        st.caption(f"Endpoint: {endpoint}")
        
        # Show technical details in expander
        with st.expander("Technical Details"):
            st.code(message, language=None)
            st.caption(f"Endpoint: {endpoint}")
            st.caption(f"Checked at: {status.get('checked_at', 'unknown')}")


def _render_lmstudio_model_selector() -> None:
    """Render model selector for discovered LM Studio models."""
    models = st.session_state.lmstudio_models
    ss = get_session_state()
    
    st.markdown("**Available Models**")
    
    if not models:
        st.warning("No models available. Load a model in LM Studio and click 'Discover Models'.")
        return
    
    # Check if currently selected model is still available
    current_model = ss.selected_model
    model_available = current_model in models if current_model else False
    
    if current_model and not model_available:
        st.warning(f"Previously selected model '{current_model}' is no longer available. Please select a new model.")
    
    selected = st.selectbox(
        "Select Model",
        models,
        index=models.index(current_model) if model_available else 0,
        key="lmstudio_model_select",
        help="Select a model loaded in LM Studio",
    )
    ss.selected_model = selected
    if ss.audit_config:
        ss.audit_config.model_name = selected


def _render_lmstudio_generation_settings() -> None:
    """Render LM Studio generation settings."""
    ss = get_session_state()
    
    st.markdown("**Generation Settings**")
    col1, col2 = st.columns(2)
    with col1:
        temperature = st.slider(
            "Temperature",
            0.0, 2.0,
            value=ss.lmstudio_gen_config.get("temperature", 0.2) if hasattr(ss, "lmstudio_gen_config") else 0.2,
            step=0.05,
            key="lmstudio_temp",
            help="Controls randomness in generation",
        )
    with col2:
        top_p = st.slider(
            "Top P",
            0.0, 1.0,
            value=ss.lmstudio_gen_config.get("top_p", 0.95) if hasattr(ss, "lmstudio_gen_config") else 0.95,
            step=0.05,
            key="lmstudio_top_p",
            help="Nucleus sampling threshold",
        )
    
    col1, col2 = st.columns(2)
    with col1:
        max_tokens = st.number_input(
            "Max Tokens",
            value=ss.lmstudio_gen_config.get("max_tokens", 512) if hasattr(ss, "lmstudio_gen_config") else 512,
            min_value=1,
            max_value=8192,
            step=64,
            key="lmstudio_max_tokens",
        )
    with col2:
        timeout = st.number_input(
            "Timeout (seconds)",
            value=ss.lmstudio_gen_config.get("timeout", 60) if hasattr(ss, "lmstudio_gen_config") else 60,
            min_value=5,
            max_value=300,
            step=5,
            key="lmstudio_timeout",
        )
    
    # Store in session for use when creating backend
    ss.lmstudio_gen_config = {
        "temperature": temperature,
        "top_p": top_p,
        "max_tokens": max_tokens,
        "timeout": timeout,
    }


def _save_lmstudio_config(endpoint: str, api_key: str) -> None:
    """Save LM Studio configuration to ConfigStore."""
    store = get_config_store()
    ss = get_session_state()
    
    model_config = ModelConfig(
        backend="lmstudio",
        model_name=ss.selected_model,
        base_url=endpoint,
        api_key=api_key,
    )
    store.save_model_config(model_config)
    
    # Update session state
    ss.selected_backend = "lmstudio"
    if ss.audit_config:
        ss.audit_config.backend = "lmstudio"
        ss.audit_config.model_name = ss.selected_model
    
    st.success("LM Studio configuration saved!")


def _test_current_connection() -> None:
    """Test the currently selected model connection."""
    ss = get_session_state()
    store = get_config_store()

    model_config = store.get_model_config(ss.selected_backend)
    if not model_config:
        st.warning(f"No saved configuration for {ss.selected_backend}. Using defaults.")
        return

    if ss.selected_backend == "lmstudio":
        _test_lmstudio_connection(model_config.base_url, model_config.api_key)
    else:
        st.info(f"Testing {ss.selected_backend} connection... (health check not yet implemented)")


if __name__ == "__main__":
    render()