---
page_type: sample
description: "Web API Service Agent."
languages:
- python
products:
- azure
- azure-app-service
---

## Local Testing

To try the application on your local machine:

### Create a local env file

To be able to run in local create a local .env file with the following keys

`IS_DEVELOPMENT=Y`
<br/>
`AZURE_SQL_CONNECTIONSTRING=<database connection string>`
<br/> 

### Creating python environment

`python -m venv .venv`

### Install the requirements

`pip install -r requirements.txt`

### Start the application

`uvicorn main:app --reload`

### Example call

http://127.0.0.1:8000/docs

This would provide the swagger page to invoke the api

## Next Steps

Review the application architecture to see how API is deployed in Azure App service