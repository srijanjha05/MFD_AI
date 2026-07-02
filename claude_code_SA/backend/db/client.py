import os
from dotenv import load_dotenv
from supabase import create_client, Client

load_dotenv(
    dotenv_path=os.path.join(os.path.dirname(__file__), '../../.env'),
    override=True
)


def get_supabase() -> Client:
    url = os.environ["SUPABASE_URL"]
    key = os.environ["SUPABASE_KEY"]
    return create_client(url, key)
