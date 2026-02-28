from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file="/opt/vpnbot/.env", env_file_encoding="utf-8")

    BOT_TOKEN: str

    SUBWRAP_BASE: str
    SUBWRAP_ROOT: str

    XUI_BASE: str = "http://127.0.0.1:54322"
    XUI_USERNAME: str = ""
    XUI_PASSWORD: str = ""
    XUI_INBOUND_ID: int = 0

    ADMINS: str = ""

    DATABASE_URL: str  # postgresql+asyncpg://...

    @property
    def admin_ids(self) -> set[int]:
        out: set[int] = set()
        for x in (self.ADMINS or "").split(","):
            x = x.strip()
            if x.isdigit():
                out.add(int(x))
        return out

settings = Settings()
