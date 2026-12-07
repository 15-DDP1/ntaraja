import os
from supabase import create_client


def get_supabase_client():
    url = os.getenv("SUPABASE_URL", "").strip()
    key = os.getenv("SUPABASE_KEY", "").strip()
    if not url or not key:
        raise RuntimeError("SUPABASE_URL dan SUPABASE_KEY belum diatur.")
    return create_client(url, key)


def get_bucket_name():
    return os.getenv("SUPABASE_BUCKET", "arsip")

def get_profile_client():
    url = os.environ["SUPABASE_URL"].strip()
    key = os.environ["SUPABASE_PROFILE_SECRET_KEY"].strip()
    return create_client(url, key)