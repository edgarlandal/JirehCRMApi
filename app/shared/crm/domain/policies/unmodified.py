from collections.abc import Mapping

from app.shared.crm.domain.exceptions import CRMRecordModified


def ensure_unmodified(record: object, expected: Mapping[str, object] | None) -> None:
    """Exige que el registro conserve los valores en los que se basó la edición."""
    for name, value in (expected or {}).items():
        if getattr(record, name) != value:
            raise CRMRecordModified("Record was modified")
