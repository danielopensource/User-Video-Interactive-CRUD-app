import streamlit as st
from db import (
    delete_interaction,
    fetch_interactions,
    get_interaction_by_id,
    insert_interaction,
    list_interaction_ids,
    test_connection,
    update_interaction,
)

st.set_page_config(page_title="User Video Interaction System", layout="centered")

BINARY_LABELS = {0: "0 - No", 1: "1 - Yes"}
FILTER_OPTIONS = {"All": None, "Yes (1)": 1, "No (0)": 0}


def get_mysql_secrets():
    """Read optional MySQL credentials from Streamlit secrets if present."""
    try:
        if "mysql" in st.secrets:
            return dict(st.secrets["mysql"])
    except Exception:
        pass
    return None


def interaction_form_fields(defaults=None):
    """Render shared input fields for Create and Update forms."""
    defaults = defaults or {}
    col1, col2 = st.columns(2)
    with col1:
        user_id = st.number_input(
            "User ID",
            min_value=1,
            step=1,
            value=int(defaults.get("user_id", 101)),
        )
        play_time_ms = st.number_input(
            "Play Time (ms)",
            min_value=0,
            step=100,
            value=int(defaults.get("play_time_ms", 10000)),
        )
    with col2:
        video_id = st.number_input(
            "Video ID",
            min_value=1,
            step=1,
            value=int(defaults.get("video_id", 5001)),
        )
        is_click = st.selectbox(
            "Is Click",
            options=[0, 1],
            index=int(defaults.get("is_click", 1)),
            format_func=lambda v: BINARY_LABELS[v],
        )
    is_like = st.selectbox(
        "Is Like",
        options=[0, 1],
        index=int(defaults.get("is_like", 0)),
        format_func=lambda v: BINARY_LABELS[v],
    )
    return int(user_id), int(video_id), int(play_time_ms), int(is_click), int(is_like)


def render_create(db_type, mysql_cfg):
    """Create view: insert a new video interaction record."""
    st.subheader("Add New Interaction Record")
    with st.form("create_form"):
        user_id, video_id, play_time_ms, is_click, is_like = interaction_form_fields()
        submitted = st.form_submit_button("Insert Record", type="primary")

    if submitted:
        try:
            new_id = insert_interaction(
                db_type, user_id, video_id, play_time_ms, is_click, is_like, mysql_cfg
            )
            st.success(f"Record inserted successfully (Interaction ID: {new_id}).")
        except Exception as exc:
            st.error(f"Insert failed: {exc}")


def render_read(db_type, mysql_cfg):
    """Read view: display, search, and conditionally filter records."""
    st.subheader("View Video Interactions")
    col1, col2, col3 = st.columns(3)
    with col1:
        search_text = st.text_input("Search by Any ID", placeholder="e.g. 101")
    with col2:
        click_filter = st.selectbox("Click Status", list(FILTER_OPTIONS.keys()))
    with col3:
        like_filter = st.selectbox("Like Status", list(FILTER_OPTIONS.keys()))

    search_id = None
    if search_text.strip():
        try:
            search_id = int(search_text.strip())
        except ValueError:
            st.warning("Search ID must be a valid integer.")
            return

    try:
        rows = fetch_interactions(
            db_type,
            search_id=search_id,
            is_click=FILTER_OPTIONS[click_filter],
            is_like=FILTER_OPTIONS[like_filter],
            mysql_cfg=mysql_cfg,
        )
    except Exception as exc:
        st.error(f"Failed to retrieve records: {exc}")
        return

    if rows:
        st.dataframe(rows, width="stretch", hide_index=True)
        st.caption(f"Showing {len(rows)} record(s).")
    else:
        st.info("No matching records found.")


def render_update(db_type, mysql_cfg):
    """Update view: select a record by ID and modify its fields."""
    st.subheader("Update Existing Interaction")
    ids = list_interaction_ids(db_type, mysql_cfg)
    if not ids:
        st.info("No records available to update.")
        return

    selected_id = st.selectbox("Select Interaction ID", ids, key="update_select_id")
    record = get_interaction_by_id(db_type, selected_id, mysql_cfg)
    if not record:
        st.warning(f"Record {selected_id} was not found.")
        return

    with st.form(f"update_form_{selected_id}"):
        user_id, video_id, play_time_ms, is_click, is_like = interaction_form_fields(record)
        submitted = st.form_submit_button("Update Record", type="primary")

    if submitted:
        try:
            updated = update_interaction(
                db_type, selected_id, user_id, video_id, play_time_ms, is_click, is_like, mysql_cfg
            )
            if updated:
                st.success(f"Interaction ID {selected_id} updated successfully.")
            else:
                st.warning(f"No record found with Interaction ID {selected_id}.")
        except Exception as exc:
            st.error(f"Update failed: {exc}")


def render_delete(db_type, mysql_cfg):
    """Delete view: select a record by ID and delete after confirmation."""
    st.subheader("Delete Interaction Record")
    if "delete_msg" in st.session_state:
        st.success(st.session_state.pop("delete_msg"))

    ids = list_interaction_ids(db_type, mysql_cfg)
    if not ids:
        st.info("No records available to delete.")
        return

    selected_id = st.selectbox("Select Interaction ID", ids, key="delete_select_id")
    record = get_interaction_by_id(db_type, selected_id, mysql_cfg)
    if not record:
        st.warning(f"Record {selected_id} was not found.")
        return

    st.dataframe([record], width="stretch", hide_index=True)
    confirm = st.checkbox("I confirm that I want to delete this record.")

    if st.button("Delete Record", type="primary", disabled=not confirm):
        try:
            deleted = delete_interaction(db_type, selected_id, mysql_cfg)
            if deleted:
                st.session_state["delete_msg"] = f"Interaction ID {selected_id} deleted successfully."
                st.rerun()
            else:
                st.warning(f"No record found with Interaction ID {selected_id}.")
        except Exception as exc:
            st.error(f"Delete failed: {exc}")


def main():
    st.title("User Video Interaction System")
    st.caption("KuaiRand Dataset — Streamlit & Python DB-API Application")

    col_db, col_status = st.columns([2, 1])
    with col_db:
        db_type = st.radio("Database Selection", ["SQLite", "MySQL"], horizontal=True)

    mysql_cfg = get_mysql_secrets() if db_type == "MySQL" else None
    connected, status_msg = test_connection(db_type, mysql_cfg)

    with col_status:
        st.write("")
        if connected:
            st.success("Connected")
        else:
            st.error("Disconnected")

    if not connected:
        st.error(f"Unable to connect to {db_type}: {status_msg}")
        st.stop()

    st.divider()
    operation = st.radio(
        "Navigation",
        ["Create", "Read", "Update", "Delete"],
        horizontal=True,
    )

    views = {
        "Create": render_create,
        "Read": render_read,
        "Update": render_update,
        "Delete": render_delete,
    }
    views[operation](db_type, mysql_cfg)


if __name__ == "__main__":
    main()
