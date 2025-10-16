import os
from pymongo import MongoClient
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()
print ( "Mongo URL" + os.getenv('MONGODB_URI', 'mongodb://localhost:27017/'))

def get_database():
    """
    Get MongoDB database connection
    """
    mongodb_uri = os.getenv('MONGODB_URI', 'mongodb://localhost:27017/')
    database_name = os.getenv('DATABASE_NAME', 'vehicle_tracking')

    print (database_name)
    try:
        client = MongoClient(mongodb_uri)
        # Verify connection
        client.admin.command('ping')
        print("Successfully connected to MongoDB")
        return client[database_name]
    except Exception as e:
        print(f"Error connecting to MongoDB: {e}")
        raise

def close_connection(client):
    """
    Close MongoDB connection
    """
    if client:
        client.close()