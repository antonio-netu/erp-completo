from sqlalchemy import DateTime, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column
from app.database import Base


class AppSettings(Base):
    __tablename__ = "app_settings"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    system_name: Mapped[str] = mapped_column(String(60), default="ERP Loja", nullable=False)
    primary_color: Mapped[str] = mapped_column(String(7), default="#2459d3", nullable=False)
    icon_filename: Mapped[str | None] = mapped_column(String(120), nullable=True)
    updated_at: Mapped[DateTime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now()
    )
