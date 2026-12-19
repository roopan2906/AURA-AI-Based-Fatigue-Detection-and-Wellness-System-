from datetime import datetime, timezone
from sqlalchemy import create_engine, String, Float, Integer, Boolean, DateTime, ForeignKey, JSON, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship, sessionmaker
from .config import DATABASE_URL

class Base(DeclarativeBase): pass
class SessionRecord(Base):
 __tablename__="sessions"
 id: Mapped[int]=mapped_column(primary_key=True); started_at: Mapped[datetime]=mapped_column(DateTime(timezone=True),default=lambda:datetime.now(timezone.utc)); ended_at: Mapped[datetime|None]=mapped_column(DateTime(timezone=True),nullable=True)
 duration_seconds: Mapped[float]=mapped_column(Float,default=0); status: Mapped[str]=mapped_column(String(20),default="active"); fatigue_samples: Mapped[int]=mapped_column(Integer,default=0); avg_fatigue: Mapped[float|None]=mapped_column(Float,nullable=True); events=relationship("FatigueEvent",back_populates="session",cascade="all, delete-orphan")
class FatigueEvent(Base):
 __tablename__="events"
 id: Mapped[int]=mapped_column(primary_key=True); session_id: Mapped[int]=mapped_column(ForeignKey("sessions.id")); event_type: Mapped[str]=mapped_column(String(40)); occurred_at: Mapped[datetime]=mapped_column(DateTime(timezone=True),default=lambda:datetime.now(timezone.utc)); duration_seconds: Mapped[float]=mapped_column(Float,default=0); score: Mapped[int|None]=mapped_column(Integer,nullable=True); details: Mapped[dict]=mapped_column(JSON,default=dict); session=relationship("SessionRecord",back_populates="events")
class MetricRecord(Base):
 __tablename__="metrics"
 id: Mapped[int]=mapped_column(primary_key=True); session_id: Mapped[int]=mapped_column(ForeignKey("sessions.id")); timestamp: Mapped[datetime]=mapped_column(DateTime(timezone=True),default=lambda:datetime.now(timezone.utc)); score: Mapped[int|None]=mapped_column(Integer,nullable=True); ear: Mapped[float|None]=mapped_column(Float,nullable=True); mar: Mapped[float|None]=mapped_column(Float,nullable=True); blink_rate: Mapped[float]=mapped_column(Float,default=0); quality: Mapped[str]=mapped_column(String(20),default="limited"); features: Mapped[dict]=mapped_column(JSON,default=dict)
class RecommendationRecord(Base):
 __tablename__="recommendations"
 id: Mapped[int]=mapped_column(primary_key=True); session_id: Mapped[int|None]=mapped_column(ForeignKey("sessions.id"),nullable=True); action: Mapped[str]=mapped_column(String(40)); title: Mapped[str]=mapped_column(String(100)); description: Mapped[str]=mapped_column(Text); context: Mapped[list]=mapped_column(JSON); feedback: Mapped[str|None]=mapped_column(String(20),nullable=True); created_at: Mapped[datetime]=mapped_column(DateTime(timezone=True),default=lambda:datetime.now(timezone.utc))
class PreferenceRecord(Base):
 __tablename__="preferences"
 id: Mapped[int]=mapped_column(primary_key=True); settings: Mapped[dict]=mapped_column(JSON,default=dict); updated_at: Mapped[datetime]=mapped_column(DateTime(timezone=True),default=lambda:datetime.now(timezone.utc),onupdate=lambda:datetime.now(timezone.utc))

connect_args={"check_same_thread":False} if DATABASE_URL.startswith("sqlite") else {}
engine=create_engine(DATABASE_URL,connect_args=connect_args)
SessionLocal=sessionmaker(bind=engine,expire_on_commit=False)
def init_db(): Base.metadata.create_all(engine)
