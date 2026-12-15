from typing import Annotated

from fastapi import Depends

from app.config.database import SessionDep
from app.services import SessionService, UserService


def get_session_service(session: SessionDep) -> SessionService:
    return SessionService(session)


def get_user_service(session: SessionDep) -> UserService:
    return UserService(session)


SessionServiceDep = Annotated[SessionService, Depends(get_session_service)]
UserServiceDep = Annotated[UserService, Depends(get_user_service)]
