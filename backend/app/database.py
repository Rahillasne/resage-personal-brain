import os
from motor.motor_asyncio import AsyncIOMotorClient
from dotenv import load_dotenv

load_dotenv()

class Database:
    client: AsyncIOMotorClient = None
    database = None

db = Database()

async def get_database():
    """Get database connection"""
    if db.database is None:
        mongodb_uri = os.getenv("MONGODB_URI", "mongodb://localhost:27017")
        db.client = AsyncIOMotorClient(mongodb_uri)
        db.database = db.client[os.getenv("DATABASE_NAME", "resage")]
    return db.database

async def close_database():
    """Close database connection"""
    if db.client:
        db.client.close()
