import os
import sys
import glob
from pathlib import Path
from datetime import datetime
import csv
from db.conn import get_database
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

class VehicleDataProcessor:
    def __init__(self, source_folder):
        self.source_folder = source_folder
        self.db = get_database()
        print(f"Error reading trackLog.csv")

        self.vehicle_profiles_collection = self.db['VehicleProfile']
        self.trips_collection = self.db['Trips']
        self.trip_logs_collection = self.db['TripLog']
        
    def parse_profile_properties(self, file_path):
        """
        Parse profile.properties file and return as dictionary
        """
        profile_data = {}
        try:
            with open(file_path, 'r', encoding='utf-8') as file:
                for line in file:
                    line = line.strip()
                    if line and '=' in line and not line.startswith('#'):
                        key, value = line.split('=', 1)
                        profile_data[key.strip()] = value.strip()
            return profile_data
        except Exception as e:
            print(f"Error parsing profile.properties {file_path}: {e}")
            return None
    
    def read_track_log(self, file_path):
        """
        Read trackLog.csv and return list of records
        """
        track_logs = []
        try:
            with open(file_path, 'r', encoding='utf-8') as file:
                csv_reader = csv.DictReader(file)
                for row in csv_reader:
                    # Clean up the row data
                    cleaned_row = {k.strip(): v.strip() for k, v in row.items()}
                    track_logs.append(cleaned_row)
            return track_logs
        except Exception as e:
            print(f"Error reading trackLog.csv {file_path}: {e}")
            return []
    
    def get_timestamp_folders(self):
        """
        Get all timestamp folders in reverse chronological order (newest first)
        """
        try:
            folders = []
            for item in os.listdir(self.source_folder):
                item_path = os.path.join(self.source_folder, item)
                if os.path.isdir(item_path) and item.isdigit():
                    folders.append(item)
            
            # Sort in reverse chronological order (newest first)
            folders.sort(key=lambda x: int(x), reverse=True)
            return folders
        except Exception as e:
            print(f"Error reading source folder: {e}")
            return []
    
    def log_profile_info(self, profile_data, action, folder_name):
        """
        Log profile.properties information to console
        """
        print(f"\n{'='*50}")
        print(f"Folder: {folder_name}")
        print(f"Action: {action}")
        print(f"Profile Information:")
        for key, value in profile_data.items():
            print(f"  {key}: {value}")
        print(f"{'='*50}")
    
    def process_vehicle_profile(self, profile_data, folder_name, action):
        """
        Process VehicleProfile document based on action
        """
        try:
            # Extract vehicle ID or use folder name as identifier
            vehicle_id = profile_data.get('vehicleId', folder_name)
            
            if action == 'skip':
                existing_profile = self.vehicle_profiles_collection.find_one({'vehicleId': vehicle_id})
                if existing_profile:
                    print(f"Skipping VehicleProfile for vehicleId: {vehicle_id}")
                    return existing_profile['_id']
                else:
                    # If doesn't exist, create it
                    action = 'create'
            
            profile_doc = {
                'vehicleId': vehicle_id,
                'timestamp': datetime.fromtimestamp(int(folder_name) / 1000),
                'folderName': folder_name,
                'profileData': profile_data,
                'createdAt': datetime.now(),
                'updatedAt': datetime.now()
            }
            
            if action == 'create':
                result = self.vehicle_profiles_collection.insert_one(profile_doc)
                print(f"Created VehicleProfile with ID: {result.inserted_id}")
                return result.inserted_id
                
            elif action == 'update':
                # Update existing or insert new
                result = self.vehicle_profiles_collection.update_one(
                    {'vehicleId': vehicle_id},
                    {'$set': {**profile_doc, 'updatedAt': datetime.now()}},
                    upsert=True
                )
                if result.upserted_id:
                    print(f"Created VehicleProfile with ID: {result.upserted_id}")
                    return result.upserted_id
                else:
                    existing = self.vehicle_profiles_collection.find_one({'vehicleId': vehicle_id})
                    print(f"Updated VehicleProfile with ID: {existing['_id']}")
                    return existing['_id']
                    
            elif action == 'drop':
                # Delete existing and create new
                self.vehicle_profiles_collection.delete_one({'vehicleId': vehicle_id})
                result = self.vehicle_profiles_collection.insert_one(profile_doc)
                print(f"Re-created VehicleProfile with ID: {result.inserted_id}")
                return result.inserted_id
                
        except Exception as e:
            print(f"Error processing VehicleProfile: {e}")
            return None
    
    def process_trip(self, profile_data, folder_name, vehicle_profile_id, action):
        """
        Process Trip document based on action
        """
        try:
            trip_id = f"{folder_name}_{profile_data.get('vehicleId', 'unknown')}"
            
            if action == 'skip':
                existing_trip = self.trips_collection.find_one({'tripId': trip_id})
                if existing_trip:
                    print(f"Skipping Trip for tripId: {trip_id}")
                    return existing_trip['_id']
                else:
                    action = 'create'
            
            trip_doc = {
                'tripId': trip_id,
                'vehicleProfileId': vehicle_profile_id,
                'folderName': folder_name,
                'timestamp': datetime.fromtimestamp(int(folder_name) / 1000),
                'tripData': profile_data,
                'createdAt': datetime.now(),
                'updatedAt': datetime.now()
            }
            
            if action == 'create':
                result = self.trips_collection.insert_one(trip_doc)
                print(f"Created Trip with ID: {result.inserted_id}")
                return result.inserted_id
                
            elif action == 'update':
                result = self.trips_collection.update_one(
                    {'tripId': trip_id},
                    {'$set': {**trip_doc, 'updatedAt': datetime.now()}},
                    upsert=True
                )
                if result.upserted_id:
                    return result.upserted_id
                else:
                    existing = self.trips_collection.find_one({'tripId': trip_id})
                    return existing['_id']
                    
            elif action == 'drop':
                self.trips_collection.delete_one({'tripId': trip_id})
                result = self.trips_collection.insert_one(trip_doc)
                print(f"Re-created Trip with ID: {result.inserted_id}")
                return result.inserted_id
                
        except Exception as e:
            print(f"Error processing Trip: {e}")
            return None
    
    def process_trip_logs(self, track_logs, trip_id, folder_name, action):
        """
        Process TripLog documents based on action
        """
        try:
            if action == 'drop':
                # Delete existing logs for this trip
                self.trip_logs_collection.delete_many({'tripId': trip_id})
            
            if not track_logs:
                print(f"No track logs to process for trip: {trip_id}")
                return 0
            
            trip_log_docs = []
            for i, log in enumerate(track_logs):
                log_doc = {
                    'tripId': trip_id,
                    'folderName': folder_name,
                    'logData': log,
                    'sequence': i,
                    'timestamp': datetime.fromtimestamp(int(folder_name) / 1000),
                    'createdAt': datetime.now()
                }
                trip_log_docs.append(log_doc)
            
            if trip_log_docs:
                result = self.trip_logs_collection.insert_many(trip_log_docs)
                print(f"Created {len(result.inserted_ids)} TripLog documents")
                return len(result.inserted_ids)
            return 0
            
        except Exception as e:
            print(f"Error processing TripLogs: {e}")
            return 0
    
    def process_folder(self, folder_name, action):
        """
        Process a single timestamp folder
        """
        folder_path = os.path.join(self.source_folder, folder_name)
        profile_file = os.path.join(folder_path, 'profile.properties')
        track_log_file = os.path.join(folder_path, 'trackLog.csv')
        
        # Check if required files exist
        if not os.path.exists(profile_file):
            print(f"profile.properties not found in {folder_path}")
            return False
        
        # Read profile.properties
        profile_data = self.parse_profile_properties(profile_file)
        if not profile_data:
            print(f"Failed to parse profile.properties in {folder_path}")
            return False
        
        # Log profile information
        self.log_profile_info(profile_data, action, folder_name)
        
        # Process VehicleProfile
        vehicle_profile_id = self.process_vehicle_profile(profile_data, folder_name, action)
        if not vehicle_profile_id:
            print(f"Failed to process VehicleProfile for {folder_name}")
            return False
        
        # Process Trip
        trip_id = self.process_trip(profile_data, folder_name, vehicle_profile_id, action)
        if not trip_id:
            print(f"Failed to process Trip for {folder_name}")
            return False
        
        # Process trackLog.csv if exists
        if os.path.exists(track_log_file):
            track_logs = self.read_track_log(track_log_file)
            log_count = self.process_trip_logs(track_logs, trip_id, folder_name, action)
            print(f"Processed {log_count} track log entries")
        else:
            print(f"trackLog.csv not found in {folder_path}")
        
        return True
    
    def process_all_folders(self, action):
        """
        Process all timestamp folders in reverse chronological order
        """
        folders = self.get_timestamp_folders()
        if not folders:
            print("No timestamp folders found")
            return
        
        print(f"Found {len(folders)} timestamp folders")
        print(f"Processing in reverse chronological order (newest first)")
        
        success_count = 0
        for folder in folders:
            print(f"\nProcessing folder: {folder}")
            if self.process_folder(folder, action):
                success_count += 1
            else:
                print(f"Failed to process folder: {folder}")
        
        print(f"\nProcessing completed: {success_count}/{len(folders)} folders processed successfully")

