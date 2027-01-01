from functools import partial

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse

from app.shared.crm.domain.exceptions import (
    CRMAccessDenied,
    CRMConflict,
    CRMError,
    CRMInvalidOperation,
    CRMRecordNotFound,
)

STATUS_BY_ERROR: dict[type[CRMError], int] = {
    CRMAccessDenied: status.HTTP_403_FORBIDDEN,
    CRMRecordNotFound: status.HTTP_404_NOT_FOUND,
    CRMConflict: status.HTTP_409_CONFLICT,
    CRMInvalidOperation: status.HTTP_422_UNPROCESSABLE_CONTENT,
}


async def _crm_error_response(
    status_code: int, _request: Request, exc: CRMError
) -> JSONResponse:
    return JSONResponse(status_code=status_code, content={"detail": str(exc)})


def register_crm_error_handlers(app: FastAPI) -> None:
    for error, status_code in STATUS_BY_ERROR.items():
        app.add_exception_handler(error, partial(_crm_error_response, status_code))
