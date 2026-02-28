from app.utils.config import settings

def build_sub_url(sub_id: str) -> str:
    base = settings.SUBWRAP_BASE.rstrip("/")
    root = settings.SUBWRAP_ROOT.strip()
    return f"{base}/{root}/{sub_id}"

def build_happ_url(sub_id: str) -> str:
    return f"happ://add/{build_sub_url(sub_id)}"
