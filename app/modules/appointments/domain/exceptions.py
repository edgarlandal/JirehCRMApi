from app.shared.crm.domain.exceptions import CRMInvalidOperation, CRMRecordNotFound


class AppointmentNotFound(CRMRecordNotFound):
    pass


class InvalidAppointmentInterval(CRMInvalidOperation):
    pass
