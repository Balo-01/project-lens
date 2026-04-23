# AI Development and Evaluation


## Folder structure
- *app.py* - main streamlit app. Keep there only the streamlit main logic.
- *README.md* - this file
- *requirements.txt* - all the python requirements for all the script in the app (with versions where needed)
- *components/* - a folder for streamlit components used in the app. Meaning a specific formatted container, a custom button etc
- *pages/* - useful if and when the app will become multipage
- *scripts/* - AI, Data, Processing scrips will go here. E.g. - all AI code will go in some_ai_script.py (example name), etc
- *utils/* - all functions that would generally help the scripting part, e.g. data formaters, string cleaners 
- *config/* - contains file for model initialisation, logging and other constants
- *logs/* - contains error and info logs. included in .gitignore
- *conversations/* - contains conversation history. included in .gitignore

## .env file
OPENAI_API_KEY=<your_api_key> 

DB_HOST=db

DB_NAME=ragdb

DB_USER=raguser

DB_PASSWORD=ragpass


## How to run with Docker 

Rancher Desktop MUST be installed, opened and its engine set to dockerd(moby). 

### Ports
Streamlit App: http://localhost:5001

Vector Database: http://localhost:5432

### Start the app (first time)
Docker:

```bash
   docker compose build streamlit
   docker compose run --rm frontend bun install
```

Make shortcut:

```bash
   make setup
```

This builds the Streamlit image and installs frontend dependencies into the Docker volume.

### Start the app
Docker:

```bash
   docker compose up
```

Make shortcut:

```bash
   make start
```

### Install frontend dependencies only
Docker:

```bash
   docker compose run --rm frontend bun install
```

Make shortcut:

```bash
   make frontend-install
```

### Ingest and index documents
Document ingestion is no longer triggered automatically when the app starts.
Run it explicitly after the containers are up, or whenever files in `documents/` change.

Docker:

```bash
   docker compose exec streamlit ./ingest.sh
```

Make shortcut:

```bash
   make ingest
```

### Stop the app
Docker:

```bash
   docker compose down
```

Make shortcut:

```bash
   make stop
```