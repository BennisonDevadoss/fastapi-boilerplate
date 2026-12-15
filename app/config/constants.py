from enum import StrEnum


class ENVIRONMENT_TYPE(StrEnum):
    TEST = "test"
    STAGING = "staging"
    PRODUCTION = "production"
    DEVELOPMENT = "development"


class USER_ROLES(StrEnum):
    # Manages users and everything else in the system.
    ADMIN = "admin"

    # Default role for people who sign up.
    MEMBER = "member"


class QUEUES(StrEnum):
    DEFAULT = "default"
    EMAIL = "email"
