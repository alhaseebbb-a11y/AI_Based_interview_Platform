from enum import Enum


class StorageProvider(str, Enum):
    LOCAL = "local"
    S3 = "s3"
    AZURE = "azure"



class LLMProvider(str, Enum):
    OLLAMA = "ollama"
    API = "api"
    OPENAI = "openai"
    ANTHROPIC = "anthropic"


class CandidateStatus(str, Enum):
    PENDING = "PENDING"
    REJECTED = "REJECTED"
    PASSED = "PASSED"
    DISQUALIFIED = "DISQUALIFIED"
    COMPLETED = "COMPLETED"


class ProctorEventType(str, Enum):
    TAB_SWITCH = "TAB_SWITCH"
    FOCUS_LOST = "FOCUS_LOST"


class UserRole(str, Enum):
    RECRUITER = "RECRUITER"
    CANDIDATE = "CANDIDATE"

