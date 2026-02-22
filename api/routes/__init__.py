from pymongo import MongoClient
import os
from dotenv import load_dotenv
from pymongo import MongoClient

load_dotenv()

MONGO_URI = os.getenv("MONGO_URI")
MONGO_DB = os.getenv("MONGO_DB", "cosmorum")

client = MongoClient(MONGO_URI)
db = client[MONGO_DB]

collections = ["users", "observations", "astronomical_events"]
for collection in collections:
    if collection not in db.list_collection_names():
        db.create_collection(collection)

if "email_1" not in db.users.index_information():
    db.users.create_index("email", unique=True)

if "created_at_1" not in db.observations.index_information():
    db.observations.create_index("created_at")

if "event_date_1" not in db.astronomical_events.index_information():
    db.astronomical_events.create_index("event_date")

print("You did it!")
