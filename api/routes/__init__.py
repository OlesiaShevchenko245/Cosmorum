from api.db import db, users, observations, astronomical_events

for name in ["users", "observations", "astronomical_events"]:
    if name not in db.list_collection_names():
        db.create_collection(name)

users.create_index("email", unique=True)
observations.create_index("created_at")
astronomical_events.create_index("event_date")

print("You did it!")