from dataclasses import asdict
from pathlib import Path

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse

from src.modules.document.application.queries import DownloadDocumentQuery, GetDocumentsQuery
from src.seedwork.domain.value_objects import GenericUUID

from ..dependencies import ApplicationDep, PaginationQueryDep, authenticate
from ..schemas.file_manage import DocumentInfo
from ..schemas.paginate import PaginationResponse

module_item = Path(__file__).stem

router = APIRouter(
    prefix=f"/{module_item}", tags=[module_item], responses={404: {"description": "NotFound"}}
)


@router.get(
    "/documents",
    summary="取得文件列表",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["view_page"]))],
    response_model=PaginationResponse[DocumentInfo],
)
async def get_documents(application: ApplicationDep, pagination: PaginationQueryDep):
    query = GetDocumentsQuery()
    total, documents = await application.execute(query, pagination)
    return PaginationResponse[DocumentInfo](
        **asdict(pagination),
        total=total,
        items=[DocumentInfo(**asdict(document)) for document in documents],
    )


@router.get(
    "/documents/{document_id}",
    summary="取得文件",
    dependencies=[Depends(authenticate(module_item=module_item, permissions=["view_page"]))],
    response_class=StreamingResponse,
)
async def get_document(document_id: GenericUUID, application: ApplicationDep):
    query = DownloadDocumentQuery(document_id=document_id)
    document = await application.execute(query)
    return StreamingResponse(
        content=document.stream,
        media_type=document.content_type,
        headers={"Content-Disposition": f'attachment; filename="{document.filename}"'},
    )
