import os
import json
from typing import Dict, Any, Optional
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

# SQLite database setup
SQLALCHEMY_DATABASE_URL = "sqlite:///./app.db"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False}
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# MongoDB or Local File Storage abstraction
class GeneratedOutputStorage:
    def __init__(self, mongodb_uri: Optional[str] = None):
        self.use_mongo = False
        self.client = None
        self.db = None
        
        # Read from environment variables if not provided
        if not mongodb_uri:
            mongodb_uri = os.getenv("MONGODB_URI")

        if mongodb_uri:
            try:
                from pymongo import MongoClient
                # Fast timeout so it doesn't block startup
                self.client = MongoClient(mongodb_uri, serverSelectionTimeoutMS=2000)
                self.client.server_info()  # trigger connection check
                self.db = self.client["ai_internship"]
                self.collection = self.db["generated_outputs"]
                self.use_mongo = True
                print("MongoDB storage initialized successfully.")
            except Exception as e:
                print(f"MongoDB connection failed: {e}. Falling back to local file storage.")
                
        if not self.use_mongo:
            self.local_dir = "generated_outputs"
            os.makedirs(self.local_dir, exist_ok=True)
            print(f"Local file storage initialized under directory: '{self.local_dir}'")

    def save_generation(self, selection_id: int, data: Dict[str, Any]) -> None:
        """Saves generated output for a given selection_id."""
        if self.use_mongo:
            # Upsert by selection_id
            self.collection.replace_one(
                {"selection_id": selection_id},
                {**data, "selection_id": selection_id},
                upsert=True
            )
        else:
            filepath = os.path.join(self.local_dir, f"selection_{selection_id}.json")
            with open(filepath, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, ensure_ascii=False)

    def get_generation(self, selection_id: int) -> Optional[Dict[str, Any]]:
        """Retrieves generated output for a given selection_id, or None if not found."""
        if self.use_mongo:
            res = self.collection.find_one({"selection_id": selection_id})
            if res:
                res.pop("_id", None)
                return res
            return None
        else:
            filepath = os.path.join(self.local_dir, f"selection_{selection_id}.json")
            if os.path.exists(filepath):
                try:
                    with open(filepath, "r", encoding="utf-8") as f:
                        return json.load(f)
                except Exception:
                    return None
            return None

# Instantiated storage helper
storage = GeneratedOutputStorage()
