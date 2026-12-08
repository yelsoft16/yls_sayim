import importlib

MODULES = [
    ("akrida_fac_bridge.access", None),
    ("akrida_fac_bridge.init", None),
    ("akrida_fac_bridge.models", None),
    ("akrida_fac_bridge.quota", None),
    ("akrida_fac_bridge.stream", None),
    ("akrida_fac_bridge.install", None),
]

SYMBOLS = [
    ("frappe_assistant_core.api", "fac_endpoint"),
    ("frappe_assistant_core.chat.api._helpers", "_safe_error"),
    ("frappe_assistant_core.chat.api._rate_limits", "rate_limit"),
    ("frappe_assistant_core.chat.api._rate_limits", "session_user_or_ip"),
    ("frappe_assistant_core.chat.api.block_builder", "BlockBuilder"),
    ("frappe_assistant_core.chat.api.block_builder", "truncate_result_for_emit"),
    ("frappe_assistant_core.chat.api.chat", "live_turn"),
    ("frappe_assistant_core.chat.api.chat.cancel", "clear"),
    ("frappe_assistant_core.chat.api.chat.cancel", "is_cancelled"),
    ("frappe_assistant_core.chat.api.chat.helpers", "_attach_files_to_message"),
    ("frappe_assistant_core.chat.api.chat.helpers", "_emit_socket_event"),
    ("frappe_assistant_core.chat.api.chat.helpers", "_ensure_assistant_msg"),
    ("frappe_assistant_core.chat.api.chat.helpers", "_find_assistant_msg_by_message_id"),
    ("frappe_assistant_core.chat.api.chat.helpers", "_is_processing_restricted"),
    ("frappe_assistant_core.chat.api.chat.helpers", "_log_conversation"),
    ("frappe_assistant_core.chat.api.chat.messages", "_assert_session_owner"),
    ("frappe_assistant_core.chat.api.chat.messages", "_files_addendum"),
    ("frappe_assistant_core.chat.api.chat.messages", "_mark_turn_started"),
    ("frappe_assistant_core.chat.api.chat.messages", "_relay_pool"),
    ("frappe_assistant_core.chat.api.chat.messages", "_render_client_signals"),
    ("frappe_assistant_core.chat.api.chat.relay", "_dispatch_relay_event"),
    ("frappe_assistant_core.chat.api.chat.relay", "_handle_stream_aborted"),
    ("frappe_assistant_core.chat.api.chat.relay", "_persist_partial_assistant_turn"),
    ("frappe_assistant_core.chat.api.chat.relay", "_update_faco_message_merged"),
    ("frappe_assistant_core.chat.api.chat.conversation_files", "conversation_files_addendum"),
    ("frappe_assistant_core.chat.api.chat.conversation_files", "_conversation_files"),
    ("frappe_assistant_core.chat.doctype.fac_chat_message.fac_chat_message", "FACChatMessage"),
    ("frappe_assistant_core.chat.quota_cache", "_write"),
    ("frappe_assistant_core.chat.fac_cloud_client", "get_fac_cloud_client"),
]


def execute():
    print("--- MODUL IMPORT ---")
    for m, _ in MODULES:
        try:
            importlib.import_module(m)
            print("MOD|%s|OK" % m)
        except Exception as e:
            print("MOD|%s|HATA|%s: %s" % (m, type(e).__name__, e))

    print("--- SEMBOL ---")
    for m, s in SYMBOLS:
        try:
            mod = importlib.import_module(m)
            ok = hasattr(mod, s)
            print("SEM|%s.%s|%s" % (m, s, "VAR" if ok else "YOK"))
        except Exception as e:
            print("SEM|%s.%s|MODUL_YOK|%s" % (m, s, e))
    return "OK"
