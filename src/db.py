# -*- coding: utf-8 -*-
from pymongo import MongoClient

from src.config import MONGO_DB, MONGO_URI


def get_client():
    return MongoClient(MONGO_URI, serverSelectionTimeoutMS=5000)


def get_db():
    client = get_client()
    client.admin.command("ping")
    return client[MONGO_DB]
