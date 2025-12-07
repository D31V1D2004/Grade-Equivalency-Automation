from sqlalchemy import create_engine, Column, Integer, String, LargeBinary
from sqlalchemy.orm import declarative_base, sessionmaker

Base = declarative_base()

class Template(Base):
    __tablename__ = 'templates'
    id = Column(Integer, primary_key=True)
    nume = Column(String(255), nullable=False)
    continut = Column(LargeBinary, nullable=False)

engine = create_engine("sqlite:///echivalare.db")
Base.metadata.create_all(engine)
Session = sessionmaker(bind=engine)