def main():
    """
    Main function with command line argument handling
    """
    if len(sys.argv) < 2:
        print("Usage: python process_vehicle_data.py <source_folder> [action]")
        print("Actions: skip, update, drop (default: skip)")
        sys.exit(1)
    
    source_folder = sys.argv[1]
    
    # Validate source folder
    if not os.path.exists(source_folder):
        print(f"Error: Source folder '{source_folder}' does not exist")
        sys.exit(1)
    
    # Get action from command line or default to 'skip'
    action = 'skip'
    if len(sys.argv) > 2:
        action = sys.argv[2].lower()
        if action not in ['skip', 'update', 'drop']:
            print("Invalid action. Using default: skip")
            action = 'skip'
    
    print(f"Source folder: {source_folder}")
    print(f"Action: {action}")
    
    # Confirm action if not skip
    if action != 'skip':
        confirm = input(f"Are you sure you want to '{action}' existing data? (y/N): ")
        if confirm.lower() != 'y':
            print("Operation cancelled")
            sys.exit(0)
    
    # Process the data
    processor = VehicleDataProcessor(source_folder)
    try:
        processor.process_all_folders(action)
    except Exception as e:
        print(f"Error during processing: {e}")
    finally:
        # Close database connection
        if hasattr(processor, 'db') and processor.db.client:
            processor.db.client.close()

if __name__ == "__main__":
    main()