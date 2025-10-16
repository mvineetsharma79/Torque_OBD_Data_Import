# Torque_OBD_Data_Import


Project Structure
text
project/
├── db/
│   └── conn.py
├── .env
├── requirements.txt
└── process_vehicle_data.py
1. Environment Configuration (.env)
env
MONGODB_URI=mongodb://localhost:27017/
DATABASE_NAME=vehicle_tracking
2. Database Connection (db/conn.py)
python
import os
from pymongo import MongoClient
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

def get_database():
    """
    Get MongoDB database connection
    """
    mongodb_uri = os.getenv('MONGODB_URI', 'mongodb://localhost:27017/')
    database_name = os.getenv('DATABASE_NAME', 'vehicle_tracking')
    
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
3. Main Script (process_vehicle_data.py)
python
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
4. Requirements (requirements.txt)
txt
pymongo==4.5.0
python-dotenv==1.0.0
Usage Instructions
Install dependencies:

bash
pip install -r requirements.txt
Set up MongoDB connection in .env file

Run the script:

bash
# Skip existing documents (default)
python process_vehicle_data.py /path/to/your/data/folder

# Update existing documents
python process_vehicle_data.py /path/to/your/data/folder update

# Drop and re-create documents
python process_vehicle_data.py /path/to/your/data/folder drop
Features
Reverse chronological processing: Processes folders from newest to oldest

Flexible actions: Skip, update, or drop/re-create documents

Comprehensive logging: Shows profile information for each action

Error handling: Robust error handling for file operations and database connections

MongoDB integration: Proper connection management with environment variables

Command line interface: Easy to use with command line parameters

The script will create three collections in MongoDB:

VehicleProfile: Stores vehicle profile information

Trips: Stores trip information linked to vehicle profiles

TripLog: Stores individual track log entries linked to trips

Each document includes timestamps and maintains relationships between the collections.



## Getting started

To make it easy for you to get started with GitLab, here's a list of recommended next steps.

Already a pro? Just edit this README.md and make it your own. Want to make it easy? [Use the template at the bottom](#editing-this-readme)!

## Add your files

- [ ] [Create](https://docs.gitlab.com/ee/user/project/repository/web_editor.html#create-a-file) or [upload](https://docs.gitlab.com/ee/user/project/repository/web_editor.html#upload-a-file) files
- [ ] [Add files using the command line](https://docs.gitlab.com/topics/git/add_files/#add-files-to-a-git-repository) or push an existing Git repository with the following command:

```
cd existing_repo
git remote add origin https://gitlab.com/mvineetsharma/torque_obd_data_import.git
git branch -M main
git push -uf origin main
```

## Integrate with your tools

- [ ] [Set up project integrations](https://gitlab.com/mvineetsharma/torque_obd_data_import/-/settings/integrations)

## Collaborate with your team

- [ ] [Invite team members and collaborators](https://docs.gitlab.com/ee/user/project/members/)
- [ ] [Create a new merge request](https://docs.gitlab.com/ee/user/project/merge_requests/creating_merge_requests.html)
- [ ] [Automatically close issues from merge requests](https://docs.gitlab.com/ee/user/project/issues/managing_issues.html#closing-issues-automatically)
- [ ] [Enable merge request approvals](https://docs.gitlab.com/ee/user/project/merge_requests/approvals/)
- [ ] [Set auto-merge](https://docs.gitlab.com/user/project/merge_requests/auto_merge/)

## Test and Deploy

Use the built-in continuous integration in GitLab.

- [ ] [Get started with GitLab CI/CD](https://docs.gitlab.com/ee/ci/quick_start/)
- [ ] [Analyze your code for known vulnerabilities with Static Application Security Testing (SAST)](https://docs.gitlab.com/ee/user/application_security/sast/)
- [ ] [Deploy to Kubernetes, Amazon EC2, or Amazon ECS using Auto Deploy](https://docs.gitlab.com/ee/topics/autodevops/requirements.html)
- [ ] [Use pull-based deployments for improved Kubernetes management](https://docs.gitlab.com/ee/user/clusters/agent/)
- [ ] [Set up protected environments](https://docs.gitlab.com/ee/ci/environments/protected_environments.html)

***

# Editing this README

When you're ready to make this README your own, just edit this file and use the handy template below (or feel free to structure it however you want - this is just a starting point!). Thanks to [makeareadme.com](https://www.makeareadme.com/) for this template.

## Suggestions for a good README

Every project is different, so consider which of these sections apply to yours. The sections used in the template are suggestions for most open source projects. Also keep in mind that while a README can be too long and detailed, too long is better than too short. If you think your README is too long, consider utilizing another form of documentation rather than cutting out information.

## Name
Choose a self-explaining name for your project.

## Description
Let people know what your project can do specifically. Provide context and add a link to any reference visitors might be unfamiliar with. A list of Features or a Background subsection can also be added here. If there are alternatives to your project, this is a good place to list differentiating factors.

## Badges
On some READMEs, you may see small images that convey metadata, such as whether or not all the tests are passing for the project. You can use Shields to add some to your README. Many services also have instructions for adding a badge.

## Visuals
Depending on what you are making, it can be a good idea to include screenshots or even a video (you'll frequently see GIFs rather than actual videos). Tools like ttygif can help, but check out Asciinema for a more sophisticated method.

## Installation
Within a particular ecosystem, there may be a common way of installing things, such as using Yarn, NuGet, or Homebrew. However, consider the possibility that whoever is reading your README is a novice and would like more guidance. Listing specific steps helps remove ambiguity and gets people to using your project as quickly as possible. If it only runs in a specific context like a particular programming language version or operating system or has dependencies that have to be installed manually, also add a Requirements subsection.

## Usage
Use examples liberally, and show the expected output if you can. It's helpful to have inline the smallest example of usage that you can demonstrate, while providing links to more sophisticated examples if they are too long to reasonably include in the README.

## Support
Tell people where they can go to for help. It can be any combination of an issue tracker, a chat room, an email address, etc.

## Roadmap
If you have ideas for releases in the future, it is a good idea to list them in the README.

## Contributing
State if you are open to contributions and what your requirements are for accepting them.

For people who want to make changes to your project, it's helpful to have some documentation on how to get started. Perhaps there is a script that they should run or some environment variables that they need to set. Make these steps explicit. These instructions could also be useful to your future self.

You can also document commands to lint the code or run tests. These steps help to ensure high code quality and reduce the likelihood that the changes inadvertently break something. Having instructions for running tests is especially helpful if it requires external setup, such as starting a Selenium server for testing in a browser.

## Authors and acknowledgment
Show your appreciation to those who have contributed to the project.

## License
For open source projects, say how it is licensed.

## Project status
If you have run out of energy or time for your project, put a note at the top of the README saying that development has slowed down or stopped completely. Someone may choose to fork your project or volunteer to step in as a maintainer or owner, allowing your project to keep going. You can also make an explicit request for maintainers.
