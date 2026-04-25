---
page_type: sample
description: "Azure Function for Artefact Ingestor."
languages:
- python
products:
- azure
- azure-functions
---

## Local Testing

To try the application on your local machine:

### Create a local env file

Create a file named "local.settings.json" with the following information


`
{
  "IsEncrypted": false,
  "Values": {
    "AzureWebJobsStorage": "",
    "FUNCTIONS_WORKER_RUNTIME": "python"
  }
}
`
<br/> 

### Creating python environment

`python -m venv .venv`

### Install the requirements

`pip install -r requirements.txt`

### Start the application

`func host start --port 7072`


## Next Steps

Review the application architecture to see how API is deployed in Azure App service