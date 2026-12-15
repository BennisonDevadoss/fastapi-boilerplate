import pytest
from alembic import command
from alembic.config import Config


@pytest.mark.usefixtures("database")
def test_models_match_migrations(alembic_config: Config) -> None:
    """Fails when a model changed without a migration."""
    command.check(alembic_config)
