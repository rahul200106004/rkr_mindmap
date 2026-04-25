from fastapi import APIRouter, Request, Depends
from ai.schemas import ChatResponse, ChatRequest, FeedbackResponse, FeedbackRequest
from uuid import uuid4
from life_span import lifespan
from common.request_context import RequestContext
from ai.knowledge_retrieval_agent import KnowledgeRetrievalAgent
from dependencies import azure_auth_scheme, get_user, get_token_on_behalf_of_user
import logging

router = APIRouter(lifespan=lifespan)
knowledge_agent = KnowledgeRetrievalAgent()
logger = logging.getLogger("uvicorn")


@router.post(
    "/chat",
    tags=["Chat session"],
    response_model=ChatResponse,
    dependencies=[Depends(azure_auth_scheme)],
)
async def process_chat_request(request: Request, chat_request: ChatRequest):
    if not chat_request.session_id:
        chat_request.session_id = str(uuid4())
    user_id = get_user(request)
    user_graph_token = get_token_on_behalf_of_user(request)
    logger.info(
        f"Processing message from user : {user_id} for session: {chat_request.session_id}"
    )
    context = RequestContext(
        user_id=user_id if user_id else "System",
        llm_http_client=request.app.llm_http_client,
        eam_http_client=request.app.eam_http_client,
        user_access_token=user_graph_token,
    )
    return await knowledge_agent.run(chat_request, context)


@router.post(
    "/chat/feedback",
    tags=["Record chat feedback"],
    response_model=FeedbackResponse,
    dependencies=[Depends(azure_auth_scheme)],
)
def process_feedback_request(request: Request, feedback_request: FeedbackRequest):
    user_id = get_user(request)
    logger.info(
        f"Processing feedback from user : {user_id} for session: {feedback_request.session_id}"
    )
    return knowledge_agent.store_feedback(
        feedback_request, user_id if user_id else "System"
    )
