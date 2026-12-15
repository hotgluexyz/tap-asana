"""Asana tap class."""

from __future__ import annotations

from hotglue_singer_sdk import Stream, Tap
from hotglue_singer_sdk import typing as th  # JSON schema typing helpers
from typing_extensions import override

from tap_asana.streams import (
    ProjectsStream,
    UsersStream,
)

STREAM_TYPES = [
    ProjectsStream,
    UsersStream,
]


class TapAsana(Tap):
    """Singer tap for Asana."""

    name = "tap-asana"

    config_jsonschema = th.PropertiesList(
        th.Property(
            "access_token",
            th.StringType,
            required=True,
            description="Asana personal access token (sensitive).",
        ),
        th.Property("workspace_gid", th.StringType, required=True),
        th.Property("portfolio_gid", th.StringType, required=True),
    ).to_dict()

    @override
    def discover_streams(self) -> list[Stream]:
        """Return a list of discovered streams."""
        return [stream_class(tap=self) for stream_class in STREAM_TYPES]


if __name__ == "__main__":
    TapAsana.cli()
