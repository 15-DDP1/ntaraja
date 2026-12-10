from flask import session
from supabase_client import get_profile_client


def draft_table():
    return get_profile_client().table("quiz_drafts")


def load_draft():
    rows = draft_table().select("*").eq("user_id", session["user_id"]).limit(1).execute().data
    return rows[0] if rows else None
