from sqlalchemy import String, create_engine
from sqlalchemy.orm import session, declarative_base , sessionmaker 
from sqlalchemy import Column, Integer, DateTime

DATABASE_URL = "sqlite:///./appoinment_db.db"

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()

class appoinment(Base):
    __tablename__ = "appoinments"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, index=True)
    date = Column(String, index=True)
    time = Column(String, index=True)
    
    
    
    
def init_db(): 
    Base.metadata.create_all(bind=engine)

init_db()

