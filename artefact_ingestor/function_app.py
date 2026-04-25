import logging
import azure.functions as func
from sources.sharepoint.sharepoint_artefact_ingestor import SharePointArtefactsIngestor
from sources.servicenow.servicenow_artefact_ingestor_v1 import (
    ServiceNowArtefactIngestorV1,
)
from sources.confluence.confluence_artefact_ingestor import ConfluenceArtefactsIngestor
from common.configuration import (
    ENABLE_SERVICENOW_INGESTION,
    ENABLE_CONFLUENCE_INGESTION,
    ENABLE_SHAREPOINT_INGESTION,
)

app = func.FunctionApp()


@app.timer_trigger(
    schedule="%SHAREPOINT_INGESTION_SCHEDULE%",
    arg_name="sharepointTrigger",
    run_on_startup=False,
    use_monitor=False,
)
async def sharepoint_artefact_ingestor(sharepointTrigger: func.TimerRequest) -> None:
    if sharepointTrigger.past_due:
        logging.info("The sharepoint timer is past due!")
    
    if __is_ingestion_enabled("sharepoint"):
        logging.info("Ingestion from SharePoint is enabled and running now.")
        await ingest_from_source("sharepoint")
    else:
        logging.info("Ingestion from SharePoint is disabled via configuration.")
    logging.info("Completing SharePoint ingestion schedule.")


@app.timer_trigger(
    schedule="%CONFLUENCE_INGESTION_SCHEDULE%",
    arg_name="confluenceTrigger",
    run_on_startup=False,
    use_monitor=False,
)
async def confluence_artefact_ingestor(confluenceTrigger: func.TimerRequest) -> None:
    if confluenceTrigger.past_due:
        logging.info("The confluence timer is past due!")
    
    if __is_ingestion_enabled("confluence"):
        logging.info("Ingestion from Confluence is enabled and running now.")
        await ingest_from_source("confluence")
    else:
        logging.info("Ingestion from Confluence is disabled via configuration.")
    logging.info("Completing Confluence ingestion schedule.")


@app.timer_trigger(
    schedule="%SERVICENOW_INGESTION_SCHEDULE%",
    arg_name="servicenowTrigger",
    run_on_startup=False,
    use_monitor=False,
)
async def servicenow_artefact_ingestor(servicenowTrigger: func.TimerRequest) -> None:
    if servicenowTrigger.past_due:
        logging.info("The servicenow timer is past due!")
    
    if __is_ingestion_enabled("servicenow"):
        logging.info("Ingestion from ServiceNow is enabled and running now.")
        await ingest_from_source("servicenow")
    else:
        logging.info("Ingestion from ServiceNow is disabled via configuration.")
    logging.info("Completing ServiceNow ingestion schedule.")


@app.route(route="local_dev", auth_level=func.AuthLevel.ANONYMOUS)
async def local_dev(req: func.HttpRequest) -> func.HttpResponse:
    logging.info(
        "This is only an endpoint for local testing do not use for Prod, and remove once deplyed to PROD."
    )
    source = req.params.get("source")
    if not source:
        return func.HttpResponse(
            "Please pass the parameter source for testing the ingestion from a particular source",
            status_code=400,
        )
    else:
        await ingest_from_source(source)
        return func.HttpResponse(
            "This HTTP triggered function executed successfully.", status_code=200
        )


async def ingest_from_source(source: str):
    match source:
        case "servicenow":
            ingester = ServiceNowArtefactIngestorV1()
            await ingester.ingest_artefacts()
        case "sharepoint":
            ingester = SharePointArtefactsIngestor()
            await ingester.ingest_artefacts()
        case "confluence":
            ingester = ConfluenceArtefactsIngestor()
            await ingester.ingest_artefacts()
        case _:
            logging.info("Source not configured")


def __is_ingestion_enabled(source: str) -> bool:
    if source == "servicenow":
        return ENABLE_SERVICENOW_INGESTION.lower() == "y"
    elif source == "confluence":
        return ENABLE_CONFLUENCE_INGESTION.lower() == "y"
    elif source == "sharepoint":
        return ENABLE_SHAREPOINT_INGESTION.lower() == "y"
    else:
        logging.error(f"Unknown source: {source}")
        return False
