from sqlalchemy import Column, Integer, String
from database import Base, engine, SessionLocal


# A simple test table
class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    email = Column(String, unique=True, nullable=False)


# Create the table in app.db
Base.metadata.create_all(bind=engine)
print("Tables created")

db = SessionLocal()
try:
    # Insert
    user = User(name="Test User", email="test@example.com")
    db.add(user)
    db.commit()
    db.refresh(user)
    print(f"Inserted: id={user.id}, name={user.name}, email={user.email}")

    # Read
    users = db.query(User).all()
    print(f"Total users in DB: {len(users)}")
    for u in users:
        print(f" - {u.id}: {u.name} ({u.email})")

    # Delete, so the script can be re-run without hitting the unique email constraint
    db.delete(user)
    db.commit()
    print("Test row deleted")
finally:
    db.close()