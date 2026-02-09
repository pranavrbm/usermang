from fastapi import FastAPI , HTTPException , Depends
from typing import Annotated, List
from sqlalchemy.orm import Session
import json
import redis
from fastapi.encoders import jsonable_encoder
import models 
import schemas
from database import engine, SessionLocal

redis_client= redis.Redis(host="localhost", port=6379 , db=0, decode_responses=True)

app = FastAPI()

models.Base.metadata.create_all(bind=engine)

def get_db():
    db = SessionLocal()
    try:
        yield db 
    finally:
        db.close()
        
db_dependency  = Annotated[Session,Depends(get_db)]

@app.post("/user/",response_model=schemas.UserResponse)
async def create_user(user:schemas.UserCreate, db:db_dependency):
    db_user = models.User(username=user.username , email= user.email)
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    
    redis_client.delete("all_users")
    
    return db_user


@app.get("/users/",response_model=List[schemas.UserResponse])
async def read_users(db: db_dependency):
    print("checking cache...")
    cached_user = redis_client.get("all_users")
    
    if cached_user:
        print("printing from cached")
        return json.loads(cached_user)
    
    
    users = db.query(models.User).all()
    
    print("cache miss")
    user_json = jsonable_encoder(users)
    
    redis_client.setex("all_users", 60 , json.dumps(user_json))
    return users
    