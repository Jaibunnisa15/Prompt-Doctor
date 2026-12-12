"""
Prompt Doctor Pro - MongoDB Client Utility

Provides a singleton MongoDB client instance
for services that directly use PyMongo.
"""

from pymongo import MongoClient
from flask import current_app

_client = None


def get_mongo_client() -> MongoClient:
    """
    Get singleton MongoDB client.

    Returns:
        MongoClient: Active MongoDB client instance
    """
    global _client

    if _client is None:
        mongo_uri = current_app.config.get("MONGO_URI")

        _client = MongoClient(
            mongo_uri,
            maxPoolSize=50,
            minPoolSize=5,
            serverSelectionTimeoutMS=5000,
            connectTimeoutMS=10000
        )

    return _client