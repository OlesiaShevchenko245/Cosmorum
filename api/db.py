from pymongo import MongoClient
from pymongo.collection import Collection
from datetime import datetime, timezone
from dotenv import load_dotenv
import os

load_dotenv()

client = MongoClient(os.getenv("MONGO_URL", "mongodb://localhost:27017/"))
db = client[os.getenv("MONGO_DB", "cosmorum")]

observations: Collection = db["observations"]
users: Collection = db["users"]
astronomical_events: Collection = db["astronomical_events"]

def get_mongo_db():
    return db


def save_observation(observation_id: str, data: dict):
    data["last_modified"] = datetime.now(timezone.utc)
    result = observations.replace_one(
        {"_id": observation_id},
        {"_id": observation_id, **data},
        upsert=True
    )
    return result

def get_observation(observation_id: str):
    return observations.find_one({"_id": observation_id})

def get_all_observations(filter: dict = {}):
    return list(observations.find(filter))

def save_event(events: list[dict]):
    try:
        astronomical_events.insert_many(events)
        print("Events successfully saved to MongoDB.")
    except Exception as e:
        print(f"Error saving events to database: {e}")

def get_all_events():
    return list(astronomical_events.find().sort("event_date"))

def get_event(event_id: str):
    return astronomical_events.find_one({"_id": event_id})

def subscribe_to_event(event_id: str, email: str):
    return astronomical_events.update_one(
        {"_id": event_id},
        {"$addToSet": {"subscribers": email}}
    )