# Torque_OBD_Data_Import

## Deepseek Prompt
```
scan thru the root directory folder structure like in reverse chronicle order 

1711321739034->profile.properties
1711321739034->trackLog.csv

1711502934887->profile.properties
1711502934887->trackLog.csv

read profile.properties and create document in VehicleProfile collection in Mongodb if exists

read profile.properties and create document in Trips collection in Mongodb for VehicleProfile document

read trackLog.csv at same level and create documents in TripLog collection with oid as relation key obtained from profile.properties

Prompt for source folder along with argument below

While running accept the command line parameter to confirm if folder exists, then present the skip, update or drop and re-create the documents. 

If no argument passed default skip. Log the info from profile.properties in console for each action

Create a python script to perform the above actions with mongodb connection.
Save Mongodb connection in db/conn.py and in .env file. and use .env at priority
```


# Project Structure
```
project/
├── Data/
├── db/
│   └── conn.py
├── .env
├── requirements.txt
└── process_vehicle_data.py
```
## 1. Environment Configuration (.env)
```
MONGODB_URI=mongodb://localhost:27017/
DATABASE_NAME=vehicle_tracking
```
## 2. Database Connection (db/conn.py)
```

import os
from pymongo import MongoClient
from dotenv import load_dotenv
load_dotenv()
def get_database():
  ...

```

## 3. Main Script (process_vehicle_data.py)
```
python
import os
import sys
import glob
from pathlib import Path
from datetime import datetime
import csv
from db.conn import get_database
from dotenv import load_dotenv
load_dotenv()

class VehicleDataProcessor:
    def __init__(self, source_folder):
    .......
```

## 4. Requirements (requirements.txt)
```
pymongo==4.5.0
python-dotenv==1.0.0
```

# Usage Instructions

## Install dependencies:
``` 
bash
pip install -r requirements.txt
Set up MongoDB connection in .env file
```
## Run the script:
```

bash
# Skip existing documents (default)
python process_vehicle_data.py /path/to/your/data/folder

# Update existing documents
python process_vehicle_data.py /path/to/your/data/folder update

# Drop and re-create documents
python process_vehicle_data.py /path/to/your/data/folder drop

```

## Sample Output
```
Processing folder: 1711502934887

==================================================
Folder: 1711502934887
Action: skip
Profile Information:
  profile: ciaz
  time: 13770.489
  distanceWhilstConnectedToOBD: 152.3930931079433
  distance: 152.3930931079433
==================================================
Created VehicleProfile with ID: 68f09c02ffc7e8fb91f8f4cb
Created Trip with ID: 68f09c02ffc7e8fb91f8f4cc
Created 12978 TripLog documents
Processed 12978 track log entries

Processing folder: 1711321739034

==================================================
Folder: 1711321739034
Action: skip
Profile Information:
  profile: ciaz
  time: 0.0
  distanceWhilstConnectedToOBD: 2.907756195899106
  distance: 2.907756195899106
==================================================
Created VehicleProfile with ID: 68f09c05ffc7e8fb91f9277f
Created Trip with ID: 68f09c05ffc7e8fb91f92780
No track logs to process for trip: 68f09c05ffc7e8fb91f92780
Processed 0 track log entries

Processing completed: 79/79 folders processed successfully
```


# Features
* **Reverse chronological processing:** Processes folders from newest to oldest

* **Flexible actions:** Skip, update, or drop/re-create documents
* **Comprehensive logging:** Shows profile information for each action
* **Error handling:** Robust error handling for file operations and database connections
* **MongoDB integration:** Proper connection management with environment variables
* **Command line interface:** Easy to use with command line parameters

### The script will create three collections in MongoDB:

* **VehicleProfile:** Stores vehicle profile information

* **Trips:** Stores trip information linked to vehicle profiles

* **TripLog:** Stores individual track log entries linked to trips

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
