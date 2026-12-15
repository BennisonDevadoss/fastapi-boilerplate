"""Repository pattern: the only layer that talks to the database.

Repositories flush but never commit. The calling service owns the transaction,
so it can combine several repositories in a single one.
"""

from .role_repository import RoleRepository
from .user_repository import UserRepository

__all__ = ["RoleRepository", "UserRepository"]
