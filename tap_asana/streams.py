"""Portfolio projects with live completion counts, and workspace users."""

from hotglue_singer_sdk import typing as th

from tap_asana.client import AsanaStream


class ProjectsStream(AsanaStream):
    """Full refresh includes task completion changes even when project modified_at is unchanged."""

    name = "projects"
    fields = "gid,resource_type"

    @property
    def path(self):
        return f"/portfolios/{self.config['portfolio_gid']}/items"

    schema = th.PropertiesList(
        th.Property("gid", th.StringType),
        th.Property("name", th.StringType),
        th.Property("modified_at", th.DateTimeType),
        th.Property("start_on", th.DateType),
        th.Property("due_on", th.DateType),
        th.Property("permalink_url", th.StringType),
        th.Property("owner", th.ObjectType(th.Property("gid", th.StringType))),
        th.Property(
            "current_status_update",
            th.ObjectType(
                th.Property("gid", th.StringType), th.Property("status_type", th.StringType)
            ),
        ),
        th.Property(
            "custom_fields",
            th.ArrayType(
                th.ObjectType(
                    th.Property("gid", th.StringType),
                    th.Property("name", th.StringType),
                    th.Property("text_value", th.StringType),
                    th.Property("number_value", th.NumberType),
                    th.Property(
                        "enum_value",
                        th.ObjectType(
                            th.Property("gid", th.StringType), th.Property("name", th.StringType)
                        ),
                    ),
                )
            ),
        ),
        th.Property(
            "task_counts",
            th.ObjectType(
                th.Property("num_tasks", th.IntegerType),
                th.Property("num_completed_tasks", th.IntegerType),
            ),
        ),
    ).to_dict()

    def post_process(self, row, context=None):
        if row.get("resource_type") != "project":
            return None
        project = self.fetch_data(
            f"/projects/{row['gid']}",
            "gid,name,modified_at,start_on,due_on,permalink_url,owner,"
            "current_status_update.status_type,custom_fields.gid,custom_fields.name,"
            "custom_fields.text_value,custom_fields.number_value,custom_fields.enum_value.name",
        )
        project["task_counts"] = self.fetch_data(
            f"/projects/{row['gid']}/task_counts", "num_tasks,num_completed_tasks"
        )
        return project


class UsersStream(AsanaStream):
    """Workspace users for owner resolution."""

    name = "users"
    fields = "gid,name,email"

    @property
    def path(self):
        return f"/workspaces/{self.config['workspace_gid']}/users"

    schema = th.PropertiesList(
        th.Property("gid", th.StringType),
        th.Property("name", th.StringType),
        th.Property("email", th.StringType),
    ).to_dict()
