from app.shared.crm.domain.exceptions import CRMAccessDenied, CRMRecordNotFound


class TicketCommentNotFound(CRMRecordNotFound):
    pass


class TicketCommentEditDenied(CRMAccessDenied):
    pass
