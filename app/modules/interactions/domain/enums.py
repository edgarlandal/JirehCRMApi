from enum import Enum


class InteractionChannel(str, Enum):
    CALL = "CALL"
    EMAIL = "EMAIL"
    WHATSAPP = "WHATSAPP"
    MEETING = "MEETING"
    NOTE = "NOTE"
