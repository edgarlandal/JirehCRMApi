from app.shared.crm.domain.exceptions import CRMConflict, CRMRecordNotFound


class TicketNotFound(CRMRecordNotFound):
    pass


class InvalidTicketTransition(CRMConflict):
    pass
