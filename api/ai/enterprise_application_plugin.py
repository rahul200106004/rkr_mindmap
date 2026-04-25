from semantic_kernel.functions import kernel_function
from typing import Annotated
from ai.ai_search_client import AISearchClient
from ai.eam_api_client import EAMApiClient
from common.request_context import RequestContext


class EAMPlugin:
    def __init__(self, context: RequestContext):
        self.current_user = context.user_id
        self.eam_api_client = EAMApiClient(context)

    @kernel_function(
        description="Provides metadata about application from Enterprise Application Management (EAM). "
        "AI agents must make use of this tool for the following type of queries:"
        "Who is the application manager for <App Name or Id> ?:"
        "Who is the service owner for <App Name or Id> ?:"
        "Who is the domain architect for <App Name or Id> ?:"
        "Which line of business is responsible for <App Name or Id> ?:"
        "What is the BGW rating for <App Name or Id> ?: (hint look at values : itSecurityDetails.bgwCategorization)"
        "What are the CIA values for <App Name or Id> ?: (hint look at values : itSecurityDetails.confidentiality, itSecurityDetails.integrity, itSecurityDetails.availability)"
        "Does <App Name or Id> have any AI usage?: (hint look at values : aiUsage, aiTechnologySource, aiEuCategory)"
        "What AI category is assigned to <App Name or Id> ?: (hint look at values : aiUsage, aiTechnologySource, aiEuCategory)"
        "What is the DR/ER requirement for <App Name or Id> ?: (hint look at values : drClassTechnical, drClassDemandRequirement. Note: state only the value as is do not explain the meaning of DR class or requirement)"
        "What is the DR/ER class for <App Name or Id> ?: (hint look at values : drClassTechnical, drClassDemandRequirement. Note: state only the value as is do not explain the meaning of DR class or requirement)"
        "What is the description for <App Name or Id> ?:"
        "What is the (lifecycle) status for <App Name or Id> ?: (hint look at values : internalLifecycle)"
        "What is the hosting type for <App Name or Id> ?: (hint look at values : serviceHostingModel)"
        "What is the authentication/ authorization mechanism used by <App Name or Id> ?: (hint look at values : authenticationMechanism, authorization)"
        "What region is used by <App Name or Id> ?: (hint look at values : regionOfDataStorage, regionOfAdministration)"
        "Which DR/ER pattern is implemented by <App Name or Id> ?: (hint look at values : drPatternImplemented. Note: state only the value as is do not explain the meaning of DR class or requirement)"
        "Give me details about <App Name or Id> ?:"
    )
    async def get_application_metadata_by_name_or_id(
        self,
        app_id: Annotated[
            str | None,
            "Application identifier. Sometimes known as EAM Id or BSN Id. EAM Ids are numeric. BSN Ids start with BSN."
            "e.g. For question like 'Give me the details for EAMID 205433' or 'Give me the details for BSNID BSN123455', app_id is '205433' or 'BSN123455'",
        ] = None,
        app_name: Annotated[
            str | None,
            "Application name. Full or partial name of the application. "
            "e.g. For question like 'Who is the application manager for Document Review Assistant', app_name is 'Document Review Assistant'",
        ] = None,
    ) -> Annotated[str, "Application metadata. Returned generally in json format."]:
        metadata = await self.eam_api_client.get_application_metadata(app_id, app_name)
        return metadata

    @kernel_function(
        description="Provides metadata about applications from Enterprise Application Management (EAM) for Current user is responsible for. "
        "AI agents must make use of this tool for the following type of queries:"
        "What applications am I responsible for?"
        "List all applications I am responsible for?"
        "Which all applications do I manage?"
        "Which applications are tagged to me as service owner?"
        "Which applications are tagged to me as application manager?"
        "Which applications are tagged to me as domain architect?"
        "Which applications are tagged to me?"
    )
    async def get_applications_responsible_for_me(
        self,
    ) -> Annotated[str, "Application metadata. Returned generally in json format."]:
        # Assuming user_id is in email format
        current_user = self.current_user.split("@")[0]
        metadata = await self.eam_api_client.get_responsible_apps_for_user_id(
            current_user
        )
        return metadata

    @kernel_function(
        description="Provides metadata about applications from Enterprise Application Management (EAM) for given user is responsible for. "
        "AI agents must make use of this tool for the following type of queries:"
        "What applications A02725 or A02725@uniper.energy responsible for?. A02725 or A02725@uniper.energy being the user id."
        "List all applications for which <user id> is responsible for?"
        "Which all applications do <user id> manage?"
        "Which applications are tagged to <user id> as service owner?"
        "Which applications are tagged to <user id> as application manager?"
        "Which applications are tagged to <user id> as domain architect?"
        "Which applications are tagged to <user id>?"
    )
    async def get_applications_responsible_for_user_id(
        self,
        user_id: Annotated[
            str,
            "User ID of the user to query applications for. This is a mandatory parameter.",
        ],
    ) -> Annotated[str, "Application metadata. Returned generally in json format."]:
        # If user id is in email format
        current_user_id = user_id.split("@")[0]
        metadata = await self.eam_api_client.get_responsible_apps_for_user_id(
            current_user_id
        )
        return metadata

    @kernel_function(
        description="Provides metadata about applications from Enterprise Application Management (EAM) for a given user name is responsible for. "
        "AI agents must make use of this tool for the following type of queries:"
        "What applications Fred Bloggs responsible for?. Fred Blogs being the last name and first name of the user."
        "List all applications for which <user name> is responsible for?. <user name> being the last name and first name of the user."
        "Which all applications do <user name> manage? <user name> being the last name and first name of the user."
        "Which applications are tagged to <user name> as service owner?"
        "Which applications are tagged to <user name> as application manager?"
        "Which applications are tagged to <user name> as domain architect?"
        "Which applications are tagged to <user name>?"
    )
    async def get_applications_responsible_for_given_user(
        self,
        last_name: Annotated[
            str,
            "Last name of the user to query applications for. This is a mandatory parameter. Also must have atleast 3 characters.",
        ],
        first_name: Annotated[
            str | None,
            "First name of the user to query applications for. This is a mandatory parameter. Also must have atleast 3 characters.",
        ] = None,
    ) -> Annotated[str, "Application metadata. Returned generally in json format."]:
        metadata = await self.eam_api_client.get_responsible_apps_for_username(
            last_name, first_name
        )
        return metadata

    @kernel_function(
        description="Searches and Provides metadata about applications for different BGW categories. "
        "The BGW categories are: Black, Grey, White, WhiteMC"
        "Black - Data processing outside the country is prohibited by law. Offshoring of data is not allowed and must be processed within the respective country."
        "Grey - Special categories of personal data are processed. Offshoring is not allowed and data must not leave the EU/EEA."
        "White - No personal data is processed. Offshoring is allowed, provided that no personal data is processed."
        "WhiteMC - Common personal data is processed, excluding special categories. Offshoring is possible under certain conditions, such as setting up European Model Clauses (EUMC) and Data Processing Agreements."
        "For a link to servicenow page which lists applications for given BGW category, use get_servicenow_page_for_bgw_category_query function."
    )
    async def get_applications_by_bgw_category(
        self,
        bgw_category: Annotated[
            str,
            "BGW category to query applications for. This is a mandatory parameter. Must be one of Black, Grey, White, WhiteMC",
        ],
    ) -> Annotated[str, "Application metadata. Returned generally in json format. Include id, name and url in the response."]:
        metadata = await self.eam_api_client.get_app_metadata_by_bgw_category(
            bgw_category
        )
        return metadata

    @kernel_function(
        description="This function provides a link to servicenow page which lists applications for given BGW category. "
        "This is useful when there are too many applications to list in the response. AI agent can use this as a reference / source link to user."
        "AI agents can make use of this tool along with get_applications_by_bgw_category to provide list of applications for a given BGW category, and a link to all apps belonging to that category."
        "The Allowed values for BGW categories are: Black, Grey, White, White MC"
    )
    async def get_servicenow_page_for_bgw_category_query(
        self,
        bgw_category: Annotated[
            str,
            "BGW category to query applications for. This is a mandatory parameter. Must be one of Black, Grey, White, WhiteMC",
        ],
    ) -> Annotated[str, "Application metadata. Returned generally in json format."]:
        bgw_category_id = ""
        match bgw_category.lower():
            case "black":
                bgw_category_id = "6"
            case "grey":
                bgw_category_id = "4"
            case "white":
                bgw_category_id = "2"
            case "whitemc" | "white mc":
                bgw_category_id = "3"
            case _:
                return "Invalid BGW category. Allowed values are Black, Grey, White, WhiteMC"

        return f"https://uniperprod.service-now.com/now/nav/ui/classic/params/target/cmdb_ci_business_app_list.do?sysparm_query=u_bgw_categorization%3D{bgw_category_id}"
