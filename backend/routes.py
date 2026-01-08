from . import app
import os
import json
import pymongo
from flask import jsonify, request, make_response, abort, url_for  # noqa; F401
from pymongo import MongoClient
from bson import json_util
from pymongo.errors import OperationFailure
from pymongo.results import InsertOneResult
from bson.objectid import ObjectId
import sys

SITE_ROOT = os.path.realpath(os.path.dirname(__file__))
json_url = os.path.join(SITE_ROOT, "data", "songs.json")
songs_list: list = json.load(open(json_url))

# client = MongoClient(
#     f"mongodb://{app.config['MONGO_USERNAME']}:{app.config['MONGO_PASSWORD']}@localhost")
mongodb_service = os.environ.get('MONGODB_SERVICE')
mongodb_username = os.environ.get('MONGODB_USERNAME')
mongodb_password = os.environ.get('MONGODB_PASSWORD')
mongodb_port = os.environ.get('MONGODB_PORT')

print(f'The value of MONGODB_SERVICE is: {mongodb_service}')

if mongodb_service == None:
    app.logger.error('Missing MongoDB server in the MONGODB_SERVICE variable')
    # abort(500, 'Missing MongoDB server in the MONGODB_SERVICE variable')
    sys.exit(1)

if mongodb_username and mongodb_password:
    url = f"mongodb://{mongodb_username}:{mongodb_password}@{mongodb_service}"
else:
    url = f"mongodb://{mongodb_service}"


print(f"connecting to url: {url}")

try:
    client = MongoClient(url)
except OperationFailure as e:
    app.logger.error(f"Authentication error: {str(e)}")

db = client.songs
db.songs.drop()
db.songs.insert_many(songs_list)

def parse_json(data):
    return json.loads(json_util.dumps(data))

######################################################################
# INSERT CODE HERE
######################################################################

@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "OK"})

@app.route("/count", methods=["GET"])
def count():
    """return length of data"""
    count = db.songs.count_documents({})
    return {"count": count}, 200

@app.route("/song", methods=["GET"])
def songs():
    """Return all songs in the database"""
    all_songs = list(db.songs.find({}))
    return parse_json({"songs": all_songs}), 200

@app.route("/song/<int:id>", methods=["GET"])
def get_song_by_id(id):
    """Return a song by its id"""
    song = db.songs.find_one({"id": id})
    if not song:
        return {"message": f"song with id {id} not found"}, 404
    return parse_json(song), 200

@app.route("/song", methods=["POST"])
def create_song():
    """Create a new song in the database"""
    song = request.get_json()

    # Check if song with the same id already exists
    existing_song = db.songs.find_one({"id": song.get("id")})
    if existing_song:
        return {"Message": f"song with id {song['id']} already present"}, 302

    # Insert new song
    result: InsertOneResult = db.songs.insert_one(song)
    return {"inserted id": str(result.inserted_id)}, 201

@app.route("/song/<int:id>", methods=["PUT"])
def update_song(id):
    """Update an existing song by id"""
    new_data = request.get_json()
    
    # Find the existing song
    song = db.songs.find_one({"id": id})
    if not song:
        return {"message": "song not found"}, 404

    # Check if the new data is actually different
    updated_fields = {k: v for k, v in new_data.items() if song.get(k) != v}
    if not updated_fields:
        return {"message": "song found, but nothing updated"}, 200

    # Update the song in the database
    db.songs.update_one({"id": id}, {"$set": updated_fields})
    
    # Return the updated song
    updated_song = db.songs.find_one({"id": id})
    return parse_json(updated_song), 201

@app.route("/song/<int:id>", methods=["DELETE"])
def delete_song(id):
    """Delete a song by its id"""
    result = db.songs.delete_one({"id": id})
    if result.deleted_count == 0:
        return {"message": "song not found"}, 404
    return "", 204


