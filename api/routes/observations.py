import datetime
from fastapi import APIRouter, HTTPException, Path, Depends
from typing import List
from bson import ObjectId
from api.db import observations, users
from api.auth import get_current_user
from api.models import ObservationModel, ObservationUpdateModel
from api.utils.geolocation import geocode_place_name

router = APIRouter()


async def enrich_location_if_needed(location: dict) -> dict:
    """Resolve lat/lon from place_name if coordinates are missing."""
    place_name = location.get("place_name")
    if place_name and (not location.get("latitude") or not location.get("longitude")):
        lat, lon = await geocode_place_name(place_name)
        if lat is not None and lon is not None:
            location["latitude"] = lat
            location["longitude"] = lon
        else:
            raise HTTPException(status_code=400, detail=f"Could not resolve location: '{place_name}'")
    return location


def serialize_doc(doc: dict) -> dict:
    doc["id"] = str(doc["_id"])
    del doc["_id"]
    if "user_id" in doc:
        doc["user_id"] = str(doc["user_id"])
    return doc


@router.post("/confirm", response_model=dict)
async def confirm_observation(
    observation: ObservationModel,
    current_user: dict = Depends(get_current_user)
):
    observation_dict = observation.model_dump()
    observation_dict["user_id"] = ObjectId(current_user["id"])

    location = observation_dict.get("location")
    if location:
        observation_dict["location"] = await enrich_location_if_needed(location)

    inserted = observations.insert_one(observation_dict)
    return {"id": str(inserted.inserted_id)}


@router.put("/{observation_id}", response_model=dict)
async def update_observation(
    observation_id: str,
    observation: ObservationUpdateModel,
    current_user: dict = Depends(get_current_user)
):
    update_data = {k: v for k, v in observation.model_dump(exclude_unset=True).items()}
    update_data["last_modified"] = datetime.datetime.utcnow()

    location = update_data.get("location")
    if location:
        update_data["location"] = await enrich_location_if_needed(location)

    result = observations.update_one(
        {"_id": ObjectId(observation_id), "user_id": ObjectId(current_user["id"])},
        {"$set": update_data}
    )
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Observation not found")
    return {"message": "Observation updated successfully"}


@router.get("/", response_model=List[dict])
async def list_observations():
    results = list(observations.find())
    enriched = []
    for obs in results:
        obs = serialize_doc(obs)
        user = users.find_one({"_id": ObjectId(obs["user_id"])}) if obs.get("user_id") else None
        obs["username"] = user["username"] if user else "Unknown"
        enriched.append(obs)
    return enriched


@router.get("/me/observations", response_model=List[dict])
async def get_my_observations(current_user: dict = Depends(get_current_user)):
    """Get all observations belonging to the currently authenticated user."""
    user_id = ObjectId(current_user["id"])
    obs_list = list(observations.find({"user_id": user_id}))
    return [serialize_doc(obs) for obs in obs_list]


@router.get("/{observation_id}", response_model=dict)
async def get_observation(observation_id: str = Path(..., title="Observation ID")):
    observation = observations.find_one({"_id": ObjectId(observation_id)})
    if not observation:
        raise HTTPException(status_code=404, detail="Observation not found")
    return serialize_doc(observation)


@router.delete("/{observation_id}", response_model=dict)
async def delete_observation(
    observation_id: str,
    current_user: dict = Depends(get_current_user)
):
    result = observations.delete_one({
        "_id": ObjectId(observation_id),
        "user_id": ObjectId(current_user["id"])
    })
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Observation not found")
    return {"message": "Observation deleted successfully"}